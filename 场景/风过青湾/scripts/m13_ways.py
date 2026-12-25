"""《风过青湾》M13 道路与新干线：资产包 kways。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python scripts/m13_ways.py -- kways
调试：M13_SHOT=<目录> 出检查图；M13_VIEWS=a,b 只出这几张；M13_ONLY=Deck,Pier 只建这几件（不写资产包）；M13_DRY=1 不写资产包；M4_REPAINT=<贴图名> 重画某张贴图。

网页端把 Deck / DeckS / DeckFar / DeckSFar 的顶点按 (x 沿线里程, y 左侧横距, z 高) 弯到真实曲线上，所以这四件：
  沿 X 每 ≤2 m 一圈顶点；x=0 和 x=L 截面、颜色、遮蔽完全一致，不封口；贴图 u 就是 x（米），L=12 是所用贴图周期（4、3、1.5、1.2 m）的整数倍；随机的污渍、裂缝都不跨端头。
混凝土上的旧痕全是贴着面的薄片：和底下用同一张贴图、同一套 uv，只换顶点色，色差在边上收到零，所以没有硬边，像一层层罩上去的颜色。
坐标：Deck* 原点在 x=0 端、桥面中心、桥面顶；Pier 原点在盖梁顶中心；Portal* 原点在端墙面、路面中心，面朝 −X；Bullet* 原点在轨面中心，车头 +X；MastS 原点在桥面中心；MastK 原点在线路中心地面。

尺寸来历
  任务给定：桥面净宽、护栏高和内外侧、梁底高、两股轨道中心和轨面高、墩子尺寸、洞口净宽、车长、门形架横跨、单柱位置、导线高。
  按照片（Wikimedia Commons：御坂トンネル 旧隧道口、スラブ軌道 相关各张）：PortalS 的平直端墙、带框的隧道名、两侧长满苔的翼墙；轨道板、扣件座的样子。
  按通用做法推测：箱梁和翼缘的厚薄、对拉螺栓孔距、轨道板长 4 m（实物约 4.93 m，为了 12 m 能整除改的）、扣件距 0.6 m、缓冲工的长度、新干线车体宽 3.36 高 3.60 和车头长。
列车是原创外形和涂装；隧道名、里程牌、标志都是自己画的。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("wb_m13_rail", S + "/m13_rail.py")
R = importlib.util.module_from_spec(spec)
sys.modules["wb_m13_rail"] = R
spec.loader.exec_module(R)
T, K, X, B8 = R.T, R.K, R.X, R.B8
SH = R.PG.SH                                                                    # 乱石、方石砌筑

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
box, cbox, beam, bar, rod, quad, poly, disc, fill, at = T.box, T.cbox, T.beam, T.bar, T.rod, T.quad, T.poly, T.disc, T.fill, T.at
strip, finish, put_col, put_walk, mark, flat_walk = R.strip, R.finish, T.put_col, T.put_walk, T.mark, T.flat_walk
PRE, SHOT = "TEX_M13_Ways_", os.environ.get("M13_SHOT", "")
L = 12.0                                                                        # 高架模块长
CON, CON2, CON3 = "#C4BFB2", "#B9B4A7", "#A9A498"                               # 护栏与翼缘、箱梁、背阴处
MOLD, SOOT, RUSTY, LIME, ALGAE, DAMP = "#625F54", "#4E4C47", "#96603A", "#E8E4D8", "#768250", "#837D6E"      # 霉斑、煤黑、锈水、泛碱、青苔水、潮痕
ROAD, PAINTW, PAINTY, STEEL, DKST = "#77787B", "#EBE8DD", "#E0A63C", "#9AA1A4", "#565C60"

T.GLYPH.update({
    "ト": [[(.36, .96), (.36, .04)], [(.36, .62), (.78, .42)]],
    "ン": [[(.14, .84), (.34, .70)], [(.16, .10), (.56, .28), (.88, .72)]],
    "ネ": [[(.48, .98), (.54, .84)], [(.16, .78), (.84, .78), (.56, .48), (.10, .24)], [(.52, .50), (.52, .02)], [(.62, .40), (.90, .22)]],
    "ル": [[(.30, .90), (.28, .46), (.08, .06)], [(.58, .92), (.58, .10), (.76, .20), (.94, .48)]],
    "非": [[(.40, .96), (.40, .30), (.22, .04)], [(.60, .96), (.60, .03)], [(.10, .80), (.40, .80)], [(.12, .56), (.40, .56)], [(.06, .32), (.40, .34)], [(.60, .80), (.92, .80)], [(.60, .56), (.90, .56)], [(.60, .32), (.95, .32)]],
    "常": [[(.50, .99), (.50, .84)], [(.26, .96), (.34, .85)], [(.74, .96), (.66, .85)], [(.08, .66), (.08, .80), (.92, .80), (.92, .66)], [(.32, .70), (.32, .54), (.68, .54), (.68, .70), (.32, .70)],
           [(.18, .06), (.18, .40), (.82, .40), (.82, .08), (.74, .10)], [(.50, .52), (.50, .00)]],
    "電": [[(.18, .95), (.82, .95)], [(.08, .72), (.08, .84), (.92, .84), (.92, .72)], [(.50, .95), (.50, .62)], [(.24, .74), (.38, .72)], [(.62, .74), (.76, .72)], [(.20, .54), (.80, .54), (.80, .18), (.20, .18), (.20, .54)],
           [(.20, .36), (.80, .36)], [(.50, .54), (.50, .06), (.90, .06), (.92, .16)]],
    "話": [[(.10, .94), (.32, .94)], [(.04, .78), (.38, .78)], [(.10, .62), (.32, .62)], [(.10, .48), (.32, .48)], [(.10, .32), (.10, .06), (.32, .06), (.32, .32), (.10, .32)], [(.88, .96), (.50, .86)], [(.44, .66), (.98, .66)], [(.70, .88), (.70, .42)],
           [(.52, .42), (.52, .05), (.90, .05), (.90, .42), (.52, .42)]],
    "P": [[(.18, .05), (.18, .95), (.60, .95), (.78, .78), (.76, .58), (.58, .46), (.18, .46)]], ".": [[(.36, .06), (.44, .06)]],
})


# ============================================================================ 贴图
def tex_concrete():
    """清水混凝土：一格 4 m，2048 像素。大软晕打底，抹痕、模板木纹、雨痕、气泡孔、细砂一层层叠上去；近中性，颜色由顶点色乘。v 朝上。"""
    def paint():
        p, r = K.Painter(PRE + "Concrete", 2048, 4.0, "#C6C2B7", seed=1401), np.random.default_rng(41)
        t = ["#CBC7BC", "#C6C2B7", "#BFBBB0", "#C9C4B7", "#C1BFB7"]
        up = pi / 2
        p.strokes(110, (.9, 2.4), (.45, 1.2), t, ang=(.05, .5), brush="wash", alpha=.9, brk=(.32, .68))
        p.strokes(620, (.22, .80), (.045, .130), t, ang=(0, .13), brush="flat", grain=.045, jit=.010, brk=(.28, .72))
        p.strokes(420, (.10, .46), (.018, .055), t, ang=(0, .20), brush="dry", grain=.06, jit=.012, brk=(.2, .8))
        p.strokes(70, (.5, 1.6), (.06, .18), ["#B7B3A8", "#BCB8AD", "#CFCBC0"], ang=(up, .05), brush="wash", alpha=.55, brk=(.3, .6))
        p.strokes(900, (.25, 1.1), (.0025, .0060), ["#BBB7AC", "#D0CCC1", "#B6B2A8"], ang=(0, .012), brush="line", brk=(.25, .75))                # 模板的木纹印
        p.strokes(260, (.10, .60), (.005, .014), ["#B4B0A5", "#D3CFC4", "#BAB6AB"], ang=(up, .03), brush="leaf", grain=.04, brk=(.3, .7))           # 雨痕
        p.strokes(130, (.05, .20), (.012, .030), ["#D1CDC2", "#CECABF"], ang=(.2, .6), brush="leaf", grain=.05, brk=(.62, .9))                     # 磨亮的小片
        p.strokes(110, (.05, .20), (.012, .030), ["#B7B3A8", "#BAB6AB"], ang=(.2, .6), brush="leaf", grain=.05, brk=(.12, .35))
        q, d = r.uniform(0, 4, (1000, 2)), .0035 + .010 * r.random(1000) ** 2.2                                                               # 气泡孔：一点暗、下沿一点亮
        for i in range(1000):
            p.strokes(1, (d[i] * 1.5,) * 2, (d[i] * 1.2,) * 2, ["#DAD6CB"], xy=[q[i] - (0, d[i] * .45)], ang=(0, .3), brush="dab", brk=(.75, .95))
            p.strokes(1, (d[i],) * 2, (d[i] * .85,) * 2, ["#9A968B", "#A39F94", "#918D82"], xy=[q[i]], ang=(0, 1), brush="dab", brk=(0, .15))
        p.strokes(3200, (.004, .010), (.003, .008), ["#B2AEA3", "#D8D4C9", "#A9A499", "#CFC6B4"], ang=(0, 2), brush="dab", brk=(.2, .85))
        p.strokes(16, (.18, .60), (.003, .005), ["#9C988D", "#A5A196"], ang=(.9, 1.2), brush="line", brk=(.05, .25))
        return p.render()
    return K.tex(PRE + "Concrete", paint)


def tex_road():
    """高速路面：一格 4 m，2048 像素，u 沿行车方向。沥青底上一颗颗碎石，磨亮的顺向长痕，几道补缝。"""
    def paint():
        p, r = K.Painter(PRE + "Road", 2048, 4.0, "#A7A5A1", seed=1402), np.random.default_rng(42)
        t = ["#ACAAA6", "#A7A5A1", "#A09E9B", "#A9A7A0", "#A3A3A3"]
        p.strokes(90, (.9, 2.4), (.4, 1.1), t, ang=(0, .4), brush="wash", alpha=.9, brk=(.35, .65))
        p.strokes(420, (.30, 1.10), (.03, .10), t, ang=(0, .05), brush="dry", grain=.06, jit=.010, brk=(.25, .75))
        for n, a, b, cc in ((5200, .012, .024, ["#BDBBB5", "#93918E", "#B2ADA3", "#9B9B9B", "#C6C3BB", "#8A8886"]), (3400, .022, .038, ["#B4B2AC", "#98968F", "#A7A8A8", "#BBB4A6"])):
            p.strokes(n, (a, b), (a * .7, b * .75), cc, ang=(0, 2), brush="dab", jit=.03, brk=(.1, .9))
        p.strokes(1500, (.006, .012), (.005, .010), ["#D5D2CA", "#7D7B79"], ang=(0, 2), brush="dab", brk=(.1, .95))
        p.strokes(190, (.10, .50), (.006, .016), ["#BCBAB5", "#918F8C"], ang=(0, .03), brush="leaf", grain=.05, brk=(.3, .8))
        p.strokes(14, (.3, .9), (.008, .014), ["#83817E", "#8A8885"], ang=(.3, 1.0), brush="line", brk=(.05, .2))
        return p.render()
    return K.tex(PRE + "Road", paint)


ART = dict(name=(.05, 3.45, 1.95, 3.95), sos=(2.05, 3.05, 2.55, 3.95), exit=(2.65, 3.45, 3.35, 3.95), km=(3.45, 3.45, 3.95, 3.95), pno=(2.65, 3.05, 3.35, 3.38), winA=(.05, 2.45, .62, 3.35), winB=(.72, 2.45, 1.29, 3.35), winC=(1.39, 2.45, 1.96, 3.35),
           door=(2.05, 2.10, 2.40, 2.95), cab=(.05, 1.35, 1.95, 2.35), sideL=(2.50, 2.10, 3.95, 2.95), grille=(2.05, 1.35, 2.95, 2.0), vent=(3.05, 1.35, 3.95, 2.0), numb=(.05, .95, .75, 1.25), chev=(.85, .75, 1.95, 1.25), led=(2.05, .95, 3.35, 1.25), refl=(3.45, .85, 3.85, 1.25))


def tex_art():
    """牌子和车窗：隧道名、非常电话、出口、里程、墩号、新干线车窗与驾驶室、百叶。"""
    def paint():
        p, r = K.Painter(PRE + "Art", 2048, 4.0, "#8F9294", tile=False, seed=1403), np.random.default_rng(43)
        W = lambda *a, **k: R.write(p, r, *a, **k)

        def bg(n, cols, k=5, horiz=True, m=0.0):
            x0, y0, x1, y1 = ART[n]
            fill(p, x0 + m, y0 + m, x1 - m, y1 - m, cols, n=k, horiz=horiz, over=1.045, jit=.012, grain=.035)
            return x0, y0, x1, y1

        def frame(n, col, w=.03, m=.03):
            x0, y0, x1, y1 = ART[n]
            for q in (y0 + m, y1 - m):
                at(p, [((x0 + x1) / 2, q)], x1 - x0 - 2 * m, w, col, 0, da=0)
            for q in (x0 + m, x1 - m):
                at(p, [(q, (y0 + y1) / 2)], y1 - y0 - 2 * m, w, col, pi / 2, da=0)
        fill(p, 0, 0, 4, 4, ["#8F9294", "#888B8D"], n=20, over=1.05)
        x0, y0, x1, y1 = bg("name", ["#A9A294", "#A19A8C", "#B0A99B"], 7)                             # 石匾：字刻进去，描一道亮边
        W("トンネル", x0 + .195, y0 + .085, .33, "#D9D3C4", 1.16, w=.13); W("トンネル", x0 + .185, y0 + .095, .33, "#4E4A42", 1.16, w=.12)
        p.strokes(60, (.05, .22), (.01, .03), ["#8E9068", "#9A9C74", "#8F897B"], ang=(pi / 2, .2), brush="leaf", xy=np.stack([r.uniform(x0 + .05, x1 - .05, 60), y1 - r.uniform(.02, .16, 60)], 1), brk=(.2, .5))
        x0, y0, x1, y1 = bg("sos", ["#C8452F", "#C03F2A", "#D04D36"], 5, False); frame("sos", "#F3EFE4", .02)
        W("非常", x0 + .065, y1 - .30, .18, "#F6F2E8", 1.05, w=.12); W("電話", x0 + .065, y1 - .52, .18, "#F6F2E8", 1.05, w=.115)
        at(p, [((x0 + x1) / 2, y0 + .19)], .24, .10, "#F6F2E8", .7, "flat", da=0); at(p, [((x0 + x1) / 2 - .09, y0 + .11), ((x0 + x1) / 2 + .09, y0 + .27)], .10, .08, "#F6F2E8", .7 + pi / 2, da=0)
        x0, y0, x1, y1 = bg("exit", ["#2E8B57", "#2A8351", "#339360"], 5); at(p, [(x0 + .20, y0 + .33)], .10, .10, "#F3F6EE", 0, "dab"); at(p, [(x0 + .20, y0 + .20)], .20, .08, "#F3F6EE", 1.2, da=0); at(p, [(x0 + .27, y0 + .11), (x0 + .14, y0 + .10)], .15, .045, "#F3F6EE", [.6], da=.9); W("←", x0 + .36, y0 + .13, .25, "#F3F6EE", w=.16)
        x0, y0, x1, y1 = bg("km", ["#2C6B4F", "#286449"], 4); frame("km", "#F1EFE4", .018, .035); W("82", x0 + .09, y0 + .22, .18, "#F1EFE4", .86, w=.14); W(".4", x0 + .14, y0 + .07, .12, "#F1EFE4", .7, w=.14)
        x0, y0, x1, y1 = bg("pno", ["#E9E5D8", "#E3DFD1"], 4); W("P", x0 + .06, y0 + .09, .16, "#2E3A44", w=.14); W("128", x0 + .22, y0 + .09, .16, "#2E3A44", .86, w=.14)
        for n, k in (("winA", 0), ("winB", 1), ("winC", 2)):                                          # 新干线的小窗：遮光帘、椅头、对面的窗
            x0, y0, x1, y1 = bg(n, ["#4E6A76", "#466270", "#587581"], 7)
            fill(p, x0 + .08, y0 + .30, x1 - .08, y1 - .16, ["#9FC4CB", "#ADD0D4", "#93BAC3"], n=4, over=1.0)
            at(p, [(x0 + (.18, .40, .28)[k], y0 + .16)], .36, .24, ["#3F638F", "#486D99"], pi / 2, da=0); at(p, [(x0 + (.18, .40, .28)[k], y0 + .33)], .24, .11, "#EFEBDF", 0, da=0)
            if k != 1:
                fill(p, x0 + .02, y1 - (.18, 0, .46)[k], x1 - .02, y1 - .02, ["#E6E0CF", "#DED7C4"], n=3, over=1.0)
            for q in range(3):
                at(p, [(x0 + .16 + q * .13, y0 + .42 + q * .05)], .42, .030, ["#C7E0E0", "#B7D5D8"], 1.05, da=.02, brk=(.7, .95))
        x0, y0, x1, y1 = bg("door", ["#4E6A76", "#466270"], 5); fill(p, x0 + .05, y0 + .25, x1 - .05, y1 - .10, ["#9FC4CB", "#ADD0D4"], n=3, over=1.0); at(p, [(x0 + .15, y0 + .45), (x0 + .23, y0 + .55)], .40, .028, "#C7E0E0", 1.05, da=.02)
        x0, y0, x1, y1 = bg("cab", ["#2E434E", "#293C47", "#354B57"], 9)                                # 驾驶室：操纵台、椅背、天光
        fill(p, x0, y0, x1, y0 + .26, ["#1F2B33", "#1A252C"], n=3, over=1.03); fill(p, x0 + .1, y1 - .34, x1 - .1, y1 - .05, ["#5E8290", "#6C909C", "#7FA2AB"], n=4, over=1.02)
        at(p, [(x0 + q, y0 + .20) for q in (.4, .62, .9, 1.2, 1.45)], .14, .045, ["#8FC4DA", "#D9C27A", "#7BE08A"], 0, da=0); at(p, [(x0 + .66, y0 + .42)], .40, .26, "#22303A", pi / 2, da=0)
        p.strokes(9, (.5, .9), (.03, .08), ["#8FB7BC", "#A9CCCD"], xy=np.stack([np.linspace(x0 + .25, x1 - .25, 9), r.uniform(y0 + .45, y1 - .35, 9)], 1), ang=(.9, .04), brush="flat", brk=(.6, .95))
        x0, y0, x1, y1 = bg("sideL", ["#334853", "#2E424D"], 5); p.strokes(6, (.3, .6), (.03, .07), ["#86AEB6", "#9CC2C7"], xy=np.stack([np.linspace(x0 + .2, x1 - .2, 6), r.uniform(y0 + .3, y1 - .3, 6)], 1), ang=(.9, .04), brush="flat", brk=(.6, .95))
        for n, c0, c1, m in (("grille", "#8D959A", "#4A5258", 11), ("vent", "#C9CDCC", "#7E878B", 9)):
            x0, y0, x1, y1 = bg(n, [c1], 3)
            for i in range(m):
                at(p, [((x0 + x1) / 2, y0 + (i + .5) * (y1 - y0) / m)], x1 - x0 - .06, (y1 - y0) / m * .58, c0, 0, da=0); at(p, [((x0 + x1) / 2, y0 + (i + .78) * (y1 - y0) / m)], x1 - x0 - .06, .010, "#E3E6E4", 0, da=0, brk=(.8, 1))
        x0, y0, x1, y1 = bg("numb", ["#F1F0EA"], 3); W("7", x0 + .10, y0 + .05, .20, "#2F5FA8", .9, w=.15); W("-", x0 + .27, y0 + .05, .20, "#2F5FA8", .9, w=.15); W("3", x0 + .43, y0 + .05, .20, "#2F5FA8", .9, w=.15)
        x0, y0, x1, y1 = bg("chev", ["#E9B93C", "#E3B134"], 4)
        for i in range(4):
            q = x0 + .10 + i * .27
            at(p, [(q + .07, y0 + .36)], .36, .085, "#2C2E30", -.95, da=0); at(p, [(q + .07, y0 + .14)], .36, .085, "#2C2E30", .95, da=0)
        x0, y0, x1, y1 = bg("led", ["#22262A", "#1E2226"], 3); W("富士山", x0 + .30, y0 + .06, .19, "#FFB64A", 1.3, w=.13)
        x0, y0, x1, y1 = bg("refl", ["#5B6063"], 3); at(p, [((x0 + x1) / 2, (y0 + y1) / 2)], .36, .36, "#F29A3C", 0, "dab", brk=(.6, .8))
        for q in range(5):
            at(p, [((x0 + x1) / 2, y0 + .08 + q * .06)], .26, .012, "#FFD08A", 0, "line", da=0)
        return p.render()
    return K.tex(PRE + "Art", paint)


M = None


def mats():
    global M
    R.mats()
    M = R.M
    art = tex_art()
    for k, t, sp, web in (("con", tex_concrete(), 4.0, None), ("road", tex_road(), 4.0, None), ("moss", B8.tex_moss(), 1.6, None), ("stone", K.tex("TEX_M4_Stone"), 1.6, None), ("art", art, 4.0, None), ("artlit", art, 4.0, dict(tail=T.Mats.SELF)),
                          ("artglow", art, 4.0, dict(glow=1, glowColor="#FFE9BC"))):
        M.put(k, K.mat_paint("MAT_M13_Ways_" + k.capitalize(), *t, sp), np.ones(3) if k.startswith("art") else K.mean_hex(t[0]), web)
    M.put("tube", K.mat_flat("MAT_M13_Ways_Tube", "#FFDDA2"), np.ones(3), dict(tail="c = base * 1.30;"))                   # 隧道灯：白天黑夜都亮
    M.put("hole", K.mat_flat("MAT_M13_Ways_Hole", "#050608"), np.ones(3), dict(tail="c = vec3(.004, .005, .007);"))        # 洞底的黑
    for m in M.list:
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    T.LIT = tuple(T.LIT) + ("art", "artlit", "artglow", "tube")


# ============================================================================ 面与旧痕
class Pl:
    """一块平面：O 原点，U 横向，D 顺着往下（水往哪儿流），N 朝外。uv(u, t) 与底下那张面的贴图坐标一致。"""

    def __init__(self, O, U, D, N, uv=None, col=CON, mat="con"):
        self.O, self.U, self.D, self.N, self.uv, self.col, self.mat = A3(*O), unit(A3(*U)), unit(A3(*D)), unit(A3(*N)), uv or (lambda u, t: (u, -t)), col, mat
        self.flip = np.dot(np.cross(self.U, self.D), self.N) < 0

    def P(self, u, t, off=.004):
        u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float))
        return self.O + u[..., None] * self.U + t[..., None] * self.D + np.broadcast_to(np.asarray(off, float), u.shape)[..., None] * self.N


def tone(base, stain, al):
    """底色 → 污色的倍率，al=0 时正好等于底色。"""
    al = np.asarray(al, float)[..., None]
    return np.clip(1 + (K.to_lin(stain) / np.maximum(K.to_lin(base), 1e-4) - 1) * al, .02, 4)


def skin(a, pl, UT, al, F, stain, off=.004, k=1.0):
    """贴面薄片：UT (n,2) 平面坐标，al 每点有多脏。"""
    UT = np.asarray(UT, float)
    if getattr(a, "clip", None):                                                  # 会接着拼的模块：痕迹不跨端头
        UT = np.stack([np.clip(UT[:, 0], *a.clip), UT[:, 1]], 1)
    V = pl.P(UT[:, 0], UT[:, 1], off)
    F = [f[::-1] for f in F] if pl.flip else F
    uv = np.array([pl.uv(*UT[i]) for f in F for i in f])
    a.__dict__.setdefault("thin", set()).add(len(a.V))                            # 记下哪几片是贴面的：遮蔽要跟底下那张面一样
    a.put(K.Piece(V, F, None, uv), pl.mat, pl.col, 0, k=tone(pl.col, stain, al) * k, occ=.55)


def stroke(a, pl, u, t, ln, w, stain, al=.8, ang=0.0, n=6, soft=True, head=.10, off=.004, tail=1.3):
    """一笔污渍：从 (u, t) 往下淌 ln 长，w 宽；头上钝、尾巴尖，越往下越淡。soft 两边也收淡。"""
    r = a.rng
    s = np.linspace(0, 1, n + 1)
    bend = np.cumsum(np.r_[0, r.normal(0, .035 * w ** .5 * ln / n, n)])
    cu, ct = u + ln * s * sin(ang) + bend, t + ln * s * cos(ang)
    hw = w / 2 * np.minimum(1, (s + .03) / head) ** .5 * (1 - s) ** .32 * (1 + r.normal(0, .13, n + 1))
    hw[-1] = .002
    q = al * (1 - s ** tail)
    q[0] *= .75
    cols = ((-1, 0.0), (-.45, .92), (.45, 1.0), (1, 0.0)) if soft else ((-1, 1.0), (1, .92))
    UT = np.array([(cu[i] + c * hw[i] * cos(ang), ct[i] - c * hw[i] * sin(ang)) for i in range(n + 1) for c, _ in cols])
    A = np.array([q[i] * z for i in range(n + 1) for _, z in cols])
    m = len(cols)
    skin(a, pl, UT, A, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n) for j in range(m - 1)], stain, off)


def drips(a, pl, u, t, ln, w, stain, al=.7, n=4, broad=True):
    """一处流痕：一片宽的淡影，上面几道长短不一的细痕。"""
    r = a.rng
    if broad:
        stroke(a, pl, u, t, ln * .8, w * 1.5, stain, al * .55, n=4, off=.0030)
    for _ in range(n):
        stroke(a, pl, u + r.uniform(-.5, .5) * w, t + r.uniform(0, .02), ln * r.uniform(.35, 1.0), w * r.uniform(.07, .20), stain, al * r.uniform(.7, 1.1), n=3, soft=False, off=.0045 + r.uniform(0, .0015))


def blot(a, pl, u, t, ru, rt, stain, al=.6, m=10, crisp=0.0, off=.0035):
    """一块不规则的斑。crisp>0 时边是清楚的（剥落、补丁）。"""
    r = a.rng
    g = np.arange(m) * TAU / m + r.uniform(0, 1)
    q = 1 + .22 * np.sin(2 * g + r.uniform(0, 6)) + .14 * np.sin(5 * g + r.uniform(0, 6)) + r.normal(0, .06, m)
    ring = lambda k: np.stack([u + ru * q * k * np.cos(g), t + rt * q * k * np.sin(g)], 1)
    UT = np.concatenate([[(u, t)], ring(.55), ring(1.0)])
    A = np.r_[al, np.full(m, al * .92), np.full(m, al * crisp)]
    F = [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)] + [(1 + i, 1 + m + i, 1 + m + (i + 1) % m, 1 + (i + 1) % m) for i in range(m)]
    skin(a, pl, UT, A, F, stain, off)


def crack(a, pl, u, t, ln, ang=0.0, w=.006, stain="#5E5A50", lime=True):
    """裂缝：一道细折线，缝下有时泛一片白碱。"""
    r, n = a.rng, max(4, int(ln / .16))
    P = [(u, t)]
    for _ in range(n):
        g = ang + r.normal(0, .5)
        P.append((P[-1][0] + ln / n * sin(g), P[-1][1] + ln / n * cos(g)))
    P = np.array(P)
    if lime:
        for i in range(1, n, 2):
            stroke(a, pl, P[i][0], P[i][1], r.uniform(.12, .36), r.uniform(.03, .07), LIME, .75, n=3, soft=False, off=.0036)
    d = unit(np.gradient(P, axis=0))
    nn = np.stack([-d[:, 1], d[:, 0]], 1) * (w / 2 * np.linspace(1, .3, n + 1))[:, None]
    skin(a, pl, np.concatenate([P + nn, P - nn]), np.ones(2 * n + 2), [(i, i + 1, n + 2 + i, n + 1 + i)[::-1] for i in range(n)], stain, .0055)


def seam(a, pl, u0, t0, u1, t1, w=.012, al=.8, lip=True, stain="#4E4B44"):
    """模板接缝：一道暗线，旁边一道被蹭亮的浆边。"""
    d = unit(np.array([u1 - u0, t1 - t0], float))
    q = np.array([-d[1], d[0]])
    n = max(1, int(math.hypot(u1 - u0, t1 - t0) / 1.99) + 1)
    s = np.linspace(0, 1, n + 1)[:, None]
    C = np.array([u0, t0]) + s * np.array([u1 - u0, t1 - t0])
    for off, hw, st, k, o in ((0, w / 2, stain, al, .0050),) + (((w * .95, w * .40, "#E4E0D4", .30, .0048),) if lip else ()):
        UT = np.concatenate([C + q * (off - hw), C + q * (off + hw)])
        F = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
        skin(a, pl, UT, np.full(2 * n + 2, k), F if np.cross(np.append(d, 0), np.append(q, 0))[2] > 0 else [f[::-1] for f in F], st, o)


def hole(a, pl, u, t, r=.020, drip=False):
    """对拉螺栓孔：砂浆补过的浅窝，有的往下淌锈。"""
    g = np.arange(7) * TAU / 7
    if drip:
        stroke(a, pl, u, t, a.rng.uniform(.12, .42), r * 2.0, RUSTY if a.rng.random() < .5 else DAMP, .75, n=4, off=.0042)
    skin(a, pl, np.stack([u + 1.55 * r * np.cos(g), t + 1.55 * r * np.sin(g)], 1), np.full(7, .55), [tuple(range(7))], "#DDD9CD", .0050)
    skin(a, pl, np.stack([u + r * np.cos(g), t - .15 * r + r * np.sin(g)], 1), np.full(7, .85), [tuple(range(7))], "#57534A", .0060)


def pad(a, pl, u, t, ru, rt, h=.035, m=7, cols=("#7F9A4C", "#8BA557", "#6F8B45", "#97AE62")):
    """一团苔：鼓起来的小垫子，边上贴着墙。"""
    r = a.rng
    g = np.arange(m) * TAU / m + r.uniform(0, 1)
    q = 1 + .25 * np.sin(2 * g + r.uniform(0, 6)) + r.normal(0, .10, m)
    V = np.concatenate([pl.P(np.r_[u], np.r_[t], h), pl.P(u + .62 * ru * q * np.cos(g), t + .62 * rt * q * np.sin(g), h * .72), pl.P(u + ru * q * np.cos(g), t + rt * q * np.sin(g), .001)])
    F = [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)] + [(1 + i, 1 + m + i, 1 + m + (i + 1) % m, 1 + (i + 1) % m) for i in range(m)]
    F = [f[::-1] for f in F] if pl.flip else F
    o = r.uniform(0, 3, 2)
    U = np.r_[[(0, 0)], np.stack([.62 * ru * q * np.cos(g), .62 * rt * q * np.sin(g)], 1), np.stack([ru * q * np.cos(g), rt * q * np.sin(g)], 1)] + o
    a.put(K.Piece(V, F, None, np.array([U[i] for f in F for i in f])), "moss", cols[int(r.integers(len(cols)))], .06, k=np.r_[1.12, np.full(m, 1.0), np.full(m, .72)], smooth=True, occ=.4)


GREENS = ("#6E9D4C", "#82AE58", "#5C8B46", "#94B862")


def tuft(a, p, h=.14, n=7, out=(0, 0, 1), cols=GREENS, spread=.03, sway=.03):
    """缝里的一撮草：几片弯叶。"""
    r, p, out = a.rng, A3(*p), unit(A3(*out))
    for i in range(max(4, int(n * .75))):
        d = unit(out + r.normal(0, .42, 3))
        s = unit(np.cross(d, r.normal(0, 1, 3)))
        b, q, w = p + r.normal(0, spread, 3) * (1 - np.abs(out)), h * r.uniform(.55, 1.15), .0075 * (h / .14) ** .5
        droop = A3(0, 0, -1) * q * .30
        V = [b - s * w, b + s * w, b + d * q * .55 + s * w * .8, b + d * q * .55 - s * w * .8, b + d * q + droop]
        a.put(K.Piece(V, [(0, 1, 2, 3), (3, 2, 4)]), "plant", cols[int(r.integers(len(cols)))], .06, k=[.72, .72, 1.05, 1.05, 1.22], sway=np.array([0, 0, .4, .4, 1.0]) * sway * h / .14, nrm=np.tile(unit(out + A3(0, 0, .6)), (5, 1)), occ=.3)


def ivy(a, pl, stems, n, size=(.07, .13), spread=.16, cols=("#4F7844", "#5E8A4C", "#6F9A55", "#86AE62", "#466B3C"), warm=.05, thick=.013, keep=None):
    """爬藤：stems 是平面上的折线；叶子一片搭一片，越靠梢越密。"""
    r = a.rng
    C, w = [], []
    for st in stems:
        st = np.asarray(st, float)
        q = np.linspace(0, len(st) - 1, 6)
        s = np.stack([np.interp(q, np.arange(len(st)), st[:, i]) for i in (0, 1)], 1)
        s[1:-1] += r.normal(0, .04, (4, 2))
        a.put(K.tube(pl.P(s[:, 0], s[:, 1], .014), np.linspace(thick, thick * .35, 6), 3, caps=False), "wood", "#6B563F", .05, smooth=True, occ=.4)
        C.append(s)
        w.append(np.linspace(.45, 1, 6))
    C, w = np.concatenate(C), np.concatenate(w)
    for i in r.choice(len(C), n, p=w / w.sum()):
        u, t = C[i] + r.normal(0, spread * .62, 2)
        if keep and not keep(u, t):                                                  # 飘到墙外的叶子拉回茎上
            u, t = C[i] + np.abs(r.normal(0, .05, 2)) * [0, 1]
        g, q, e = r.uniform(-1.1, 1.1), r.uniform(*size), r.uniform(.02, .085)
        dn, sd = pl.D * cos(g) + pl.U * sin(g), pl.U * cos(g) - pl.D * sin(g)
        c = pl.P(np.r_[u], np.r_[t], e)[0]
        V = [c, c + q * (.36 * dn - .56 * sd) + pl.N * .012, c + q * (.80 * dn - .30 * sd) + pl.N * .022, c + q * 1.12 * dn + pl.N * .004, c + q * (.80 * dn + .30 * sd) + pl.N * .022, c + q * (.36 * dn + .56 * sd) + pl.N * .012]
        a.put(K.Piece(V, [(0, 1, 2, 3), (0, 3, 4, 5)]), "plant", "#B98A4A" if r.random() < warm else cols[int(r.integers(len(cols)))], .07, sway=np.array([.002, .008, .012, .016, .012, .008]), k=(.60 + .55 * e / .085) * np.array([.85, 1, 1.05, 1.1, 1.05, 1]), nrm=np.tile(unit(pl.N * .8 + A3(0, 0, .6)), (6, 1)), occ=.35)


def art(a, n, pl, u0, u1, t0, t1, off=.006, mat="art", flip=False):
    """图集里的一块贴在平面上；t0 是上边。"""
    q = [(u0, t1), (u1, t1), (u1, t0), (u0, t0)]
    V = [pl.P(np.r_[u], np.r_[t], off)[0] for u, t in q]
    F = (0, 1, 2, 3)
    if np.dot(np.cross(V[1] - V[0], V[2] - V[0]), pl.N) < 0:                      # 从外面看 U 朝左：左右对调，字才是正的
        V = [V[1], V[0], V[3], V[2]]
    a.put(K.Piece(V, [F], None, np.array(R.cell_uv([(0, 0), (1, 0), (1, 1), (0, 1)], ART[n], .03, flip))), mat, "#FFFFFF", 0)


def settle(a, coll, p=(0, 0, 0), dist=.95, ln=None, lift=0.0, floor=False, strength=1.0, sharp=40):
    """收尾：先只用真正的几何烘遮蔽，贴面的痕迹再照它底下那一点取值，这样淡到零的地方和底色一模一样。
    ln：会首尾相接的模块长，烘的时候左右各摆一个自己，端头才不会亮一圈。lift：悬空的件抬高了建。"""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    thin = a.__dict__.get("thin", set())
    core = T.Asm(a.name + "_core", 0)
    body = [i for i in range(len(a.V)) if i not in thin]
    off = np.r_[0, np.cumsum([len(v) for v in a.V])]
    for k in ("V", "T", "uv", "c", "w", "m", "s", "sw", "nr", "og"):
        setattr(core, k, [getattr(a, k)[i] for i in body])
    n = 0
    for i in body:
        core.L.append(a.L[i] - off[i] + n)
        n += len(a.V[i])
    ob = core.to_object(core.name, coll, M.list)
    near = []
    for q in (-1, 1) if ln else ():
        e = bpy.data.objects.new("TMP_near", ob.data.copy())
        e.location = (q * ln, 0, 0)
        coll.objects.link(e)
        near.append(e)
    bpy.context.view_layer.update()
    K.bake_occ(ob, dist=dist, rays=44, floor=floor, others=near, strength=strength)
    me = ob.data
    v = np.empty(len(me.vertices), np.float32)
    me.attributes["occ"].data.foreach_get("value", v)
    v *= np.concatenate(core.og)
    for keys, f in ((T.LIT + ("hole",), .25), (("cloth",), .35), (("plant",), .6)):
        slot = {M.idx[k] for k in keys if k in M.idx}
        ii = np.unique([i for q in me.polygons if q.material_index in slot for i in q.vertices])
        if len(ii):
            v[ii.astype(int)] *= f
    occ = np.zeros(off[-1], np.float32)
    n = 0
    for i in body:
        occ[off[i]:off[i + 1]] = v[n:n + len(a.V[i])]
        n += len(a.V[i])
    if thin:
        co, polys = [q.co.copy() for q in me.vertices], [tuple(q.vertices) for q in me.polygons]
        tree = BVHTree.FromPolygons(co, polys)
        for i in thin:
            for k, q in enumerate(a.V[i]):
                hit = tree.find_nearest(K.Vector(q))
                f = polys[hit[2]]
                occ[off[i] + k] = float(np.dot(poly_3d_calc([co[g] for g in f], hit[0]), v[list(f)]))
    for e in near + [ob]:
        bpy.data.objects.remove(e)
    ob = a.done(coll, (0, 0, 0), occ=None, sharp=sharp)
    at_ = ob.data.attributes.get("occ") or ob.data.attributes.new("occ", "FLOAT", "POINT")
    at_.data.foreach_set("value", occ)
    if lift:
        ob.data.transform(K.Matrix.Translation((0, 0, -lift)))
    ob.location = p
    bpy.context.view_layer.update()
    return ob


# ============================================================================ 高架的断面
def per(x, seed, n=3, lo=1):
    """沿线的起伏，周期正好是一个模块。"""
    r = np.random.default_rng(seed)
    return sum(r.uniform(.4, 1) * np.sin(TAU * (lo + i) * np.asarray(x) / L + r.uniform(0, TAU)) for i in range(n)) / n


def section(h, wall, bot=2.10):
    """半边断面，从护栏内侧脚下走一圈到梁底正中（+Y 一侧，从里往外）。返回点和各段的名字对应的下标。"""
    o = h + .36
    P = [(h, 0.0), (h + .006, .05), (h + .015, wall - .05), (h + .04, wall), (o - .04, wall), (o - .01, wall - .025), (o, -.33), (o, -.40), (o - .015, -.46), (o - .070, -.48), (o - .085, -.452), (o - .130, -.452), (o - .145, -.48),
         (o - .26, -.50), (3.05, -.74), (2.62, -1.02), (2.42, -bot + .12), (2.33, -bot), (0.0, -bot)]
    return np.array(P), dict(inner=(1, 2), top=(3, 4), outer=(5, 6), under=(13, 14), haunch=(14, 15), web=(15, 16), soffit=(17, 18))


def face(P, i, j, side, col, mat="con"):
    """断面上从第 i 点到第 j 点那一段 → 贴痕迹用的平面。i 在上、j 在下。side=±1。"""
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    p, q = P[i] * [side, 1], P[j] * [side, 1]
    d = unit(q - p)
    g = 1 if j > i else -1
    n = A3(0, -d[1], d[0]) * side * g
    return Pl((0, *p), (1, 0, 0), (0, *d), n, lambda u, t: (u, arc[i] + g * t), col, mat)


def shell(a, P, side, cut, xs, joints, col=CON, col2=CON2, seed=1):
    """护栏（带收缩缝）和梁身。cut：护栏到第几点为止。"""
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    d0, d1 = unit(P - np.roll(P, 1, 0)), unit(np.roll(P, -1, 0) - P)
    nn = unit(np.stack([-(d0[:, 1] + d1[:, 1]), d0[:, 0] + d1[:, 0]], 1))
    w = np.ones(cut + 1)
    w[[0, cut]] = 0
    gx = sorted({round(float(q), 4) for q in np.r_[np.arange(0, L + .01, 1.5), [j + e for j in joints for e in (-.024, -.006, .006, .024)]]} - {round(float(j), 4) for j in joints})
    deep = lambda x: .020 if any(abs(x - j) < .007 for j in joints) else 0.0

    def sec(x, i0, i1):
        q = P[i0:i1 + 1].copy()
        if i1 == cut:
            q = q - nn[i0:i1 + 1] * (deep(x) * w)[:, None]
        q = q * [side, 1]
        return q if side > 0 else q[::-1]

    def shade(x, y, z):
        k = 1 + .035 * per(x, seed) + .02 * per(x, seed + 7, 3, 4)
        k = k * np.where((np.abs(y) < P[2][0] + .01) & (np.abs(z - .25) < .26), 1 - .20 * np.exp(-np.clip(z, 0, 1) / .10), 1)             # 路边溅起来的泥水
        k = k * np.where(z < -.50, .97 + .05 * np.clip((z + 2.1) / 1.6, 0, 1), 1)
        return k
    groove = lambda x, y, z: shade(x, y, z) * np.where(np.array([deep(float(q)) > 0 for q in x]), .40, 1.0)
    for i0, i1, X_, c in ((0, cut, gx, col), (cut, len(P) - 1, list(np.linspace(0, L, 9)), col2)):
        v0 = arc[i0] if side > 0 else -arc[i1]
        strip(a, lambda x: sec(x, i0, i1), X_, "con", c, v0=v0, k=groove if i0 == 0 else shade, smooth=False, occ=.8, wear=0.0)


def face2(P, i, j, side, col, mat="con"):
    """同 face，但 −Y 一侧的面贴图是倒着走的（strip 反向），这里把 v 对上。"""
    f = face(P, i, j, side, col, mat)
    if side < 0:
        g = f.uv
        f.uv = lambda u, t: (u, -g(u, t)[1])
    return f


def pipe_run(a, y, z, r, col=STEEL, clip=2.0, side=1, wall_y=None):
    """顺着桥走的管子：每 2 m 一个抱箍。"""
    a.put(K.tube([(x, y, z) for x in np.linspace(0, L, 7)], r, 7 if r > .03 else 6, caps=False), "rubber", col, 0, smooth=True, occ=.6)
    for x in np.arange(clip / 2, L, clip):
        a.put(K.lathe([(r + .001, -.022), (r + .010, -.012), (r + .010, .012), (r + .001, .022)], 7).turn(0, pi / 2, 0).move(x, y, z), "rubber", DKST, 0, smooth=False)
        if wall_y is not None:
            a.put(box(x - .02, x + .02, min(y, wall_y), max(y, wall_y), z - .012, z + .012, "", .3), "rubber", DKST, 0)


def reflector(a, x, y, z, side):
    """护栏顶上的反光标：小支座、两面圆片。"""
    a.put(cbox(a.rng, x - .05, x + .05, y - .035, y + .035, z - .004, z + .022, .006, .001), "rubber", DKST, 0)
    a.put(box(x - .008, x + .008, y - .012, y + .012, z + .02, z + .10, "tb"), "rubber", DKST, 0)
    a.put(K.lathe([(.044, -.024), (.050, -.019), (.050, .019), (.044, .024)], 12).turn(0, pi / 2, 0).move(x, y, z + .145), "rubber", "#D9DCDA", 0, smooth=False)
    for s in (-1, 1):
        g = np.arange(12) * TAU / 12
        V = [(x + s * .0255, y + .044 * cos(t), z + .145 + .044 * sin(t)) for t in g]
        x0, y0, x1, y1 = ART["refl"]
        uv = np.array([((x0 + x1) / 2 + .17 * cos(t), (y0 + y1) / 2 + .17 * sin(t)) for t in g])
        F = tuple(range(12)) if s > 0 else tuple(range(11, -1, -1))
        a.put(K.Piece(V, [F], None, uv[list(F)]), "artlit", "#FFFFFF", 0)


def weather(a, P, idx, side, joints, seed, wall, busy=1.0):
    """一侧护栏和梁身的旧痕：接缝、螺栓孔、流痕、霉斑、苔、裂缝。都离端头 0.2 m 以上。"""
    r = a.rng
    ux = lambda m=.35: r.uniform(m, L - m)
    outer, inner, web, haunch, under, soff = (face2(P, *idx[k], side, c) for k, c in (("outer", CON), ("inner", CON), ("web", CON2), ("haunch", CON2), ("under", CON2), ("soffit", CON2)))
    inner = face2(P, idx["inner"][1], idx["inner"][0], side, CON)                  # 内侧面：从上往下
    top = face2(P, *idx["top"], side, CON)
    hO, hI = wall + .305, wall - .10
    lw, lh, lu = (float(np.linalg.norm(P[idx[k][1]] - P[idx[k][0]])) for k in ("web", "haunch", "under"))
    # 护栏外侧：压顶下来的黑霉和雨痕，缝边上的尤其长
    for x in np.arange(.55, L - .3, .70 / busy):
        drips(a, outer, x + r.normal(0, .12), 0.0, r.uniform(.25, .95), r.uniform(.10, .30), MOLD if r.random() < .65 else DAMP, r.uniform(.50, .88), int(r.integers(2, 4)))
    for j in joints:
        for e in (-.05, .05):
            stroke(a, outer, j + e, .02, r.uniform(.8, 1.15), r.uniform(.07, .13), SOOT, .62, n=6)
        stroke(a, inner, j + r.normal(0, .03), .02, r.uniform(.5, .8), .09, MOLD, .55, n=5)
    for x in np.arange(.75, L, 1.5):                                               # 模板的对拉孔
        for t in (.30, .88):
            hole(a, outer, x, t, .017, drip=r.random() < .30)
    seam(a, outer, 0, hO * .52, L, hO * .52, .008, .38, lip=False)
    # 护栏内侧：轮胎蹭的黑印、撞掉的角、根脚一线泥
    for _ in range(int(9 * busy)):
        x, ln = ux(.8), r.uniform(.35, 1.3)
        stroke(a, inner, x, r.uniform(.25, .62), ln, r.uniform(.03, .09), "#434345", r.uniform(.55, .9), ang=pi / 2 - r.uniform(-.06, .06), n=5, soft=r.random() < .6, head=.45)
    for x in np.arange(.5, L - .2, .8):
        drips(a, inner, x + r.normal(0, .15), 0.0, r.uniform(.15, .55), r.uniform(.08, .20), DAMP if r.random() < .5 else MOLD, r.uniform(.5, .85), 2)
    for _ in range(3):
        blot(a, inner, ux(), hI - r.uniform(.02, .10), r.uniform(.15, .40), r.uniform(.05, .12), ALGAE, .60, m=10)
    for _ in range(4):
        blot(a, top, ux(), .14, r.uniform(.12, .34), r.uniform(.05, .11), MOLD, .55, m=9)
    blot(a, outer, ux(1.0), .10, .13, .075, "#8E8574", .95, m=9, crisp=.95, off=.0055)                     # 崩掉的一角，露出骨料和一截锈筋
    # 翼缘底面、滴水线
    for x in np.arange(.4, L - .2, .72):
        stroke(a, under, x + r.normal(0, .1), 0.0, r.uniform(.25, 1.1), r.uniform(.05, .20), MOLD if r.random() < .5 else DAMP, r.uniform(.35, .65), n=4)
    for x in np.arange(1.0, L, 2.0):
        seam(a, under, x, .02, x, lu - .02, .009, .42)
    # 梁身：模板缝一格格，螺栓孔两排，流痕、裂缝
    for x in np.arange(1.0, L, 2.0):
        seam(a, haunch, x, 0, x, lh, .010, .55)
        seam(a, web, x, 0, x, lw, .010, .55)
        seam(a, soff, x, 0, x, P[-2][0], .010, .50)
    seam(a, web, 0, lw * .50, L, lw * .50, .009, .45)
    seam(a, soff, 0, P[-2][0] * .52, L, P[-2][0] * .52, .009, .45)
    for x in np.arange(.75, L, 1.5):
        for t in (lw * .25, lw * .75):
            hole(a, web, x, t, .019, drip=r.random() < .22)
    for _ in range(int(8 * busy)):
        drips(a, web, ux(), 0.0, r.uniform(.35, .95), r.uniform(.12, .40), DAMP if r.random() < .5 else MOLD, r.uniform(.5, .8), 3)
    for _ in range(3):
        crack(a, web, ux(1.0), r.uniform(.05, .25), r.uniform(.4, .7), r.normal(0, .4))
    for _ in range(3):
        blot(a, soff, ux(), r.uniform(.5, 1.9), r.uniform(.2, .6), r.uniform(.15, .4), (LIME, DAMP, MOLD)[int(r.integers(3))], .45, m=10)
    crack(a, soff, ux(1.5), .6, 1.3, r.normal(0, .3))
    # 滴水线下面挂着的几团苔
    lip = Pl((0, side * P[7][0], P[7][1]), (1, 0, 0), (0, 0, -1), (0, side, 0), col=CON, mat="con")
    for _ in range(3):
        pad(a, lip, ux(), .01, r.uniform(.04, .10), r.uniform(.02, .04), .018, 7)


# ============================================================================ 高速公路高架
def road_top(a, rows, xs, seed, half_lane):
    """路面一条条拼：rows = [(y0, y1, 颜色 或 [(x0, x1, 颜色)], 分几格)]。标线和沥青在同一层。"""
    def shade(x, y, z):
        k = 1 + .030 * per(x, seed) + .020 * per(x + y * 3, seed + 3, 3, 5)
        k = k * (1 - .085 * sum(np.exp(-((np.abs(np.abs(y) - c) - .74) / .26) ** 2) for c in half_lane))      # 轮迹压得更黑更亮
        k = k * (1 + .055 * sum(np.exp(-((np.abs(y) - c) / .22) ** 2) for c in half_lane) * -1)               # 车道正中滴的油
        return k * (1 + .10 * np.exp(-(5.2 - np.abs(y)) / .30))                                               # 路边积的灰
    for y0, y1, col, n in rows:
        for x0, x1, c in ([(0.0, L, col)] if isinstance(col, str) else col):
            X_ = [x for x in xs if x0 - 1e-6 <= x <= x1 + 1e-6]
            X_ = sorted({round(float(q), 4) for q in [x0, *X_, x1]})
            strip(a, [(y, 0.0) for y in np.linspace(y0, y1, n + 1)], X_, "road", c, v0=y0 + 8, k=shade if c == ROAD else (lambda x, y, z: .97 + .05 * per(x, seed + 9, 4, 6)), occ=.7)


def grate(a, x, y, w=.52, d=.34):
    """雨水箅：铁框、一根根栅条，底下是黑的。"""
    a.put(quad((x - w / 2 - .06, y - d / 2 - .06, -.10), (x + w / 2 + .06, y - d / 2 - .06, -.10), (x + w / 2 + .06, y + d / 2 + .06, -.10), (x - w / 2 - .06, y + d / 2 + .06, -.10)).box_uv(), "hole", "#FFFFFF", 0)
    for q in ((x - w / 2 - .03, x + w / 2 + .03, y - d / 2 - .03, y - d / 2), (x - w / 2 - .03, x + w / 2 + .03, y + d / 2, y + d / 2 + .03), (x - w / 2 - .03, x - w / 2, y - d / 2, y + d / 2), (x + w / 2, x + w / 2 + .03, y - d / 2, y + d / 2)):
        a.put(box(*q, -.10, .006, "b", .5), "rubber", "#7E8285", .02)
    for u in np.linspace(x - w / 2 + .035, x + w / 2 - .035, 9):
        a.put(box(u - .011, u + .011, y - d / 2, y + d / 2, -.040, .004, "bkf", .5), "rubber", "#8B8F90", .03)


def finger_joint(a, x, h, w=.30):
    """伸缩缝：两排互相咬住的钢齿板，缝里是黑的。"""
    m = int(round(2 * h / .20))
    a.put(quad((x - w / 2, -h, -.006), (x + w / 2, -h, -.006), (x + w / 2, h, -.006), (x - w / 2, h, -.006)).box_uv(), "hole", "#FFFFFF", 0)
    y = np.linspace(-h, h, 2 * m + 1)
    for s in (-1, 1):
        e = np.array([(x - s * .018) if (i % 2) == (s > 0) else (x + s * .052) for i in range(len(y))])
        o = x + s * w / 2
        V = [(o, q, .003) for q in y] + [(p, q, .003) for p, q in zip(e, y)]
        n = len(y)
        F = [(i, i + 1, n + i + 1, n + i) if s < 0 else (n + i, n + i + 1, i + 1, i) for i in range(n - 1)]
        F = [f if np.cross(A3(*V[f[1]]) - A3(*V[f[0]]), A3(*V[f[2]]) - A3(*V[f[0]]))[2] > 0 else f[::-1] for f in F]
        a.put(K.Piece(V, F).box_uv(), "rubber", "#81868A", 0, occ=.3)
        for q in np.arange(-h + .5, h, 1.05):                                        # 压板螺栓
            a.put(K.lathe([(.016, 0), (.013, .009), (.001, .010)], 5).move(x + s * .115, q, .003), "rubber", "#A5AAAC", 0)


def post(a, x, y):
    """中线上的橡胶分道柱。"""
    a.put(K.lathe([(.100, .000), (.098, .014), (.044, .036), (.040, .10), (.040, .64), (.026, .695), (.001, .702)], 11).move(x, y, 0), "rubber", "#D2622F", .02, smooth=True)
    for z in (.40, .52):
        a.put(K.lathe([(.0412, z), (.0412, z + .065)], 11).move(x, y, 0), "rubber", "#F4F1E6", 0, smooth=True)
    for t in np.arange(3) * TAU / 3 + .4:
        a.put(K.lathe([(.011, .0), (.010, .010), (.001, .011)], 6).move(x + .080 * cos(t), y + .080 * sin(t), .012), "rubber", "#A5AAAC", 0)


LANE = (1.36, 3.86)                                                               # 两条车道的中心离中线多远


def deck(coll, p):
    a = T.Asm("Deck", 1411)
    a.clip = (.08, L - .08)
    r, h, wall = a.rng, 5.2, .95
    P, idx = section(h, wall)
    joints = (1.5, 4.5, 7.5, 10.5)
    xs = np.linspace(0, L, 13)
    J = 6.0
    ROW = lambda c: [(0.0, J - .15, c), (J + .15, L, c)]
    gut = [(0.0, 2.75, "#A29F96"), (3.25, J - .15, "#A29F96"), (J + .15, L, "#A29F96")]          # 箅子那儿留洞
    edge = [(q0, q1, PAINTW) for q0, q1, _ in gut]
    dash = [(0.0, 3.0, ROAD), (3.0, J - .15, PAINTW), (J + .15, 9.0, PAINTW), (9.0, L, ROAD)]
    rows = [(-h, -5.15, ROW("#A29F96"), 1), (-5.15, -5.0, gut, 1), (-5.0, -4.85, edge, 1), (-4.85, -2.68, ROW(ROAD), 5), (-2.68, -2.54, dash, 1), (-2.54, -.24, ROW(ROAD), 5), (-.24, -.12, ROW(PAINTY), 1), (-.12, .12, ROW(ROAD), 1),
            (.12, .24, ROW(PAINTY), 1), (.24, 2.54, ROW(ROAD), 5), (2.54, 2.68, dash, 1), (2.68, 4.85, ROW(ROAD), 5), (4.85, 5.0, edge, 1), (5.0, 5.15, gut, 1), (5.15, h, ROW("#A29F96"), 1)]
    road_top(a, rows, xs, 5, LANE)
    finger_joint(a, J, h)
    for x in joints:
        post(a, x, 0.0)
    for side in (-1, 1):
        shell(a, P, side, 7, xs, joints, seed=21 + side)
        weather(a, P, idx, side, joints, 31 + side, wall)
        grate(a, 3.0, side * 5.0, .50, .30)
        for x in (3.0, 9.0):
            reflector(a, x, side * (h + .18), wall, side)
        # 落水管：箅子下来，贴着翼缘走到梁身，再顺梁身往下
        y0, y1, y2 = side * 4.98, side * 2.90, side * 2.52
        rod(a, [(3.0, y0, -.44), (3.0, y0, -.66), (3.0, y0 - side * .10, -.74), (3.0, y1, -1.02), (3.0, y2 + side * .10, -1.20), (3.0, y2 + side * .03, -1.36), (3.0, side * 2.50, -2.16)], .055, "rubber", "#8C9294", 10, True)
        for q in ((3.0, side * 4.0, -.875), (3.0, side * 2.545, -1.55), (3.0, side * 2.505, -1.95)):
            a.put(cbox(r, q[0] - .085, q[0] + .085, q[1] - .070, q[1] + .070, q[2] - .022, q[2] + .022, .008, .001), "rubber", DKST, 0)
        # 检修电缆槽：翼缘底下一条带盖的槽盒，每米一个吊架；旁边两根管
        yc, zc = side * 4.62, -.80
        C = [(yc - .13, zc - .075), (yc - .13, zc + .065), (yc + .13, zc + .065), (yc + .13, zc - .075), (yc - .13, zc - .075)]
        strip(a, C, np.linspace(0, L, 9), "rubber", "#A4AAAB", wear=.25, occ=.7)
        C = [(yc - .145, zc + .062), (yc - .145, zc + .082), (yc + .145, zc + .082), (yc + .145, zc + .062)]
        strip(a, C, np.linspace(0, L, 9), "rubber", "#B4B9B9", wear=.4, occ=.7)
        for x in np.arange(.75, L, 1.5):
            for e in (-.165, .165):
                a.put(box(x - .012, x + .012, yc + e - .006, yc + e + .006, zc - .09, -.50 - abs(abs(yc + e) - 5.30) * .107, "tb"), "rubber", DKST, 0)
            a.put(box(x - .02, x + .02, yc - .175, yc + .175, zc - .10, zc - .078, "", .4), "rubber", DKST, 0)
        for y, z, rr in ((side * 4.30, -.72, .030), (side * 4.20, -.73, .022)):
            pipe_run(a, y, z, rr)
    # 路面上的旧痕：补过的一块、裂缝灌的胶、刹车印、油滴、标线剥落
    pr = Pl((0, 0, 0), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (u, 8 - t), ROAD, "road")
    for x, y, lx, ly in ((8.4, 3.65, .98, .70), (1.6, -1.55, .8, .95)):
        UT = [(x - lx, -y - ly), (x + lx, -y - ly * .97), (x + lx * .985, -y + ly), (x - lx * .99, -y + ly * .98)]
        skin(a, pr, UT, np.full(4, .85), [(0, 1, 2, 3)], "#606165", .0032)
        for i in range(4):
            seam(a, pr, *UT[i], *UT[(i + 1) % 4], .030, .85, lip=False, stain="#3E3F42")
    for x, y, ln, g in ((3.3, 1.9, 2.0, 1.3), (9.2, -3.2, 2.2, 1.8), (7.0, 4.2, 1.5, 1.4), (10.2, 1.2, 1.3, .6)):
        crack(a, pr, x, -y, ln, g, .020, "#3C3D40", lime=False)
    for y, x, ln in ((3.12, 6.6, 4.4), (4.60, 6.8, 4.2), (-.62, .5, 4.6), (-2.10, .6, 4.5)):
        stroke(a, pr, x, -y, ln, .17, "#3B3C40", .62, ang=pi / 2, n=9, tail=1.0, off=.0030)
    for _ in range(26):
        c = r.choice(LANE) * r.choice((-1, 1))
        blot(a, pr, r.uniform(.4, L - .4), -(c + r.normal(0, .12)), r.uniform(.03, .12), r.uniform(.03, .08), "#45464A", .6, m=7)
    for y0, y1, x0, x1, c, n in ((-5.0, -4.85, .2, 11.8, PAINTW, 12), (4.85, 5.0, .2, 11.8, PAINTW, 12), (2.54, 2.68, 3.1, 8.9, PAINTW, 8), (-2.68, -2.54, 3.1, 8.9, PAINTW, 8), (.12, .24, .2, 11.8, PAINTY, 9), (-.24, -.12, .2, 11.8, PAINTY, 9)):
        q = Pl((0, 0, 0), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (u, 8 - t), c, "road")
        for _ in range(n):
            x = r.uniform(x0, x1)
            if abs(x - J) > .35:
                blot(a, q, x, -r.uniform(y0 + .02, y1 - .02), r.uniform(.02, .085), r.uniform(.008, .024), ROAD, .80, m=7, crisp=.80, off=.003)
    for x in (3.0, 9.0):                                                            # 车道线上的反光道钉
        for y in (-2.61, 2.61):
            a.put(cbox(r, x - .055, x + .055, y - .05, y + .05, 0, .020, .012, .001), "rubber", "#C9CDCB", 0)
            for s in (-1, 1):
                a.put(poly([(x + s * .056, y - s * .035, .004), (x + s * .056, y + s * .035, .004), (x + s * .047, y + s * .035, .017), (x + s * .047, y - s * .035, .017)]), "rubber", "#E8963C", 0)
    for side in (-1, 1):                                                            # 护栏根上的沙土和草
        q = Pl((0, 0, 0), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (u, 8 - t), "#A29F96", "road")
        for _ in range(9):
            blot(a, q, r.uniform(.5, L - .5), -side * r.uniform(5.08, 5.15), r.uniform(.15, .5), r.uniform(.03, .05), "#8B7B62", .75, m=8, off=.0040)
        for _ in range(5):
            x = r.uniform(.4, L - .4)
            if abs(x - 3.0) > .4 and abs(x - J) > .3:
                tuft(a, (x, side * 5.17, .0), r.uniform(.08, .17), 7, (0, -side * .35, 1))
    a.put(box(9.70, 10.10, -h - .012, -h + .004, .46, .86, "f", .4), "rubber", "#A9AEB0", 0)
    art(a, "km", Pl((0, -h + .004, .86), (1, 0, 0), (0, 0, -1), (0, 1, 0)), 9.715, 10.085, .015, .385, .003, "artlit")
    settle(a, coll, p, ln=L)


# ============================================================================ 新干线高架
SLAB, RT = (1.17, .125), .32                                                     # 轨道板半宽、顶面高；轨面高
TC, G2 = 2.15, 1.435 / 2 + .0325                                                 # 线路中心、钢轨中心离线路中心
JS = (2.0, 6.0, 10.0)                                                            # 轨道板之间的缝：板长 4 m


def rail60(y):
    """60 kg 级钢轨：先轨头，再两侧。"""
    z = RT
    head = [(y - .0325, z - .014), (y - .025, z), (y + .025, z), (y + .0325, z - .014)]
    side = lambda s: [(y + s * .0325, z - .014), (y + s * .0325, z - .040), (y + s * .0095, z - .052), (y + s * .0085, z - .135), (y + s * .022, z - .152), (y + s * .0725, z - .163), (y + s * .0725, z - .174)]
    return head, side(1), side(-1)[::-1]


def clip_set(a, x, y):
    """一套扣件：铁垫板、两只弹条、两颗螺栓、绝缘垫块。"""
    r = a.rng
    a.put(box(x - .085, x + .085, y - .175, y + .175, SLAB[1] - .002, SLAB[1] + .020, "b", .4), "rubber", "#5E5550", .05)
    for s in (-1, 1):
        P = [(x - .055, y + s * .150, SLAB[1] + .028), (x - .050, y + s * .075, SLAB[1] + .046), (x + .050, y + s * .075, SLAB[1] + .046), (x + .055, y + s * .150, SLAB[1] + .028)]
        a.put(K.tube(P, .0095, 3, caps=False), "rubber", "#6B5A4E", .05, smooth=True, occ=.5)
        g = np.arange(5) * TAU / 5
        V = [(x + .019 * cos(t), y + s * .125 + .019 * sin(t), z) for z in (SLAB[1] + .018, SLAB[1] + .040) for t in g]
        a.put(K.Piece(V, [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [tuple(range(5, 10))], [.3] * 6).box_uv(), "rubber", "#7A6A5C", .05)


def lids(a, y0, y1, z, step, seed, col="#BFBBB0"):
    """电缆沟盖板：一块块水泥板，两头各一个提手孔，偶尔翘一点、换过一块新的。"""
    r = np.random.default_rng(seed)
    n = int(round(L / step))
    ym = (y0 + y1) / 2
    for i in range(n):
        x0, x1 = i * step + .008, (i + 1) * step - .008
        c = "#D2CEC3" if r.random() < .10 else col
        dz, tilt = r.normal(0, .0025), r.normal(0, .004)
        V = [(x, y, z + dz + (tilt if y > ym else -tilt) - (.012 if k else 0)) for k, e in ((1, 0), (0, .012)) for x, y in ((x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e))]
        a.put(K.Piece(V, [(4, 5, 6, 7), (1, 2, 6, 5), (3, 0, 4, 7)], [0, .8, .8]).box_uv(r), "con", c, .035, occ=.7)          # 贴着沟壁的两条侧边看不见，不做
        for e in (.10, step - .10):
            a.put(disc((x0 + e, ym, z + dz + .0015), .017, 6, "z", ry=.030), "rubber", "#4B4A46", 0, occ=.2)
    strip(a, [(y0 - .035, z - .024), (y1 + .035, z - .024)], np.linspace(0, L, 9), "rubber", "#3C3B38", occ=.3)          # 沟里的黑，两边伸到沟沿底下，斜着看也不露空


def slab_track(a, yc, seed):
    """一股板式轨道：4 m 一块的轨道板、板下的砂浆层、凸台、扣件和 60 kg 钢轨。轨旁一片铁粉锈。"""
    r = a.rng
    w, zt = SLAB
    ys = np.array([-w, -w + .015, -.98, -.80, -G2, -.60, -.35, 0, .35, .60, G2, .80, .98, w - .015, w])
    zs = np.r_[zt - .015, np.full(len(ys) - 2, zt), zt - .015]

    def shade(x, y, z):
        q = np.abs(y - yc)
        k = 1 + .03 * per(x, seed) + .02 * per(x + y, seed + 2, 3, 4)
        rust = np.exp(-((q - G2) / .17) ** 2)
        base = np.stack([k] * 3, 1)
        return base * tone(CON, "#8A6B52", .62 * rust + .22 * (q < G2))
    edges = [0.0, *JS, L]
    for i in range(4):
        x0, x1 = edges[i] + (.035 if i else 0), edges[i + 1] - (.035 if i < 3 else 0)
        X_ = np.linspace(x0, x1, max(2, int(round((x1 - x0) / 1.0))) + 1)
        strip(a, [(yc + q, z) for q, z in zip(ys, zs)], X_, "con", CON, v0=.4, k=shade, occ=.7, wear=0.0)
        for s in (-1, 1):
            for z0, z1, c in ((.045, zt - .015, CON), (.0, .045, "#6E6A62")):         # 板侧、砂浆层
                S_ = [(yc + s * (w - (.03 if z0 == 0 else 0)), z0), (yc + s * (w - (.03 if z0 == 0 else 0)), z1)]
                strip(a, S_ if s < 0 else S_[::-1], X_, "con", c, occ=.8)
        for x, d in ((x0, -1), (x1, 1)):
            if .01 < x < L - .01:                                                    # 板的端面
                V = [(x, yc - w, .0), (x, yc + w, .0), (x, yc + w, zt - .01), (x, yc - w, zt - .01)]
                a.put(poly(V if d > 0 else V[::-1]), "con", "#8E8A7F", 0)
    for x in JS:                                                                     # 凸台：两块板之间的圆柱
        a.put(K.lathe([(.215, .05), (.215, zt - .010), (.200, zt), (.001, zt)], 14).move(x, yc, 0), "con", "#CDC9BE", 0, smooth=False)
        a.put(K.lathe([(.245, zt - .025), (.216, zt - .012)], 14).move(x, yc, 0), "rubber", "#3A3936", 0)
    for s in (-1, 1):
        y = yc + s * G2
        head, a1, a2 = rail60(y)
        X_ = np.linspace(0, L, 9)
        strip(a, head, X_, "rubber", "#C6CACC", occ=.2, wear=.35)
        strip(a, a1, X_, "rubber", "#7B5B48", occ=.6)
        strip(a, a2, X_, "rubber", "#7B5B48", occ=.6)
        for x in np.arange(.3, L, .60):
            if min(abs(x - j) for j in JS) > .05:
                clip_set(a, x, y)
    top = Pl((0, yc, zt), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (u, .4 + w - t), "#A9927D", "con")
    for _ in range(16):                                                              # 锈水往两边流
        x, s = r.uniform(.3, L - .3), r.choice((-1, 1))
        stroke(a, top, x, -s * (G2 + .12), r.uniform(.12, .28), r.uniform(.05, .16), "#7A5238", .55, ang=0 if s < 0 else pi, n=3)


def deckS(coll, p):
    a = T.Asm("DeckS", 1421)
    a.clip = (.08, L - .08)
    r, h, wall = a.rng, 5.5, 1.15
    P, idx = section(h, wall)
    joints = (1.0, 3.0, 5.0, 7.0, 9.0, 11.0)                                         # 预制防音墙板 2 m 一块
    X_ = np.linspace(0, L, 13)
    base = "#B3AEA2"
    sh = lambda x, y, z: 1 + .035 * per(x, 3) + .025 * per(x + y, 8, 3, 3) - .10 * np.exp(-(5.5 - np.abs(y)) / .25)
    for y0, y1, n in ((-h, -4.66, 1), (-4.04, -3.98, 1), (-3.80, -.40, 5), (.40, 3.80, 5), (3.98, 4.04, 1), (4.66, h, 1)):
        strip(a, [(y, 0) for y in np.linspace(y0, y1, n + 1)], X_, "con", base, v0=y0 + 8, k=sh, occ=.7)
    for s in (-1, 1):
        # 排水沟：凹下去的一道，沟底湿黑
        q = [(s * 3.80, 0), (s * 3.81, -.07), (s * 3.97, -.07), (s * 3.98, 0)]
        strip(a, q if s > 0 else q[::-1], X_, "con", "#7A766B", v0=1.0, k=lambda x, y, z: np.where(z < -.01, .72, 1.0) * (1 + .05 * per(x, 12)), occ=.8)
        # 两侧电缆沟；外边 4.66–5.44 空着，给接触网支柱的基础
        q = [(s * 4.04, 0), (s * 4.04, .235), (s * 4.055, .25), (s * 4.10, .25)]
        strip(a, q if s > 0 else q[::-1], X_, "con", CON, v0=2.0, k=sh, wear=.0)
        q = [(s * 4.60, .25), (s * 4.645, .25), (s * 4.66, .235), (s * 4.66, 0)]
        strip(a, q if s > 0 else q[::-1], X_, "con", CON, v0=2.6, k=sh)
        lids(a, min(s * 4.10, s * 4.60), max(s * 4.10, s * 4.60), .262, .50, 61 + s)
        slab_track(a, s * TC, 40 + s)
        shell(a, P, s, 7, X_, joints, seed=51 + s)
        weather(a, P, idx, s, joints, 55 + s, wall, .75)
        for j in joints:                                                             # 墙板背后的立柱和两颗螺栓
            a.put(box(j - .075, j + .075, min(s * (h - .055), s * (h + .02)), max(s * (h - .055), s * (h + .02)), 0, wall - .12, "bk" if s > 0 else "bf", .5), "con", "#B8B4A8", .02)
            for z in (.28, .80):
                a.put(K.lathe([(.024, 0), (.019, .015), (.001, .016)], 5).turn(s * pi / 2, 0, 0).move(j, s * (h - .055), z), "rubber", "#8F9698", 0)
        # 墙内侧的扶手管、沿线的信号电缆
        pipe_run(a, s * (h - .085), .92, .021, "#A9AFB0")
        a.put(K.tube([(x, s * 5.37 + .02 * per(x, 77 + s), .022) for x in np.linspace(0, L, 13)], .018, 6, caps=False), "rubber", "#3B3E40", 0, smooth=True)
        # 翼缘下的管线
        for y, z, rr in ((s * 4.75, -.66, .055), (s * 4.55, -.68, .032)):
            pipe_run(a, y, z, rr, "#8E9597")
        for x in np.arange(1.0, L, 2.0):
            a.put(box(x - .02, x + .02, s * 4.48 if s > 0 else s * 4.86, s * 4.86 if s > 0 else s * 4.48, -.735, -.715, "", .4), "rubber", DKST, 0)
            for y in (s * 4.49, s * 4.85):
                a.put(box(x - .010, x + .010, y - .006, y + .006, -.73, -.50 - abs(abs(y) - 5.60) * .092, "tb"), "rubber", DKST, 0)
        rod(a, [(3.0, s * 3.89, -.40), (3.0, s * 3.89, -.70), (3.0, s * 3.70, -.80), (3.0, s * 2.90, -.99), (3.0, s * 2.62, -1.15), (3.0, s * 2.55, -1.34), (3.0, s * 2.50, -2.16)], .050, "rubber", "#8C9294", 10, True)
        for q in ((s * 2.54, -1.55), (s * 2.50, -1.95)):
            a.put(cbox(r, 2.92, 3.08, q[0] - .065, q[0] + .065, q[1] - .020, q[1] + .020, .008, .001), "rubber", DKST, 0)
    # 中央通道：一条大电缆沟，盖板就是走道
    for s in (-1, 1):
        q = [(s * .40, 0), (s * .40, .165), (s * .385, .18), (s * .35, .18)]
        strip(a, q[::-1] if s > 0 else q, X_, "con", CON, v0=3.0, k=sh)
    lids(a, -.35, .35, .192, .60, 71)
    pw = Pl((0, 0, 0), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (u, 8 - t), base, "con")
    for _ in range(22):
        blot(a, pw, r.uniform(.4, L - .4), r.choice((-1, 1)) * r.uniform(.6, .85) if r.random() < .5 else r.choice((-1, 1)) * r.uniform(3.4, 3.7), r.uniform(.15, .6), r.uniform(.05, .13), (MOLD, DAMP, "#8A6B52")[int(r.integers(3))], .6, m=8)
    for _ in range(10):
        x, s = r.uniform(.4, L - .4), r.choice((-1, 1))
        blot(a, pw, x, s * r.uniform(4.80, 5.25), r.uniform(.12, .4), r.uniform(.04, .09), ALGAE, .75, m=8)
    for _ in range(6):
        tuft(a, (r.uniform(.4, L - .4), r.choice((-1, 1)) * r.choice((4.70, 5.44)), 0), r.uniform(.07, .13), 6)
    # 信号应答器、里程牌
    a.put(cbox(r, 7.2, 7.75, TC - .19, TC + .19, SLAB[1], SLAB[1] + .055, .02), "rubber", "#D8A93E", 0)
    a.put(cbox(r, 7.34, 7.61, TC - .09, TC + .09, SLAB[1] + .05, SLAB[1] + .068, .01), "rubber", "#8E8F88", 0)
    a.put(box(9.55, 9.95, -h + .004, -h + .018, .52, .92, "f", .4), "rubber", "#A9AEB0", 0)
    art(a, "km", Pl((0, -h + .018, .92), (1, 0, 0), (0, 0, -1), (0, 1, 0)), 9.565, 9.935, .015, .385, .003, "artlit")
    settle(a, coll, p, ln=L)


# ============================================================================ 墩子
def pier(coll, p):
    """T 形墩：盖梁两头往下收，墩身四角削角。顶上有支座垫石，正面一根落水管；水渍从盖梁往下淌，越往下越淡。"""
    a = T.Asm("Pier", 1431)
    r = a.rng
    CX, CY, SX, SY = .95, 2.70, .95, 1.25
    cap = [(-CY, 0.0), (CY, 0.0), (CY, -.62), (SY, -1.32), (-SY, -1.32), (-CY, -.62)]
    b = .07
    with a.at((0, 0, 40.0)):
        # 盖梁：正反两面沿 y 分格，四周一圈削角
        out = np.array(cap)
        d0, d1 = unit(out - np.roll(out, 1, 0)), unit(np.roll(out, -1, 0) - out)
        n0, n1 = np.stack([d0[:, 1], -d0[:, 0]], 1), np.stack([d1[:, 1], -d1[:, 0]], 1)               # 顺时针走一圈，右手边朝里
        nin = (n0 + n1) / (1 + (n0 * n1).sum(1))[:, None]
        rg = out + nin * b
        ys = np.unique(np.round(np.r_[np.linspace(rg[0][0], rg[1][0], 13), rg[2:, 0]], 5))
        low = lambda y: np.interp(y, rg[[5, 4, 3, 2], 0], rg[[5, 4, 3, 2], 1])
        fc = {}
        for s in (-1, 1):
            X0 = s * CX
            V = [(X0, y, -b + (low(y) + b) * t) for y in ys for t in (0, .4, 1.0)]
            U = [(v[1] + 20, v[2]) for v in V]
            n = len(ys)
            F = [(3 * i + j, 3 * i + 3 + j, 3 * i + 4 + j, 3 * i + 1 + j) for i in range(n - 1) for j in range(2)]
            F = [f if (np.cross(A3(*V[f[1]]) - A3(*V[f[0]]), A3(*V[f[2]]) - A3(*V[f[0]]))[0] * s) > 0 else f[::-1] for f in F]
            a.put(K.Piece(V, F, None, np.array([U[i] for f in F for i in f])), "con", CON2, 0, k=np.array([1.02, 1.0, .95] * n))
            fc[s] = Pl((X0, 0, 0), (0, 1, 0), (0, 0, -1), (s, 0, 0), lambda u, t: (u + 20, -t), CON2)
        # 顶、底、端头和削角：用一圈截面放样
        prof = [(-CX, b), (-CX + b, 0.0), (0.0, 0.0), (CX - b, 0.0), (CX, b)]
        V, F, U, we = [], [], [], []
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.roll(out, -1, 0) - out, axis=1))]
        m = len(out)
        for x, ins in prof:
            for q, v in zip(out, nin):
                V.append((x, *(q + v * ins)))
        for j in range(len(prof) - 1):
            for i in range(m):
                f = (j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i)
                nr = np.cross(A3(*V[f[1]]) - A3(*V[f[0]]), A3(*V[f[2]]) - A3(*V[f[0]]))
                c = np.mean([V[k] for k in f], 0) - [0, 0, -.5]
                u4 = [(prof[j][0], arc[i]), (prof[j][0], arc[i + 1]), (prof[j + 1][0], arc[i + 1]), (prof[j + 1][0], arc[i])]
                if nr @ c < 0:
                    f, u4 = f[::-1], u4[::-1]
                F.append(f); U += u4; we.append(.7 if j in (0, 3) else 0)
        a.put(K.Piece(V, F, we, np.array(U)), "con", CON2, 0)
        # 墩身：八边形截面，一圈圈往下
        LEV = np.r_[-1.30, np.arange(-1.8, -9.1, -.9), np.arange(-10.5, -28.0, -2.5), -28.0]
        c8 = [(-SX + b, -SY), (SX - b, -SY), (SX, -SY + b), (SX, SY - b), (SX - b, SY), (-SX + b, SY), (-SX, SY - b), (-SX, -SY + b)]
        ex = [c8[0], (0, -SY), *c8[1:3], (SX, -.4), (SX, .4), *c8[3:5], (0, SY), *c8[5:7], (-SX, .4), (-SX, -.4), c8[7]]                                # 长边中间加点，水渍才有层次
        per_ = np.r_[0, np.cumsum(np.linalg.norm(np.roll(np.array(ex), -1, 0) - np.array(ex), axis=1))]
        m = len(ex)
        run = np.clip(r.normal(.45, .30, m), .05, 1)
        V = [(x, y, z) for z in LEV for x, y in ex]
        F, U, we = [], [], []
        for j in range(len(LEV) - 1):
            for i in range(m):
                F.append((j * m + i, (j + 1) * m + i, (j + 1) * m + (i + 1) % m, j * m + (i + 1) % m))
                U += [(per_[i], LEV[j]), (per_[i], LEV[j + 1]), (per_[i + 1], LEV[j + 1]), (per_[i + 1], LEV[j])]
                e = np.linalg.norm(np.array(ex[(i + 1) % m]) - np.array(ex[i]))
                we.append(.75 if e < .12 else 0)
        k = np.concatenate([np.stack([1 - .16 * run * math.exp(-(-1.3 - z) / 4.0) + r.normal(0, .012, m)] * 3, 1) for z in LEV])
        a.put(K.Piece(V, F, we, np.array(U)), "con", CON2, 0, k=k)
        # 四个面上的旧痕
        S4 = [Pl((s * SX, 0, -1.3), (0, 1, 0), (0, 0, -1), (s, 0, 0), None, CON2) for s in (1, -1)] + [Pl((0, s * SY, -1.3), (1, 0, 0), (0, 0, -1), (0, s, 0), None, CON2) for s in (1, -1)]
        i_ = {0: 3, 1: 9, 2: 6, 3: 0}
        S4[0].uv = lambda u, t: (per_[3] + (u + SY - b), -1.3 - t)
        S4[1].uv = lambda u, t: (per_[10] + (SY - b - u), -1.3 - t)
        S4[2].uv = lambda u, t: (per_[7] + (SX - b - u), -1.3 - t)
        S4[3].uv = lambda u, t: (per_[0] + (u + SX - b), -1.3 - t)
        for q, hw in zip(S4, (SY - b, SY - b, SX - b, SX - b)):
            for j in range(1, 15):                                                    # 每次浇筑 1.8 m 的水平缝
                seam(a, q, -hw, j * 1.8 - .1, hw, j * 1.8 - .1, .016 if j < 6 else .02, .60)
            if hw > 1:
                seam(a, q, 0, .02, 0, 26.6, .010, .45)
            for j in range(7):
                for u in (-hw * .62, hw * .62):
                    for e in (.45, 1.30):
                        hole(a, q, u, j * 1.8 + e, .021, drip=r.random() < .3)
            for _ in range(7):                                                         # 从盖梁上淌下来的
                drips(a, q, r.uniform(-hw * .8, hw * .8), r.uniform(0, .1), r.uniform(1.2, 5.5), r.uniform(.14, .42), (MOLD, DAMP, SOOT)[int(r.integers(3))], r.uniform(.45, .8), 3)
            for j in range(1, 8):
                if r.random() < .8:
                    drips(a, q, r.uniform(-hw * .7, hw * .7), j * 1.8 - .1, r.uniform(.5, 1.6), r.uniform(.10, .30), LIME if r.random() < .3 else DAMP, r.uniform(.4, .75), 2)
            crack(a, q, r.uniform(-hw * .5, hw * .5), r.uniform(1.5, 5), r.uniform(.8, 1.4), r.normal(0, .3), .008)
            for _ in range(4):
                blot(a, q, r.uniform(-hw * .7, hw * .7), r.uniform(4, 24), r.uniform(.2, .5), r.uniform(.4, 1.3), ALGAE if r.random() < .5 else DAMP, .5, m=10)
        for s, q in fc.items():
            for _ in range(11):
                u = r.uniform(-CY + .2, CY - .2)
                drips(a, q, u, .08, r.uniform(.25, .95) * (-float(low(u)) - .1), r.uniform(.10, .32), (MOLD, SOOT, DAMP)[int(r.integers(3))], r.uniform(.5, .85), 3)
            for u in np.arange(-2.1, 2.2, .7):
                hole(a, q, u, .42, .020, drip=r.random() < .35)
            seam(a, q, -SY, 1.24, SY, 1.24, .012, .5)
            for u in (-1.6, .9):
                blot(a, q, u, .16, r.uniform(.2, .4), .07, ALGAE, .8, m=9)
        # 垫石、支座、顶上积的土和草
        for y in (-1.75, 1.75):
            a.put(cbox(r, -.50, .50, y - .42, y + .42, -.02, .055, .012), "con", "#CFCBC0", 0)
        for _ in range(7):
            pad(a, Pl((0, 0, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1)), r.choice((-1, 1)) * r.uniform(.3, 2.4), r.choice((-1, 1)) * r.uniform(.70, .84), r.uniform(.08, .20), r.uniform(.05, .10), .025, 8)
        for _ in range(4):
            tuft(a, (r.choice((-1, 1)) * .80, r.uniform(-2.3, 2.3), .0), r.uniform(.12, .24), 8, (0, 0, 1))
        # 落水管：从盖梁侧面绕下来，一直到底；管箍、检查口
        x = SX + .085
        rod(a, [(x + .02, .82, .10), (x + .02, .82, -.40), (x, .82, -1.2), *[(x, .82, z) for z in np.arange(-2.5, -28, -3.0)], (x, .82, -28.0)], .060, "rubber", "#8C9294", 10, True)
        for z in np.arange(-.9, -27, -1.8):
            a.put(cbox(r, SX - .01, x + .075, .82 - .078, .82 + .078, z - .025, z + .025, .008, .001), "rubber", DKST, 0)
        a.put(K.lathe([(.078, -.13), (.078, .13)], 10).move(x, .82, -3.4), "rubber", "#7E8588", 0, smooth=True)
        # 墩号牌
        q = Pl((SX, -.42, -3.0), (0, 1, 0), (0, 0, -1), (1, 0, 0))
        a.put(box(SX, SX + .012, -.62, -.10, -3.30, -3.03, "l", .4), "rubber", "#A9AEB0", 0)
        art(a, "pno", q, -.18, .30, .045, .285, .015)
    settle(a, coll, p, dist=1.1, lift=40.0)


def pier_far(coll, p):
    a = T.Asm("PierFar", 1432)
    c = "#A39F94"
    cap = [(-2.7, 0), (2.7, 0), (2.7, -.62), (1.25, -1.32), (-1.25, -1.32), (-2.7, -.62)]
    for s in (-1, 1):
        V = [(s * .95, y, z) for y, z in cap]
        a.put(K.Piece(V, [tuple(range(6))[::-s]]), "far", c, 0)
    for i in range(6):
        (y0, z0), (y1, z1) = cap[i], cap[(i + 1) % 6]
        V = [(-.95, y0, z0), (.95, y0, z0), (.95, y1, z1), (-.95, y1, z1)]
        n = np.cross(A3(*V[1]) - A3(*V[0]), A3(*V[2]) - A3(*V[0]))
        o = A3(0, (y0 + y1) / 2, (z0 + z1) / 2 + .6)
        a.put(K.Piece(V, [(0, 1, 2, 3) if n @ o > 0 else (3, 2, 1, 0)]), "far", c, 0, k=np.full(4, .72 if z1 < -.7 or z0 < -.7 else 1.0))
    a.put(box(-.95, .95, -1.25, 1.25, -28.0, -1.32, "tb"), "far", c, 0)
    finish(a, coll, p, occ=None)


# ============================================================================ 远景的高架：同样的断面少几条边，颜色取近景的平均
def deck_far(coll, p, shin=False):
    a = T.Asm("DeckSFar" if shin else "DeckFar", 1441 + shin)
    h, wall = (5.5, 1.15) if shin else (5.2, .95)
    X_ = np.linspace(0, L, 7)
    c1, c2 = T.tone(CON, .84), T.tone(CON2, .74)
    road = T.tone(ROAD, .92)
    if shin:
        for y0, y1, z, c in ((-h, -3.32, .0, "#9D978B"), (-3.32, -.98, SLAB[1], "#A08B78"), (-.98, .98, .10, "#A9A498"), (.98, 3.32, SLAB[1], "#A08B78"), (3.32, h, .0, "#9D978B")):
            strip(a, [(y0, z), (y1, z)], X_, "far", c)
        for yc in (-TC, TC):
            for s in (-1, 1):
                strip(a, [(yc + s * G2 - .04, RT - .10), (yc + s * G2 - .03, RT), (yc + s * G2 + .03, RT), (yc + s * G2 + .04, RT - .10)][1:3], X_, "far", "#A9A9A8")
    else:
        for y0, y1, c in ((-h, -.16, road), (-.16, .16, "#C2954A"), (.16, h, road)):
            strip(a, [(y0, 0), (y1, 0)], X_, "far", c)
        for y in (-4.92, 4.92):
            strip(a, [(y - .07, .012), (y + .07, .012)], X_, "far", "#D9D6CB")
    for s in (1, -1):
        for q, c, f in (([(h, 0), (h, wall), (h + .36, wall), (h + .36, -.44)], c1, (.95, 1.03, 1.03, .92)), ([(h + .36, -.44), (3.05, -.74), (2.55, -1.05), (2.34, -2.10), (0, -2.10)], c2, (.80, .80, .86, .86, .78))):
            S_ = [(s * y, z) for y, z in q]
            f = np.array(f)
            strip(a, S_ if s > 0 else S_[::-1], X_, "far", c, k=lambda x, y, z, f=f if s > 0 else f[::-1]: np.tile(f, len(X_)))
    finish(a, coll, p, occ=None)


# ============================================================================ 隧道口
class Ad:
    """让 m4_stonehouse、m5_pagoda 的砌石函数能往 m5_town 的装配器里加东西。"""

    def __init__(self, a, k=1.0):
        self.a, self.k = a, k

    def add(self, p, col, mat, smooth=False, k=None):
        self.a.put(p, {"step": "stone", "plaster": "con"}.get(mat, mat), col, 0, k=self.k if k is None else np.asarray(k, float) * self.k, smooth=smooth, occ=.75)

    def at(self, *q, **w):
        return self.a.at(*q, **w)


def bore(W, h, n=22):
    """洞口净空轮廓，从 +Y 墙脚往上、过拱顶、到 −Y 墙脚：直墙加半个扁椭圆。"""
    q = W / 2
    b = .72 * q
    t = np.linspace(0, pi, n + 1)
    sp = h - b
    side = [(q, sp * f) for f in (0, .35, .7)]
    return np.array(side + [(q * cos(g), sp + b * sin(g)) for g in t] + [(-y, z) for y, z in side[::-1]])


def grow(P, e):
    """轮廓往外放 e；墙脚两点保持在地面。"""
    d = unit(np.gradient(P, axis=0))
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    Q = P + n * e
    Q[0], Q[-1] = P[0] + [e, 0], P[-1] - [e, 0]
    return Q


def lining(a, P, x1, lamps, seed, x0=0.0, col="#CFCABD"):
    """衬砌：内壁一圈。越往里越暗，灯底下留一片暖光；每 3.5 m 一道施工缝，墙脚熏黑。"""
    X_ = np.unique(np.round(np.r_[np.arange(x0, x0 + 4.1, .5), np.linspace(x0 + 4.0, x1, 9), [j + e for j in np.arange(x0 + 3.5, x1 - .5, 3.5) for e in (-.034, -.018, .018, .034)]], 4))
    J = np.arange(x0 + 3.5, x1 - .5, 3.5)

    def shade(x, y, z):
        d = 1 - .90 * np.clip((x - x0 - .8) / (x1 - x0 - 2.0), 0, 1) ** .55
        warm = sum(np.exp(-((x - q[0]) ** 2 / 2.2 + (y - q[1]) ** 2 / 2.0 + (z - q[2]) ** 2 / 2.4)) for q in lamps)
        k = d * (1 + .05 * np.sin(x * 2.1 + z) * np.sin(y * 1.3 + x)) * (1 - .30 * np.exp(-z / .5)) * np.where(np.min(np.abs(x[:, None] - J[None]), 1) < .02, .55, 1.0)
        return np.stack([k + warm * w for w in (.62, .47, .26)], 1)
    strip(a, [tuple(q) for q in P], X_, "con", col, v0=0.0, k=shade, smooth=True, occ=.5)
    r = np.random.default_rng(seed)
    n = len(P)
    for s in (0, 1):                                                                # 直墙上的流痕，只在看得清的前几米
        i, j = (3, 0) if s == 0 else (n - 4, n - 1)
        D = P[j] - P[i]
        ln = float(np.linalg.norm(D))
        q = Pl((0, *P[i]), (1, 0, 0), (0, *unit(D)), (0, -1 if s == 0 else 1, 0), None, col)
        for _ in range(9):
            x = r.uniform(x0 + .2, x0 + 4.5)
            f = 1 - .9 * np.clip((x - x0 - .8) / (x1 - x0 - 2.0), 0, 1) ** .55
            q.col = "#%02X%02X%02X" % tuple(int(255 * v) for v in np.clip(T.tone(col, f * .97), 0, 1))
            drips(a, q, x, r.uniform(0, .3), ln * r.uniform(.4, .85), r.uniform(.12, .34), SOOT if r.random() < .5 else DAMP, .55, 3)


def wall_grid(a, P, X_w, top, zb, col, mat="con", x=0.0, wob=0.0):
    """端墙面（朝 −X）：洞口上方按拱线、两侧到底，分格够密，遮蔽烘得上去。P 是洞口轮廓（拱圈外沿）。"""
    ys, zs = P[:, 0], P[:, 1]
    k0, k1 = 2, len(P) - 3
    col_y = np.r_[np.linspace(X_w, ys[k0], 5)[:-1], ys[k0:k1 + 1], np.linspace(ys[k1], -X_w, 5)[1:]]
    m = len(col_y)
    V, U = [], []
    rows = 6
    for i, y in enumerate(col_y):
        inside = 4 <= i < m - 4
        z0 = zs[k0 + i - 4] if inside else zb
        for j in range(rows + 1):
            z = z0 + (top - z0) * j / rows
            V.append((x, y, z))
            U.append((-y + 20, z))
    F = [(i * (rows + 1) + j, i * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j + 1, (i + 1) * (rows + 1) + j) for i in range(m - 1) for j in range(rows) if i not in (3, m - 5)]
    for s, i, k in ((1, 3, k0), (-1, m - 5, k1)):                                      # 拱脚两侧的直墙条：洞口边到第一列
        ya, yb = col_y[i], col_y[i + 1]
        b = len(V)
        for y in (ya, yb):
            for j in range(rows + 1):
                z = zb + (top - zb) * j / rows
                V.append((x, y, z)); U.append((-y + 20, z))
        F += [(b + j, b + j + 1, b + rows + 2 + j, b + rows + 1 + j) for j in range(rows)]
    G = []
    for f in F:
        nr = np.cross(A3(*V[f[1]]) - A3(*V[f[0]]), A3(*V[f[2]]) - A3(*V[f[0]]))
        G.append(f if nr[0] < 0 else f[::-1])
    kk = 1 + .04 * np.sin(np.array(U)[:, 0] * 1.1) * np.sin(np.array(U)[:, 1] * .9)
    a.put(K.Piece(V, G, None, np.array([U[i] for f in G for i in f])), mat, col, 0, k=kk)


def voussoirs(a, P, t, x0, x1, cols, key=1.18):
    """拱圈石：沿拱线一块块楔石，拱顶一块突出的龙门石；直墙部分是隅石。"""
    r = a.rng
    Q = grow(P, t)
    arcs = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = int(round(arcs[-1] / .52)) | 1
    at_ = lambda A, u: np.array([np.interp(u, arcs, A[:, 0]), np.interp(u, arcs, A[:, 1])])
    B_, m = grow(P, .014), len(P)                                                    # 石缝后面的灰浆：正面一圈、拱底一圈
    V = [(x0 + .05, *q) for q in B_] + [(x0 + .05, *q) for q in Q] + [(x0 + .05, *q) for q in B_] + [(.02, *q) for q in B_]
    F = [(j, j + 1, m + j + 1, m + j) for j in range(m - 1)] + [(2 * m + j, 2 * m + j + 1, 3 * m + j + 1, 3 * m + j) for j in range(m - 1)]
    want = lambda k: A3(-1, 0, 0) if k < m - 1 else A3(0, 0, P[:, 1].max() * .4) - A3(0, *P[k - m + 1])
    F = [f if np.cross(A3(*V[f[1]]) - A3(*V[f[0]]), A3(*V[f[2]]) - A3(*V[f[0]])) @ want(k) > 0 else f[::-1] for k, f in enumerate(F)]
    a.put(K.Piece(V, F).box_uv(), "stone", "#6F6A5E", 0)
    for i in range(n):
        u0, u1 = arcs[-1] * i / n + .010, arcs[-1] * (i + 1) / n - .010
        k = key if i == n // 2 else 1 + r.uniform(-.03, .03)
        p = [at_(P, u0), at_(P, u1), at_(P, u1) + (at_(Q, u1) - at_(P, u1)) * k, at_(P, u0) + (at_(Q, u0) - at_(P, u0)) * k]
        xf = x0 - (.05 if i == n // 2 else 0) + r.uniform(-.012, .012)
        c = np.mean(p, 0)
        b = .030
        inner = [q + unit(c - q) * b * 1.35 for q in p]
        V = [(x1, *q) for q in p] + [(xf + b, *q) for q in p] + [(xf, *q) for q in inner]
        F = [(8, 9, 10, 11)] + [(4 + j, 4 + (j + 1) % 4, 8 + (j + 1) % 4, 8 + j) for j in range(4)] + [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)]
        F = SH.orient(V, F)
        a.put(K.Piece(V, F, [0] + [r.uniform(.4, .9)] * 4 + [0] * 4).box_uv(r), "stone", cols[int(r.integers(len(cols)))], .05, k=np.r_[np.full(4, .82), np.full(8, 1.0)], occ=.7)


def coping(a, y0, y1, z, x0, x1, h, col, step=.95, mat="con"):
    """压顶、线脚：一块接一块，缝里留一线影。"""
    r = a.rng
    n = max(1, int(round(abs(y1 - y0) / step)))
    e = np.linspace(y0, y1, n + 1)
    a.put(box(x0 + .035, x1 - .02, y0 + .01, y1 - .01, z + .01, z + h - .030), mat, "#8C8678", 0)
    for i in range(n):
        d = r.uniform(-.006, .006)
        a.put(cbox(r, x0 + d, x1, min(e[i], e[i + 1]) + .005, max(e[i], e[i + 1]) - .005, z, z + h + r.uniform(-.004, .004), .025, .004), mat, col, .035, occ=.75)


ROCK = ["#A9A392", "#9C9686", "#B5AD9A", "#8F8B7E", "#A79C86", "#B0A48C"]
FACE = ["#BDB39C", "#B1A78F", "#C7BDA6", "#A69D88", "#B9AC92"]


def wing(a, side, X_w, hi, lo, ln, flare, seed):
    """翼墙：毛石砌，越往外越矮，斜压顶；墙面长苔，缝里有草，压顶上垂着藤，墙根两三个泄水孔。side=±1 哪一侧。"""
    r = a.rng
    dx, dy = -ln * cos(flare), side * ln * sin(flare)
    p0, p1 = ((dx, side * X_w + dy), (0.0, side * X_w)) if side > 0 else ((0.0, side * X_w), (dx, side * X_w + dy))
    yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    top = (lambda u: lo + (hi - lo) * np.clip(u / ln, 0, 1)) if side > 0 else (lambda u: hi - (hi - lo) * np.clip(u / ln, 0, 1))
    with a.at((*p0, 0), yaw):
        R.PG.masonry(Ad(a), np.random.default_rng(seed), 0.0, ln, -.45, top, size=(.86, .52))
        xs = np.linspace(0, ln, 6)
        for q, w in zip(xs[:-1], xs[1:]):
            a.put(poly([(q, .02, -3.0), (w, .02, -3.0), (w, .02, -.40), (q, .02, -.40)]), "con", "#8F8A7E", 0)
            a.put(poly([(w, .50, -3.0), (q, .50, -3.0), (q, .50, float(top(q))), (w, .50, float(top(w)))]), "con", "#9A9588", 0)
        e = 0.0 if side > 0 else ln
        V = [(e, .02, -3.0), (e, .50, -3.0), (e, .50, float(top(e))), (e, .02, float(top(e)))]
        a.put(poly(V[::-1] if side > 0 else V), "con", "#9A9588", 0)
        n = int(round(ln / .92))
        bar(a, (.01, .22, float(top(0)) + .075), (ln - .01, .22, float(top(ln)) + .075), .60, .15, "con", "#8C8678")
        for i in range(n):                                                          # 斜压顶
            q0, q1 = ln * i / n + .006, ln * (i + 1) / n - .006
            beam(a, (q0, .22, float(top(q0)) + .09), (q1, .22, float(top(q1)) + .09), .66, .19, "con", "#BFB9AA", j=.04, bevel=.028)
        pl = Pl((0, -.075, 0), (1, 0, 0), (0, 0, -1), (0, -1, 0), None, "#A9A392", "stone")
        for u in np.arange(1.1, ln - .4, 1.9):                                       # 泄水孔
            z = .55 + r.uniform(-.1, .1)
            a.put(K.lathe([(.042, 0), (.052, 0), (.052, .13), (.040, .13), (.040, .02)], 10).turn(pi / 2, 0, 0).move(u, -.02, z), "rubber", "#7E8486", 0, smooth=True)
            a.put(disc((u, -.115, z), .040, 8), "hole", "#FFFFFF", 0)
            stroke(a, pl, u, -z + .06, .62, .10, MOLD, .8, n=4, off=.030)
        for _ in range(int(ln * 2.3)):                                               # 苔垫，越靠下越多
            u = r.uniform(.2, ln - .2)
            t = float(top(u))
            pad(a, pl, u, -t * r.uniform(.05, .92) ** 1.3, r.uniform(.08, .26), r.uniform(.05, .13), .040, 7)
        for _ in range(int(ln * 1.3)):
            u = r.uniform(.2, ln - .2)
            tuft(a, (u, -.07, float(top(u)) * r.uniform(.08, .9)), r.uniform(.10, .22), 6, (0, -1, .5))
        for u in np.arange(.2, ln, .45):                                             # 墙根的草
            tuft(a, (u + r.normal(0, .08), -.10, -.02), r.uniform(.14, .36), 7, (0, -.35, 1), spread=.06)
        ih = Pl((0, -.13, 0), (1, 0, 0), (0, 0, -1), (0, -1, 0))
        for u in (ln * (.30 if side > 0 else .70), ln * (.72 if side > 0 else .28)):    # 从压顶上垂下来的藤
            t = lambda u: float(top(np.clip(u, 0, ln))) + .13
            ivy(a, ih, [[(u + g * .2, -t(u + g * .2)), (u + g * .45, -t(u + g * .2) + .7), (u + g * .7 + .1, -t(u + g * .2) + r.uniform(1.3, 2.2))] for g in (-1.0, -.2, .5, 1.1)], 76, spread=.22, size=(.10, .18), keep=lambda u, v: v > -t(u) + .02)
    return p0, p1, yaw


def face_marks(a, X_w, P, top, zl, col, seed, n=16):
    """端墙上的旧痕。"""
    r = np.random.default_rng(seed)
    f = Pl((0, 0, 0), (0, -1, 0), (0, 0, -1), (-1, 0, 0), lambda u, t: (u + 20, -t), col)
    arch = lambda y: float(np.interp(-abs(y), -P[::1][: len(P) // 2 + 1, 0], P[: len(P) // 2 + 1, 1])) if abs(y) < P[0][0] else -.3
    for _ in range(n):
        y = r.uniform(-X_w + .3, X_w - .3)
        room = zl - max(arch(y), 0) - .1
        drips(a, f, -y, -zl, max(.3, room * r.uniform(.35, 1.0)), r.uniform(.15, .55), (MOLD, SOOT, DAMP, MOLD)[int(r.integers(4))], r.uniform(.55, .9), 3)
    for _ in range(4):
        y = r.choice((-1, 1)) * r.uniform(P[0][0] + .8, X_w - .5)
        crack(a, f, -y, -r.uniform(2.5, zl - .5), r.uniform(.8, 1.6), r.normal(0, .5), .010)
    for _ in range(7):
        y = r.choice((-1, 1)) * r.uniform(P[0][0] + .6, X_w - .3)
        blot(a, f, -y, -r.uniform(.2, 2.0), r.uniform(.25, .7), r.uniform(.2, .6), ALGAE, .65, m=11)
    return f


def fixture(a, x, y, z, nrm):
    """隧道壁灯：灰壳、暖光管，斜着朝路面。"""
    n = unit(A3(0, *nrm))
    with a.at((x, y, z), R=np.stack([A3(1, 0, 0), np.cross(n, A3(1, 0, 0)), n], 1)):
        a.put(cbox(a.rng, -.46, .46, -.13, .13, .0, .13, .025, .002), "rubber", "#8F9698", 0)
        a.put(box(-.41, .41, -.095, .095, .125, .140, "b"), "tube", "#FFFFFF", 0)
        for e in (-.30, .30):
            a.put(box(e - .02, e + .02, -.17, .17, -.04, .02, "", .3), "rubber", DKST, 0)


def portal(coll, p, name, W, h, X_in, style, seed, lamps_x=(1.6, 5.2, 8.8)):
    """公路隧道口。style：old 旧混凝土端墙配石拱圈，stone 毛石端墙，new 新式混凝土端墙。"""
    a = T.Asm(name, seed)
    r = a.rng
    q = W / 2
    P, X_w = bore(W, h), q + X_in
    ring, zl, top = .58, h + 1.02, h + 2.42                                          # 拱圈厚、线脚高、压顶底
    Po = grow(P, ring)
    lm = [(x, s * q * cos(.62) * .97, P[3][1] + .72 * q * sin(.62) * .97) for x in lamps_x for s in ((1, -1) if style != "old" else (1,))]
    lining(a, P, 14.0, lm, seed + 1)
    a.put(K.Piece([(13.9, y, z) for y, z in np.r_[P, [(-q, 0), (q, 0)]]], [tuple(range(len(P) + 2))[::-1]]).box_uv(), "hole", "#FFFFFF", 0)
    col = {"old": "#B4AFA2", "stone": "#8C877A", "new": "#C6C2B6"}[style]
    wall_grid(a, Po if style != "new" else grow(P, .30), X_w, top, -3.0, col)
    if style == "stone":                                                            # 毛石端墙：一块块砌，拱圈压在上面
        inn = grow(P, .16)
        nn = unit(np.gradient(inn, axis=0))
        nn = np.stack([nn[:, 1], -nn[:, 0]], 1)
        deep = grow(P, -.35)                                                         # 中心落在洞里很深的才不要；挨边的留下外面半块
        hit = lambda u, v: abs(u) < np.interp(v, deep[: len(deep) // 2 + 1, 1], deep[: len(deep) // 2 + 1, 0]) if v < deep[:, 1].max() else False

        def trim(c):                                                                # 挨着洞口的石头沿拱线切齐，藏在拱圈后面
            i = int(np.argmin(np.hypot(inn[:, 0] - c[0], inn[:, 1] - max(c[1], 0))))
            return [(inn[i], -nn[i])]
        g = np.random.default_rng(seed + 5)
        polys = SH.rubble(g, -X_w, X_w, -.35, top - .02, size=(.86, .50), bed=2.6, cut=trim, skip=lambda u, v: hit(u, v) or v > top or abs(v - zl - .09) < .20)
        with a.at((0, 0, 0), -pi / 2):
            SH.stones(Ad(a), g, [c for c in polys if len(c) > 2], col=ROCK, moss=lambda u, v: np.clip(.38 - .10 * v + .8 * float(K.perlin(np.array([u * .4]), np.array([v * .5]), 81)[0]), 0, .5), depth=.070, bevel=.042, gap=.018, lean=True, rounds=0)
    else:
        f = face_marks(a, X_w, Po, top, zl, col, seed + 2, 18 if style == "old" else 11)
        for z in np.arange(.9, top, 1.8):                                            # 模板缝
            half = float(np.interp(z, Po[: len(Po) // 2 + 1, 1], Po[: len(Po) // 2 + 1, 0])) if z < Po[:, 1].max() else 0
            for s in (-1, 1):
                seam(a, f, s * (half + .04), -z, s * (X_w - .02), -z, .014, .6)
        for s in (-1, 1):
            for y in np.arange(q + ring + .55, X_w - .4, .9):
                for z in np.arange(.45, zl - .3, .9):
                    hole(a, f, s * y, -z, .020, drip=r.random() < .3)
    # 拱圈
    if style == "new":                                                              # 新式：一圈抹角的混凝土环
        G = [grow(P, e) for e in (0, 0, .06, .46, .52, .52)]
        X_ = [.30, -.16, -.22, -.22, -.16, .0]
        V = [(x, *g[i]) for g, x in zip(G, X_) for i in range(len(P))]
        n = len(P)
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(5) for i in range(n - 1)]
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        run = np.r_[0, .46, .54, .94, 1.02, 1.18]
        cen = A3(0, 0, h * .35)
        U = lambda i: (arc[i % n], run[i // n])
        c0 = [np.cross(A3(*V[g[1]]) - A3(*V[g[0]]), A3(*V[g[2]]) - A3(*V[g[0]])) for g in F]
        want = lambda j, i: A3(0, *(A3(0, *P[i]) - cen)[1:]) * (-1 if j == 0 else 1) if j in (0, 4) else A3(-1, 0, 0)
        F = [g if c @ want(k // (n - 1), k % (n - 1)) > 0 else g[::-1] for k, (g, c) in enumerate(zip(F, c0))]
        a.put(K.Piece(V, F, np.repeat([0, .8, 0, .8, 0], n - 1), np.array([U(i) for g in F for i in g])), "con", "#D6D2C7", 0, smooth=True)
    else:
        voussoirs(a, P, ring, -.17 if style == "old" else -.20, .45, FACE if style == "old" else ["#C9BEA6", "#BFB39A", "#D2C8B2", "#B5A98F"])
    # 线脚、女儿墙、压顶、两头的墙垛
    c1 = "#C9C3B4" if style != "stone" else "#C2B8A2"
    m1 = "con" if style != "stone" else "stone"
    coping(a, -X_w, X_w, zl, -.13, .10, .17, c1, 1.30, m1)
    coping(a, -X_w - .10, X_w + .10, top, -.20, .95, .26, c1, 1.30, m1)
    for s in (-1, 1):
        y0, y1 = sorted((s * (X_w - .72), s * (X_w + .04)))
        for i, (z0, z1) in enumerate(zip(np.r_[-3.0, np.linspace(0, zl, 5)[:-1]], np.linspace(0, zl, 5))):
            a.put(cbox(r, -.15, .3, y0, y1, z0 + .004, z1 - .004, .028, .003), m1, c1, .04)
        a.put(cbox(r, -.15, .3, y0, y1, zl + .17, top, .028, .003), m1, c1, .04)
        a.put(cbox(r, -.24, .98, y0 - .06, y1 + .06, top + .24, top + .44, .04, .004), m1, c1, .03)
    # 隧道名：石匾加框
    pw, ph = (1.16, .30) if style == "old" else (1.28, .33)
    zc = (zl + .17 + top) / 2
    a.put(cbox(r, -.085, .05, -pw - .02, pw + .02, zc - ph - .02, zc + ph + .02, .01, .001), "con", "#9A9486", 0)
    f = Pl((-.085, 0, zc + ph), (0, -1, 0), (0, 0, -1), (-1, 0, 0))
    art(a, "name", f, -pw, pw, 0, 2 * ph, .008)
    for y0, y1, z0, z1 in ((-pw - .13, pw + .13, zc + ph, zc + ph + .12), (-pw - .13, pw + .13, zc - ph - .12, zc - ph), (-pw - .13, -pw, zc - ph, zc + ph), (pw, pw + .13, zc - ph, zc + ph)):
        a.put(cbox(r, -.15, .05, y0, y1, z0, z1, .022, .002), m1, c1, .03)
    # 墙背：厚度、回填土、截水沟、垂下来的草和藤
    for s in (-1, 1):
        V = [(0, s * X_w, -3.0), (14.2, s * X_w, -3.0), (14.2, s * X_w, top - .15), (0, s * X_w, top - .15)]
        a.put(poly(V if s < 0 else V[::-1]), "con", "#A39E91", 0)
    a.put(poly([(14.2, X_w, -3.0), (14.2, -X_w, -3.0), (14.2, -X_w, top - .15), (14.2, X_w, top - .15)][::-1]), "con", "#948F83", 0)      # 背后封住，不露出洞底那块黑
    a.put(poly([(.93, -X_w, top + .24), (.93, -X_w, top - .40), (.93, X_w, top - .40), (.93, X_w, top + .24)]), "con", "#8F8A7E", 0)
    strip_y = [(0.95, top - .30), (1.02, top - .30), (1.05, top - .52), (1.38, top - .52), (1.41, top - .30), (1.50, top - .30)]
    V = [(x, y, z) for y in np.linspace(-X_w, X_w, 9) for x, z in strip_y]
    F = [(i * 6 + j, i * 6 + j + 1, i * 6 + 7 + j, i * 6 + 6 + j) for i in range(8) for j in range(5)]
    F = [g if np.cross(A3(*V[g[1]]) - A3(*V[g[0]]), A3(*V[g[2]]) - A3(*V[g[0]]))[2] >= -1e-6 else g[::-1] for g in F]
    a.put(K.Piece(V, F).box_uv(r), "con", "#A29D90", 0, k=np.tile([1, 1, .55, .55, 1, 1], 9))
    earth = K.sheet(lambda u, v: np.stack([1.5 + 12.7 * u, -X_w + 2 * X_w * v, top - .28 + .16 * np.sin(u * 9 + v * 4) * np.sin(v * 13) * (u > .02)], 1), 6, 10, 12.7, 2 * X_w)
    a.put(earth, "moss", "#7C8F4C", 0, k=.9, smooth=True)
    for _ in range(int(X_w * 5.5)):
        tuft(a, (r.uniform(1.5, 2.4), r.uniform(-X_w + .2, X_w - .2), top - .25), r.uniform(.25, .55), 7, (-.35, 0, 1), spread=.09, sway=.06)
    up = Pl((-.215, 0, top + .27), (0, -1, 0), (0, 0, -1), (-1, 0, 0))
    for y in ((-.64, .54, .84) if style != "new" else (.80,)):
        u = y * X_w
        ivy(a, up, [[(u + g * .15, -.05), (u + g * .5, .55), (u + g * .9, r.uniform(1.0, 2.1))] for g in (-1.2, -.4, .3, 1.0)], 98, spread=.24, size=(.10, .19), keep=lambda u, v: v > -.02)
    for _ in range(int(X_w * 2.2)):
        pad(a, Pl((0, 0, top + .26), (0, 1, 0), (1, 0, 0), (0, 0, 1)), r.uniform(-X_w, X_w), r.uniform(-.12, .8), r.uniform(.10, .26), r.uniform(.05, .12), .035, 7)
    for _ in range(5):
        pad(a, Pl((-.13, 0, zl + .17), (0, 1, 0), (1, 0, 0), (0, 0, 1)), r.uniform(-X_w + .8, X_w - .8), .06, r.uniform(.10, .30), .05, .03, 7)
    # 翼墙
    ln, fl = (7.2, .50) if style != "new" else (6.4, .42)
    ws = [wing(a, s, X_w + .02, zl - .15, 1.15, ln, fl, seed + 20 + s) for s in (-1, 1)]
    # 洞里：路面、检修道、边线、灯、电缆、非常电话
    dark = lambda x: 1 - .90 * np.clip((x - .8) / 12.0, 0, 1) ** .55
    pool = lambda x, y: sum(np.exp(-((x - l_[0]) ** 2 / 3.0 + (y - l_[1] * .5) ** 2 / 6.0)) for l_ in lm)
    kd = lambda x, y, z: np.stack([dark(x) + pool(x, y) * w for w in (.42, .32, .18)], 1)
    ed, X_ = q - .78, np.linspace(-.5, 14.0, 16)
    for y0, y1, c, m, z in ((-ed, -ed + .10, "#A29F96", "road", 0), (-ed + .10, -ed + .25, PAINTW, "road", 0), (-ed + .25, -.075, ROAD, "road", 0), (-.075, .075, PAINTY if style == "new" else PAINTW, "road", 0), (.075, ed - .25, ROAD, "road", 0), (ed - .25, ed - .10, PAINTW, "road", 0), (ed - .10, ed, "#A29F96", "road", 0)):
        strip(a, [(y, .012) for y in np.linspace(y0, y1, 4 if y1 - y0 > 1 else 2)], X_, m, c, v0=y0 + 8, k=kd, occ=.4)
    for s in (-1, 1):
        S_ = [(s * ed, .0), (s * ed, .23), (s * (ed + .03), .26), (s * q, .26)]
        strip(a, S_ if s > 0 else S_[::-1], np.linspace(0, 14, 15), "con", CON, k=kd, wear=.0, occ=.6)
        a.put(poly([(0, s * ed, 0), (0, s * q, 0), (0, s * q, .26), (0, s * (ed + .03), .26)][::-1 if s > 0 else 1]), "con", CON, 0)
        for x in np.arange(.5, 7.0, .5):                                             # 盖板缝
            c = "#%02X%02X%02X" % tuple(int(255 * v) for v in np.clip(T.tone(CON, float(dark(np.array(x)))), 0, 1))
            seam(a, Pl((0, 0, .26), (1, 0, 0), (0, 1, 0), (0, 0, 1), None, c), x, s * (ed + .05), x, s * (q - .02), .014, .8, lip=False)
        ew = P[2][1]                                                                 # 直墙上的电缆架、管子
        for z in (min(2.35, ew + .1), min(2.55, ew + .3), min(2.72, ew + .47)):
            y = s * (float(np.interp(z, P[: len(P) // 2 + 1, 1], P[: len(P) // 2 + 1, 0])) - .07)
            a.put(K.tube([(x, y, z) for x in np.linspace(.6, 13.5, 8)], .024, 6, caps=False), "rubber", "#6E7477", 0, smooth=True, k=np.repeat(dark(np.linspace(.6, 13.5, 8)), 6))
        for x in np.arange(1.0, 7, 2.0):
            z = min(2.5, ew + .25)
            y = s * (float(np.interp(z, P[: len(P) // 2 + 1, 1], P[: len(P) // 2 + 1, 0])) - .05)
            a.put(box(x - .02, x + .02, y - .05, y + .05, z - .25, z + .32, "", .3), "rubber", DKST, 0, k=np.full(8, float(dark(np.array(x)))))
        # 洞口两边的黄黑警示板
        a.put(cbox(r, -.42, -.38, min(s * (q + .10), s * (q + .72)), max(s * (q + .10), s * (q + .72)), .62, 1.02, .008, .001), "rubber", "#8E9698", 0)
        art(a, "chev", Pl((-.42, s * (q + .41), 1.02), (0, -1, 0), (0, 0, -1), (-1, 0, 0)), -.29, .29, .03, .37, .006, "artlit")
        for y in (s * (q + .22), s * (q + .60)):
            bar(a, (-.36, y, -.3), (-.36, y, 1.0), .045, None, "rubber", "#8E9698", up=(1, 0, 0))
    for x, y, z in lm:
        fixture(a, x, y, z, (-y, P[3][1] * .55 - z))
    y = -(q - .02)
    a.put(cbox(r, 2.3, 2.78, y, y + .13, 1.12, 2.0, .015, .001), "rubber", "#A83E2B", 0)
    art(a, "sos", Pl((2.3, y + .13, 2.0), (1, 0, 0), (0, 0, -1), (0, 1, 0)), .02, .46, .02, .86, .006, "artlit")
    a.put(cbox(r, 4.4, 5.0, y - .05, y + .10, 2.05, 2.46, .012, .001), "rubber", "#6E7477", 0)
    art(a, "exit", Pl((4.4, y + .10, 2.46), (1, 0, 0), (0, 0, -1), (0, 1, 0)), .02, .58, .02, .39, .006, "artlit")
    ob = settle(a, coll, p, dist=1.2, floor=True)
    # 碰撞：端墙两侧、门楣、衬砌、翼墙；走进去 3 米挡住
    n = [0]

    def col_(x0, x1, y0, y1, z0, z1):
        n[0] += 1
        put_col(coll, name, n[0], p, x0, x1, y0, y1, z0, z1)
    for s in (-1, 1):
        y0, y1 = sorted((s * q, s * X_w))
        col_(-.15, 1.2, y0, y1, -3.0, top + .3)
        col_(1.2, 3.4, y0, y1, -3.0, top - .24)                                       # 压顶后面是填土，脚踩的面跟着低下来
    col_(-.2, 1.2, -q, q, h - .15, top + .3)
    col_(1.2, 3.4, -q, q, h - .15, top - .24)
    col_(3.15, 3.55, -q, q, -1.0, h)
    for y0, y1 in ((q * .72, q), (-q, -q * .72)):                                      # 拱肩
        col_(0, 3.2, y0, y1, P[3][1] + .72 * q * .70, h)
    for p0, p1, yaw in ws:
        hi, lo = zl, 1.3
        for i in range(3):                                                            # 斜着的翼墙分三段
            e0, e1 = i / 3, (i + 1) / 3
            c = (A3(*p0, 0) * (1 - (e0 + e1) / 2) + A3(*p1, 0) * (e0 + e1) / 2)
            far = 1 - (e0 + e1) / 2 if p1[0] == 0 else (e0 + e1) / 2                    # 0 靠洞口，1 最外
            z1 = hi + (lo - hi) * far + .3
            n[0] += 1
            SH.helper("COL", "%s_%d" % (name, n[0]), coll, c=(p[0] + c[0] - sin(yaw) * .22, p[1] + c[1] + cos(yaw) * .22, (z1 - 3) / 2), size=(math.dist(p0, p1) / 3, .66, z1 + 3), yaw=yaw)
    put_walk(coll, name, 1, p, flat_walk(-.6, 3.3, -ed, ed, .012))
    put_walk(coll, name, 2, p, flat_walk(0, 3.3, ed, q, .26) + flat_walk(0, 3.3, -q, -ed, .26))
    for i, x in enumerate((2.0, 7.5)):
        mark(coll, "lantern_%s_%d" % (name, i), (p[0] + x, p[1], p[2] + h * .72), 0.0, always=1, reach=8.0, of=name)
    return ob


# ============================================================================ 新干线隧道口：喇叭形缓冲工
def portalR(coll, p):
    """净宽 12.6。洞外一截 9 m 的混凝土缓冲工：口子大、往里收，口沿斜切，外面三道肋，侧面开泄压窗；套在高架桥面外面。"""
    a = T.Asm("PortalR", 1481)
    r = a.rng
    W, h, HL = 12.6, 7.7, 9.0
    q, P = W / 2, bore(W, h, 22)
    n = len(P)
    lm = [(3.0, q * .80, 5.6), (3.0, -q * .80, 5.6), (9.0, q * .80, 5.6), (9.0, -q * .80, 5.6)]
    lining(a, P, 14.0, lm, 1482)
    end = np.r_[P, [(-q, 0), (q, 0)]]
    a.put(K.Piece([(13.9, y, z) for y, z in end], [tuple(range(n + 2))[::-1]]).box_uv(), "hole", "#FFFFFF", 0)
    # 缓冲工：内壳、外壳、口沿
    front = lambda z: -HL + 3.4 * (np.clip(z, 0, 9) / h) ** 1.15
    flare = lambda x: 1 + .115 * (np.clip(-x, 0, HL) / HL) ** 1.7
    th = .46
    Po = grow(P, th)
    X_ = np.linspace(0, 1, 10)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]

    def skin_(Q, inner):
        V, k = [], []
        for t in X_:
            for (y, z) in Q:
                x = front(z) * (1 - t)
                f = flare(x)
                V.append((x, y * f, z * (1 + (f - 1) * .8)))
                k.append((.62 + .38 * (1 - t)) if inner else 1.0 - .10 * math.exp(-max(z, 0) / .8) + .04 * math.sin(x * 1.3 + z))
        F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(X_) - 1) for j in range(n - 1)]
        F = F if inner else [f[::-1] for f in F]
        U = lambda i: (V[i][0], arc[i % n])
        a.put(K.Piece(V, F, None, np.array([U(i) for f in F for i in f])), "con", "#C9C5B9" if inner else "#C2BDB0", 0, k=np.array(k), smooth=True, occ=.7)
        return V
    Vi, Vo = skin_(P, True), skin_(Po, False)
    V = Vi[:n] + Vo[:n]
    ch = [tuple(np.array(v) + [-.07, 0, 0]) for v in V]
    c = np.array([(np.array(ch[i]) + ch[n + i]) / 2 for i in range(n)])
    rim = [tuple(c[i] + (np.array(ch[i]) - c[i]) * .72) for i in range(n)] + [tuple(c[i] + (np.array(ch[n + i]) - c[i]) * .72) for i in range(n)]
    G = V + rim
    F = [(j, j + 1, 2 * n + j + 1, 2 * n + j) for j in range(n - 1)] + [(2 * n + j, 2 * n + j + 1, 3 * n + j + 1, 3 * n + j) for j in range(n - 1)] + [(3 * n + j, 3 * n + j + 1, n + j + 1, n + j) for j in range(n - 1)]
    F = [f if np.cross(A3(*G[f[1]]) - A3(*G[f[0]]), A3(*G[f[2]]) - A3(*G[f[0]]))[0] < 0 else f[::-1] for f in F]
    a.put(K.Piece(G, F, [.8] * (n - 1) + [0] * (n - 1) + [.8] * (n - 1), np.array([(G[i][0], arc[i % n]) for f in F for i in f])), "con", "#D3CFC3", 0, smooth=True)
    # 三道肋：外壳上鼓出来的一圈
    for t in (.12, .46, .80):
        ring = []
        for e0, e1 in ((0, 0), (0, .20), (.30, .20), (.30, 0)):
            Q = grow(P, th - .02 + e1)
            for (y, z) in Q:
                x = front(z) * (1 - t) + e0
                f = flare(x)
                ring.append((x, y * f, z * (1 + (f - 1) * .8)))
        F = [(k * n + j, k * n + j + 1, (k + 1) * n + j + 1, (k + 1) * n + j) for k in range(3) for j in range(n - 1)]
        out = [f for k in range(3) for f in F[k * (n - 1):(k + 1) * (n - 1)]]
        want = [A3(-1, 0, 0), None, A3(1, 0, 0)]
        faces = []
        for i, f in enumerate(out):
            nr = np.cross(A3(*ring[f[1]]) - A3(*ring[f[0]]), A3(*ring[f[2]]) - A3(*ring[f[0]]))
            w = want[i // (n - 1)]
            w = A3(0, ring[f[0]][1], ring[f[0]][2] - 2.0) if w is None else w
            faces.append(f if nr @ w > 0 else f[::-1])
        a.put(K.Piece(ring, faces, [.5] * len(faces), np.array([(ring[i][0], arc[i % n]) for f in faces for i in f])), "con", "#CBC7BB", 0, smooth=True, occ=.7)
    # 侧面的泄压窗：框和百叶；顶上到侧面几条水痕
    for s in (-1, 1):
        for t, w in ((.30, 1.5), (.63, 1.5)):
            zc = 2.55
            x = front(zc) * (1 - t)
            yo = s * (float(np.interp(zc, Po[: n // 2 + 1, 1], Po[: n // 2 + 1, 0])) * flare(x) + .02)
            pl = Pl((x, yo, zc + .75), (1, 0, 0), (0, 0, -1), (0, s, 0))
            for q0, q1, z0, z1 in ((-w / 2 - .12, w / 2 + .12, zc + .75, zc + .87), (-w / 2 - .12, w / 2 + .12, zc - .87, zc - .75), (-w / 2 - .12, -w / 2, zc - .75, zc + .75), (w / 2, w / 2 + .12, zc - .75, zc + .75)):
                a.put(cbox(r, x + q0, x + q1, min(yo - s * .25, yo + s * .10), max(yo - s * .25, yo + s * .10), z0, z1, .02, .002), "con", "#D3CFC3", .02)
            art(a, "grille", pl, -w / 2, w / 2, 0, 1.5, .045)
            drips(a, Pl((x, yo, zc - .87), (1, 0, 0), (0, 0, -1), (0, s, 0), lambda u, t_: (u + 3, -t_), "#C2BDB0"), r.uniform(-.5, .5), .0, 1.5, .5, MOLD, .7, 4)
        side = Pl((0, 0, 0), (1, 0, 0), (0, 0, -1), (0, s, 0), lambda u, t_: (u, -t_), "#C2BDB0")
        for _ in range(9):
            x = r.uniform(-7.4, -.4)
            z = r.uniform(2.6, 3.2)
            y = s * (float(np.interp(z, Po[: n // 2 + 1, 1], Po[: n // 2 + 1, 0])) * float(flare(x)))
            side.O = A3(0, y + s * .012, 0)
            drips(a, side, x, -z, r.uniform(1.2, 2.4), r.uniform(.2, .5), (MOLD, DAMP, SOOT)[int(r.integers(3))], .7, 3)
    # 端墙、压顶、翼墙
    X_w, top = q + 3.6, h + 2.0
    wall_grid(a, grow(P, .35), X_w, top, -3.0, "#C1BCAF")
    face_marks(a, X_w, grow(P, .5), top, top - .2, "#C1BCAF", 1483, 12)
    coping(a, -X_w - .10, X_w + .10, top, -.20, .95, .26, "#CFCABD", 1.30)
    for s in (-1, 1):
        V = [(0, s * X_w, -3.0), (14.2, s * X_w, -3.0), (14.2, s * X_w, top - .15), (0, s * X_w, top - .15)]
        a.put(poly(V if s < 0 else V[::-1]), "con", "#A39E91", 0)
    a.put(poly([(14.2, X_w, -3.0), (14.2, -X_w, -3.0), (14.2, -X_w, top - .15), (14.2, X_w, top - .15)][::-1]), "con", "#948F83", 0)      # 背后封住，不露出洞底那块黑
    a.put(poly([(.93, -X_w, top + .24), (.93, -X_w, top - .40), (.93, X_w, top - .40), (.93, X_w, top + .24)]), "con", "#8F8A7E", 0)
    a.put(K.sheet(lambda u, v: np.stack([.9 + 13.3 * u, -X_w + 2 * X_w * v, top - .22 + .16 * np.sin(u * 9 + v * 4) * np.sin(v * 13) * (u > .02)], 1), 6, 10, 13.3, 2 * X_w), "moss", "#7C8F4C", 0, k=.9, smooth=True)
    for _ in range(46):
        tuft(a, (r.uniform(1.0, 2.0), r.uniform(-X_w + .2, X_w - .2), top - .2), r.uniform(.25, .55), 7, (-.35, 0, 1), spread=.09, sway=.06)
    up = Pl((-.215, 0, top + .27), (0, -1, 0), (0, 0, -1), (-1, 0, 0))
    for u in (-X_w * .84, X_w * .80):
        ivy(a, up, [[(u + g * .15, -.05), (u + g * .5, .7), (u + g * .9, r.uniform(1.4, 2.8))] for g in (-1.0, -.2, .5, 1.1)], 105, spread=.26, size=(.10, .18), keep=lambda u, v: v > -.02)
    for s in (-1, 1):                                                                # 端墙两头的墙垛，压住和翼墙之间的缝
        y0, y1 = sorted((s * (X_w - .55), s * (X_w + .06)))
        for z0, z1 in ((-3.0, 3.0), (3.0, top)):
            a.put(box(-.16, .20, y0, y1, z0, z1, "bt", .5), "con", "#CBC6B9", .02)
    ws = [wing(a, s, X_w + .02, top - .8, 1.3, 6.2, .40, 1490 + s) for s in (-1, 1)]
    # 洞里：道床板、钢轨、扣件座，两侧通道
    dark = lambda x: (1 - .90 * np.clip((x - .8) / 12.0, 0, 1) ** .55)
    kd = lambda x, y, z: np.stack([dark(x)] * 3, 1)
    XR = np.linspace(0, 14.0, 15)
    strip(a, [(y, .012) for y in np.linspace(-q, q, 9)], XR, "con", "#A8A397", v0=9, k=kd, occ=.5)
    for yc in (-TC, TC):
        w_, zt = SLAB
        strip(a, [(yc - w_, 0), (yc - w_, zt), (yc - G2, zt), (yc, zt), (yc + G2, zt), (yc + w_, zt), (yc + w_, 0)], XR, "con", "#AE9A86", v0=3, k=kd, occ=.6)
        for s in (-1, 1):
            for i, f in enumerate(rail60(yc + s * G2)):
                strip(a, f, np.r_[0, 2, 5, 8, 11, 14.0], "rubber", "#C6CACC" if i == 0 else "#7B5B48", k=kd, occ=.3)
            for x in np.arange(.3, 6.6, .60):
                a.put(box(x - .085, x + .085, yc + s * G2 - .175, yc + s * G2 + .175, zt - .002, zt + .035, "b", .4), "rubber", "#5E5550", .05, k=np.full(8, float(dark(np.array(x)))))
    for s in (-1, 1):
        S_ = [(s * 4.55, .0), (s * 4.55, .27), (s * 4.58, .30), (s * q, .30)]
        strip(a, S_ if s > 0 else S_[::-1], XR, "con", CON, k=kd, occ=.6)
        a.put(poly([(0, s * 4.55, 0), (0, s * q, 0), (0, s * q, .30), (0, s * 4.58, .30)][::-1 if s > 0 else 1]), "con", CON, 0)
    for x, y, z in lm:
        fixture(a, x, y, z, (-y, 1.0 - z))
    settle(a, coll, p, dist=1.2, floor=True)
    m = [0]

    def col_(x0, x1, y0, y1, z0, z1):
        m[0] += 1
        put_col(coll, "PortalR", m[0], p, x0, x1, y0, y1, z0, z1)
    for s in (-1, 1):
        y0, y1 = sorted((s * q, s * X_w))
        col_(-.15, 1.2, y0, y1, -3.0, top + .3)
        col_(1.2, 3.4, y0, y1, -3.0, top - .24)                                       # 压顶后面是填土，脚踩的面跟着低下来
        for i in range(3):                                                            # 缓冲工侧壁，口子外张，分三段
            xa, xb = -HL + i * 3.0, -HL + (i + 1) * 3.0
            f = float(flare((xa + xb) / 2))
            y0, y1 = sorted((s * q * f, s * (q * f + th)))
            col_(xa, xb, y0, y1, -.5, 4.0 + i)
    col_(-5.6, 3.4, -q, q, h, top + .3)
    col_(3.15, 3.55, -q, q, -1.0, h)
    for p0, p1, yaw in ws:
        for i in range(3):
            e = (i + .5) / 3
            c = A3(*p0, 0) * (1 - e) + A3(*p1, 0) * e
            far = 1 - e if p1[0] == 0 else e
            z1 = top - .5 + (1.3 - top + .5) * far
            m[0] += 1
            SH.helper("COL", "PortalR_%d" % m[0], coll, c=(p[0] + c[0] - sin(yaw) * .22, p[1] + c[1] + cos(yaw) * .22, (z1 - 3) / 2), size=(math.dist(p0, p1) / 3, .66, z1 + 3), yaw=yaw)
    put_walk(coll, "PortalR", 1, p, flat_walk(0, 3.3, -4.55, 4.55, .012))
    put_walk(coll, "PortalR", 2, p, flat_walk(0, 3.3, 4.55, q, .30) + flat_walk(0, 3.3, -q, -4.55, .30))
    for i, x in enumerate((2.5, 8.5)):
        mark(coll, "lantern_PortalR_%d" % i, (p[0] + x, p[1], p[2] + 5.4), 0.0, always=1, reach=9.0, of="PortalR")


# ============================================================================ 新干线列车：车头 +X，z=0 是轨面，编组间距 25.0 m
BZ = [(.18, 1.440), (.40, 1.575), (.80, 1.655), (1.30, 1.690), (1.76, 1.690), (2.60, 1.628), (2.90, 1.525), (3.12, 1.360), (3.28, 1.170), (3.42, .920), (3.52, .660), (3.585, .340), (3.60, 0.0)]      # 1.76–2.60 是一整条平面，小窗都落在上面
XN, XT, XB = 1.9, 12.42, 12.27                                                  # 车头从哪儿开始收、鼻尖、平端面
BLUE, PEARL, SILL, GLASSK = "#2A5DA6", "#F4F4EF", "#C9CED0", "#22282D"


def curve(xs, ys):
    """单调三次插值：给几个控制点，过渡是圆的，不会鼓出去。"""
    xs, ys = np.array(xs, float), np.array(ys, float)
    d = np.diff(ys) / np.diff(xs)
    m = np.r_[d[0], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(np.abs(d[1:] + d[:-1]) < 1e-9, 1, d[1:] + d[:-1]), 0), d[-1]]

    def f(x):
        x = np.clip(x, xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return (1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h * m[i + 1]
    return f


N_H = curve([0, .10, .20, .30, .42, .55, .68, .80, .90, .96, 1.0], [3.60, 3.57, 3.42, 3.10, 2.62, 2.18, 1.82, 1.50, 1.22, 1.03, .80])                 # 车顶线：驾驶舱后面先缓后陡，再拉成长鼻子
N_W = curve([0, .25, .45, .62, .76, .88, .95, 1.0], [1, .995, .965, .90, .80, .64, .50, .30])
N_B = curve([0, .5, .8, 1.0], [.18, .18, .22, .34])


NOSE = True                                                                     # 正在做头车（有鼻子）还是中间车
GX = np.r_[np.linspace(-XB, XN, 13), XN + (XT - XN) * np.array([.04, .08, .12, .16, .20, .24, .28, .32, .37, .42, .48, .54, .60, .66, .72, .78, .84, .895, .94, .97, .99, 1.0])]
GQ = np.array([(c[0] - .18) / 3.42 for c in BZ])
snose = lambda x: np.clip((np.asarray(x, float) - XN) / (XT - XN), 0, 1) * NOSE


def hull0(x, q, side):
    """车体的理想曲面：q 0 裙板底 → 1 车顶中线，side=±1。"""
    s = snose(x)
    z0, z1 = N_B(s), N_H(s)
    b = np.clip(s * 1.25, 0, 1)
    b = b * b * (3 - 2 * b)
    w0 = np.interp(.18 + q * 3.42, [c[0] for c in BZ], [c[1] for c in BZ])
    e = np.where(q > .30, (q - .30) / .70, (.30 - q) / .30 * .42)
    w1 = 1.69 * np.sqrt(np.clip(1 - np.clip(e, 0, 1) ** 2.1, 0, 1))
    return np.stack([x + 0 * q, side * N_W(s) * (w0 * (1 - b) + w1 * b), z0 + q * (z1 - z0)], -1)


def hull(x, q, side, off=0.0):
    """车体上的点。按网格的棱面取，不按理想曲面：贴上去的窗、色带才和底下平行，不会被棱面吃掉。"""
    x, q = np.broadcast_arrays(np.asarray(x, float), np.asarray(q, float))

    def P_(x, q):
        i, j = np.clip(np.searchsorted(GX, x) - 1, 0, len(GX) - 2), np.clip(np.searchsorted(GQ, q) - 1, 0, len(GQ) - 2)
        t, w = ((x - GX[i]) / (GX[i + 1] - GX[i]))[..., None], ((q - GQ[j]) / (GQ[j + 1] - GQ[j]))[..., None]
        return (hull0(GX[i], GQ[j], side) * (1 - t) + hull0(GX[i + 1], GQ[j], side) * t) * (1 - w) + (hull0(GX[i], GQ[j + 1], side) * (1 - t) + hull0(GX[i + 1], GQ[j + 1], side) * t) * w
    p = P_(x, q)
    if off:
        e = 2e-3
        du, dv = P_(x + e, q) - P_(x - e, q), P_(x, np.minimum(q + e, 1)) - P_(x, np.maximum(q - e, 0))
        p = p - unit(np.cross(du, dv)) * side * (off + .009 * np.clip(snose(x)[..., None] * 12, 0, 1))
    return p


def q_of(x, z):
    s = snose(x)
    return np.clip((z - N_B(s)) / (N_H(s) - N_B(s)), 0, 1)


def sheet_on(a, xs, qs, side, off, mat, col, uv=None, k=None, flip=False, smooth=True, snap=False):
    """贴在车体上的一片。qs 可以是 x 的函数（返回等长的几个 q）。snap：只认首尾两个 q，中间按车体的棱分格。"""
    xs = np.asarray(xs, float)
    if len(xs) > 2:
        xs = np.unique(np.round(np.r_[xs, GX[(GX > xs[0] + .02) & (GX < xs[-1] - .02)]], 5))                # 碰到底下网格的棱就跟着折
    Q = np.array([qs(x) if callable(qs) else qs for x in xs], float)
    if snap:
        Q = np.array([np.r_[q[0], np.clip(GQ, q[0], q[-1]), q[-1]] for q in Q])
    m = Q.shape[1]
    V = np.concatenate([hull(np.full(m, x), q, side, off) for x, q in zip(xs, Q)])
    F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(len(xs) - 1) for j in range(m - 1) if max(Q[i][j + 1] - Q[i][j], Q[i + 1][j + 1] - Q[i + 1][j]) > 1e-6]
    F = F if side < 0 else [f[::-1] for f in F]
    if uv:
        g = lambda i: ((i // m) / (len(xs) - 1), (i % m) / (m - 1))
        U = np.array(R.cell_uv([g(i) if side < 0 else (1 - g(i)[0], g(i)[1]) for f in F for i in f], ART[uv], .03, flip))
    else:
        U = np.array([(V[i][0], .55 + (V[i][2] - .15) * .70) for f in F for i in f])
    a.put(K.Piece(V, F, None, U), mat, col, 0, k=None if k is None else k(V), smooth=smooth, occ=.35)


def rnd(w, h, c=.10):
    """圆角矩形，12 点。"""
    t = lambda x, y, a0: [(x + c * cos(a0 + g), y + c * sin(a0 + g)) for g in (0, pi / 4, pi / 2)]
    return np.array(t(w / 2 - c, h / 2 - c, 0) + t(-w / 2 + c, h / 2 - c, pi / 2) + t(-w / 2 + c, -h / 2 + c, pi) + t(w / 2 - c, -h / 2 + c, 3 * pi / 2))


def pane_on(a, x, z, w, h, side, cell, mat="artglow", c=.10, rim=.030, rimc=GLASSK):
    """车体上的一扇圆角窗：黑胶条一圈，里面是玻璃。"""
    for q, off, m_, col in ((rnd(w + 2 * rim, h + 2 * rim, c + rim * .7), .005, "rubber", rimc), (rnd(w, h, c), .009, mat, "#FFFFFF")):
        V = hull(x + q[:, 0], q_of(x + q[:, 0], z + q[:, 1]), side, off)
        F = tuple(range(12)) if side < 0 else tuple(range(11, -1, -1))
        U = np.array(R.cell_uv([(.5 - side * q[i][0] / w, .5 + q[i][1] / h) for i in F], ART[cell], .03)) if m_ == mat else np.array([q[i] for i in F])
        a.put(K.Piece(V, [F], None, U), m_, col, 0, occ=.2)


def bullet(kind):
    global NOSE, GX
    NOSE = kind == "A"
    if not NOSE:
        GX = np.linspace(-XB, XB, 19)
    a = T.Asm("Bullet" + kind, 1500 + (kind == "M"))
    r, A_ = a.rng, kind == "A"
    x1 = XT if A_ else XB
    X_, qz = GX, GQ
    dirt = lambda V: 1 - .16 * np.exp(-np.clip(V[:, 2] - .18, 0, 9) / .28) + .012 * np.sin(V[:, 0] * 1.7)
    for s in (-1, 1):
        sheet_on(a, X_, qz, s, 0.0, "carpaint", PEARL, k=dirt)
        # 腰线：一条宽蓝带、上面一道细线；到鼻子上收成一支箭
        lo = (lambda x: 1.00) if not A_ else curve([-XB, XN, 6.0, 9.0, 11.6], [1.00, 1.00, 1.02, 1.03, 1.06])
        hi = (lambda x: 1.40) if not A_ else curve([-XB, XN, 5.0, 8.0, 10.4, 11.6], [1.40, 1.40, 1.46, 1.42, 1.24, 1.07])
        B_ = X_[X_ <= 11.6] if A_ else X_
        B_ = np.r_[B_, 11.6] if A_ else B_
        sheet_on(a, B_, lambda x: q_of(x, np.linspace(float(lo(x)), float(hi(x)), 2)), s, .004, "carpaint", BLUE, k=dirt, snap=True)
        C_ = X_[X_ <= 8.6] if A_ else X_
        sheet_on(a, C_, lambda x: q_of(x, np.array([1.475, 1.520]) + (0 if not A_ else .05 * np.clip((x - XN) / 4, 0, 1))), s, .004, "carpaint", "#5C8BC8", snap=True)
        sheet_on(a, C_ if A_ else X_, lambda x: q_of(x, np.array([.20, .60])), s, .003, "carpaint", "#BFC5C8", k=dirt, snap=True)
        # 小窗一排
        for i, x in enumerate(np.arange(-9.85, (.8 if A_ else 10.2), .985)):
            pane_on(a, x, 2.18, .56, .64, s, ("winA", "winB", "winC", "winB")[(i * 7 + (s > 0) * 2) % 4])
        # 车门：塞拉门，缝、窗、把手、踏板、门旁的号牌和目的地屏
        for xd in ((-11.15, 1.75) if A_ else (-11.15, 11.15)):
            for w, h, off, c in ((.86, 1.96, .0035, GLASSK), (.80, 1.90, .0065, PEARL)):
                Z = np.array([1.20, 1.30, 1.76, 2.60, 2.90, 3.12, 3.16])
                VV = np.concatenate([hull(np.full(2, 0) + xd + np.array([-w / 2, w / 2]), q_of(np.full(2, xd), np.clip(z, 2.18 - h / 2, 2.18 + h / 2)), s, off) for z in Z])
                F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(6)]
                a.put(K.Piece(VV, F if s < 0 else [f[::-1] for f in F], None, np.array([(VV[i][0], VV[i][2] * .8 + .4) for f in (F if s < 0 else [f[::-1] for f in F]) for i in f])), "carpaint" if c == PEARL else "rubber", c, 0, smooth=True, occ=.3)
            sheet_on(a, [xd - .40, xd + .40], q_of(xd, np.linspace(1.195, 1.40, 3)), s, .0085, "carpaint", BLUE)
            pane_on(a, xd, 2.20, .34, .66, s, "door", c=.08)
            p = hull(np.r_[xd - s * -.30], q_of(np.r_[xd], 1.95), s, .02)[0]
            a.put(cbox(r, p[0] - .015, p[0] + .015, p[1] - .012, p[1] + .012, 1.80, 2.08, .005, .001), "rubber", "#8F9698", 0)
            y0 = hull(np.r_[xd], q_of(np.r_[xd], 1.18), s)[0][1]
            a.put(cbox(r, xd - .46, xd + .46, min(y0 - s * .05, y0 + s * .05), max(y0 - s * .05, y0 + s * .05), 1.165, 1.205, .010, .001), "rubber", "#9AA1A4", 0)
            xn = xd + (.95 if xd < 0 else -.95)
            for cell, z, w, h in (("led", 2.70, .62, .13), ("numb", 1.655, .40, .17)):
                sheet_on(a, [xn - w / 2, xn + w / 2], q_of(xn, np.array([z - h / 2, z + h / 2])), s, .006, "artlit" if cell == "led" else "art", "#FFFFFF", uv=cell)
        # 裙板：分缝、检修盖、通风百叶、螺栓；转向架罩鼓出来一层
        end = 8.4 if A_ else XB - .3
        for x in np.arange(-XB + 1.4, end, 1.55):
            sheet_on(a, [x - .006, x + .006], q_of(x, np.linspace(.20, .97, 4)), s, .0055, "rubber", "#5A6166")
        for x in (-5.4, -2.2, -.6) + ((4.3,) if A_ else (2.5, 5.0)):
            sheet_on(a, [x - .42, x + .42], q_of(x, np.linspace(.42, .78, 3)), s, .0075, "art", "#FFFFFF", uv="grille")
        for xb in (-8.75, 8.75) if not A_ else (-8.75, 6.6):
            e = [xb - 1.75, xb - 1.60, xb - .8, xb, xb + .8, xb + 1.60, xb + 1.75]
            sheet_on(a, e, lambda x: q_of(x, np.array([.205, .24, .40, .80, .90, .945])), s, .022, "carpaint", "#D3D8D9", k=dirt)
            for x0 in (xb - 1.02, xb, xb + 1.02):
                sheet_on(a, [x0 - .32, x0 + .32], q_of(x0, np.linspace(.42, .76, 3)), s, .027, "art", "#FFFFFF", uv="grille")
            for x0 in np.linspace(xb - 1.5, xb + 1.5, 4):
                for z in (.33, .855):
                    c = hull(np.r_[x0], q_of(np.r_[x0], z), s, .024)[0]
                    a.put(K.lathe([(.018, 0), (.015, .008), (.001, .009)], 5).turn(s * -pi / 2 * -1, 0, 0).move(*c), "rubber", "#8F9698", 0)
    # 转向架：露在裙板底下的轮子和构架
    for xb in ((-8.75, 8.75) if not A_ else (-8.75, 6.6)):
        for e in (-1.25, 1.25):
            rod(a, [(xb + e, -.72, .43), (xb + e, .72, .43)], .07, "rubber", "#5D6164", 8)
            for s in (-1, 1):
                with a.at((xb + e, s * .72, .43), R=K.rot(-s * pi / 2, 0, 0)):
                    a.put(K.lathe([(.14, -.02), (.455, -.02), (.455, .006), (.430, .013), (.424, .13), (.36, .13), (.30, .08), (.12, .10), (.001, .10)], 18), "rubber", "#74706B", 0, smooth=True, occ=.5)
        for s in (-1, 1):
            a.put(cbox(r, xb - 1.65, xb + 1.65, min(s * .92, s * 1.10), max(s * .92, s * 1.10), .34, .56, .04), "rubber", "#4F5457", 0)
    bot = [(-XB, -1.44), (XN, -1.44)] + ([tuple(hull(np.r_[x], np.r_[0.0], -1)[0][:2]) for x in (4.5, 7.0, 9.0, 10.8, 11.8, 12.2, 12.42)] if A_ else [(XB, -1.44)])
    bot = bot + [(x, -y) for x, y in bot[::-1]]
    a.put(K.Piece([(x, y, .30) for x, y in bot[::-1]], [tuple(range(len(bot)))]).box_uv(), "rubber", "#3F4447", 0, occ=.5)
    # 车顶：空调平整罩、通风口、天线、高压线
    for x in ((-7.6, -1.6) if A_ else (-8.6, 8.6)):
        G = [(-2.0, 0), (-1.85, .085), (1.85, .085), (2.0, 0)]
        for y0, y1 in ((-.78, .78),):
            V = [(x + u, y, 3.50 + (h_ if abs(y) < .9 else 0) + (.02 if h_ else 0)) for u, h_ in G for y in (-.98, -.78, .78, .98)]
            V = [(vx, vy, vz if abs(vy) < .9 else 3.36) for vx, vy, vz in V]
            F = [(i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1) for i in range(3) for j in range(3)]
            a.put(K.Piece(V, F, [.4] * 9).box_uv(r), "rubber", "#DDE1E1", 0, smooth=False)
        for e in (-.95, .95):
            a.put(quad((x + e - .62, -.55, 3.612), (x + e + .62, -.55, 3.612), (x + e + .62, .55, 3.612), (x + e - .62, .55, 3.612), R.cell_uv([(0, 0), (1, 0), (1, 1), (0, 1)], ART["vent"], .03)), "art", "#FFFFFF", 0)
    for x in np.arange(-11.0, (1.0 if A_ else 11.2), 2.45):                          # 车顶横缝
        for s in (-1, 1):
            sheet_on(a, [x - .006, x + .006], np.linspace(.86, 1.0, 4), s, .004, "rubber", "#8E979B")
    if A_:
        a.put(cbox(r, .7, 1.25, -.09, .09, 3.58, 3.70, .04), "rubber", "#C9CED0", 0)
    else:                                                                             # 受电弓：单臂，两侧挡风板，收着
        for s in (-1, 1):
            V = [(x, s * .98, z) for x, z in ((2.4, 3.40), (2.9, 3.98), (5.9, 3.98), (6.4, 3.40))]
            W_ = [(x, s * 1.03, z) for x, z in ((2.4, 3.36), (2.9, 3.98), (5.9, 3.98), (6.4, 3.36))]
            a.put(K.Piece(V + W_, SH.orient(V + W_, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]), [0, 0, .5, .5, .5]).box_uv(r), "rubber", "#E3E6E4", 0)
        for y in (-.42, .42):
            for x in (3.4, 5.1):
                a.put(K.lathe([(.05, 3.56), (.08, 3.60), (.045, 3.63), (.075, 3.67), (.04, 3.70), (.04, 3.76)], 9).move(x, y, 0), "rubber", "#D9D5C9", 0, smooth=True)
            bar(a, (3.2, y, 3.78), (5.3, y, 3.78), .06, None, "rubber", DKST)
        rod(a, [(5.1, 0, 3.80), (3.5, 0, 3.90)], .05, "rubber", "#8C9396", 8, True)
        for s in (-1, 1):
            rod(a, [(3.52, s * .05, 3.93), (4.95, s * .25, 4.02)], .026, "rubber", "#8C9396", 6, True)
        rod(a, [(4.95, y, 4.06 - .10 * max(0, abs(y) - .5) / .3) for y in (-.82, -.64, -.48, .48, .64, .82)], .028, "rubber", "#33383B", 6, True)
        rod(a, [(3.2, .55, 3.62), (0, .58, 3.63), (-6, .58, 3.63), (-11.9, .55, 3.62)], .025, "rubber", "#33383B", 5)
    # 平端面：贯通门、全周折棚
    for d in ((-1,) if A_ else (-1, 1)):
        with a.at((0, 0, 0), 0.0 if d > 0 else pi):
            prof = [(c[1], c[0]) for c in BZ]
            ring = [(-w, z) for w, z in prof[:-1]] + [(0.0, 3.60)] + [(w, z) for w, z in prof[:-1]][::-1]
            for i, (x, e, c) in enumerate(((XB, 0.0, "#4A5054"), (XB + .06, .05, "#5A6165"), (XB + .12, .02, "#4A5054"), (XB + .18, .05, "#5A6165"), (12.49, .02, "#4A5054"))):
                sc = lambda e: [(y * (1 - e / 1.7), 1.9 + (z - 1.9) * (1 - e / 1.7)) for y, z in ring]
                if i:
                    V = [(px, *q) for q in sc(pe)] + [(x, *q) for q in sc(e)]
                    m = len(ring)
                    F = SH.orient(V, [(j, j + 1, m + j + 1, m + j) for j in range(m - 1)], (px, 0, 1.6))
                    a.put(K.Piece(V, F).box_uv(), "rubber", c, 0, smooth=False, occ=.5)
                px, pe = x, e
            Q = [(12.49, *q) for q in sc(.02)]
            I_ = [(12.49, y * .86, 1.9 + (z - 1.9) * .86) for y, z in ring]
            m = len(ring)
            F = [(j, j + 1, m + j + 1, m + j) for j in range(m - 1)]
            G = Q + I_
            F = [f if np.cross(A3(*G[f[1]]) - A3(*G[f[0]]), A3(*G[f[2]]) - A3(*G[f[0]]))[0] > 0 else f[::-1] for f in F]
            a.put(K.Piece(G, F).box_uv(), "rubber", "#3C4245", 0)
            V = [(x, y * .86, 1.9 + (z - 1.9) * .86) for x in (12.20, 12.49) for y, z in ring]                 # 折棚里侧
            F = [f[::-1] for f in SH.orient(V, [(j, j + 1, m + j + 1, m + j) for j in range(m - 1)], (12.3, 0, 1.6))]
            a.put(K.Piece(V, F).box_uv(), "rubber", "#33393D", 0, occ=.6)
            a.put(K.Piece([(12.20, y * .86, 1.9 + (z - 1.9) * .86) for y, z in ring][::-1], [tuple(range(m))]).box_uv(), "rubber", "#7D868A", 0, occ=.8)
            a.put(quad((12.21, -.45, 1.22), (12.21, .45, 1.22), (12.21, .45, 3.10), (12.21, -.45, 3.10)).box_uv(), "rubber", "#33393D", 0)
            a.put(quad((XB - .05, 1.40, .20), (12.49, 1.40, .20), (12.49, -1.40, .20), (XB - .05, -1.40, .20)).box_uv(), "rubber", "#33393D", 0)     # 折棚的底，免得影子里漏光
            a.put(cbox(r, 11.9, 12.5, -.16, .16, .72, 1.02, .03, 0.0), "rubber", "#5D6164", 0)
    if A_:
        bullet_nose(a)
    return a


def bullet_nose(a):
    """车头上的东西：驾驶舱大玻璃、侧窗、雨刷、鼻尖的连接器盖缝、灯罩、排障器。"""
    s_ = lambda t: XN + (XT - XN) * t
    r = a.rng
    for s in (-1, 1):
        lo = curve([.195, .24, .33, .43, .47], [.93, .745, .725, .80, .93])
        for off, ins, mat, col, uv in ((.005, 0.0, "rubber", GLASSK, None), (.010, .022, "artglow", "#FFFFFF", "cab")):
            ts = np.unique(np.round(np.r_[np.linspace(.200 + ins * .35, .465 - ins * .35, 8), [t for t in (GX - XN) / (XT - XN) if .205 + ins < t < .46 - ins]], 5))
            C_ = np.r_[GQ[(GQ > .70) & (GQ < .999)], 1.0]                              # 横向就按车体的棱分格，玻璃才贴得住
            m, w_ = len(C_), len(ts)
            V = np.concatenate([hull(np.full(m, s_(t)), np.maximum(C_, min(float(lo(t)) + ins, .985)), s, off) for t in ts])
            F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(w_ - 1) for j in range(m - 1)]
            F = F if s < 0 else [f[::-1] for f in F]
            if uv:                                                                      # 图里上边是车顶一侧，左右对着驾驶台
                w = np.abs(V[:, 1]).max()
                U = np.array(R.cell_uv([(.5 + V[i][1] / w * .48, 1 - (V[i][0] - V[:, 0].min()) / np.ptp(V[:, 0])) for f in F for i in f], ART[uv], .03))
            else:
                U = np.array([(V[i][0], V[i][1]) for f in F for i in f])
            a.put(K.Piece(V, F, None, U), mat, col, 0, smooth=True, occ=.2)
        for off, e, mat, col, uv in ((.005, .0, "rubber", GLASSK, None), (.009, .03, "artglow", "#FFFFFF", "sideL")):      # 驾驶室侧窗
            xs = np.linspace(s_(.13) + e, s_(.225) - e, 4)
            sheet_on(a, xs, lambda x: np.linspace(.565 + e * .25, .70 - e * .25 - .02 * (x - s_(.13)), 4), s, off, mat, col, uv=uv)
        sheet_on(a, np.linspace(s_(.66), s_(.835), 5), lambda x: np.array([.50, .70]), s, .005, "rubber", GLASSK, snap=True)                     # 灯罩
        for t in np.linspace(.88, .985, 4)[:1]:                                         # 鼻尖连接器盖的缝
            for q0, q1 in ((.10, .96),):
                sheet_on(a, [s_(t) - .008, s_(t) + .008], np.linspace(q0, q1, 8), s, .004, "rubber", "#8E979B")
        rod(a, [hull(np.r_[s_(.455)], np.r_[.985], s, .02)[0], hull(np.r_[s_(.36)], np.r_[.93], s, .03)[0], hull(np.r_[s_(.27)], np.r_[.90], s, .025)[0]], .012, "rubber", "#15191C", 4)
    V = hull(np.full(15, XT), np.linspace(0, 1, 15), -1)
    ring = np.concatenate([V, hull(np.full(15, XT), np.linspace(0, 1, 15), 1)[::-1][1:]])
    c = ring.mean(0) + [.10, 0, 0]
    m = len(ring)
    G = [tuple(q) for q in ring] + [tuple(c + (q - c) * [.35, .62, .62]) for q in ring] + [tuple(c)]
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [(m + j, m + (j + 1) % m, 2 * m) for j in range(m)]
    F = [f if np.cross(A3(*G[f[1]]) - A3(*G[f[0]]), A3(*G[f[2]]) - A3(*G[f[0]]))[0] > 0 else f[::-1] for f in F]
    a.put(K.Piece(G, F, None, np.array([(G[i][1], .6 + G[i][2] * .8) for f in F for i in f])), "carpaint", PEARL, 0, smooth=True, occ=.3)


def bullets(coll, p, kind):
    settle(bullet(kind), coll, p, dist=.75, floor=True, sharp=46)
    n = "Bullet" + kind
    put_col(coll, n, 1, p, -12.5, 8.0 if kind == "A" else 12.5, -1.70, 1.70, .15, 3.6)
    if kind == "A":
        put_col(coll, n, 2, p, 8.0, 12.4, -1.3, 1.3, .2, 2.0)
        s_ = lambda t: XN + (XT - XN) * t
        for name, mat, t0, t1, q0, q1 in (("BulletHead", "head", .675, .765, .525, .675), ("BulletTail", "tail", .775, .825, .525, .665)):
            a = T.Asm(name, 1510)
            for s in (-1, 1):
                sheet_on(a, np.linspace(s_(t0), s_(t1), 3), lambda x: np.array([q0, q1]), s, .010, mat, "#FFFFFF", snap=True)
            ob = finish(a, coll, p, occ=None)
            ob["of"] = "BulletA"
    for i, x in enumerate((-11.15, 1.75) if kind == "A" else (-11.15, 11.15)):
        for s in (-1, 1):
            mark(coll, "door_%s_%d" % (n, 2 * i + (s > 0)), (p[0] + x, p[1] + s * 1.72, p[2] + 1.2), 0.0 if s < 0 else pi, of=n)


# ============================================================================ 接触网支柱
def insulator(a, p, d, n=5, r=.062, ln=.34, col="#E7E1D3"):
    """一串瓷瓶，沿 d 方向。"""
    prof = [(.022, 0)]
    for i in range(n):
        z = ln * (i + .5) / n
        prof += [(.026, z - ln / n * .28), (r, z), (.026, z + ln / n * .20)]
    prof += [(.022, ln)]
    a.put(K.lathe(prof, 8).turn(K.frame(A3(*d), (.31, .17, 1.0))[:, [1, 2, 0]]).move(*p), "rubber", col, .02, smooth=True, occ=.5)


def clampband(a, x, y, z, rr, w=.05):
    a.put(K.lathe([(rr + .002, -w), (rr + .014, -w), (rr + .014, w), (rr + .002, w)], 12).move(x, y, z), "rubber", DKST, 0, smooth=False)
    for s in (-1, 1):
        a.put(cbox(a.rng, x + s * (rr + .03) - .03, x + s * (rr + .03) + .03, y - .018, y + .018, z - w * .8, z + w * .8, .006, .001), "rubber", DKST, 0)


def bracket(a, post, side, yw, zc, zm, col="#A9B0B2"):
    """可动腕臂：两只瓷瓶、斜撑管、水平管、定位器。post=(x, y) 柱上的点，side 往哪边伸，yw 线的横距，zc 导线高，zm 承力索高。返回两个挂线点。"""
    x, y = post
    d = side
    a0, a1 = A3(x, y + d * .10, zc + .55), A3(x, y + d * .10, zm + .30)
    insulator(a, a0, (0, d, .62), ln=.36)
    insulator(a, a1, (0, d, 0), ln=.36)
    q0, q1 = a0 + unit(A3(0, d, .62)) * .36, a1 + A3(0, d * .36, 0)
    tip = A3(x, yw, zm + .02)
    rod(a, [q0, tip + A3(0, d * .10, .06)], .030, "rubber", col, 9, True)
    rod(a, [q1, A3(x, yw - d * .12, zm + .30)], .024, "rubber", col, 8, True)
    k = q0 + (tip - q0) * .30
    rod(a, [k, A3(x, yw + d * .55, zc + .50)], .022, "rubber", col, 8, True)                   # 定位管
    rod(a, [A3(x, yw + d * .55, zc + .50), A3(x, yw + d * .42, zc + .16), A3(x, yw, zc + .03)], .013, "rubber", "#8C9396", 6, True)
    a.put(cbox(a.rng, x - .05, x + .05, yw - .035, yw + .035, zm - .03, zm + .05, .012, .001), "rubber", DKST, 0)
    a.put(cbox(a.rng, x - .04, x + .04, yw - .016, yw + .016, zc, zc + .06, .006, .001), "rubber", "#B98A4A", 0)
    rod(a, [A3(x, yw - d * .12, zm + .30), tip], .012, "rubber", "#8C9396", 5)
    for c in (a0, a1):
        a.put(cbox(a.rng, x - .05, x + .05, min(c[1] - d * .10, c[1] + d * .02), max(c[1] - d * .10, c[1] + d * .02), c[2] - .07, c[2] + .07, .012, .001), "rubber", DKST, 0)
    return (x, yw, zc), (x, yw, zm)


def pole_tube(a, x, y, z0, z1, r0, r1, col="#A3AAAC"):
    zs = np.linspace(z0, z1, 7)
    a.put(K.lathe([(r0 + (r1 - r0) * i / 6, z) for i, z in enumerate(zs)] + [(r1 * .6, z1 + .03), (.001, z1 + .04)], 14).move(x, y, 0), "rubber", col, 0, k=np.repeat(np.r_[.86, .95, np.ones(5), 1, 1], 14), smooth=True, occ=.6)


def mastS(coll, p):
    """新干线高架的门形架：两根钢管柱立在防音墙里侧，上面一道桁架梁，梁上垂下吊柱，各挂一套腕臂；外侧横担挂馈线。"""
    a = T.Asm("MastS", 1521)
    r, Y, zb = a.rng, 5.0, 7.35
    wires = []
    for s in (-1, 1):
        a.put(cbox(r, -.34, .34, s * Y - .30, s * Y + .30, -.02, .10, .03), "con", "#BDB9AD", 0)
        a.put(cbox(r, -.27, .27, s * Y - .24, s * Y + .24, .10, .135, .01), "rubber", "#8F9698", 0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.put(K.lathe([(.030, .135), (.030, .165), (.016, .168), (.016, .23), (.001, .232)], 6).move(sx * .20, s * Y + sy * .17, 0), "rubber", "#7B8183", 0)
        for g in np.arange(4) * TAU / 4 + pi / 4:                                       # 柱脚加劲板
            c, d = A3(cos(g), sin(g), 0), A3(-sin(g), cos(g), 0) * .008
            V = [c * .13 + A3(0, s * Y, .135), c * .27 + A3(0, s * Y, .135), c * .13 + A3(0, s * Y, .42)]
            a.put(K.Piece([v + e for e in (d, -d) for v in V], SH.orient([v + e for e in (d, -d) for v in V], [(0, 1, 2), (3, 4, 5), (1, 2, 5, 4)]), [0, 0, .5]).box_uv(r), "rubber", "#8F9698", 0)
        pole_tube(a, 0, s * Y, .13, 8.35, .140, .115)
        for z in (zb, zb + .62):
            clampband(a, 0, s * Y, z, .122)
        # 外侧横担：馈线和回流线
        beam(a, (0, s * (Y - .20), 8.05), (0, s * (Y + .95), 8.05), .09, .09, "rubber", "#A3AAAC", bevel=.01, warp=0, chip=0)
        rod(a, [(0, s * (Y + .10), 7.60), (0, s * (Y + .70), 8.02)], .022, "rubber", "#8C9396", 6)
        for y, z, role in ((s * (Y + .85), 8.095, "feeder"), (s * (Y + .30), 8.095, "return")):
            insulator(a, (0, y, z), (0, 0, 1), n=4 if role == "feeder" else 2, ln=.30 if role == "feeder" else .16, r=.07)
            wires.append(((0, y, z + (.31 if role == "feeder" else .17)), role, s))
    # 桁架梁：四根弦杆、腹杆
    for x in (-.17, .17):
        for z in (zb, zb + .62):
            rod(a, [(x, -Y, z), (x, 0, z + .03), (x, Y, z)], .038, "rubber", "#A3AAAC", 7, True)
    n = 12
    for i in range(n):
        y0, y1 = -Y + .22 + (2 * Y - .44) * i / n, -Y + .22 + (2 * Y - .44) * (i + 1) / n
        up = i % 2 == 0
        for x in (-.17, .17):
            rod(a, [(x, y0, zb if up else zb + .62), (x, y1, zb + .62 if up else zb)], .018, "rubber", "#98A0A3", 4)
        for z in (zb, zb + .62):
            rod(a, [(-.17, y0, z), (.17, y1 if up else y0, z)], .015, "rubber", "#98A0A3", 4)
    # 两套腕臂，吊柱从梁上垂下来
    for s in (-1, 1):
        yp = s * 3.75
        pole_tube(a, 0, yp, 5.35, zb + .70, .062, .062)
        for z in (zb, zb + .62):
            a.put(cbox(r, -.21, .21, yp - .085, yp + .085, z - .055, z + .055, .012, .001), "rubber", DKST, 0)
        c, m = bracket(a, (0, yp), -s, s * TC, RT + 5.0, RT + 5.95)
        wires += [(c, "contact", s), (m, "messenger", s)]
    # 号牌
    q = Pl((-.150, 0, 2.05), (0, -1, 0), (0, 0, -1), (-1, 0, 0))
    a.put(box(-.150, -.138, Y - .17, Y + .17, 1.88, 2.05, "", .3), "rubber", "#A9AEB0", 0)
    art(a, "pno", q, -Y - .16, -Y + .16, .005, .165, .003)
    settle(a, coll, p, dist=.6, lift=0.0)
    for i, (c, role, s) in enumerate(wires):
        mark(coll, "wire_MastS_%d" % (i + 1), tuple(np.add(p, c)), 0.0, of="MastS", role=role, side=s)
    for i, s in enumerate((-1, 1)):
        put_col(coll, "MastS", i + 1, p, -.16, .16, s * Y - .16, s * Y + .16, -.1, 8.3)


def mastK(coll, p):
    """富士急单线：一根水泥电杆立在 y=+2.6，伸一只腕臂到线路中心；杆顶横担挂馈线。z=0 是道床外的地面，轨面 +0.25。"""
    a = T.Asm("MastK", 1531)
    r, y = a.rng, 2.6
    zs = np.array([-1.6, -.05, .4, 2.0, 4.0, 6.0, 8.0, 8.7])
    a.put(K.lathe([(.185 - .0068 * z, z) for z in zs] + [(.10, 8.73), (.001, 8.75)], 14, r, .003).move(0, y, 0), "con", "#C3BFB4", 0, k=np.repeat(np.r_[.80, .80, .90, 1, 1, 1, .97, .95, 1, 1], 14), smooth=True, occ=.6)
    f = Pl((0, y - .180, 8.4), (1, 0, 0), (0, 0, -1), (0, -1, 0), None, "#C3BFB4")
    for i in range(6):                                                                  # 黄黑护套
        a.put(K.lathe([(.192, .35 + i * .26), (.190, .35 + (i + 1) * .26)], 14).move(0, y, 0), "rubber", ("#E1B045", "#3F4144")[i % 2], .02, smooth=True)
    for z in (5.55, 6.72):
        clampband(a, 0, y, z, .150)
    c, m = bracket(a, (0, y - .10), -1, 0.0, .25 + 5.0, .25 + 5.90)
    wires = [(c, "contact"), (m, "messenger")]
    beam(a, (0, y - .75, 8.15), (0, y + .75, 8.15), .085, .085, "rubber", "#A3AAAC", bevel=.01, warp=0, chip=0)
    for e in (-1, 1):
        rod(a, [(0, y + e * .12, 7.70), (0, y + e * .50, 8.11)], .020, "rubber", "#8C9396", 6)
        insulator(a, (0, y + e * .62, 8.19), (0, 0, 1), n=4, ln=.28, r=.065)
        wires.append(((0, y + e * .62, 8.48), "feeder"))
    clampband(a, 0, y, 8.15, .132)
    rod(a, [(.12, y + .10, 8.0), (.15, y + .11, 6.0), (.16, y + .12, 3.0), (.18, y + .13, -.2)], .016, "rubber", "#6C706E", 5)          # 接地线
    for i in range(9):                                                                  # 脚钉
        z, s = 2.6 + i * .45, 1 if i % 2 else -1
        bar(a, (s * .13, y, z), (s * .30, y, z + .012), .020, None, "rubber", "#8E8F8B")
    q = Pl((0, y - .192, 2.62), (1, 0, 0), (0, 0, -1), (0, -1, 0))
    a.put(box(-.15, .15, y - .192, y - .178, 2.46, 2.62, "k", .3), "rubber", "#A9AEB0", 0)
    art(a, "pno", q, -.14, .14, .01, .15, .004)
    for _ in range(4):
        tuft(a, (r.uniform(-.25, .25), y + r.choice((-1, 1)) * .24, -.02), r.uniform(.14, .30), 7)
    settle(a, coll, p, dist=.6, floor=False)
    for i, (c, role) in enumerate(wires):
        mark(coll, "wire_MastK_%d" % (i + 1), tuple(np.add(p, c)), 0.0, of="MastK", role=role)
    put_col(coll, "MastK", 1, p, -.18, .18, y - .18, y + .18, -.5, 8.6)


# ============================================================================ 入口
def main():
    dry, only = os.environ.get("M13_DRY"), [q for q in os.environ.get("M13_ONLY", "").split(",") if q]
    K.stage(floor="#6BAC27" if SHOT else None)
    mats()
    coll = K.ensure_coll("AST_M13_kways")
    print("【kways】", flush=True)
    for n, (fn, p) in PARTS.items():
        if not only or n in only:
            fn(coll, p)
    R.report(coll)
    if not dry and not only:
        st = X.export("kways", coll, os.environ.get("M13_OUT"))
        print("【kways】三角 %d，bin %.2f MB" % (st["tris"], st["bytes"] / 1e6), flush=True)
        if st["tris"] > 160000 or st["bytes"] > 5e6:
            raise SystemExit("超出面数或体积上限")
    if SHOT:
        shots(coll)


def shots(coll):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    portals = any(o.name.startswith("Portal") for o in coll.objects)
    bpy.data.objects["STAGE_Floor"].location.z = 0.0 if portals else -7.0         # 隧道口要看地面，高架要看底下：分两次出图

    def copy(name, loc, yaw=0.0):
        if name in bpy.data.objects:
            ob = bpy.data.objects[name].copy()
            ob.location, ob.rotation_euler = loc, (0, 0, yaw)
            coll.objects.link(ob)
    for i in range(-2, 3):                                                          # 拼几节看接缝
        copy("Deck", (i * L, 100, 0))
        copy("DeckS", (i * L, 130, 0))
        copy("DeckFar", (i * L, 160, 0))
        copy("DeckSFar", (i * L, 190, 0))
    for i in (-1, 1):
        copy("Pier", (i * 15.0, 100, -2.0))
        copy("Pier", (i * 15.0, 130, -2.0))
    only = [q for q in os.environ.get("M13_VIEWS", "").split(",") if q]
    for name, need, eye, look, lens, res in VIEWS:
        if (not only or name in only) and need in bpy.data.objects:
            K.shoot(os.path.join(SHOT, "kways_%s.png" % name), eye, look, lens, res, 12)


PARTS = {"Deck": (deck, (0, 0, 0)), "DeckS": (deckS, (0, 16, 0)), "DeckFar": (deck_far, (0, 32, 0)), "DeckSFar": (lambda c, p: deck_far(c, p, True), (0, 48, 0)), "Pier": (pier, (20, 0, 0)), "PierFar": (pier_far, (26, 0, 0)),
         "PortalS": (lambda c, p: portal(c, p, "PortalS", 7.0, 5.2, 3.0, "old", 1451, (1.8, 6.0, 10.2)), (50, 0, 0)), "PortalM": (lambda c, p: portal(c, p, "PortalM", 9.2, 6.1, 3.2, "stone", 1461), (50, 32, 0)),
         "PortalL": (lambda c, p: portal(c, p, "PortalL", 12.0, 6.5, 3.4, "new", 1471), (50, 68, 0)),
         "PortalR": (portalR, (50, 106, 0)), "BulletA": (lambda c, p: bullets(c, p, "A"), (0, -16, 0)), "BulletM": (lambda c, p: bullets(c, p, "M"), (0, -24, 0)), "MastS": (mastS, (-20, 0, 0)), "MastK": (mastK, (-20, 16, 0))}
VIEWS = [("pR", "PortalR", (27.0, 99.0, 3.2), (48, 106.4, 3.6), 24, (1300, 850)), ("pR_side", "PortalR", (38.0, 88.0, 3.0), (46, 101, 3.2), 26, (1300, 850)), ("bA", "BulletA", (18.5, -26.0, 2.2), (6.0, -16, 1.6), 34, (1300, 750)), ("bA_side", "BulletA", (2, -44, 2.6), (1, -16, 1.8), 36, (1500, 560)), ("bA_nose", "BulletA", (20.5, -18.4, 1.7), (9, -16, 1.4), 34, (1200, 850)),
         ("bA_win", "BulletA", (-6.0, -20.2, 1.9), (-9.6, -17.0, 1.8), 30, (1300, 850)), ("bM", "BulletM", (14.5, -32.5, 5.2), (3, -24, 2.4), 32, (1300, 800)), ("mS", "MastS", (-27.0, -6.5, 1.7), (-20, 0, 5.2), 24, (1100, 950)), ("mS_arm", "MastS", (-22.6, -.6, 5.0), (-20, -3.0, 6.2), 30, (1200, 850)), ("mK", "MastK", (-25.0, 11.5, 1.7), (-20, 17.4, 4.6), 26, (900, 1100)),
         ("pS", "PortalS", (36.5, -2.6, 1.9), (50, .4, 3.2), 26, (1300, 850)), ("pS_near", "PortalS", (45.6, -1.6, 1.6), (51, 1.2, 2.6), 22, (1300, 850)), ("pS_wing", "PortalS", (45.5, 2.6, 1.6), (47.0, 7.4, 2.0), 28, (1300, 850)), ("pS_in", "PortalS", (49.2, .8, 1.6), (58, -.8, 2.2), 20, (1200, 850)),
         ("pM", "PortalM", (34.0, 28.6, 2.0), (50, 32.4, 3.6), 26, (1300, 850)), ("pM_near", "PortalM", (45.0, 30.4, 1.6), (50.5, 34.5, 3.4), 24, (1300, 850)), ("pL", "PortalL", (31.0, 64.0, 2.2), (50, 68.4, 3.6), 24, (1300, 850)), ("pS_top", "PortalS", (38, -12, 14), (50, 0, 3), 32, (1300, 850)),
         ("deck_walk", "Deck", (-6.0, 103.9, 1.6), (6, 100.6, .4), 26, (1300, 850)), ("deck_wall", "Deck", (2.0, 102.6, 1.5), (4.6, 105.3, .45), 30, (1300, 850)), ("deck_out", "Deck", (-3.0, 114.5, .8), (4.5, 105.0, -.6), 34, (1300, 850)), ("deck_under", "Deck", (-5.0, 109.0, -5.0), (5, 102.0, -1.4), 28, (1300, 850)),
         ("deckS_walk", "DeckS", (-6.0, 130.0, 1.8), (6, 131.6, .4), 24, (1300, 850)), ("deckS_track", "DeckS", (3.5, 133.8, 1.3), (5.6, 131.8, .15), 30, (1300, 850)), ("deckS_out", "DeckS", (-4.0, 144.0, 3.2), (4.5, 134.0, -.2), 34, (1300, 850)), ("deckS_top", "DeckS", (-5, 119, 11), (4, 130, 0), 34, (1300, 850)),
         ("pier", "Pier", (23.5, 90.5, -5.4), (15.0, 100, -3.6), 30, (1000, 1000)), ("pier_cap", "Pier", (19.5, 95.5, -2.6), (15.0, 99.5, -2.8), 30, (1200, 900)), ("far", "DeckFar", (-30, 145, 6), (10, 170, -1), 34, (1300, 700)),
         ("deck_top", "Deck", (-8, 86, 13), (3, 100, 0), 34, (1300, 850))]

if __name__ == "__main__":
    main()
