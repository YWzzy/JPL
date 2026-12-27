"""《风过青湾》M16 大淵笹場茶园的小件：资产包 tea。茶垄、农道是网页按地形现场铺的（roam/tea.js），这里只有摆在上面的东西和茶叶贴图。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python scripts/m16_tea.py -- tea
调试：M16_SHOT=<目录> 出单件检查图；M16_DRY=1 不写资产包；M4_REPAINT=<贴图名> 重画贴图。

每件原点在自己的落地中心，正面朝 −Y；COL_<件>_n、WALK_<件>_n、MARK_<类别>_<件>_n（带 of=<件>）和件摆在一起。
  WALL_0..2  低石垣，长 2 米（x 从 −1 到 1），墙面在 y=0，后面是长草的土坡，网页把它顺着地面错切着接起来
  HUT        农具小屋 4.4 × 3.2 米，石脚往下 2.4 米，坡地上不露空
  SEKI       野点的茶席：长凳铺红毡、大红伞、茶碗点心      SIGN 木牌      KAGO 竹篓      HASAMI 采茶剪和接叶子的布袋      BAKO 装茶青的木箱
尺寸都是按常见实物估的，没有查测绘资料；木牌上的地名是真名，其余图案原创。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("wb_m13_ways", S + "/m13_ways.py")
W = importlib.util.module_from_spec(spec)
sys.modules["wb_m13_ways"] = W
spec.loader.exec_module(W)
R, T, K, X = W.R, W.T, W.K, W.X

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
box, cbox, beam, bar, rod, quad, poly, disc, fill, at = T.box, T.cbox, T.beam, T.bar, T.rod, T.quad, T.poly, T.disc, T.fill, T.at
PRE, SHOT = "TEX_M16_tea_", os.environ.get("M16_SHOT", "")
STONE = ["#8F8A7C", "#A19A8A", "#7F7C72", "#B0A996", "#938770", "#86857C"]
OLD = ["#B7A084", "#A8937A", "#C2AC8E", "#9C8D7C", "#C9B495"]
GRASS = ("#6E9D4C", "#82AE58", "#5C8B46", "#94B862", "#A9B96A")
TEA = ("#8FBF3E", "#A6CF52", "#78A835", "#B9DA66")
pick = lambda r, c: c[int(r.integers(len(c)))]

T.GLYPH.update({
    "淵": [[(.10, .90), (.20, .78)], [(.04, .62), (.15, .53)], [(.06, .10), (.22, .42)], [(.40, .95), (.39, .40), (.30, .04)], [(.92, .95), (.92, .04)], [(.36, .50), (.96, .50)], [(.54, .94), (.54, .73), (.76, .73)], [(.76, .96), (.76, .58)], [(.54, .42), (.54, .06)], [(.54, .26), (.76, .26)], [(.76, .42), (.76, .04)]],
    "笹": [[(.20, .98), (.06, .76)], [(.12, .86), (.44, .86)], [(.28, .86), (.34, .74)], [(.62, .98), (.50, .78)], [(.56, .86), (.92, .86)], [(.72, .86), (.78, .74)], [(.04, .46), (.96, .46)], [(.27, .66), (.27, .08), (.92, .08)], [(.52, .68), (.52, .26)], [(.76, .68), (.76, .26)], [(.52, .26), (.76, .26)]],
    "場": [[(.04, .66), (.34, .66)], [(.19, .92), (.19, .22)], [(.02, .16), (.36, .27)], [(.48, .95), (.48, .62), (.86, .62), (.86, .95), (.48, .95)], [(.48, .78), (.86, .78)], [(.38, .50), (.98, .50)], [(.54, .50), (.36, .22)], [(.50, .36), (.93, .36), (.86, .04), (.74, .05)], [(.66, .36), (.46, .06)], [(.80, .36), (.62, .04)]],
})


_put = lambda g, x, w: [[(x + w * a, b) for a, b in st] for st in g]               # 偏旁：把现成的字压窄了放一边
T.GLYPH.update({
    "肥": _put(T.GLYPH["月"], -.02, .48) + [[(.54, .90), (.54, .10), (.98, .10), (.98, .28)], [(.54, .90), (.94, .90), (.94, .50), (.54, .50)], [(.74, .90), (.74, .50)]],
    "料": _put(T.GLYPH["米"], -.02, .54) + [[(.62, .86), (.72, .74)], [(.60, .62), (.70, .50)], [(.54, .30), (.99, .38)], [(.84, .96), (.84, .02)]],
})


def tex_leaf():
    """茶垄的表面：一格 1.4 m。暗底上一层层小叶，越往上越亮，叶尖一点高光。颜色由着色器按季节给，这里主要管明暗和叶形。"""
    def paint():
        p, r = K.Painter(PRE + "Leaf", 1024, 1.4, "#33471F", seed=1621), np.random.default_rng(162)
        p.strokes(90, (.20, .50), (.12, .28), ["#2C3E1B", "#3A5023", "#30451D"], ang=(0, 2), brush="wash", alpha=.9, brk=(.1, .4))
        for n, L, w, cc, b in ((2200, (.050, .085), (.020, .032), ["#3D5726", "#465F2B", "#39511F"], (.05, .45)), (2400, (.045, .080), (.018, .029), ["#537033", "#5E7C38", "#4B692D"], (.25, .65)), (1900, (.040, .072), (.016, .026), ["#6F8F41", "#7D9C49", "#65853A"], (.45, .85)), (820, (.034, .060), (.012, .021), ["#93B056", "#A3BD63", "#88A64E"], (.65, 1))):
            p.strokes(n, L, w, cc, ang=(pi / 2, .85), brush="leaf", grain=.10, jit=.05, brk=b)
        p.strokes(900, (.020, .045), (.0025, .0045), ["#C3D58A", "#B5C97A"], ang=(pi / 2, .9), brush="line", brk=(.8, 1))
        p.strokes(170, (.03, .06), (.010, .018), ["#2F431D", "#35491F"], ang=(0, 2), brush="leaf", brk=(0, .15))
        return p.render()
    return K.tex(PRE + "Leaf", paint)


CELL = dict(name=(.05, .55, 3.95, 1.95), sub=(.05, .05, 3.95, .45))


def tex_sign():
    """木牌：四个大字“大淵笹場”，底下一行茶叶和富士山的小画。"""
    def paint():
        p, r = K.Painter(PRE + "Sign", (1024, 512), (4.0, 2.0), "#A88A63", tile=False, seed=1622), np.random.default_rng(163)
        fill(p, 0, 0, 4, 2, ["#AE9069", "#A5875F", "#B4976F", "#9F8259"], n=9, over=1.05, jit=.02, grain=.06)
        p.strokes(120, (.3, 1.4), (.006, .016), ["#8B7050", "#947957", "#BFA37B"], ang=(0, .02), brush="line", brk=(.1, .6))
        R.write(p, r, "大淵笹場", .30, .78, .74, "#2E2722", 1.16, w=.125)
        for i in range(12):
            q = (i + .5) / 12
            at(p, [(3.35, .10 + q * .28)], .62 * (1 - q) ** 1.35 + .05, .036, "#F1EBDD" if q > .60 else "#5E7C93", 0, da=0)
        for x in np.linspace(.35, 2.7, 9):
            for s in (-1, 1):
                at(p, [(x + s * .06, .24)], .17, .062, ["#5E8A3A", "#74A048"], pi / 2 - s * .75, "leaf", da=.05)
            at(p, [(x, .20)], .16, .012, "#3F6B2C", pi / 2, "line", da=.03)
        return p.render()
    return K.tex(PRE + "Sign", paint)


BITS = dict(cal=(.05, 1.05, .65, 1.95), bagA=(.75, 1.25, 1.95, 1.95), bagB=(.75, .45, 1.95, 1.15), note=(.05, .55, .65, .95), t0=(.05, .20, .25, .45), t1=(.35, .20, .55, .45), warn=(.65, .05, 1.25, .35), dial=(1.35, .05, 1.70, .40))


def tex_bits():
    """小屋里的零碎：月历、两种肥料袋的印花、贴在墙上的作业表、地块标桩的号码、风扇箱上的警示、挂钟。都是自己画的。"""
    def paint():
        p, r = K.Painter(PRE + "Bits", 1024, 2.0, "#D9D3C4", tile=False, seed=1623), np.random.default_rng(164)

        def bg(n, cols, k=5):
            x0, y0, x1, y1 = BITS[n]
            fill(p, x0, y0, x1, y1, cols, n=k, over=1.05, jit=.008, grain=.04)
            return x0, y0, x1, y1
        x0, y0, x1, y1 = bg("cal", ["#F3EFE3", "#EDE8DA"])                          # 上半张是茶园和富士山，下半张是日子
        fill(p, x0 + .03, y0 + .48, x1 - .03, y1 - .03, ["#9CC3D8", "#A9CCDD", "#8FB9D1"], n=5, over=1.03, jit=.006, grain=.03)
        for i in range(9):
            q = (i + .5) / 9
            at(p, [((x0 + x1) / 2, y0 + .56 + q * .19)], .44 * (1 - q) ** 1.3 + .04, .028, "#F6F1E6" if q > .55 else "#6D8AA4", 0, da=0)
        for i in range(5):
            at(p, [((x0 + x1) / 2, y0 + .50 + i * .018)], .53, .020, ["#5E8A3A", "#7FAF46"][i % 2], .03 * (-1) ** i, da=.01)
        R.write(p, r, "5月", x0 + .05, y0 + .345, .10, "#C94434", 1.1, w=.14) if "5" in T.GLYPH else R.write(p, r, "月", x0 + .05, y0 + .345, .10, "#C94434", 1.1, w=.14)
        for j in range(5):
            for i in range(7):
                if (j, i) not in ((0, 0), (0, 1), (4, 5), (4, 6)):
                    at(p, [(x0 + .065 + i * .078, y0 + .285 - j * .058)], .030, .024, "#C94434" if i == 0 else "#5B6266", 0, "dab", da=0)
        at(p, [(x0 + .065 + 3 * .078, y0 + .285 - .058)], .070, .060, "#E2A33A", 0, "dab", da=0); at(p, [(x0 + .065 + 3 * .078, y0 + .285 - .058)], .030, .024, "#5B6266", 0, "dab", da=0)      # 圈出来的八十八夜
        for n, cols, ink, word in (("bagA", ["#E9E6DA", "#E2DECF"], "#3E7F4A", "茶肥料"), ("bagB", ["#D9E3E8", "#D0DCE3"], "#2F5F96", "花肥料")):
            x0, y0, x1, y1 = bg(n, cols, 6)
            for y, h in ((y1 - .10, .10), (y0 + .09, .08)):
                at(p, [((x0 + x1) / 2, y)], x1 - x0 - .06, h, ink, 0, da=0)
            R.write(p, r, word, x0 + .22, y0 + .25, .24, ink, 1.12, w=.14)
            for k in range(5):
                at(p, [(x0 + .10, y0 + .20 + k * .07)], .10, .034, "#7FAF46", .9 * (-1) ** k, "leaf", da=.05)
            at(p, [((x0 + x1) / 2, y0 + .175)], .66, .022, ink, 0, "line", da=0)
        x0, y0, x1, y1 = bg("note", ["#F2EBD4", "#EADFC0"], 4)
        for i in range(6):
            at(p, [((x0 + x1) / 2, y1 - .06 - i * .056)], .48, .010, "#6B655C", 0, "line", da=.004)
        for i in range(4):
            at(p, [(x0 + .12 + i * .13, (y0 + y1) / 2)], .32, .008, "#6B655C", pi / 2, "line", da=.004)
        for _ in range(9):
            at(p, [(x0 + .07 + int(r.integers(4)) * .13, y1 - .09 - int(r.integers(5)) * .056)], .05, .022, ["#C94434", "#3F6E93"][int(r.integers(2))], .5, da=.2)
        for n, w in (("t0", "3"), ("t1", "8")):
            x0, y0, x1, y1 = bg(n, ["#F1EDE1", "#E8E3D5"], 3)
            if w in T.GLYPH:
                R.write(p, r, w, x0 + .055, y0 + .05, .15, "#33507A", 1.0, w=.17)
            else:
                at(p, [((x0 + x1) / 2, (y0 + y1) / 2)], .12, .03, "#33507A", pi / 2, da=0)
        x0, y0, x1, y1 = bg("warn", ["#EBBE3A", "#E4B531"], 3)
        for i in range(5):
            at(p, [(x0 + .05 + i * .13, (y0 + y1) / 2)], .34, .05, "#33353A", 1.05, da=0)
        x0, y0, x1, y1 = bg("dial", ["#F4F1E6"], 3)
        c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        for i in range(12):
            t = i * TAU / 12
            at(p, [c + .135 * np.array([cos(t), sin(t)])], .030, .012, "#33353A", t, da=0)
        for t, L in ((.9, .09), (2.3, .12)):
            at(p, [c + L / 2 * np.array([cos(t), sin(t)])], L, .013, "#33353A", t, da=0)
        return p.render()
    return K.tex(PRE + "Bits", paint)


M = None


def mats():
    global M
    W.mats()
    M = W.M
    for k, t, sp, web in (("grass", K.tex("TEX_M13_Waters_Grass"), 4.0, dict(body="base = wbGrassYear(base, P.xy);")), ("old", K.tex("TEX_M13_Shrine_OldWood"), (2.0, 1.0), None), ("weave", K.tex("TEX_M7_Room_Weave"), .6, None), ("board", tex_sign(), (4.0, 2.0), None), ("bits", tex_bits(), 2.0, None), ("steel", K.tex("TEX_M7_Room_Metal"), .8, None), ("tealeaf", tex_leaf(), 1.4, None)):
        M.put(k, K.mat_paint("MAT_M16_Tea_" + k.capitalize(), *t, sp), np.ones(3) if k in ("board", "bits") else K.mean_hex(t[0]), web)
    M.put("sprout", K.mat_plant("MAT_M16_Tea_Sprout"), np.ones(3), dict(body="if (!gl_FrontFacing) N = -N;"))
    for m in M.list:
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    T.LIT = tuple(T.LIT) + ("board", "bits")


def pic(a, n, V, off=0.0):
    tab, m = (BITS, "bits") if n in BITS else (CELL, "board")
    a.put(K.Piece(V, [(0, 1, 2, 3)], None, np.array(R.cell_uv([(0, 0), (1, 0), (1, 1), (0, 1)], tab[n], .02))), m, "#FFFFFF", 0)


def sack(a, x, y, z, yaw, print_="bagA", L=.62, W_=.42, h=.13):
    """一袋肥料：四角收着、中间鼓，正面印着字。"""
    r = a.rng
    n, m = 7, 5
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    U, V = U.ravel(), V.ravel()
    e = np.clip(1 - np.maximum(abs(U) ** 3, abs(V) ** 3), 0, 1) ** .55
    P = np.stack([L / 2 * U * (1 - .06 * abs(V) ** 3), W_ / 2 * V * (1 - .10 * abs(U) ** 3), h * (.42 + .58 * e) + r.normal(0, .004, n * m)], 1)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
    uv = np.array(R.cell_uv([(0, 0), (1, 1)], BITS[print_], .02))                 # 和 pic 同一套换算
    q = np.array([[uv[0][0] + (uv[1][0] - uv[0][0]) * (U[k] + 1) / 2, uv[0][1] + (uv[1][1] - uv[0][1]) * (V[k] + 1) / 2] for f in F for k in f])
    rim = [i for i in range(n)] + [j * n + n - 1 for j in range(1, m)] + [(m - 1) * n + i for i in range(n - 2, -1, -1)] + [j * n for j in range(m - 2, 0, -1)]
    b = P[rim]
    k = len(rim)
    with a.at((x, y, z), yaw):
        a.put(K.Piece(P, F, None, q), "bits", "#FFFFFF", .02, smooth=True, occ=.2)
        S_ = np.concatenate([b, b * [1.02, 1.02, .5], b * [.95, .95, 0]])
        a.put(K.Piece(S_, [(l * k + (i + 1) % k, l * k + i, (l + 1) * k + i, (l + 1) * k + (i + 1) % k) for l in range(2) for i in range(k)]).box_uv(), "trim", "#DDD8C8", .03, smooth=True, occ=.5)


def coat(a, x, y, z, yaw, col, trim, L=.78, sleeve=.50):
    """挂在钉子上的工作服：前襟一道深边，袖子耷拉着，褶子往下走。局部 −Y 朝外。"""
    r = a.rng
    ph = r.uniform(0, 6)
    with a.at((x, y, z), yaw):
        fn = lambda u, v: np.stack([(-1 + 2 * u) * (.10 + .15 * np.clip(v * 7, 0, 1) + .05 * v), -.012 - np.sin(u * pi) ** .6 * (.045 + .035 * v) - .014 * np.sin(u * 23 + ph) * v, -v * L], 1)
        a.put(K.sheet(fn, 16, 7, .5, L), "cloth", col, 0, smooth=True, occ=.35)
        for s in (-1, 1):
            f2 = lambda u, v, s=s: np.stack([s * (.19 + .10 * v + .075 * (u - .5) * 2), -.015 - np.sin(u * pi) * (.045 - .01 * v) - .006 * np.sin(v * 17 + ph), -.04 - v * sleeve], 1)
            a.put(K.sheet(f2, 6, 5, .2, sleeve), "cloth", col, 0, smooth=True, k=.93, occ=.4)
            rod(a, [(s * .055, -.052, -.01), (s * .030, -.088, -.18), (s * .024, -.098, -L * .97)], .012, "cloth", trim, 4)
        rod(a, [(0, .0, .03), (0, -.05, .035), (0, -.06, .06)], .007, "rubber", "#5A4A3A", 5)


def sprigs(a, c, rad, n, L=.06, pal=TEA):
    """一堆摘下来的茶青。"""
    r = a.rng
    for _ in range(n):
        p = A3(*c) + r.uniform(-1, 1, 3) * rad
        d, s = unit(r.normal(0, 1, 3) + [0, 0, .5]), None
        s = unit(np.cross(d, r.normal(0, 1, 3)))
        q = L * r.uniform(.7, 1.3)
        a.put(K.Piece([p - d * q * .4, p + s * q * .22, p + d * q * .6, p - s * q * .22], [(0, 1, 2, 3)]), "sprout", pick(r, pal), .08, nrm=np.tile(unit(d * .4 + A3(0, 0, .9)), (4, 1)), occ=.3)


# ============================================================================ 石垣
def wall(coll, i, p):
    name = "WALL_%d" % i
    a = T.Asm(name, 1700 + i)
    r = a.rng
    rows = [(-.40, .00), (.00, .19 + .03 * (i == 1)), (.19 + .03 * (i == 1), .37), (.37, .54)]
    for j, (z0, z1) in enumerate(rows):
        x = -1.0
        while x < .995:
            w = r.uniform(.24, .46) if j else r.uniform(.4, .6)
            if 1.0 - x - w < .20:
                w = 1.0 - x
            e = lambda: r.uniform(-.026, .026)
            y, b = r.uniform(-.045, .01), .030
            q = [(x + .008 + (0 if x <= -1 else e()), z0 + .008 + e()), (x + w - .008 + (0 if x + w >= 1 else e()), z0 + .008 + e()), (x + w - .008, z1 - .006 + e()), (x + .008, z1 - .006 + e())]
            c = np.mean(q, 0)
            V = [(u, .10, z) for u, z in q] + [(u, y + .02, z) for u, z in q] + [(u + (c[0] - u) * .24, y - .022, z + (c[1] - z) * .28) for u, z in q]
            F = [(k + n, k + (n + 1) % 4, k + 4 + (n + 1) % 4, k + 4 + n) for k in (0, 4) for n in range(4)] + [(8, 9, 10, 11)]
            k = np.r_[np.full(4, .45), np.full(4, .82), np.full(4, 1.08)]
            a.put(K.Piece(V, F, [0] * 4 + [.7] * 4 + [.1]).box_uv(r), "stone", pick(r, STONE), .07, k=k, occ=.6)
            if r.random() < .28 and j:                                             # 缝里的苔和小草
                pl = W.Pl((c[0], y - .02, c[1]), (1, 0, 0), (0, 0, -1), (0, -1, 0))
                W.pad(a, pl, r.uniform(-.08, .08), .06, r.uniform(.05, .10), r.uniform(.025, .05), .018, 7)
            x += w
    a.put(quad((-1, .085, -.4), (1, .085, -.4), (1, .085, .5), (-1, .085, .5)).box_uv(), "stone", "#4E4B42", 0, occ=.3)
    S_ = [(.0, -.42), (.0, .50), (.05, .56), (.34, .555), (.66, .295), (1.0, -.165), (1.0, -.42)]                # 两头封上，只有垄口看得见
    for s in (-1, 1):
        V = [(s * .998, y, z) for y, z in S_]
        a.put(poly(V if s < 0 else V[::-1]), "stone", "#6F6A5C", 0, occ=.3)
    # 顶上和后面：长草的土坡，往后斜下去没进地里
    xs = np.linspace(-1, 1, 6)
    Y = [(-.02, .49), (.05, .565), (.34, .56), (.66, .30), (1.0, -.16)]
    V = np.array([(x, y, z + (.022 * sin(x * 5 + i * 2 + y * 7) if 0 < n < 5 and 0 < m < len(Y) - 1 else 0)) for m, (y, z) in enumerate(Y) for n, x in enumerate(xs)])
    F = [(m * 6 + n, m * 6 + n + 1, m * 6 + 7 + n, m * 6 + 6 + n) for m in range(len(Y) - 1) for n in range(5)]
    a.put(K.Piece(V, F, None, np.array([(V[q][0], V[q][1]) for f in F for q in f])), "grass", "#6DA63C", 0, k=np.repeat([.70, .95, 1.05, .95, .75], 6), smooth=True, occ=.5)
    for _ in range(15):
        x, y = r.uniform(-.95, .95), r.uniform(-.01, .55)
        W.tuft(a, (x, y, float(np.interp(y, [q[0] for q in Y], [q[1] for q in Y])) - .01), r.uniform(.12, .30), 6, out=(0, -.45 if y < .1 else 0, 1), cols=GRASS, spread=.05)
    for _ in range(5):
        W.tuft(a, (r.uniform(-.95, .95), -.05, -.02), r.uniform(.10, .24), 6, out=(0, -.3, 1), cols=GRASS, spread=.05)
    a.done(coll, p, occ=.5)


# ============================================================================ 农具小屋
def inside(a, hx, hy, ze):
    """屋里的家什：层架上的茶篓和铁罐、工作台上的剪枝机和茶具、肥料袋、挂着的工作服、月历、挂钟、灯。"""
    r = a.rng
    bk = hy - .058                                                                # 背墙的里面
    # 第三层搁板和上面叠着的茶篓
    beam(a, (-hx + .10, hy - .30, 1.70), (-.72, hy - .30, 1.70), .36, .03, "old", pick(r, OLD))
    for x in (-hx + .14, -1.02, .16):
        a.put(cbox(r, x - .025, x + .025, hy - .58, hy - .53, .0, 1.70 if x < 0 else 1.22, .006), "old", "#94836C", .03)
    for x, z, n, c, q in ((-1.80, 1.716, 3, "#B99C6E", .95), (-1.32, 1.716, 2, "#C7AB7C", .85), (-.92, .64, 2, "#C0A478", .8), (-.10, .64, 1, "#B08F60", .9), (-1.45, .64, 1, "#CBB083", .75)):      # 一只套一只
        for k in range(n):
            P = np.array([(.13, 0), (.19, .13), (.21, .25), (.19, .25), (.17, .12), (.001, .06)]) * [q, q]
            a.put(K.lathe([tuple(v) for v in P], 14).move(x, hy - .36, z + k * .075), "weave", c, .05, smooth=True)
            t = np.arange(15) * TAU / 14
            a.put(K.tube(np.stack([x + .203 * q * np.cos(t), hy - .36 + .203 * q * np.sin(t), np.full(15, z + k * .075 + .245 * q)], 1), .009, 4, caps=False), "old", "#A98A56", .04, smooth=True)
    for x, z, c, h in ((-.86, 1.20, "#5E7E6A", .20), (-.70, 1.20, "#B4533C", .16), (-.18, 1.20, "#3F6E93", .22), (.02, 1.20, "#C9A23C", .15)):      # 铁皮茶罐
        a.put(K.lathe([(.001, h), (.052, h), (.055, h - .012), (.055, h - .05), (.060, h - .052), (.060, 0), (.001, 0)][::-1], 14).move(x, hy - .40, z), "steel", c, .02, smooth=True); a.put(K.lathe([(.0612, .04), (.0612, .10)], 14).move(x, hy - .40, z), "trim", "#E6DFCB", 0, smooth=True)
    a.put(K.lathe([(.001, .13), (.05, .125), (.062, .065), (.05, .005), (.001, 0)][::-1], 12).move(-.28, hy - .52, .64), "weave", "#C9B184", 0, smooth=True)      # 一团麻绳
    # 工作台：厚板台面，底下塞着木箱和一盘水管
    for x in (.44, 1.98):
        for y in (hy - .60, hy - .16):
            a.put(cbox(r, x - .035, x + .035, y - .035, y + .035, 0, .74, .008), "old", "#8F7E6A", .03)
    for k in range(3):
        a.put(cbox(r, .36, 2.06, hy - .65 + k * .19, hy - .465 + k * .19, .74, .785, .008), "old", pick(r, OLD), .04)
    beam(a, (.44, hy - .60, .20), (1.98, hy - .60, .20), .05, .07, "old", "#8F7E6A")
    t = np.linspace(0, TAU * 4, 65)
    a.put(K.tube(np.stack([.78 + (.21 + .012 * np.sin(t * .7)) * np.cos(t), hy - .36 + (.19 + .012 * np.cos(t * .6)) * np.sin(t), .03 + t / TAU * .030], 1), .014, 6), "rubber", "#4E7F5E", .02, smooth=True)
    for x, c in ((1.30, "#A58A60"), (1.72, "#94805F")):
        a.put(cbox(r, x - .19, x + .19, hy - .54, hy - .16, .01, .30, .012), "old", c, .04)
    # 剪枝机：橙色的机身、白油箱、黑把手，长长的两排齿
    with a.at((1.36, hy - .44, .785), .10):
        a.put(cbox(r, -.09, .09, -.07, .07, .035, .165, .022, .003), "trim", "#DD6B2C", .02); a.put(cbox(r, -.075, .035, -.06, .06, .165, .205, .016), "rubber", "#3B3A38", 0)
        a.put(K.lathe([(.001, 0), (.055, 0), (.055, .022), (.040, .030), (.001, .030)][::-1], 14).turn(pi / 2, 0, 0).move(0, -.070, .10), "rubber", "#4B4A47", 0, smooth=True)
        a.put(cbox(r, .09, .17, -.05, .05, .04, .11, .018), "trim", "#E9E5D8", 0); a.put(K.lathe([(.020, 0), (.020, .016), (.001, .018)], 8).move(.13, 0, .11), "trim", "#C94434", 0)
        a.put(K.tube([(-.08, -.05, .16), (-.12, -.09, .25), (-.02, -.10, .29), (.10, -.06, .27), (.13, -.03, .17)], .011, 7), "rubber", "#3B3A38", 0, smooth=True)
        a.put(K.tube([(-.09, .0, .09), (-.20, 0, .13), (-.29, 0, .11)], .015, 7), "rubber", "#3B3A38", 0, smooth=True)
        a.put(box(.16, .66 + .16, -.022, .022, .030, .042, "", .4), "steel", "#B9BFC0", .02)
        for k in range(13):
            for sg in (-1, 1):
                x = .20 + k * .048
                V = [(x - .013, sg * .022, .036), (x + .013, sg * .022, .036), (x + .005, sg * .062, .036), (x - .005, sg * .062, .036)]
                a.put(poly(V if sg > 0 else V[::-1]), "steel", "#D3D7D5", 0)
    # 台面上：铁壶、两只茶碗、手套、磨石、收音机
    a.put(K.lathe([(.001, .13), (.03, .128), (.075, .11), (.090, .06), (.075, .005), (.001, 0)][::-1], 16).move(.62, hy - .34, .785), "rubber", "#5C605F", 0, smooth=True); a.put(K.tube([(.55, hy - .34, .90), (.57, hy - .34, .99), (.67, hy - .34, .99), (.69, hy - .34, .90)], .007, 5), "rubber", "#4A4B4A", 0, smooth=True); a.put(K.tube([(.55, hy - .36, .84), (.50, hy - .38, .88), (.48, hy - .39, .905)], [.017, .012, .010], 7), "rubber", "#5C605F", 0, smooth=True)
    for x, y, c in ((.80, hy - .50, "#7E9A78"), (.92, hy - .42, "#B7A98A")):
        a.put(K.lathe([(.001, .008), (.022, .008), (.036, .055), (.040, .060), (.036, .064), (.024, 0), (.001, 0)][::-1], 12).move(x, y, .785), "trim", c, 0, smooth=True)
    a.put(cbox(r, 1.80, 2.00, hy - .30, hy - .20, .785, .925, .012), "trim", "#8C4A3A", 0); a.put(box(1.82, 1.90, hy - .3015, hy - .299, .81, .90, "", .3), "rubber", "#3B3A38", 0); rod(a, [(1.98, hy - .22, .92), (2.04, hy - .20, 1.22)], .003, "steel", "#C6C9C5", 4)
    for k, x in enumerate((1.02, 1.09)):
        a.put(cbox(r, x - .035, x + .035, hy - .62, hy - .45, .785, .812, .012), "cloth", "#E4DCC6", 0, smooth=True)
    # 墙上：月历、作业表、挂钟、镰刀、锯子、工作服、毛巾
    q = lambda n, x, z, w, h, d=.012: (a.put(box(x - w / 2, x + w / 2, bk - d, bk, z, z + h, "k"), "trim", "#CFC6B0", 0), pic(a, n, [(x - w / 2, bk - d - .004, z), (x + w / 2, bk - d - .004, z), (x + w / 2, bk - d - .004, z + h), (x - w / 2, bk - d - .004, z + h)]))
    q("cal", 1.02, 1.24, .36, .54); q("note", 1.92, 1.32, .30, .20, .004)
    with a.at((1.50, bk, 1.78)):
        a.put(K.lathe([(.001, .030), (.105, .030), (.120, .042), (.128, .030), (.128, 0)][::-1], 20).turn(pi / 2, 0, 0), "rubber", "#5A4A3A", 0, smooth=True)
        g = np.arange(16) * TAU / 16
        uv = np.array(R.cell_uv([(0, 0), (1, 1)], BITS["dial"], .02))
        a.put(K.Piece(np.stack([.106 * np.cos(g), np.full(16, -.034), .106 * np.sin(g)], 1), [tuple(range(16))], None, np.array([[uv[0][0] + (uv[1][0] - uv[0][0]) * (.5 + .5 * cos(e)), uv[0][1] + (uv[1][1] - uv[0][1]) * (.5 + .5 * sin(e))] for e in g])), "bits", "#FFFFFF", 0)
    t = np.linspace(-.4, 2.3, 9)
    a.put(K.tube(np.stack([1.44 + .13 * np.cos(t), np.full(9, bk - .02), 1.46 + .11 * np.sin(t)], 1), np.linspace(.004, .012, 9), 4), "steel", "#AEB3B1", 0, smooth=True); rod(a, [(1.56, bk - .02, 1.42), (1.60, bk - .02, 1.12)], .013, "old", "#A98E66", 6)
    a.put(K.Piece([(1.70, bk - .016, 1.06), (1.78, bk - .016, 1.06), (1.76, bk - .016, 1.40), (1.71, bk - .016, 1.40)], [(0, 1, 2, 3)]).box_uv(), "steel", "#A9AEAC", 0); a.put(cbox(r, 1.705, 1.765, bk - .034, bk - .004, 1.40, 1.54, .008), "old", "#A98E66", 0)
    coat(a, .50, bk + .004, 1.92, 0, "#3E5F86", "#E3DCC8"); coat(a, -hx + .062, .42, 1.90, pi / 2, "#8A8F72", "#6A6E55", .72)
    fn = lambda u, v: np.stack([-hx + .062 + .018 + .010 * np.sin(u * 14), .92 + .26 * u, 1.72 - v * .52 + .015 * np.cos(u * 9)], 1)
    a.put(K.sheet(fn, 8, 4, .26, .5), "cloth", "#EDE7D8", 0, smooth=True, occ=.3)
    # 推开的那扇门里：肥料袋一层压一层，旁边立着卷起来的黑遮阳网
    for k in range(5):
        sack(a, 1.70 + r.uniform(-.02, .02), -hy + .62 + r.uniform(-.02, .02), .004 + k * .122, r.uniform(-.07, .07) + (pi if k == 3 else 0), ("bagA", "bagA", "bagB", "bagA", "bagA")[k], .68, .46)
    a.put(K.lathe([(.001, .02), (.10, .02), (.115, .05), (.11, .55), (.09, .58), (.001, .56)], 12).move(.52, -hy + .32, 0), "cloth", "#3D4340", .02, smooth=True); a.put(K.lathe([(.001, .02), (.09, .02), (.10, .05), (.095, .50), (.001, .51)], 12).move(.76, -hy + .30, 0), "cloth", "#474D49", .02, smooth=True)
    for z in (.15, .42):
        t = np.arange(13) * TAU / 12
        a.put(K.tube(np.stack([.52 + .118 * np.cos(t), -hy + .32 + .118 * np.sin(t), np.full(13, z)], 1), .006, 4, caps=False), "weave", "#C9B184", 0)
    # 梁上挂的电池灯
    rod(a, [(.10, .15, ze + .10), (.10, .15, 1.98)], .004, "rubber", "#4A4B4A", 4)
    a.put(K.lathe([(.001, 0), (.045, 0), (.050, .02), (.050, .13), (.040, .15), (.001, .15)], 10).move(.10, .15, 1.76), "lamp", "#FFFFFF", 0); a.put(K.lathe([(.055, .145), (.055, .19), (.030, .215), (.001, .22)], 10).move(.10, .15, 1.76), "rubber", "#4A4B4A", 0, smooth=True)


# ============================================================================ 屋外和垄头的小件
def tray(a, x, y, z, tilt=0.0, q=.36, fresh=True):
    """竹匾：编的底、一圈圈竹边，摊着一层茶青。"""
    r = a.rng
    with a.at((x, y, z), R=K.rot(tilt, 0, r.uniform(0, 6))):
        a.put(K.lathe([(.001, .010), (q * .94, .012), (q, .055), (q + .010, .055), (q - .01, .0), (.001, -.004)][::-1], 22), "weave", "#C7AB74", .02, smooth=True)
        t = np.arange(23) * TAU / 22
        a.put(K.tube(np.stack([(q + .004) * np.cos(t), (q + .004) * np.sin(t), np.full(23, .056)], 1), .010, 5, caps=False), "old", "#A98A56", .03, smooth=True)
        g = np.arange(14) * TAU / 14
        P = np.concatenate([[[0, 0, .030]], np.stack([q * .86 * (1 + r.normal(0, .05, 14)) * np.cos(g), q * .86 * np.sin(g), np.full(14, .016)], 1)])
        c = ("#6F9A3A", "#5F8436", "#86AE48") if fresh else ("#5C6B35", "#4E5C30", "#6F7A42")
        a.put(K.Piece(P, [(0, 1 + i, 1 + (i + 1) % 14) for i in range(14)]), "sprout", c[1], 0, smooth=True, occ=.4); sprigs(a, (0, 0, .034), (q * .60, q * .60, .010), 85, .055, c)


def tap(coll, p):
    """屋外的水龙头：水泥柱、黄铜龙头，底下一只石槽，接着半桶水。"""
    a = T.Asm("TAP", 1771)
    r = a.rng
    a.put(cbox(r, -.06, .06, .16, .28, -.8, .86, .012, .003), "con", "#B7B0A2", .03); a.put(cbox(r, -.075, .075, .145, .295, .86, .90, .012), "con", "#C2BBAC", .02)
    a.put(K.tube([(0, .17, .70), (0, .06, .70), (0, .03, .685), (0, .025, .63)], [.013, .015, .014, .011], 8), "steel", "#C9A84F", 0, smooth=True); a.put(K.lathe([(.013, 0), (.013, .03), (.007, .035), (.007, .06)], 8).move(0, .075, .71), "steel", "#C9A84F", 0, smooth=True)
    for g in (0, pi / 2):
        a.put(box(-.034, .034, -.006, .006, .768, .778, "", .4).turn(0, 0, g).move(0, .075, 0), "trim", "#3F6E93", 0)
    a.put(K.tube([(0, .30, .10), (0, .305, .55), (0, .26, .70)], .010, 6), "steel", "#8F9594", 0, smooth=True)
    for q in ((-.36, .36, -.34, -.27), (-.36, .36, .07, .14), (-.36, -.29, -.27, .07), (.29, .36, -.27, .07)):
        a.put(cbox(r, *q, -.8, .17, .025, .006, .8), "stone", pick(r, STONE), .04, occ=.6)
    a.put(quad((-.29, -.27, .03), (.29, -.27, .03), (.29, .07, .03), (-.29, .07, .03)).box_uv(), "con", "#6F6C60", 0); a.put(K.lathe([(.001, .002), (.028, .002), (.030, 0)][::-1], 10).move(.18, -.18, .031), "rubber", "#3B3A38", 0)
    a.put(K.lathe([(.001, .012), (.095, .012), (.128, .235), (.138, .245), (.128, .250), (.100, 0), (.001, 0)][::-1], 16).move(-.02, -.06, .032), "steel", "#A9B0B0", 0, smooth=True); a.put(K.Piece(np.stack([-.02 + .120 * np.cos(np.arange(14) * TAU / 14), -.06 + .120 * np.sin(np.arange(14) * TAU / 14), np.full(14, .205)], 1), [tuple(range(14))]).box_uv(), "trim", "#7FA3AC", 0)
    t = np.linspace(.15, pi - .15, 9)
    a.put(K.tube(np.stack([-.02 + .135 * np.cos(t), np.full(9, -.075), .275 + .10 * np.sin(t)], 1), .005, 4), "steel", "#8F9594", 0, smooth=True)
    for _ in range(26):                                                           # 常年滴水，槽边长着苔
        x, y = r.choice([-.33, .33, r.uniform(-.3, .3)]), r.uniform(-.32, .10)
        a.put(K.lathe([(r.uniform(.02, .05), 0), (.02, .008), (.001, .012)], 6).move(x, y, .168), "moss", "#6E8E46", .08, smooth=True) if abs(x) > .29 else None
    a.done(coll, p, occ=.6)
    T.put_col(coll, "TAP", 1, p, -.36, .36, -.34, .30, -.8, .18); T.put_col(coll, "TAP", 2, p, -.08, .08, .14, .30, 0, .90)


def bench(coll, p):
    a = T.Asm("BENCH", 1781)
    r = a.rng
    for y0, y1 in ((-.17, -.005), (.005, .17)):
        a.put(cbox(r, -.60, .60, y0, y1, .385, .425, .010, .003), "old", pick(r, OLD), .04)
    for s in (-1, 1):
        for y in (-.12, .12):
            a.put(cbox(r, s * .46 - .03, s * .46 + .03, y - .03, y + .03, -.7, .385, .008), "old", "#94836C", .03)
        a.put(cbox(r, s * .46 - .02, s * .46 + .02, -.12, .12, .16, .21, .006), "old", "#94836C", .03)
    a.put(K.lathe([(.001, .008), (.022, .008), (.036, .055), (.040, .060), (.036, .064), (.024, 0), (.001, 0)][::-1], 12).move(.42, .03, .425), "trim", "#7E9A78", 0, smooth=True)
    fn = lambda u, v: np.stack([-.50 + .22 * u, -.185 - .004 * np.sin(u * 11) + np.where(v < .4, .30 * (1 - v / .4), 0), .431 - np.where(v < .4, 0, (v - .4) * .34) + .004 * np.sin(u * 9)], 1)
    a.put(K.sheet(fn, 7, 8, .22, .5), "cloth", "#C9D3D6", 0, smooth=True)
    a.done(coll, p, occ=.4)
    T.put_col(coll, "BENCH", 1, p, -.60, .60, -.17, .17, 0, .42)
    T.mark(coll, "seat_BENCH_1", tuple(np.add(p, (.05, -.05, .43))), 0.0, of="BENCH", high=.42)


def trays(coll, p):
    """摊晒的竹匾：两副竹马架着两根竹竿，三只竹匾，地上还斜靠一只空的。"""
    a = T.Asm("TRAYS", 1791)
    r = a.rng
    bam = lambda A_, B_, q=.022: (rod(a, [A_, B_], q, "old", pick(r, ["#B9A05E", "#A9925A", "#C4AC6C"]), 8, True), [a.put(K.tube([A3(*A_) * (1 - t) + A3(*B_) * t - unit(A3(*B_) - A3(*A_)) * .006, A3(*A_) * (1 - t) + A3(*B_) * t + unit(A3(*B_) - A3(*A_)) * .006], q * 1.16, 8, caps=False), "old", "#8F7B48", 0, smooth=True) for t in np.linspace(.12, .88, 5)])
    for s in (-1, 1):
        for e in (-1, 1):
            bam((s * .95 - .10, e * .42, -.7), (s * .95 + .03, e * .20, .74)); bam((s * .95 + .12, e * .42, -.7), (s * .95 - .02, e * .20, .74))
        bam((s * .95, -.34, .69), (s * .95, .34, .69), .018)
    for y in (-.20, .20):
        bam((-1.25, y, .725), (1.25, y, .725), .021)
    tray(a, -.78, 0, .752); tray(a, .02, .01, .752, 0, .37); tray(a, .80, -.01, .752, 0, .35, False)
    with a.at((1.36, -.46, .30), .5):
        tray_ = K.rot(1.25, 0, 0)
        with a.at((0, 0, 0), R=tray_):
            a.put(K.lathe([(.001, .010), (.33, .012), (.36, .055), (.37, .055), (.35, 0), (.001, -.004)][::-1], 22), "weave", "#BFA26A", .02, smooth=True)
    a.done(coll, p, occ=.4)
    T.put_col(coll, "TRAYS", 1, p, -1.15, 1.17, -.38, .38, -.3, .80)


def stake(coll, i, p):
    """地块标桩：白头的木桩，钉一块号码牌。"""
    a = T.Asm("STAKE_%d" % i, 1801 + i)
    r = a.rng
    a.put(cbox(r, -.024, .024, -.024, .024, -.35, .78, .006, .002), "old", "#B09A7E", .03); a.put(box(-.0255, .0255, -.0255, .0255, .66, .783, "b", .4), "trim", "#E9E5D8", 0)
    a.put(cbox(r, -.062, .062, -.036, -.025, .44, .60, .004), "trim", "#CFC6B0", 0); pic(a, "t%d" % i, [(-.058, -.0395, .444), (.058, -.0395, .444), (.058, -.0395, .596), (-.058, -.0395, .596)])
    if i:
        a.put(K.tube([(0, -.03, .30), (.03, 0, .30), (0, .03, .30), (-.03, 0, .30), (0, -.03, .30)], .006, 4, caps=False), "cloth", "#C94434", 0)
    a.done(coll, p, occ=.3)


def sprink(coll, p):
    """喷灌头：镀锌管从垄里伸出来，顶上一只黄铜摇臂喷头。"""
    a = T.Asm("SPRINK", 1811)
    rod(a, [(0, 0, -.35), (0, 0, 1.34)], .013, "steel", "#9FA5A3", 7)
    a.put(K.lathe([(.022, 1.30), (.022, 1.335), (.016, 1.345), (.016, 1.385), (.001, 1.39)], 8), "steel", "#C9A84F", 0, smooth=True)
    a.put(K.tube([(0, 0, 1.37), (.05, 0, 1.392), (.098, 0, 1.418)], [.012, .010, .007], 7), "steel", "#C9A84F", 0, smooth=True)
    a.put(K.tube([(-.055, 0, 1.40), (-.03, 0, 1.43), (.04, 0, 1.44), (.115, .004, 1.425)], [.010, .006, .006, .004], 5), "steel", "#B08F3E", 0, smooth=True)
    a.put(box(-.018, .018, -.0215, .0215, .62, .66, "", .4), "rubber", "#C94434", 0)
    a.done(coll, p, occ=.2)


def fan(coll, p):
    """防霜风扇：六米钢杆，顶上一台低着头的大风扇。自己带一台柴油机，不接电线。"""
    a = T.Asm("FAN", 1821)
    r = a.rng
    a.put(cbox(r, -.34, .34, -.34, .34, -.9, .10, .03, .008), "con", "#B7B0A2", .02)
    a.put(K.lathe([(.16, .10), (.16, .125), (.085, .125), (.078, 1.2), (.066, 6.1), (.001, 6.12)], 14), "steel", "#A9B0AE", 0, smooth=True)
    for g in np.arange(4) * pi / 2 + pi / 4:
        a.put(K.lathe([(.016, 0), (.016, .03), (.001, .035)], 6).move(.125 * cos(g), .125 * sin(g), .125), "steel", "#7F8684", 0)
        q = K.Piece([(.080, -.004, .13), (.155, -.004, .13), (.080, -.004, .30), (.080, .004, .13), (.155, .004, .13), (.080, .004, .30)], [(0, 1, 2), (5, 4, 3), (1, 4, 5, 2)]).box_uv()
        a.put(q.turn(0, 0, g - pi / 4), "steel", "#959C9A", 0)
    for z in np.arange(1.9, 5.7, .32):                                            # 爬梯脚钉
        rod(a, [(-.17, 0, z), (.17, 0, z)], .009, "steel", "#8F9594", 5)
    a.put(K.tube([(.02, .078, .55), (.02, .085, 3.0), (.02, .078, 5.9)], .016, 6), "rubber", "#5F6466", 0, smooth=True)
    with a.at((0, 0, 6.10), R=K.rot(.14, 0, 0)):                                  # 机头往下低八度
        a.put(K.lathe([(.001, -.34), (.10, -.34), (.13, -.28), (.13, .24), (.09, .32), (.001, .33)], 16).turn(pi / 2, 0, 0), "steel", "#B9C0BD", .02, smooth=True); a.put(cbox(r, -.07, .07, -.10, .10, -.16, -.02, .012), "steel", "#959C9A", 0)
        for y in (-.18, -.10, -.02, .06, .14):
            t = np.arange(17) * TAU / 16
            a.put(K.tube(np.stack([.134 * np.cos(t), np.full(17, y), .134 * np.sin(t)], 1), .005, 4, caps=False), "steel", "#8F9694", 0)
        a.put(K.tube([(0, .20, .12), (0, .46, .20), (0, .62, .22)], .012, 5), "steel", "#959C9A", 0); a.put(K.Piece([(0, .58, .08), (0, .84, .02), (0, .84, .42), (0, .58, .34)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "trim", "#C94434", 0)      # 尾舵
    # 脚边的机箱：百叶、排气管、油桶
    with a.at((.78, .05, 0)):
        a.put(cbox(r, -.36, .36, -.27, .27, -.7, .07, .02), "con", "#B7B0A2", .02); a.put(cbox(r, -.32, .32, -.23, .23, .07, .86, .018, .003), "steel", "#7E9479", .03); a.put(cbox(r, -.35, .35, -.26, .26, .86, .90, .012), "steel", "#6E8469", .02)
        for k in range(7):
            a.put(box(-.24, .06, -.246, -.228, .34 + k * .055, .352 + k * .055, "k", .3), "steel", "#5F7360", 0)
        a.put(cbox(r, .11, .27, -.240, -.228, .42, .74, .004), "steel", "#8FA48A", 0); pic(a, "warn", [(.115, -.244, .60), (.265, -.244, .60), (.265, -.244, .70), (.115, -.244, .70)]); a.put(box(.12, .14, -.26, -.24, .50, .56, "", .4), "rubber", "#3B3A38", 0)
        a.put(K.tube([(.20, .10, .88), (.20, .10, 1.12), (.20, .02, 1.20)], .022, 8), "steel", "#7A5A44", 0, smooth=True)
        a.put(K.tube([(-.30, 0, .30), (-.55, 0, .22), (-.74, .02, .40), (-.76, .03, .60)], .018, 6), "rubber", "#5F6466", 0, smooth=True)
    a.put(cbox(r, .20, .40, -.62, -.50, .0, .34, .03, .006), "trim", "#C94434", .02); a.put(K.tube([(.24, -.56, .33), (.26, -.56, .39), (.34, -.56, .39), (.36, -.56, .33)], .010, 5), "trim", "#B03A2C", 0)
    a.done(coll, p, occ=.4)
    T.put_col(coll, "FAN", 1, p, -.34, .34, -.34, .34, -.9, .10); T.put_col(coll, "FAN", 2, p, -.09, .09, -.09, .09, 0, 6.1); T.put_col(coll, "FAN", 3, p, .43, 1.13, -.21, .31, -.7, .90)


def blades(coll, p):
    """风扇的叶轮：原点在轮毂正中，绕 Y 轴转。"""
    a = T.Asm("BLADES", 1831)
    a.put(K.lathe([(.001, -.10), (.05, -.09), (.085, -.03), (.085, .06), (.001, .06)][::-1], 14).turn(-pi / 2, 0, 0), "steel", "#959C9A", 0, smooth=True)
    for k in range(3):
        g = np.linspace(.06, .98, 7)
        w, tw = np.interp(g, [.06, .3, .98], [.05, .115, .065]), np.interp(g, [.06, .98], [.75, .22])
        V = np.concatenate([np.stack([s * w * np.cos(tw), s * w * np.sin(tw), g], 1) for s in (-1, 1)])
        F = [(i, i + 1, 8 + i, 7 + i) for i in range(6)]
        for f in (F, [q[::-1] for q in F]):
            a.put(K.Piece(V, f).box_uv().turn(0, k * TAU / 3, 0), "trim", "#E6E3D8", 0, smooth=True)
        a.put(K.Piece(V[[5, 6, 13, 12]] * [1.03, 1.03, 1], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv().turn(0, k * TAU / 3, 0), "trim", "#E0A73A", 0)
    a.done(coll, p, occ=.1)


# ============================================================================ 农具小屋
def hut(coll, p):
    a = T.Asm("HUT", 1711)
    r = a.rng
    hx, hy, ze, zr = 2.2, 1.6, 2.18, 3.02
    for k, (L, D) in enumerate(((hx, hy), (hy, hx), (hx, hy), (hy, hx))):                       # 石脚：面上一圈方石，底下一直做到坡里
        with a.at((0, 0, 0), k * pi / 2):
            z = .0
            for j in range(4):
                h = (.24, .50, .70, .90)[j]
                x = -L - .10
                while x < L + .09:
                    w = min(r.uniform(.45, .85), L + .10 - x)
                    if L + .10 - x - w < .25:
                        w = L + .10 - x
                    a.put(cbox(r, x + .006, x + w - .006, -D - .10 + r.uniform(-.015, .01), -D + .15, z - h, z - .008, .03, .008, .8) if j < 2 else box(x + .004, x + w - .004, -D - .10, -D + .10, z - h, z - .006, "bkt", .3, r), "stone", pick(r, STONE), .06, occ=.6)
                    x += w
                z -= h
    a.put(quad((-hx, -hy, .0), (hx, -hy, .0), (hx, hy, .0), (-hx, hy, .0)).box_uv(), "con", "#A79F8E", 0)
    post = lambda x, y, z0=0.0, z1=ze, w=.12: a.put(cbox(r, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1, .014, .003), "old", pick(r, OLD), .04)
    for x in (-hx + .06, .25, hx - .06):
        post(x, -hy + .06); post(x, hy - .06)
    for y in (-.3, .7):
        post(-hx + .06, y); post(hx - .06, y)

    def planks(L, z0, ztop, holes=()):
        x = -L
        while x < L - .01:
            w = min(r.uniform(.15, .23), L - x)
            zt = ztop(x + w / 2)
            for h0, h1, u0, u1 in holes or [(9, 9, 9, 9)]:
                segs = [(z0, zt)] if not (x + w / 2 > u0 and x + w / 2 < u1) else [(z0, h0), (h1, zt)]
            for za, zb in segs:
                if zb - za > .05:
                    o = r.uniform(-.008, .004)
                    a.put(box(x + .004, x + w - .004, -.020 + o, .006 + o, za, zb - r.uniform(0, .015), "", .35, r), "old", pick(r, OLD), .07, k=np.r_[np.full(4, .74), np.full(4, 1.0)], occ=.6)
            x += w
    slope = (zr - ze) / hy
    with a.at((0, hy - .03, 0), pi):                                               # 背墙、两侧山墙
        planks(hx, .04, lambda x: ze)
    for s, yaw in ((-1, -pi / 2), (1, pi / 2)):
        with a.at((s * (hx - .03), 0, 0), yaw):
            planks(hy, .04, lambda x: zr - abs(x) * slope - .03, [(1.15, 1.75, -.42, .42)] if s > 0 else ())
    with a.at((hx - .03, 0, 0), pi / 2):                                           # 右山墙的小窗：四格毛玻璃
        for q in (-.44, .0, .44):
            a.put(cbox(r, q - .025, q + .025, -.045, .02, 1.12, 1.78, .006), "old", "#9A8871", .03)
        for z in (1.13, 1.45, 1.77):
            a.put(cbox(r, -.46, .46, -.045, .02, z - .022, z + .022, .006), "old", "#9A8871", .03)
        a.put(quad((-.42, -.004, 1.15), (.42, -.004, 1.15), (.42, -.004, 1.76), (-.42, -.004, 1.76), T.glass_uv("frost")), "glass", "#FFFFFF", 0)
    with a.at((1.22, -hy + .03, 0)):                                               # 右半边：两扇旧拉门，推开了一扇
        for q, d in ((-.47, -.02), (-.40, .03)):                                   # 靠里那扇推到左边去了，露出半间屋
            for x in np.arange(-.44, .44, .176):
                a.put(box(q + x + .003, q + x + .173, d - .018, d + .006, .06, 1.95, "", .3, r), "old", pick(r, ["#B09A7E", "#A28D74", "#BBA68A"]), .05)
            for z in (.22, 1.02, 1.80):
                a.put(cbox(r, q - .46, q + .46, d - .042, d - .014, z - .045, z + .045, .008), "old", "#9A8871", .03)
        a.put(cbox(r, -.06, -.02, -.075, -.03, .92, 1.16, .008), "rubber", "#4B4744", 0)
        planks(.94, 2.0, lambda x: ze)
        a.put(cbox(r, -.96, .96, -.07, .05, 1.94, 2.03, .01), "old", "#9A8871", .03)
    for (xa, ya), (xb, yb) in (((-hx, hy - .05), (hx, hy - .05)), ((-hx + .05, -hy), (-hx + .05, hy)), ((hx - .05, -hy), (hx - .05, hy)), ((.25, -hy + .05), (hx, -hy + .05))):      # 地栿
        beam(a, (xa, ya, .05), (xb, yb, .05), .13, .13, "old", "#8F7E6A")
    # 左半边敞着：层板、箩、锄头、挂着的草帽
    for z in (.62, 1.18):
        beam(a, (-hx + .10, hy - .36, z), (.20, hy - .36, z), .46, .035, "old", pick(r, OLD))
    for x, z, c in ((-1.75, .64, "#B99C6E"), (-1.15, .64, "#A98B5E"), (-.45, 1.20, "#C0A478")):
        a.put(K.lathe([(.13, 0), (.19, .13), (.21, .25), (.19, .25), (.17, .12), (.001, .06)], 14).move(x, hy - .36, z), "weave", c, .04, smooth=True)
    for x, c in ((-1.7, "#D9D3C2"), (-1.35, "#8FA7B0")):
        a.put(cbox(r, x - .15, x + .15, hy - .52, hy - .22, 1.20, 1.44, .02), "trim", c, .03)
    a.put(cbox(r, -hx + .15, -hx + .75, hy - .60, hy - .12, .02, .36, .02), "old", "#A08A68", .03); a.put(cbox(r, -.65, -.10, hy - .62, hy - .15, .02, .44, .02), "old", "#94805F", .03)
    for i, (x, L) in enumerate(((-hx + .22, 1.55), (-hx + .36, 1.42), (-hx + .52, 1.62))):       # 靠墙的锄头、耙子、铁锹
        beam(a, (x, -hy + .75 + i * .10, .03), (x - .07, -hy + .42 + i * .22, L), .032, .032, "old", "#A98E66")
        a.put(cbox(r, x - .09, x + .09, -hy + .68 + i * .10, -hy + .72 + i * .10, .02, .20, .006), "rubber", "#5F6162", .04)
    a.put(K.lathe([(.23, 0), (.20, .02), (.10, .05), (.085, .13), (.001, .15)], 16).turn(pi / 2 - .15, 0, 0).move(-.55, hy - .11, 1.72), "weave", "#D0B67F", .03, smooth=True)
    inside(a, hx, hy, ze)
    # 屋面：生锈的波纹铁皮，檩条、封檐板；压着几块石头
    ov, og = .42, .38
    tan = slope
    for s in (-1, 1):
        u = (s * -1, 0, 0) if s > 0 else (1, 0, 0)
        o = ((hx + og) if s > 0 else -(hx + og), s * (hy + ov), ze - ov * tan + .10)
        T.sheetroof(a, o, u, (0, -s, tan), 2 * (hx + og), (hy + ov) * math.hypot(1, tan) + .02, ("#9A7558", "#8B6A54")[s > 0], "corr", 8, 4)
        P = [(-(hx + og) + .02, s * (hy + ov) - s * .02, ze - ov * tan + .07), ((hx + og) - .02, s * (hy + ov) - s * .02, ze - ov * tan + .07), ((hx + og) - .02, 0, zr + .07), (-(hx + og) + .02, 0, zr + .07)]
        a.put(poly(P if s > 0 else P[::-1]), "old", "#9A8871", 0, occ=.5)
        for y, z in ((s * hy, ze + .02), (s * hy * .5, (ze + zr) / 2 + .02)):
            beam(a, (-hx - og + .06, y, z), (hx + og - .06, y, z), .08, .09, "old", pick(r, OLD))
        for x in (-hx - og + .03, hx + og - .03):
            beam(a, (x, s * (hy + ov), ze - ov * tan + .04), (x, 0, zr + .04), .035, .13, "old", "#9A8871")
        for _ in range(4):
            x, q = r.uniform(-hx, hx), r.uniform(.25, .9)
            y = s * (hy + ov) * q
            a.put(K.stone(r, .26, .20, .13, 1, .40, .05, 1).turn(0, 0, r.uniform(0, 6)).move(x, y, zr - abs(y) * tan + .19), "stone", pick(r, STONE), .05, smooth=True)
    beam(a, (-hx - og, 0, zr + .16), (hx + og, 0, zr + .16), .24, .035, "corr", "#7E6250")
    beam(a, (-hx - og + .06, 0, zr - .02), (hx + og - .06, 0, zr - .02), .10, .12, "old", "#9A8871")
    # 门口：踏石、水桶、挂在檐下的提灯（不接电线）
    for k in range(8):                                                             # 坡地上门口比外面高，石级一直砌到土里
        z, y = -.02 - .165 * k, -hy - .10 - .33 * k
        x = -1.78 + r.uniform(-.04, .04)
        while x < -.33:
            w = min(r.uniform(.42, .80), -.30 - x)
            w = -.30 - x if -.30 - x - w < .22 else w
            a.put(cbox(r, x + .005, x + w - .005, y - .36, y + .02, z - .34, z + r.uniform(-.006, .004), .035, .010, .9), "stone", pick(r, STONE), .05, occ=.7); a.put(box(x + .012, x + w - .012, y - .34, y + .02, z - 1.35, z - .33, "bt", .2, r), "stone", pick(r, STONE), .05, k=np.r_[np.full(4, .7), np.full(4, .85)], occ=.7)
            x += w
    a.put(K.lathe([(.12, 0), (.155, .27), (.165, .28), (.145, .27), (.115, .06), (.001, .06)], 14).move(-.02, hy - .75, .0), "rubber", "#8D979A", 0, smooth=True)
    a.put(K.lathe([(.03, .30), (.075, .28), (.085, .24), (.085, .06), (.095, .04), (.095, 0), (.001, 0)][::-1], 10).move(.25, -hy - .16, 1.62), "lamp", "#FFFFFF", 0); a.put(K.lathe([(.10, .24), (.06, .32), (.03, .35), (.001, .36)], 10).move(.25, -hy - .16, 1.62), "rubber", "#4A4B4A", 0, smooth=True)
    rod(a, [(.25, -hy + .02, 2.05), (.25, -hy - .16, 2.10), (.25, -hy - .16, 1.96)], .010, "rubber", "#4A4B4A", 5)
    a.done(coll, p, occ=.9)
    n = [0]

    def col(*q):
        n[0] += 1
        T.put_col(coll, "HUT", n[0], p, *q)
    col(-hx - .1, hx + .1, hy - .12, hy + .1, -2.3, ze + .3); col(-hx - .1, -hx + .1, -hy - .1, hy + .1, -2.3, ze + .6); col(hx - .1, hx + .1, -hy - .1, hy + .1, -2.3, ze + .6); col(.20, hx, -hy - .08, -hy + .12, -2.3, ze); col(-hx, hx, -hy - .10, hy + .1, -2.3, -.05); col(-hx + .1, .25, hy - .64, hy, 0, 1.45); col(.36, 2.06, hy - .66, hy, 0, 1.1); col(1.28, 2.08, -hy + .1, -.42, 0, .80); col(.35, 1.0, -hy + .1, -.70, 0, .60)
    T.put_walk(coll, "HUT", 1, p, T.flat_walk(-hx, hx, -hy - .1, hy, 0.0) + [[(-hx - og, s * (hy + ov), ze - ov * tan + .12), (hx + og, s * (hy + ov), ze - ov * tan + .12), (hx + og, 0, zr + .16), (-hx - og, 0, zr + .16)] for s in (-1, 1)])
    T.put_walk(coll, "HUT", 2, p, [q for k in range(8) for q in T.flat_walk(-1.76, -.32, -hy - .46 - .33 * k, -hy - .10 - .33 * k, -.02 - .165 * k)])
    T.mark(coll, "lantern_HUT_2", tuple(np.add(p, (.10, .15, 1.80))), 0.0, of="HUT", reach=4.6)
    T.mark(coll, "lantern_HUT_1", tuple(np.add(p, (.25, -hy - .22, 1.74))), 0.0, of="HUT", reach=7.0)


# ============================================================================ 茶席
def seki(coll, p):
    a = T.Asm("SEKI", 1721)
    r = a.rng
    for s in (-1, 1):
        for t in (-1, 1):
            a.put(cbox(r, s * .80 - .035, s * .80 + .035, t * .34 - .035, t * .34 + .035, -.25, .36, .008), "old", "#7A5F48", .03)
        beam(a, (s * .80, -.40, .33), (s * .80, .40, .33), .06, .07, "old", "#7A5F48")
    for k in range(6):
        beam(a, (-.95, -.39 + k * .156, .385), (.95, -.39 + k * .156, .385), .146, .035, "old", pick(r, ["#9B7C5C", "#8E7153", "#A88866"]))
    # 红毡：搭在凳面上，前后垂下来一截
    fn = lambda u, v: np.stack([-.78 + 1.56 * u + .008 * np.sin(v * 21 + u * 3), np.interp(v, [0, .12, .16, .84, .88, 1], [-.475, -.468, -.44, .44, .468, .475]), np.interp(v, [0, .12, .16, .84, .88, 1], [.20, .385, .412, .412, .385, .22]) + .012 * np.sin(u * 17) * (np.abs(v - .5) > .4)], 1)
    a.put(K.sheet(fn, 14, 12, 1.6, 1.3), "cloth", "#C63B32", 0, smooth=True, occ=.3)
    # 茶碗、点心、茶筅
    for x, y, c in ((-.42, -.12, "#4B4238"), (.44, .02, "#6F7F6C")):
        a.put(K.lathe([(.030, .0), (.034, .012), (.058, .030), (.066, .078), (.061, .078), (.050, .034), (.001, .028)], 14).move(x, y, .415), "carpaint", c, 0, smooth=True); a.put(disc((x, y, .415 + .052), .055, 12, "z"), "carpaint", "#7FA23A", 0)
        q = (x + .20, y + .03)
        a.put(cbox(r, q[0] - .07, q[0] + .07, q[1] - .07, q[1] + .07, .416, .424, .003), "old", "#5E4634", 0)
        for d, cc in ((-.025, "#F2D8DC"), (.028, "#A8C76C")):
            a.put(K.lathe([(.001, 0), (.020, .002), (.023, .014), (.014, .028), (.001, .031)], 9).move(q[0] + d, q[1], .424), "trim", cc, 0, smooth=True)
    # 野点伞：竹骨红伞面，伞柱插在石墩里
    hx, hy = .10, .80
    a.put(cbox(r, hx - .24, hx + .24, hy - .24, hy + .24, -.2, .20, .04, .008), "stone", "#A39C8C", 0)
    a.put(K.tube([(hx, hy, .1), (hx, hy, 2.52)], .024, 9), "old", "#B99A62", 0, smooth=True)
    n, Rr, zt, zb = 28, 1.42, 2.56, 2.02
    ring = lambda q: [(hx + q * Rr * cos(t), hy + q * Rr * sin(t), zt - (zt - zb) * q ** 1.18 + (.012 if i % 2 else 0) * q) for i, t in enumerate(np.arange(n) * TAU / n)]
    V = [(hx, hy, zt + .02)] + ring(.35) + ring(.70) + ring(1.0)
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + b * n + i, 1 + (b + 1) * n + i, 1 + (b + 1) * n + (i + 1) % n, 1 + b * n + (i + 1) % n) for b in range(2) for i in range(n)]
    a.put(K.Piece(V, F).box_uv(), "cloth", "#C4382F", 0, k=np.r_[.9, np.full(n, 1.0), np.full(n, 1.05), np.full(n, .95)], occ=.3)
    for i in range(0, n, 2):
        t = i * TAU / n
        bar(a, (hx, hy, zt - .02), (hx + Rr * .985 * cos(t), hy + Rr * .985 * sin(t), zb - .012), .010, .012, "old", "#C9A96C", caps=False); bar(a, (hx, hy, 1.98), (hx + Rr * .55 * cos(t), hy + Rr * .55 * sin(t), zt - (zt - zb) * .55 ** 1.18 - .02), .008, .008, "old", "#C9A96C", caps=False)
    a.put(K.lathe([(.05, zt - .02), (.045, zt + .06), (.02, zt + .10), (.001, zt + .11)], 10).move(hx, hy, 0), "old", "#6B4E38", 0, smooth=True); a.put(K.lathe([(.045, 1.93), (.045, 2.02)], 10).move(hx, hy, 0), "old", "#6B4E38", 0, smooth=True)
    # 煮水的小炉和水壶
    a.put(K.lathe([(.15, 0), (.17, .05), (.17, .20), (.15, .24), (.11, .24), (.001, .20)], 14).move(1.28, .12, 0), "stone", "#7E6A5A", 0, smooth=True)
    a.put(K.lathe([(.07, .24), (.125, .27), (.135, .33), (.10, .40), (.045, .42), (.02, .45), (.001, .455)], 14).move(1.28, .12, 0), "rubber", "#3F4243", 0, smooth=True); rod(a, [(1.19, .12, .39), (1.20, .12, .52), (1.28, .12, .57), (1.36, .12, .52), (1.37, .12, .39)], .008, "rubber", "#3F4243", 5); rod(a, [(1.16, .12, .32), (1.10, .12, .36), (1.075, .12, .41)], .014, "rubber", "#3F4243", 6, True)
    a.done(coll, p, occ=.6)
    T.put_col(coll, "SEKI", 1, p, -.95, .95, -.47, .47, 0, .40); T.put_col(coll, "SEKI", 2, p, hx - .06, hx + .06, hy - .06, hy + .06, 0, 2.5); T.put_col(coll, "SEKI", 3, p, 1.10, 1.46, -.05, .30, 0, .5)
    for i, x in enumerate((-.62, .62)):
        T.mark(coll, "guest_SEKI_%d" % i, tuple(np.add(p, (x * .55 + (.0 if i else -.1), -.20, .42))), 0.0, of="SEKI")
    T.mark(coll, "seat_SEKI_1", tuple(np.add(p, (.78, -.20, .42))), 0.0, of="SEKI", high=.42)


# ============================================================================ 木牌、竹篓、采茶剪、茶青箱
def sign(coll, p):
    a = T.Asm("SIGN", 1731)
    r = a.rng
    for s in (-1, 1):
        a.put(K.tube([(s * .82, 0, -.5), (s * .82, .01, 1.0), (s * .815, 0, 1.92)], [.062, .056, .050], 9, r, .04), "old", pick(r, OLD), .03, smooth=True)
    for z in (.92, 1.72):
        beam(a, (-1.02, .0, z), (1.02, .0, z), .06, .075, "old", "#9A8871")
    a.put(cbox(r, -.76, .76, -.062, -.026, .97, 1.67, .014, .004), "old", "#A08460", 0)
    pic(a, "name", [(-.72, -.0635, 1.12), (.72, -.0635, 1.12), (.72, -.0635, 1.64), (-.72, -.0635, 1.64)]); pic(a, "sub", [(-.72, -.0635, .985), (.72, -.0635, .985), (.72, -.0635, 1.115), (-.72, -.0635, 1.115)])
    for s in (-1, 1):                                                              # 两坡小木顶
        P = [(-1.12, s * .30, 1.93), (1.12, s * .30, 1.93), (1.12, 0, 2.10), (-1.12, 0, 2.10)]
        q = T.slab(P if s < 0 else P[::-1], .030)
        a.put(q.box_uv(r), "old", "#9A8871", .03)
        for x in np.arange(-1.1, 1.1, .20):
            a.put(cbox(r, x, x + .195, *sorted((s * .02, s * .33)), 0, .016, .005).turn(0, 0, 0).move(0, 0, 0).turn(K.rot(s * -.516, 0, 0)).move(0, 0, 2.112), "old", pick(r, OLD), .06)
    a.put(cbox(r, -1.14, 1.14, -.05, .05, 2.105, 2.145, .010), "old", "#9A8871", 0)
    for x in (-.86, -.74, .80, .92):
        W.tuft(a, (x, -.04, -.02), .24, 9, cols=GRASS)
    for x, y, z in ((-.95, -.12, .10), (.98, -.10, .09), (.72, -.16, .07)):
        a.put(K.stone(r, .26, .22, .20, 1, .4, .05, 1).move(x, y, z - .04), "stone", pick(r, STONE), .05, smooth=True)
    a.done(coll, p, occ=.6)
    T.put_col(coll, "SIGN", 1, p, -.92, .92, -.09, .07, 0, 2.1)


def kago(coll, p):
    a = T.Asm("KAGO", 1741)
    r = a.rng
    prof = [(.135, 0), (.150, .02), (.185, .16), (.205, .32), (.215, .40), (.198, .40), (.185, .30)]
    a.put(K.lathe(prof, 18), "weave", "#C2A46C", 0, smooth=True, k=np.repeat([.75, .85, .95, 1.0, 1.06, .8, .5], 18))
    for z, q in ((.03, .152), (.20, .192), (.395, .214)):
        t = np.arange(19) * TAU / 18
        a.put(K.tube(np.stack([q * np.cos(t), q * np.sin(t), np.full(19, z)], 1), .010, 5, caps=False), "old", "#A98A56", .03, smooth=True)
    for i in range(9):
        t = i * TAU / 9
        rod(a, [(.152 * cos(t), .152 * sin(t), .01), (.190 * cos(t), .190 * sin(t), .18), (.212 * cos(t), .212 * sin(t), .40)], .006, "old", "#B4945E", 4)
    for s in (-1, 1):                                                              # 背带
        rod(a, [(s * .09, .20, .36), (s * .12, .29, .30), (s * .12, .28, .12), (s * .08, .17, .04)], .013, "cloth", "#6A5A44", 5, True)
    a.put(K.lathe([(.001, .39), (.10, .385), (.185, .34)][::-1], 14), "sprout", "#7FAF3A", 0, smooth=True)
    sprigs(a, (0, 0, .385), (.15, .15, .035), 90)
    a.done(coll, p, occ=.35)
    T.put_col(coll, "KAGO", 1, p, -.17, .17, -.17, .17, 0, .40)


def hasami(coll, p):
    """手工采茶剪：两片长刃，木柄往两边弯，刃上缝一只接叶子的白布袋。平放在地上。"""
    a = T.Asm("HASAMI", 1751)
    r = a.rng
    for s in (-1, 1):
        V = [(-.02, s * .004, .045), (.36, s * .030, .040), (.38, s * .036, .040), (.34, s * .052, .040), (-.02, s * .040, .045)]
        P = np.array(V)
        q = K.Piece(np.concatenate([P, P - [0, 0, .008]]), [(0, 1, 2, 3, 4) if s > 0 else (4, 3, 2, 1, 0)] + [(5, 6, 7, 8, 9)[::-1] if s > 0 else (5, 6, 7, 8, 9)] + [((i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) if s > 0 else ((i + 1) % 5, 5 + (i + 1) % 5, 5 + i, i)) for i in range(5)], [.6] * 7).box_uv()
        a.put(q, "rubber", "#B9BFC0", .02)
        rod(a, [(-.02, s * .022, .042), (-.12, s * .055, .045), (-.24, s * .11, .050)], [.010, .011, .012], "rubber", "#5F6466", 6)
        a.put(K.tube([(-.22, s * .10, .049), (-.33, s * .14, .045), (-.42, s * .145, .040)], [.016, .018, .015], 8), "old", "#B08E5E", .03, smooth=True)
    a.put(K.lathe([(.016, 0), (.014, .014), (.001, .016)], 8).move(-.02, .0, .046), "rubber", "#6D7274", 0)
    fn = lambda u, v: np.stack([.02 + .34 * u, .055 + .20 * v + .015 * np.sin(u * 9), .040 + .085 * np.sin(np.clip(v, 0, 1) * pi) * (.6 + .4 * np.sin(u * pi)) * (1 - .3 * v) + .004], 1)
    a.put(K.sheet(fn, 8, 6, .36, .26), "cloth", "#E9E4D6", 0, smooth=True, occ=.3)
    sprigs(a, (.18, .10, .11), (.14, .05, .02), 26)
    a.done(coll, p, occ=.25)


def bako(coll, p):
    a = T.Asm("BAKO", 1761)
    r = a.rng

    def crate(x, y, z, yaw, full):
        with a.at((x, y, z), yaw):
            for s in (-1, 1):
                for k in range(3):
                    a.put(cbox(r, -.31, .31, *sorted((s * .20, s * .216)), .015 + k * .095, .10 + k * .095, .004), "old", pick(r, ["#B2976C", "#A58A60", "#BDA276"]), .05); a.put(cbox(r, *sorted((s * .295, s * .311)), -.20, .20, .015 + k * .095, .10 + k * .095, .004), "old", pick(r, ["#B2976C", "#A58A60"]), .05)
                for t in (-1, 1):
                    a.put(cbox(r, s * .285 - .015, s * .285 + .015, t * .19 - .015, t * .19 + .015, 0, .30, .004), "old", "#8F7650", .03)
            a.put(quad((-.30, -.20, .02), (.30, -.20, .02), (.30, .20, .02), (-.30, .20, .02)).box_uv(), "old", "#8F7650", 0)
            if full:
                a.put(quad((-.29, -.195, .24), (.29, -.195, .24), (.29, .195, .24), (-.29, .195, .24)).box_uv(), "sprout", "#7FAF3A", 0)
                sprigs(a, (0, 0, .265), (.25, .16, .035), 100)
    crate(0, 0, 0, .04, False); crate(.02, .01, .305, -.05, True); crate(.72, .05, 0, .22, True)
    a.put(cbox(r, -.72, -.36, -.18, .16, 0, .20, .07, .012), "cloth", "#CFC5AC", 0, smooth=True); a.put(cbox(r, -.70, -.38, -.15, .13, .19, .30, .05, .012), "cloth", "#D8CFB8", 0, smooth=True)
    a.done(coll, p, occ=.4)
    T.put_col(coll, "BAKO", 1, p, -.34, .34, -.23, .23, 0, .62); T.put_col(coll, "BAKO", 2, p, .38, 1.06, -.26, .36, 0, .32); T.put_col(coll, "BAKO", 3, p, -.72, -.36, -.18, .16, 0, .30)


ITEMS = [(lambda c, p, i=i: wall(c, i, p), (i * 3.0, 0, 0)) for i in range(3)] + [(hut, (0, 9, 0)), (seki, (7, 8, 0)), (sign, (11.5, 8, 0)), (kago, (10, 2, 0)), (hasami, (11.4, 2, 0)), (bako, (13.4, 2, 0)), (tap, (-4.5, 9, 0)), (bench, (-6.5, 9, 0)), (trays, (-6.0, 6, 0)), (lambda c, p: stake(c, 0, p), (-3.4, 5, 0)), (lambda c, p: stake(c, 1, p), (-3.0, 5, 0)), (sprink, (-2.6, 5, 0)), (fan, (-10, 10, 0)), (blades, (-10, 9.3, 6.1))]


def main():
    K.stage(floor="grass" if SHOT else None)
    mats()
    X._textures(dict(tex=PRE + "Leaf"))                                             # 茶垄的贴图，网页直接按名字取
    coll = K.ensure_coll("AST_M16_tea")
    for fn, p in ITEMS:
        fn(coll, p)
    R.report(coll)
    im = bpy.data.images[PRE + "Leaf_col"]
    px = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(px)
    print("茶叶贴图的平均亮度（线性）%.3f" % float((K.to_lin(px.reshape(-1, 4)[:, :3]) @ [.2126, .7152, .0722]).mean()))
    if not os.environ.get("M16_DRY"):
        st = X.export("tea", coll)
        print("【tea】三角 %d，bin %.2f MB" % (st["tris"], st["bytes"] / 1e6), flush=True)
        if st["bytes"] > 5e6:
            raise SystemExit("超出体积上限")
    if SHOT:
        for ob in coll.objects:
            ob.hide_render = ob.name.startswith(("COL_", "WALK_"))
        for name, eye, look, lens, res in (("wall", (1.6, -3.4, 1.5), (3.0, 0, .2), 30, (1300, 700)), ("hut", (-3.6, 3.2, 1.7), (.2, 8.6, 1.4), 28, (1200, 900)), ("seki", (4.6, 4.4, 1.7), (7.1, 8.3, 1.0), 28, (1200, 900)), ("sign", (10.6, 5.2, 1.6), (11.5, 8, 1.3), 34, (1100, 800)), ("small", (11.6, .2, 1.2), (11.8, 2.0, .1), 26, (1300, 750)), ("hutin", (-1.2, 6.6, 1.55), (-.5, 10.4, 1.15), 22, (1300, 900)), ("hutin2", (1.7, 6.7, 1.55), (1.3, 10.4, 1.05), 26, (1300, 900)), ("yard", (-5.2, 3.2, 1.55), (-5.0, 8.4, .5), 26, (1300, 850)), ("fan", (-7.0, 3.4, 1.6), (-9.8, 10.0, 3.2), 24, (900, 1100))):
            K.shoot(os.path.join(SHOT, "tea_%s.png" % name), eye, look, lens, res, 8)


if __name__ == "__main__":
    main()
