"""《风过青湾》M13 以水和岩石为主的真实景点：忍野八海 oshino + oshino2、白糸ノ滝 shiraito、音止の滝 otodome、鳴沢氷穴 hyoketsu，各带一个 _far 远景包。

oshino2 和 oshino 是同一个场地原点的两个包（一个包装不下），页面叠着画，远景共用 oshino_far；改了一个要两个一起建，M13_CHECK=1 会查它俩有没有互相穿插。
白糸ノ滝和音止の滝共用「崖上的水和绿」那一段：水是 FALL_ 网格，画法写在顶点色里（见 roam/falls.js 开头）；灌木、蕨、苔垫、石头只存一份原型 CLUMP_，位置在 BED_ 的 at 里。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python m13_waters.py -- oshino oshino_far

坐标：Z 朝上、米；场地原点在正中地面，游客从 −Y 来。小件、材质、石头、铺地的做法都用 m8_bath（及它带进来的 m7_rooms、m5_town、m5_pagoda、m4_stonehouse）现成的。
调试：M13_SHOT=<目录> 出检查图（和网页一样只画正面）；M13_VIEWS=a,b 只出这几张；M13_CHECK=1 沿主要路线走一遍，查可站面、碰撞、头顶和漏缝；M13_DRAFT=1 不烘遮蔽、不导出，只看形；M13_OUT=<目录> 导出到别处（先在那里查通过，再写进 assets）。

尺寸依据
  查到的：
    白糸ノ滝  高约 20 m；崖宽 国交省资料 120 m、多数观光资料 150 m；水从白糸溶岩层末端的层间涌出；瀑潭有步道可到。
              https://www.mlit.go.jp/river/kankyo/main/kankyou/machizukuri/natunomizube/pdf/85-060.pdf  https://www.pref.shizuoka.jp/kurashikankyo/shizenkankyo/mizu_miyako/1002389/1012436.html  https://rurubu.jp/andmore/spot/80022229
    音止の滝  落差约 25 m（静冈县「水紀行」），宽约 5 m（只有一处观光资料）；在白糸ノ滝东侧、芝川本流；观瀑台在崖顶、正对瀑布，下不到潭边。
              https://www.pref.shizuoka.jp/kurashikankyo/shizenkankyo/mizu_miyako/1002389/1012436.html  https://rurubu.jp/andmore/spot/80022259
    鳴沢氷穴  竖穴型熔岩洞，总长 153 m，最深地下 21 m，环形路线，最低处天井 0.91 m，下行 91 级、上行 101 级；左右冰墙的「氷の間」、冰柱。
              https://www.mlit.go.jp/tagengo-db/en/R1-00156.html  https://www.yamanashi-kankou.jp/kankou/spot/p1_4854.html  https://kids.rurubu.jp/article/99888/
    忍野八海  八池名称与编号次序（出口、お釜、底抜、銚子、湧、濁、鏡、菖蒲）；中池是后来挖的，不算八海；銚子池形如酒铫。
              https://www.mlit.go.jp/tagengo-db/R1-00160.html  https://www.mlit.go.jp/tagengo-db/common/001637126.pdf
  看照片量的（Wikimedia Commons：Oshino-Hakkai-Nakaike、Naka Pond Oshino、Oshino Hakkai 01–08、Oshino6874/6878、231028 …-ike 各张；Shiraito Falls (Shizuoka) zenkei-3、Fujinomiya Shiraito-Wasserfall 01–30；Narusawa-Hyoketsu-entrance、Stairs and passage…、Icicle in Narusawa Ice Cave）：
    茅葺屋的比例与屋脊样式、水车、圆木栏杆、护岸熔岩石、木桥；瀑布主瀑与细流的左右位置、出水层高（约崖高的 0.6–0.75）；氷穴售票小屋、下坑石阶、冰柱与冰块墙的木架。
  看小红书照片估的（2026-12）：
    白糸ノ滝  崖面七成是青苔、蕨和灌木，细流从高低不一的几道岩层线渗出来；音止の滝左边护坡上的两层茶屋、水边的混凝土挡墙、左右几道细流；忍野八海的「忍野八海展望台」（一层平顶、屋顶是平台）、中池边的大水车和小屋顶木箱、水上茅亭、池边木台、摊子、名水竹筒。茶屋、摊子的店名是虚构的。
  推测的：
    各池的直径与水深（没查到可靠数字），池间距离按相对方位压缩到约三成；崖壁弧线长约 145 m、展宽约 96 m；氷穴只做竖坑、隧道和一间冰室，合计长 18.5 m，净高 1.95 m 以上（实物有 0.91 m 的低处，人物走不过去）。
"""
import importlib.util
import itertools
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m8_bath", S + "/m8_bath.py")
BA = importlib.util.module_from_spec(spec)
sys.modules["m8_bath"] = BA
spec.loader.exec_module(BA)
R, T, K, X, PG = BA.R, BA.T, BA.K, BA.X, BA.PG
SH = PG.SH

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
mix, nz, ss, sdf, arr2 = BA.mix, BA.nz, BA.ss, BA.sdf, BA.arr2
PRE = "TEX_M13_Waters_"
SHOT, DRAFT = os.environ.get("M13_SHOT", ""), bool(os.environ.get("M13_DRAFT"))
UP = A3(0, 0, 1)
SIDES = (-1, 1)


# ============================================================================ 贴图
def tex_grass():
    """草地：一格 4 m。软晕打底，短叶形笔朝一个方向倒，间或几笔亮的、几片宽叶。颜色对着网页地形的草绿（线性约 .110 .380 .030）。"""
    def paint():
        p = K.Painter(PRE + "Grass", 1024, 4.0, "#5DA630", seed=1301)
        g = ["#61AA33", "#579F2D", "#6AB23A", "#51962B", "#73B940"]
        p.strokes(160, (.8, 1.9), (.4, .9), g, ang=(.7, .4), brush="wash", alpha=.85, brk=(.3, .7))
        p.strokes(5200, (.12, .30), (.030, .065), g, ang=(.9, .5), brush="leaf", grain=.06, jit=.03, brk=(.2, .8))
        p.strokes(1100, (.10, .26), (.018, .036), ["#8CC852", "#82C04A", "#98CE5C"], ang=(.9, .5), brush="leaf", brk=(.7, 1))
        p.strokes(1000, (.10, .24), (.016, .032), ["#458628", "#3F7C27", "#4C8E2C"], ang=(.9, .5), brush="leaf", brk=(0, .3))
        p.strokes(130, (.05, .10), (.030, .055), ["#7DBB48", "#5C9F34", "#A9C763"], ang=(0, 2), brush="leaf", brk=(.3, .9))
        return p.render()
    return K.tex(PRE + "Grass", paint)


def tex_lava():
    """熔岩：一格 3 m。比庭石那张更粗更黑：竖向的大块冷灰，气孔成片，裂缝口发亮。中性，颜色由顶点色给。"""
    def paint():
        p, r = K.Painter(PRE + "Lava", 1024, 3.0, "#9C9A96", seed=1302), np.random.default_rng(132)
        t = ["#A6A49E", "#95948F", "#8A8A88", "#A09B92", "#999C9C", "#ACA9A2"]
        p.strokes(70, (.8, 1.8), (.4, .9), t, ang=(pi / 2, .45), brush="wash", alpha=.9, brk=(.15, .85))
        p.strokes(520, (.25, .75), (.08, .22), t, ang=(pi / 2, .30), brush="flat", grain=.12, jit=.03, brk=(.1, .9))
        p.strokes(560, (.12, .40), (.04, .11), t + ["#7C7D7D", "#BAB7AE"], ang=(pi / 2, .5), brush="dry", grain=.14, jit=.03, brk=(.05, .95))
        p.strokes(230, (.15, .50), (.010, .028), ["#6A6C6E", "#737373"], ang=(pi / 2, .35), brush="leaf", brk=(0, .2))
        p.strokes(150, (.10, .32), (.012, .030), ["#C6C2B8", "#CDC9BE"], ang=(pi / 2, .5), brush="leaf", brk=(.75, 1))
        p.strokes(1500, (.012, .040), (.010, .028), ["#6E6F70", "#767674", "#63666A"], ang=(0, 2), brush="dab", brk=(0, .3))
        p.strokes(260, (.014, .040), (.012, .030), ["#C3C2B4", "#B9BDA8"], ang=(0, 2), brush="dab", brk=(.6, 1))
        return p.render()
    return K.tex(PRE + "Lava", paint)


def tex_basalt():
    """洞里的玄武熔岩：一格 2.4 m，u 顺着隧道走。短而钝的块面拼出剥落的棱面，一组组横着的绳状流纹（一道影、一道亮），气孔成片。中性偏冷，深浅交给顶点色。"""
    def paint():
        p, r = K.Painter(PRE + "Basalt", 1024, 2.4, "#959A9F", seed=1306), np.random.default_rng(136)
        t = ["#9FA4A9", "#8B9095", "#A6AAAE", "#81868C", "#979B9F"]
        p.strokes(70, (.5, 1.1), (.3, .7), t, ang=(0, 1.2), brush="wash", alpha=.9, brk=(.2, .8))
        p.strokes(420, (.09, .22), (.08, .17), t, ang=(.2, 1.3), brush="flat", grain=.05, jit=.03, brk=(.1, .9))                   # 块面
        p.strokes(520, (.045, .12), (.035, .085), t + ["#757A80", "#B1B5B8"], ang=(.3, 1.3), brush="flat", grain=.04, jit=.03, brk=(.05, .95))
        p.strokes(150, (.04, .10), (.018, .036), ["#C2C7CB", "#B9BEC3"], ang=(.2, 1.2), brush="flat", grain=.02, brk=(.8, 1))      # 磕出来的亮棱
        for _ in range(9):                                                                                                       # 绳状流纹：几道并排的弧，中间往前拱；粗细、长短、间距都不齐，断断续续
            c, L, n, bow = r.uniform(0, 2.4, 2), r.uniform(.30, .60), int(r.integers(3, 6)), r.uniform(.04, .12)
            y = 0.0
            for k in range(n):
                y, Lk = y + r.uniform(.035, .075), L * r.uniform(.6, 1.05)
                for q in np.linspace(-.5, .5, 8):
                    if r.random() < .16:
                        continue
                    o = c + [q * Lk + r.normal(0, .006), y + bow * (1 - 4 * q * q) + r.normal(0, .004)]
                    a = math.atan2(-8 * bow * q, Lk) + r.normal(0, .08)
                    p.strokes(1, (Lk / 6.6,) * 2, (.014, .030), ["#777C82", "#7F848A"], xy=[o - (0, .014)], ang=(a, 0), brush="flat", grain=.04, brk=(.05, .25), flip=False)
                    p.strokes(1, (Lk / 7.0,) * 2, (.012, .024), ["#A7ACB1", "#9FA4A9"], xy=[o + (0, .005)], ang=(a, 0), brush="flat", grain=.04, brk=(.6, .9), flip=False)
        p.strokes(1500, (.008, .024), (.007, .020), ["#5F646A", "#696E74", "#585D63"], ang=(0, 2), brush="dab", brk=(0, .2))        # 气孔
        p.strokes(500, (.006, .014), (.006, .012), ["#BFC4C8"], ang=(0, 2), brush="dab", brk=(.8, 1))
        return p.render()
    return K.tex(PRE + "Basalt", paint)


def tex_conglo():
    """砾岩：一格 3.2 m。土褐的胶结层里挤满大小卵石，每颗一笔影、一笔石、一两笔亮，石头之间留着细砂。"""
    def paint():
        p, r = K.Painter(PRE + "Conglo", 1024, 3.2, "#8C7F6D", seed=1305), np.random.default_rng(135)
        t = ["#94876F", "#857864", "#7D7262", "#998C78"]
        p.strokes(80, (.8, 1.8), (.3, .8), t, ang=(.1, .4), brush="wash", alpha=.9, brk=(.2, .7))
        p.strokes(900, (.06, .20), (.012, .035), t + ["#6E6455"], ang=(.1, .6), brush="dry", grain=.12, jit=.03, brk=(.05, .7))
        c3 = np.array([K.srgb(c) for c in ("#A89E8C", "#8F8778", "#B5AB98", "#7C7871", "#9C8A74", "#86807A", "#A3917C", "#6F6C69")])
        for n, a, b in ((1500, .022, .05), (620, .05, .10), (210, .10, .19), (46, .19, .32)):
            q, L = r.uniform(0, 3.2, (n, 2)), r.uniform(a, b, n)
            for i in range(n):
                w, th, c = L[i] * r.uniform(.58, .85), r.normal(0, .5), c3[r.integers(8)] * r.normal(1, .05)
                o = L[i] * .07
                p.strokes(1, (L[i] * 1.22,) * 2, (w * 1.28,) * 2, ["#4E463B"], xy=[q[i] + (o * .5, -o)], ang=(th, 0), brush="dab", brk=(0, .08))
                p.strokes(1, (L[i],) * 2, (w,) * 2, None, rgb=c[None], xy=q[i:i + 1], ang=(th, 0), brush="dab", brk=(.25, .65))
                if L[i] > .05:
                    for _ in range(2 if L[i] < .12 else 4):
                        d = r.normal(0, .16, 2) * L[i] + (-.04 * L[i], w * .14)
                        p.strokes(1, (L[i] * r.uniform(.25, .5),) * 2, (w * r.uniform(.12, .26),) * 2, None, rgb=np.clip(c[None] * r.uniform(1.04, 1.18), 0, 1), xy=[q[i] + d], ang=(th + r.normal(0, .2), 0), brush="flat" if L[i] > .1 else "leaf", brk=(.7, 1))
                    p.strokes(1, (L[i] * .55,) * 2, (w * .16,) * 2, None, rgb=np.clip(c[None] * .80, 0, 1), xy=[q[i] - (0, w * .28)], ang=(th, 0), brush="leaf", brk=(0, .2))
        return p.render()
    return K.tex(PRE + "Conglo", paint)


def tex_earth():
    """踩实的土路：一格 2.4 m。暖灰的软晕、顺着走向的拖痕，零散小石子（一笔影、一笔石、一笔亮），几根草屑。"""
    def paint():
        p, r = K.Painter(PRE + "Earth", 1024, 2.4, "#B4A489", seed=1304), np.random.default_rng(134)
        t = ["#BBAB90", "#AD9D82", "#B7A68A", "#A5967D", "#C2B398"]
        p.strokes(90, (.6, 1.5), (.25, .7), t, ang=(.2, .7), brush="wash", alpha=.9, brk=(.25, .75))
        p.strokes(380, (.20, .60), (.03, .10), t, ang=(.15, .5), brush="dry", grain=.08, jit=.02, brk=(.2, .85))
        p.strokes(240, (.10, .32), (.010, .024), ["#CBBDA2", "#D2C5AC"], ang=(.2, .6), brush="leaf", brk=(.7, 1))
        p.strokes(200, (.10, .30), (.010, .022), ["#948670", "#8C7F6B"], ang=(.2, .7), brush="leaf", brk=(0, .25))
        c3 = np.array([K.srgb(c) for c in ("#A9A294", "#C0B9A9", "#8F897D", "#CFC7B4", "#A08F78")])
        for n, a, b in ((620, .012, .028), (150, .030, .060)):
            q, L = r.uniform(0, 2.4, (n, 2)), r.uniform(a, b, n)
            for i in range(n):
                w, th, c = L[i] * r.uniform(.6, .85), r.uniform(0, 3), c3[r.integers(5)] * r.normal(1, .04)
                p.strokes(1, (L[i] * 1.25,) * 2, (w * 1.3,) * 2, ["#83765F"], xy=[q[i] + (.004, -.006)], ang=(th, 0), brush="dab", brk=(0, .1))
                p.strokes(1, (L[i],) * 2, (w,) * 2, None, rgb=c[None], xy=q[i:i + 1], ang=(th, 0), brush="dab", brk=(.3, .7))
                p.strokes(1, (L[i] * .5,) * 2, (w * .35,) * 2, None, rgb=np.clip(c[None] * 1.14, 0, 1), xy=[q[i] + (-.002, w * .16)], ang=(th * .2, 0), brush="leaf", brk=(.8, 1))
        p.strokes(70, (.05, .12), (.004, .008), ["#8E9A56", "#A59A62", "#7C8A4A"], ang=(0, 2), brush="line", brk=(.4, .8))
        return p.render()
    return K.tex(PRE + "Earth", paint)


def tex_ice():
    """冰：一格 1.6 m。很浅的蓝，斜着几片白的反光面，里头淡淡的蓝裂纹和气泡。"""
    def paint():
        p = K.Painter(PRE + "Ice", 1024, 1.6, "#C4E0EC", seed=1303)
        t = ["#CBE5EF", "#BAD9E8", "#D3EAF2", "#AFD2E4", "#C2DEEB"]
        p.strokes(70, (.4, 1.0), (.2, .5), t, ang=(1.1, .5), brush="wash", alpha=.9, brk=(.3, .8))
        p.strokes(120, (.18, .55), (.05, .16), t, ang=(1.1, .35), brush="flat", grain=.03, jit=.012, brk=(.3, .9))
        p.strokes(60, (.12, .40), (.010, .030), ["#F4FBFD", "#FFFFFF", "#EAF6FA"], ang=(1.1, .4), brush="leaf", brk=(.8, 1))
        p.strokes(40, (.10, .34), (.005, .012), ["#86B8D4", "#93C1D9"], ang=(.9, .9), brush="line", brk=(.1, .4))
        p.strokes(90, (.010, .022), (.010, .020), ["#EAF6FA", "#9CC6DB"], ang=(0, 2), brush="dab", brk=(.3, .9))
        return p.render()
    return K.tex(PRE + "Ice", paint)


# ============================================================================ 材质
def mat_view(name, web, rows=0.0):
    """水面、水帘：只给检查图用的半透明材质，网页按物体名换成自己的。col 颜色，wear 不透明度；rows>0 时顺着 v 拉出一道道白丝。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = K.B.NT(m.node_tree)
    for n in list(m.node_tree.nodes):
        m.node_tree.nodes.remove(n)
    e, t, mx, o = nt.node("ShaderNodeEmission"), nt.node("ShaderNodeBsdfTransparent"), nt.node("ShaderNodeMixShader"), nt.node("ShaderNodeOutputMaterial")
    f = nt.node("ShaderNodeFresnel")
    f.inputs["IOR"].default_value = 1.22
    a = nt.math("ADD", K.attr(nt, "wear"), nt.math("MULTIPLY", f.outputs[0], .45), clamp=True)
    c = nt.mix(f.outputs[0], K.attr(nt, "col", "Color"), (.72, .86, .95, 1))
    if rows:
        mp = nt.node("ShaderNodeVectorMath", operation="MULTIPLY")
        nt.link(nt.node("ShaderNodeUVMap", uv_map="UVMap").outputs[0], mp.inputs[0])
        mp.inputs[1].default_value = (5.0, .22, 1)
        ns = nt.node("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 2.0, 2.0
        nt.link(mp.outputs[0], ns.inputs["Vector"])
        k = nt.smooth(ns.outputs[0], .36, .58)
        c = nt.mix(k, (.36, .47, .53, 1), (.93, .97, .98, 1))
        a = nt.math("MULTIPLY", nt.math("ADD", nt.math("MULTIPLY", k, .72), .16), nt.math("SUBTRACT", 1.0, K.attr(nt, "occ")), clamp=True)
    nt.link(c, e.inputs[0])
    nt.link(a, mx.inputs[0])
    nt.link(t.outputs[0], mx.inputs[1])
    nt.link(e.outputs[0], mx.inputs[2])
    nt.link(mx.outputs[0], o.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    m["wb_web"] = json.dumps(web)
    return m


# 冰：洞里没有天光，自己留一半多的亮；缝里（遮蔽重的地方）发蓝，侧着看发白，迎着灯有一片冷白的反光
ICE_GLSL = ("vec3 ie = normalize(cameraPosition - P); float ir = 1.0 - abs(dot(N, ie)); vec3 ib = base * mix(vec3(.30, .58, .92), vec3(1.0), 1.0 - clamp(occ * 1.2, 0.0, 1.0)); c = max(c, ib * .60);"
            " float ig = pow(max(0.0, dot(reflect(-ie, N), normalize(vec3(.25, -.45, .85)))), 14.0); c = mix(c, vec3(.82, .94, 1.04) * max(.40, dot(c, vec3(.33)) * 1.3), ir * ir * .5) + ig * vec3(.30, .38, .46);")


def wbar(a, u0, u1, v0, v1, out, back=.02, col=None, skip="k", mat="wood"):
    """贴在墙上的木条：局部系 X 沿墙、−Y 朝外，看不见的背面（和 skip 里的面）不做。"""
    c = col if isinstance(col, str) else col[int(a.rng.integers(len(col)))]
    a.b(u0, u1, -out, back, v0, v1, c, mat, skip=skip, j=.035, wear=.25)


def lattice(a, r, u0, u1, v0, v1, y, nx, nz_, col, paper=True, t=.030, frame=.065):
    """格子门窗：外框 + 细棂，paper 后面贴纸（夜里透亮）。"""
    if paper:
        a.put(K.Piece([(u0, y + .03, v0), (u1, y + .03, v0), (u1, y + .03, v1), (u0, y + .03, v1)], [(0, 1, 2, 3)]).box_uv(r), "lamp", "#FFF3D6", 0, k=np.tile(A3(1.20, 1.06, .84), (4, 1)))
    for p, q, w0, w1, sk in ((u0, u1, v0, v0 + frame, "klr"), (u0, u1, v1 - frame, v1, "klr"), (u0, u0 + frame, v0, v1, "k"), (u1 - frame, u1, v0, v1, "k")):
        wbar(a, p, q, w0, w1, .03 - y, y + .03, col, sk)
    for i in range(1, nx):
        x = u0 + (u1 - u0) * i / nx
        wbar(a, x - t / 2, x + t / 2, v0 + frame * .8, v1 - frame * .8, .015 - y, y + .02, col, "ktb")
    for i in range(1, nz_):
        z = v0 + (v1 - v0) * i / nz_
        wbar(a, u0 + frame * .8, u1 - frame * .8, z - t / 2, z + t / 2, .010 - y, y + .02, col, "klr")


def boards(a, r, u0, u1, v0, v1, d, cols=None, w=.24, t=.028, vertical=True, both=False):
    """墙板：一条条竖板或横板，缝里露暗。both 两面都看得见。"""
    p, q = (u0, u1) if vertical else (v0, v1)
    n = max(1, int(round((q - p) / w)))
    e = np.linspace(p, q, n + 1) + np.r_[0, r.normal(0, .10 * w, n - 1), 0]
    if not both:
        a.put(K.Piece([(u0, .004 - d * .2, v0), (u1, .004 - d * .2, v0), (u1, .004 - d * .2, v1), (u0, .004 - d * .2, v1)], [(0, 1, 2, 3)]).box_uv(), "dark", "#3B2F27", 0)
    for i in range(n):
        o = d + t / 2 + r.uniform(-.004, .006)
        if vertical:
            wbar(a, e[i] + .004, e[i + 1] - .004, v0, v1 + r.uniform(-.006, .006), o, 0 if not both else t / 2 - d, cols, "ktb" if not both else "b")
        else:
            wbar(a, u0, u1, e[i] + .004, e[i + 1] - .004, o, 0 if not both else t / 2 - d, cols, "klr" if not both else "")


def stub(r, sx, sy, sz, b=.03, jit=.008):
    """只在顶上倒角的方石，9 面，底面不做。中心在原点。压条、柱础、井壁用它，比六面倒角的省一多半顶点。"""
    x, y, z = sx / 2, sy / 2, sz / 2
    b = min(b, .3 * min(sx, sy, sz))
    q = lambda d, w: [(-x + d, -y + d, w), (x - d, -y + d, w), (x - d, y - d, w), (-x + d, y - d, w)]
    V = np.array(q(0, -z) + q(0, z - b) + q(b, z)) + r.normal(0, jit, (12, 3))
    F = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(2) for j in range(4)] + [(8, 9, 10, 11)]
    return K.Piece(V, F, [0] * 4 + list(r.uniform(.3, .8, 4)) + [0]).box_uv(r)


def kerb(a, p0, p1, w, h, size=1.1, col=None, mat="step", z=0.0, jit=.008):
    """沿一条线摆一排方石，p0→p1 是底面中线。"""
    r = a.rng
    p0, p1 = np.asarray(p0, float)[:2], np.asarray(p1, float)[:2]
    L = float(np.linalg.norm(p1 - p0))
    n = max(1, int(round(L / size)))
    e = np.r_[0, np.sort(np.arange(1, n) / n + r.normal(0, .12 / n, n - 1)), 1] * L
    with a.at((*p0, z), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        for u, v in zip(e[:-1], e[1:]):
            c = (col or PG.GRANITE)[int(r.integers(5))]
            a.put(stub(r, v - u - .012, w * r.uniform(.95, 1.05), h * r.uniform(.95, 1.05), .03, jit).move((u + v) / 2, 0, h / 2), mat, c, .04)


class Mats(T.Mats):
    """一套材质，m8_bath、m5_pagoda、m4_stonehouse 的小件都按名字从这里取。"""

    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        both = dict(side="double")
        for k, (c, b), sp, web in (
                ("rock", BA.tex_rock(), 2.4, {}), ("lava", tex_lava(), 3.0, {}), ("conglo", tex_conglo(), 3.2, {}), ("basalt", tex_basalt(), 2.4, {}), ("moss", BA.tex_moss(), 1.6, {}), ("grass", tex_grass(), 4.0, dict(body="base = wbGrassYear(base, P.xy);")), ("gravel", BA.tex_gravel(), 1.2, {}), ("earth", tex_earth(), 2.4, {}),
                ("bark", BA.tex_bark(), 1.6, {}), ("wood", K.tex("TEX_M4_Props_Wood"), (2.0, 1.0), {}), ("dark", K.tex("TEX_M4_Wood"), (2.0, 1.0), {}), ("white", PG.tex_white(), 3.0, {}), ("step", PG.tex_step(), 1.6, {}),
                ("copper", PG.tex_copper(), 1.2, {}), ("straw", K.tex("TEX_M4_Cottage_Thatch"), 1.6, {}), ("cloth", K.tex("TEX_M4_Stonehouse_Cloth"), 2.0, both), ("ice", tex_ice(), 1.6, dict(side="double", tail=ICE_GLSL)),
                ("iron", K.tex("TEX_M4_Props_Metal"), 1.0, {}), ("glaze", R.tex_glaze(), 1.0, {}), ("paper", R.tex_paper(), .5, {})):
            self.put(k, K.mat_paint("MAT_M13_WT_" + k.capitalize(), c, b, sp), K.mean_hex(c), web)
        cl = K.tex("TEX_M4_Stonehouse_Cloth")
        self.put("lamp", K.mat_paint("MAT_M13_WT_Light", *cl, 2.0), K.mean_hex(cl[0]), dict(glow=1, glowColor="#FFD08A", side="double"))
        self.put("cold", K.mat_paint("MAT_M13_WT_ColdLight", *cl, 2.0), K.mean_hex(cl[0]), dict(glow=1, glowColor="#DCEBFF", side="double", tail="c = max(c, base * 1.15);"))
        self.put("tone", PG.mat_vcol("MAT_M13_WT_Tone"), np.ones(3))                         # 纯顶点色：只给字、鱼和远景包
        self.put("plant", BA.mat_leaf("MAT_M13_WT_Plant"), np.ones(3), dict(body="if (!gl_FrontFacing) N = -N;"))
        for a, b in (("stone", "rock"), ("plaster", "white"), ("thatch", "straw"), ("lacquer", "wood"), ("bronze", "iron"), ("metal", "iron"), ("paint", "glaze"), ("trim", "iron"), ("signcloth", "cloth"), ("glass", "tone"), ("pane", "tone"), ("water", "tone"), ("slate", "copper"), ("tile", "copper")):
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


def use_mats():
    T.M = PG.M = SH.M = Mats()
    for m in T.M.list:                                                                   # 网页只画正面，检查图也照办，缺面才看得出来
        m.use_backface_culling = json.loads(m["wb_web"]).get("side") != "double"
    T.LIT = ("lamp", "cold")


# ============================================================================ 装配
class Asm(BA.Asm):
    """m8_bath 的装配器，兼容 m5_pagoda / m4_stonehouse 的小件：add(p, 颜色, 材质名) 和 world、stack 都认。"""
    gain = 1.0

    @property
    def stack(self):
        return self.st

    def world(self, p):
        r, t = self.st[-1]
        return np.asarray(p, float) @ r.T + t

    def add(self, p, col=(1, 1, 1), mat=0, smooth=False, k=None, uv=None):
        if isinstance(mat, str):
            if mat == "wood" and K.to_lin(col) @ A3(.21, .72, .07) < .11:
                mat = "dark"
            return T.Asm.put(self, p, mat, col, 0, k=k, smooth=smooth)
        return K.Geo.add(self, p, col, mat, smooth, uv)

    def paint(self, p, rgb, mat, smooth=False, nrm=None, occ=.8, sway=0.0, k=None):
        if p.uv is None:
            p.box_uv(self.rng)
        c = K.to_lin(np.clip(rgb, 0, 1.0))
        return T.Asm.put(self, p, mat, "#FFFFFF", 0, k=c if k is None else c * np.asarray(k, float)[:, None], smooth=smooth, nrm=nrm, occ=occ, sway=sway)

    def close(self, coll, occ=.9, others=(), at=(0, 0, 0), sharp=38):
        if not self.V:
            return None
        return super().close(coll, 0 if DRAFT else occ, others, at, sharp)


UID = itertools.count()


def solid(a, coll, tag, c, size, yaw=0.0):
    PG.solid(a, "%s_%d" % (tag, next(UID)), coll, c, size, yaw)


def mark(a, coll, cat, p, yaw=0.0, **kw):
    SH.helper("MARK", "%s_%d" % (cat, next(UID)), coll, p=a.world(p), yaw=yaw + SH._yaw(a), props=kw)


def deck(a, coll, tag, rows):
    PG.deck(a, "%s_%d" % (tag, next(UID)), coll, rows)


def walkmesh(coll, tag, polys):
    """一批多边形（世界坐标）写成一个可站面。"""
    V, F = [], []
    for p in polys:
        F.append(tuple(range(len(V), len(V) + len(p))))
        V += [tuple(q) for q in p]
    if F:
        SH.helper("WALK", "%s_%d" % (tag, next(UID)), coll, V=V, F=F)


def walk_lite(coll, tag, V, tris, outer, holes=(), tol=.05, limit=1000, weight=None):
    """地形的可站面：从很粗的剖分开始，哪儿和真正的地面差得最多就往哪儿加点，直到处处差不过 tol（米）。weight(x, y) 给水下这类地方放宽。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    fine = BVHTree.FromPolygons(V.tolist(), [tuple(t) for t in tris])
    S_ = np.vstack([V, V[np.array(tris)].mean(1)])
    w = np.ones(len(S_)) if weight is None else np.asarray(weight(S_[:, 0], S_[:, 1]), float)
    loops, pts = {"T": BA.ccw(outer), **{"H%d" % i: BA.ccw(h) for i, h in enumerate(holes)}}, np.zeros((0, 2))
    def height(P):
        out = np.empty(len(P))
        for i, q in enumerate(P):
            h = fine.ray_cast(Vector((q[0], q[1], 60)), Vector((0, 0, -1)), 200)[0]
            out[i] = h.z if h is not None else fine.find_nearest(Vector((q[0], q[1], float(np.median(V[:, 2])))))[0].z
        return out
    for _ in range(40):
        P2, T3, tags = BA.cdt(loops, (), pts)
        T3 = BA.bake2([t for t, g in zip(T3, tags) if g == {"T"}], P2)
        P3 = np.column_stack([P2, height(P2)])
        co = BVHTree.FromPolygons(P3.tolist(), T3)
        worst = {}
        for q, k in zip(S_, w):
            h, _, i, _ = co.ray_cast(Vector((q[0], q[1], 60)), Vector((0, 0, -1)), 200)
            if h is not None:
                e = abs(h.z - q[2]) * k
                if e > worst.get(i, (tol,))[0]:
                    worst[i] = (e, q[0], q[1])
        if not worst or len(T3) > limit:
            break
        add = sorted(worst.values(), reverse=True)[:max(6, (limit - len(T3)) // 5)]
        pts = np.vstack([pts, [(x, y) for _, x, y in add]])
    walkmesh(coll, tag, [np.round(P3[list(t)], 2) for t in T3])
    print("   可站面 %-9s %5d → %4d 片，最大差 %.2f" % (tag, len(tris), len(T3), max([q[0] for q in worst.values()], default=0)), flush=True)


def thin_loop(P, tol=.12):
    """闭合折线抽稀（Douglas–Peucker）。"""
    P = np.asarray(P, float)
    def rec(i, j):
        if j <= i + 1:
            return []
        d = BA.seg_dist(P[i + 1:j], P[i][None], P[j % len(P)][None])
        k = int(np.argmax(d))
        return rec(i, i + 1 + k) + [i + 1 + k] + rec(i + 1 + k, j) if d[k] > tol else []
    P = np.vstack([P, P[:1]])
    m = int(np.argmax(np.linalg.norm(P[:-1] - P[0], axis=1)))
    return P[[0] + rec(0, m) + [m] + rec(m, len(P) - 1)]


# ============================================================================ 字：直接用字体的轮廓做成薄片
_WORD = {}


def words(a, text, c, h, col="#2B2624", mat="tone", vert=False, y=0.0, bold=.014, gap=1.06):
    """当前局部系里写一行字，面朝 −Y，c =（中心 x, 中心 z），h 字高。vert 竖排。"""
    n = len(text)
    w_ = np.array([1.02 if ord(q) > 0x2E80 else .36 if q == " " else .60 for q in text]) if gap is None else np.full(n, float(gap))         # gap 不给数：汉字、数字各占各的宽
    mid = np.cumsum(w_) - w_ / 2 - w_.sum() / 2
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        if ch not in _WORD:
            cu = bpy.data.curves.new("TMP_word", "FONT")
            cu.body, cu.resolution_u, cu.offset = ch, 1 if ord(ch) > 0x2E80 else 3, bold
            ob = bpy.data.objects.new("TMP_word", cu)
            bpy.context.scene.collection.objects.link(ob)
            bpy.context.view_layer.update()
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = ev.to_mesh()
            V = np.array([v.co[:2] for v in me.vertices])
            _WORD[ch] = (V - (V.min(0) + V.max(0)) / 2 if ord(ch) > 0x2E80 or len(V) < 3 else V - [(V[:, 0].min() + V[:, 0].max()) / 2, .36], [tuple(p.vertices) for p in me.polygons])
            ev.to_mesh_clear()
            bpy.data.objects.remove(ob)
            bpy.data.curves.remove(cu)
        V, F = _WORD[ch]
        o = mid[i] * h
        P = np.column_stack([c[0] + V[:, 0] * h + (0 if vert else o), np.full(len(V), y), c[1] + V[:, 1] * h - (o if vert else 0)])
        a.put(K.Piece(P, F).box_uv(), mat, col, 0, occ=0)


# ============================================================================ 地形网格
def rect(x0, x1, y0, y1, step=None):
    if not step:
        return arr2(x0, y0, x1, y0, x1, y1, x0, y1)
    return BA.resample(arr2(x0, y0, x1, y0, x1, y1, x0, y1), step, True)


def plate_mesh(outer, holes=(), lines=(), pts=(), gap=.16):
    """外轮廓 outer（闭合多边形），挖掉 holes，沿 lines（等值线）布边，撒 pts。返回 (点, 朝上的三角形)。"""
    loops = {"T": outer, **{"H%d" % i: h for i, h in enumerate(holes)}}
    ln = []
    for P, c in lines:
        ok = sdf(P, outer) < -gap
        for h in holes:
            ok &= sdf(P, h) > gap
        ln += BA.runs(P, ok, c)
    pts = np.asarray(pts, float).reshape(-1, 2)
    if len(pts):
        keep = sdf(pts, outer) < -gap * 1.5
        for h in holes:
            keep &= sdf(pts, h) > gap * 1.5
        for P, c in ln:
            keep &= BA.seg_dist(pts, P if c else P[:-1], np.roll(P, -1, 0) if c else P[1:]) > gap * 1.8
        pts = pts[keep]
    P2, tris, tags = BA.cdt(loops, ln, pts)
    tris = BA.bake2([t for t, g in zip(tris, tags) if g == {"T"}], P2)
    used = np.unique(np.array(tris))
    re = np.full(len(P2), -1)
    re[used] = np.arange(len(used))
    return P2[used], [tuple(int(re[i]) for i in t) for t in tris]


def lay(a, V, tris, pick_mat, colors, occ=.7, steep=("rock", "lava")):
    """地形网格按三角形的材质分批上色。pick_mat(重心 (n,3), 法线 (n,3)) → 材质名数组；colors[材质](V, N) → sRGB。"""
    T_ = np.array(tris)
    N = BA.area_normals(V, tris)
    cen = V[T_].mean(1)
    fn = unit(np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]))
    who = np.asarray(pick_mat(cen, fn))
    for m in np.unique(who):
        t = T_[who == m]
        u, inv = np.unique(t, return_inverse=True)
        f = [tuple(int(i) for i in q) for q in inv.reshape(-1, 3)]
        P = V[u]
        key, col = (m.split(":") + [m])[:2] if ":" in m else (m, m)
        p = K.Piece(P, f, None, None if key in steep else np.array([P[i][:2] for q in f for i in q]))
        if key in steep:
            p.box_uv()
        a.paint(p, colors[m](P, N[u]), key, smooth=True, nrm=N[u], occ=occ)


def snap(P2, tris, fn, lock=None, rail=None, relax=8):
    """两种地面的分界吸附到等值线 fn(x, y)=0 上：跨线的每条边，把离线近的那个端点沿边挪过去，不增减点和面；再让线上的点沿线匀开。
    lock 不许动的点；rail 已经在别的分界线上的点，只许顺着那条线滑。返回 (新的点, 每个三角在 fn<0 一侧, 线上的点, 线上的边)。"""
    P, T_ = np.array(P2, float), np.asarray(tris)
    n = len(P)
    lock = np.zeros(n, bool) if lock is None else np.array(lock)
    rail = np.zeros(n, bool) if rail is None else np.array(rail)
    E3 = np.sort(np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]), 1)
    E, cnt = np.unique(E3, axis=0, return_counts=True)
    rimE = cnt == 1
    turn = np.zeros((n, 2))                                                                  # 外轮廓上的拐角不动，其余只许沿轮廓滑
    for a, b in E[rimE]:
        d = unit(P[b] - P[a])
        d = d if (d[0], d[1]) > (0, 0) else -d
        lock[[v for v in (a, b) if np.any(turn[v]) and abs(turn[v] @ d) < .985]] = True
        turn[a] = turn[b] = d
    onrim = np.zeros(n, bool)
    onrim[E[rimE]] = True
    fans, nb = [[] for _ in range(n)], [set() for _ in range(n)]
    for i, t in enumerate(T_):
        for v in t:
            fans[v].append(i)
            nb[v].update(int(q) for q in t if q != v)

    def shape(t):
        q = P[T_[t]]
        u, w = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
        return 3.46 * (u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]) / ((u ** 2).sum(1) + (w ** 2).sum(1) + ((u - w) ** 2).sum(1))
    was = shape(np.arange(len(T_)))

    def move(v, q, least=.10):
        old = P[v].copy()
        P[v] = q
        g = shape(fans[v])
        if (g < np.minimum(least, was[fans[v]] * .9)).any():
            P[v] = old
            return False
        return True
    L = np.asarray(fn(*P.T), float)
    on = np.abs(L) < .02
    for _ in range(14):
        a, b = E.T
        x = np.flatnonzero(~on[a] & ~on[b] & (L[a] * L[b] < 0))
        if not len(x):
            break
        a, b, lo, hi = a[x], b[x], np.zeros(len(x)), np.ones(len(x))
        for _k in range(22):
            m = (lo + hi) / 2
            same = np.asarray(fn(*(P[a] + (P[b] - P[a]) * m[:, None]).T)) * L[a] > 0
            lo, hi = np.where(same, m, lo), np.where(same, hi, m)
        Z = P[a] + (P[b] - P[a]) * lo[:, None]
        todo = []
        for i in range(len(x)):
            for v, u in ((a[i], b[i]), (b[i], a[i])):
                if not lock[v] and (not rail[v] or rail[u]) and (not onrim[v] or rimE[x[i]]):
                    todo.append((float(np.linalg.norm(Z[i] - P[v])), int(v), int(u), i))
        done, moved = set(), False
        for _d, v, u, i in sorted(todo):
            if v not in done and u not in done and move(v, Z[i]):
                on[v] = moved = True
                L[v] = 0
                done.add(v)
        if not moved:
            break

    def sides():
        q = np.where(on, 0, L)[T_].sum(1)
        flat = on[T_].all(1)
        q[flat] = np.asarray(fn(*P[T_[flat]].mean(1).T)) if flat.any() else q[flat]
        return q < 0

    def border():
        s_ = np.concatenate([sides()] * 3)
        o = np.lexsort(E3.T)
        e, k = E3[o], s_[o]
        i = np.flatnonzero((e[1:] == e[:-1]).all(1) & (k[1:] != k[:-1]))
        return e[i]
    for _ in range(relax):
        link = {}
        for a, b in border():
            link.setdefault(int(a), []).append(int(b))
            link.setdefault(int(b), []).append(int(a))
        for v, q in link.items():                                                            # 线上的点往左右两个邻居中间靠，再投回线上
            if on[v] and len(q) == 2 and not (lock[v] or rail[v] or onrim[v]):
                c = P[v] * .5 + (P[q[0]] + P[q[1]]) * .25
                for _k in range(4):
                    h = .02
                    f0, fx, fy = np.asarray(fn(np.array([c[0], c[0] + h, c[0]]), np.array([c[1], c[1], c[1] + h])), float)
                    g = A3(fx - f0, fy - f0, 0)[:2] / h
                    c = c - g * np.clip(f0 / max(g @ g, 1e-6), -.3, .3)
                if np.linalg.norm(c - P[v]) < .8:
                    move(v, c, .22)
        ring = {u for v in link for u in nb[v]} - set(link)
        for v in ring:                                                                        # 贴着线的一圈点跟着匀一匀，三角不挤成尖条
            if not (on[v] or lock[v] or rail[v] or onrim[v]):
                c = P[v] * .5 + P[list(nb[v])].mean(0) * .5
                z = float(np.asarray(fn(c[:1], c[1:]))[0])
                if z * L[v] > 0 and abs(z) > .05 and move(v, c, .22):
                    L[v] = z
    return P, sides(), on, border()


def islands(P, tris, mask, least):
    """mask 里连成一片的三角，面积不到 least 的去掉。"""
    T_, mask = np.asarray(tris), np.array(mask)
    up = {}
    def top(v):
        while up.setdefault(v, v) != v:
            v = up[v]
        return v
    for a, b, c in T_[mask]:
        up[top(int(a))] = top(int(b))
        up[top(int(b))] = top(int(c))
    q = P[T_]
    A = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])) / 2
    k = np.array([top(int(t[0])) if m else -1 for t, m in zip(T_, mask)])
    for i in set(k[mask].tolist()):
        if A[k == i].sum() < least:
            mask[k == i] = False
    return mask


def strew(a, V, tris, line, seed, stones=0, blades=0, pick=None, side=.22, pal=("#A19E94", "#8B8980", "#B0AB9D", "#7C7A74")):
    """压在分界线上的小石子和草：石子一半埋在地里，大的 13 面、小的 5 面；草一撮五六片、一片一个三角。只加进地面这一件里。
    line 线上的边（点号对）；pick(x, y) → 出现的机会。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    g = np.random.default_rng(seed)
    tree_ = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in t) for t in tris])
    A, B = V[line[:, 0], :2], V[line[:, 1], :2]
    w = np.linalg.norm(B - A, axis=1)
    if pick is not None:
        w = w * pick(*((A + B) / 2).T)

    def spots(k, sd, flock=1):
        m = -(-k // flock)
        i = g.choice(len(w), m, p=w / w.sum())
        d = unit(B[i] - A[i])
        q = A[i] + (B[i] - A[i]) * g.random((m, 1)) + np.column_stack([-d[:, 1], d[:, 0]]) * g.normal(0, sd, (m, 1))
        q = np.repeat(q, flock, 0)[:k] + (np.arange(k) % flock > 0)[:, None] * g.normal(0, .24, (k, 2))
        for x, y in q:
            h = tree_.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)), 200)[0]
            if h is not None:
                yield x, y, h.z
    P, F, C = [], [], []
    for j, (x, y, z) in enumerate(spots(stones, side, 4) if stones else ()):                       # 一颗大的带三颗小的
        big = j % 4 == 0
        r_ = g.uniform(.09, .20) if big else g.uniform(.040, .095)
        t = g.uniform(0, TAU) + np.arange(5) * TAU / 5 + g.normal(0, .16, 5)
        e = np.stack([np.cos(t) * r_ * g.uniform(1.0, 1.5), np.sin(t) * r_ * .9], 1) * g.uniform(.85, 1.15, (5, 1))
        q = g.uniform(0, TAU)
        e = e @ np.array([[cos(q), sin(q)], [-sin(q), cos(q)]])
        h = r_ * g.uniform(.62, .95)
        k = len(P)
        low = [(x + u, y + v, z - r_ * .25) for u, v in e]
        if big:
            P += low + [(x + u * .68, y + v * .68, z + h * g.uniform(.82, 1.0)) for u, v in e]
            F += [(k + i, k + (i + 1) % 5, k + 5 + (i + 1) % 5, k + 5 + i) for i in range(5)] + [tuple(k + 5 + i for i in range(5))]
        else:
            P += low + [(x + e[0, 0] * .15, y + e[0, 1] * .15, z + h)]
            F += [(k + i, k + (i + 1) % 5, k + 5) for i in range(5)]
        c = K.srgb(pal[int(g.integers(len(pal)))]) * g.normal(1, .06)
        C += [c * .62] * 5 + [c * g.uniform(.98, 1.12)] * (5 if big else 1)
    if P:
        P = np.array(P)
        a.paint(K.Piece(P, F, None, np.array([P[i][:2] for f in F for i in f])), np.array(C), "rock", smooth=True, nrm=BA.area_normals(P, F), occ=.3)
    P, F, C, S_ = [], [], [], []
    for x, y, z in spots(blades, side * .8) if blades else ():
        n = int(g.integers(5, 8))
        c = mix("#5E9A33", "#86B54C", g.random())
        for i in range(n):
            t, L, o = g.uniform(0, TAU), g.uniform(.14, .30), g.normal(0, .045, 2)
            d = A3(cos(t), sin(t), 0)
            k = len(P)
            q = A3(x + o[0], y + o[1], z - .02)
            sd = A3(-d[1], d[0], 0) * .013
            P += [q - sd, q + sd, q + d * L * g.uniform(.25, .75) + UP * L]
            F += [(k, k + 1, k + 2), (k + 1, k, k + 2)]
            C += [c * .72, c * .72, c * 1.14]
            S_ += [0, 0, .02]
    if P:
        P = np.array(P)
        a.paint(K.Piece(P, F, None, np.array([P[i][:2] for f in F for i in f])), np.array(C), "grass", smooth=True, nrm=np.tile(UP, (len(P), 1)), occ=.3, sway=np.array(S_))


def trail(P, step=.6):
    return BA.spline_open(np.asarray(P, float).reshape(-1, 2), step)


# ============================================================================ 石头、木栏、标牌、树位
def round_stone(r, sx, sy, sz, n=2, corner=.42, rough=.065, cuts=2, skew=.12):
    """一块磨圆了棱角、又带几刀断面的石头，底面不做。做法同老村子墙脚的石头（m4_kit.stone）。底面在 z=0。"""
    p = K.stone(r, sx, sy, sz, n=n, corner=corner, rough=rough, cuts=cuts, wear=0, skew=skew)
    V = p.V
    F = [f for f in p.F if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] > -.35 * np.linalg.norm(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])) or V[list(f), 2].mean() > -.25 * sz]
    u = np.unique(np.array([i for f in F for i in f]))
    re = np.full(len(V), -1)
    re[u] = np.arange(len(u))
    return K.Piece(V[u] + [0, 0, sz / 2], [tuple(int(re[i]) for i in f) for f in F])


def stone_at(a, x, y, z, size, wl=None, moss=.35, base=None, n=10, yaw=None, bevel=0.0, flat=.35, fine=0, wet=0.0, lean=(0, 0), near=.62, **k):
    """一块石头，z 是底面高。大于一米的（bevel 给了值）用 m8_bath 的倒角大石，其余用圆角石。冷暖成片，棱上亮、窝里暗，朝上的面长苔。"""
    r = a.rng
    s = size if np.ndim(size) else (size * r.uniform(.95, 1.4), size * r.uniform(.8, 1.05), size * r.uniform(.6, .85))
    t = r.uniform(0, TAU) if yaw is None else yaw
    if base is None:
        q = .5 + .9 * float(nz(x, y, .22, 191)) + r.normal(0, .16)                       # 相邻几块冷暖接近
        base = (["#8E8576", "#978C7A", "#857C70", "#9F9583"] if q > .5 else LAVA)[int(r.integers(4))]
    if bevel and max(s) > 1.1:
        return BA.rock(a, r, (x, y, z), s, t, lean, wl=wl, moss=moss, base=base, n=max(n, 13), bevel=bevel, flat=flat, fine=fine, wet=wet)
    m = 3 if max(s) > max(1.45, near) else 2 if max(s) > near else 1
    p = round_stone(r, *s, n=m, corner=r.uniform(.34, .50), cuts=3 if m > 1 else 1, rough=.07)
    c = np.array([0, 0, s[2] / 2])
    rad = np.linalg.norm((p.V - c) / (np.array(s) / 2), axis=1)
    p.turn(lean[0], lean[1], 0).turn(0, 0, t)
    p.move(x, y, z)
    N = BA.area_normals(p.V, p.F)
    b = K.srgb(base) * r.normal(1, .05)
    col = BA.rockpaint(a, p.V, N, b, wl, moss, int(r.integers(50)), wet)
    if wl is not None:                                                                    # 水边一圈潮：水线以上半米多还是深色
        col = col * (1 - .30 * (1 - ss(.22, .62, p.V[:, 2] - wl + .10 * nz(p.V[:, 0], p.V[:, 1], 2.0, 192))))[:, None]
    col = col * (1 + .15 * ss(1.02, 1.28, rad) * (N[:, 2] > -.1) - .16 * (1 - ss(0, .30, (p.V[:, 2] - z) / s[2])))[:, None]
    a.paint(p.box_uv(r), col, "rock", smooth=True, nrm=N, occ=.85)
    return p.V


LAVA = ["#77797A", "#807D78", "#6E7173", "#8A867E", "#747068"]


def rim(a, P, zg, wl, size=(.45, .95), step=.72, skip=None, seed=0, moss=.45, inset=.0, rise=(.05, .28), closed=True, base=None, near=1.0):
    """沿水边摆一圈护岸石：底一定伸到水面以下，顶略高出地面；大块之间塞小块。zg 地面高（函数或常数）。"""
    r = a.rng
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]) if closed else P, axis=0), axis=1))]
    Q = np.vstack([P, P[:1]]) if closed else P
    at = lambda m: np.array([np.interp(m, L, Q[:, 0]), np.interp(m, L, Q[:, 1])])
    s = 0.0
    while s < L[-1] - .2:
        w = r.uniform(*size)
        m = s + w * .5
        (x, y), (x1, y1) = at(m), at(min(m + .1, L[-1]))
        s += w * step / .72 * r.uniform(.85, 1.12)
        if skip is not None and skip(x, y):
            continue
        t = math.atan2(y1 - y, x1 - x)
        g = float(zg(x, y)) if callable(zg) else zg
        top = g + r.uniform(*rise)
        h = top - wl + r.uniform(.12, .24)
        w = max(w, h * .95)
        d = max(w * r.uniform(.60, .85), h * .70)
        o = np.array([-sin(t), cos(t)])
        c = np.array([x, y]) + o * (inset + r.normal(0, .05))
        stone_at(a, c[0], c[1], top - h, (w * 1.14, d, h), wl=wl, moss=moss, yaw=t + r.normal(0, .16), base=base, near=near)
        if near < 1 and r.random() < .40:                                                   # 脚下再塞一块小的
            q = at(min(s - w * .1, L[-1]))
            u = r.uniform(.26, .44)
            c = q + o * r.uniform(.10, .30)
            if not (skip is not None and skip(*q)):
                stone_at(a, c[0], c[1], wl - u * .45, (u * 1.3, u, u * .85), wl=wl, moss=moss * .5, base=base)


LOG = ["#9A7B5C", "#8C6E51", "#A58667", "#7F6550"]


def logs(a, coll, tag, P, zf=0.0, h=.80, step=1.9, closed=False, rails=2, cols=LOG, wall=True, r=.062, ends=(True, True), over=.15):
    """圆木栏杆：立柱、两道横木，粗细弯直都不一样。zf 地面高（函数或常数）。over：碰撞盒比横木高出多少。"""
    g = a.rng
    Q = BA.resample(np.asarray(P, float), step, closed)
    z = np.array([float(zf(*q)) if callable(zf) else float(zf) for q in Q])
    n = len(Q)
    for i in range(n):
        if (i == 0 and not ends[0]) or (i == n - 1 and not ends[1] and not closed):
            continue
        t = g.normal(0, .015, 2)
        a.put(K.tube([(Q[i][0], Q[i][1], z[i] - .25), (Q[i][0] + t[0], Q[i][1] + t[1], z[i] + h + g.uniform(.03, .10))], [r * 1.12, r * 1.12], 6, g, .03), "bark", cols[int(g.integers(4))], .05, smooth=True)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        p, q = A3(*Q[i], z[i]), A3(*Q[j], z[j])
        d = unit(q - p)
        for k in range(rails):
            v = h - .02 - k * h * .47
            s = r * (.86 if k == 0 else .66)
            e = g.normal(0, .014, 2)
            a.put(K.tube([p + UP * (v + e[0]) - d * .05, q + UP * (v + e[1]) + d * .05], s, 5, caps=not closed and i in (0, n - 2)), "bark", cols[int(g.integers(4))], .05, smooth=True)
        if wall:
            m = (p + q) / 2
            solid(a, coll, tag, (m[0], m[1], m[2] + (h + over - .15) / 2), (float(np.linalg.norm((q - p)[:2])), .12, h + over + .15), math.atan2(d[1], d[0]))


def plaque(a, coll, x, y, z, text, yaw=0.0, h=1.35, small="", board="#C9A878"):
    """池名木牌：两根柱子、一块横板，黑字；小字写在下面。"""
    with a.at((x, y, z), yaw=yaw):
        w = .30 * len(text) + .26
        for s in SIDES:
            PG.bar(a, a.rng, (s * (w / 2 - .07), 0, -.4), (s * (w / 2 - .07), 0, h + .04), .075, .075, ["#7D6149"], "wood", up=(0, -1, 0), lite=False)
        PG.bar(a, a.rng, (-w / 2 - .06, -.045, h - .30), (w / 2 + .06, -.045, h - .30), .05, .46, [board], "wood", bevel=.012)
        PG.bar(a, a.rng, (-w / 2 - .14, 0, h + .09), (w / 2 + .14, 0, h + .09), .26, .045, ["#6B5240"], "wood", bevel=.010)
        words(a, text, (0, h - (.27 if small else .30)), .24, y=-.080)
        if small:
            words(a, small, (0, h - .455), .075, y=-.080)
        solid(a, coll, "sign", (0, 0, h / 2), (w, .12, h + .2))


def sit(zf, x, y, w):
    """石头底下几点里最低的地面高，免得坡上那块一头悬空。"""
    return min(float(zf(x + dx * w, y + dy * w)) for dx, dy in ((0, 0), (.45, 0), (-.45, 0), (0, .45), (0, -.45)))


def tree(a, coll, kind, x, y, z=0.0, h=9.0):
    mark(a, coll, "tree", (x, y, z), a.rng.uniform(-pi, pi), kind=kind, h=float(round(h, 1)))
    r = .012 * h + .10
    solid(a, coll, "trunk", (x, y, z + 1.4), (r * 2, r * 2, 3.0))


def fern(a, pts, s0=.46):
    BA.ferns(a, pts, s0)


def shrub(a, x, y, z, rx, ry, h, pal=("#5E7D3C", "#6F9045", "#4F6D36"), flower=None, n=None):
    BA.clipped(a, x, y, z, rx, ry, h, pal, n, flower)


def reeds(a, x, y, z, n=26, h=1.1, r=.35, pal=("#7FA64A", "#93B453", "#6C9443", "#A9BC62"), w=.030, flower=None):
    """菖蒲、芒草：一丛长叶弯出去。"""
    g = a.rng
    q = g.uniform(0, TAU, n)
    B = np.column_stack([x + r * np.sqrt(g.random(n)) * np.cos(q), y + r * np.sqrt(g.random(n)) * np.sin(q), np.full(n, z)])
    d = np.column_stack([np.cos(q), np.sin(q), np.zeros(n)]) + g.normal(0, .35, (n, 3)) * [1, 1, 0]
    H = h * g.uniform(.65, 1.1, n)
    c = BA.shades_of(g, pal, n)
    V, F, C, N, W = [], [], [], [], []
    for i in range(n):
        s = unit(np.cross(UP, d[i])) * w / 2
        m = B[i] + UP * H[i] * .55 + d[i] * H[i] * .10
        e = B[i] + UP * H[i] * .92 + d[i] * H[i] * g.uniform(.25, .55)
        b = len(V)
        V += [B[i] - s * .7, B[i] + s * .7, m + s, m - s, e]
        F += [(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 4)]
        C += [c[i] * .62, c[i] * .62, c[i], c[i], c[i] * 1.18]
        N += [unit(d[i] * .6 + UP)] * 5
        W += [0, 0, .04 * h, .04 * h, .12 * h]
    a.paint(K.Piece(np.array(V), F, None, np.zeros((7 * n, 2))), np.array(C), "plant", nrm=np.array(N), sway=np.array(W), occ=.4)
    if flower:
        m = max(2, n // 8)
        for i in range(m):
            p = B[i] + UP * H[i] * 1.02 + d[i] * .08
            t = np.arange(5) * TAU / 5
            D = np.column_stack([np.cos(t), np.sin(t), np.full(5, .25)])
            BA.leaves(a, np.tile(p, (5, 1)), D, .085, .055, np.tile(K.srgb(flower), (5, 1)), nrm=np.tile(UP, (5, 1)), sway=.03, fold=.2)


def weeds(a, x, y, z, n=26, r=.6, L=.45, pal=("#4F7F3C", "#6B9A45", "#3F6E3E"), lean=(0, 0)):
    """水草：贴着池底一丛，梢头顺着水流斜出去。"""
    g = a.rng
    q = np.sqrt(g.random(n)) * r
    t = g.uniform(0, TAU, n)
    P = np.column_stack([x + q * np.cos(t), y + q * np.sin(t), np.full(n, z)])
    D = np.column_stack([np.cos(t) * .35 + lean[0], np.sin(t) * .35 + lean[1], np.full(n, .75)]) + g.normal(0, .22, (n, 3))
    BA.leaves(a, P, D, L * g.uniform(.6, 1.2, n), .070 * L ** .5, BA.shades_of(g, pal, n, .09), nrm=np.tile(A3(0, 0, 1), (n, 1)), sway=0.0, fold=.15)


# ---------------------------------------------------------------------------- 茅葺屋面
def ring_rect(X, Y, r, mx, my, cr=3):
    """圆角矩形一圈，逆时针。mx、my 长短边各分几段。"""
    r = max(min(r, X * .9, Y * .9), 1e-3)
    out = []
    for (sx, sy, a0, m, L, d) in ((-1, -1, -pi / 2, mx, X - r, (1, 0)), (1, -1, 0, my, Y - r, (0, 1)), (1, 1, pi / 2, mx, X - r, (-1, 0)), (-1, 1, pi, my, Y - r, (0, -1))):
        t = np.arange(m) / m
        s = np.array([sx * (X - r), sy * (Y - r)]) + np.array({(1, 0): (0, -r), (0, 1): (r, 0), (-1, 0): (0, r), (0, -1): (-r, 0)}[d])
        out.append(s + np.outer(t * 2 * L, d))
        c = s + np.array(d) * 2 * L + np.array({(1, 0): (0, r), (0, 1): (-r, 0), (-1, 0): (0, -r), (0, -1): (r, 0)}[d])
        q = a0 + np.arange(cr) / cr * pi / 2
        out.append(c + r * np.column_stack([np.cos(q), np.sin(q)]))
    return np.concatenate(out)


STRAW = ["#A08F6C", "#A99873", "#978665", "#AE9E7A"]


def skin_rings(a, rings, kk, cols, moss, closed=True, uo=0.0, occ=.55, seed=0, flip=False):
    """几圈点连成一层茅草：u 顺着草（顺坡），v 沿檐口。"""
    m, n = len(rings), len(rings[0])
    V = np.concatenate(rings)
    arc = np.r_[0, np.cumsum([np.linalg.norm(rings[i + 1] - rings[i], axis=1).mean() for i in range(m - 1)])]
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([rings[0], rings[0][:1]]), axis=0), axis=1))]
    F, uv = [], []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            j2 = (j + 1) % n
            f = [(i * n + j, i, j), (i * n + j2, i, j + 1), ((i + 1) * n + j2, i + 1, j + 1), ((i + 1) * n + j, i + 1, j)]
            f = f[::-1] if flip else f
            F.append(tuple(q[0] for q in f))
            uv += [(arc[q[1]] + uo, per[q[2]]) for q in f]
    g = np.clip(.15 + 1.5 * nz(V[:, 0] + V[:, 1] * .3, V[:, 2] + V[:, 1] * .7, .55, 71 + seed), 0, 1) * moss
    c = np.tile(K.srgb(cols), (len(V), 1)) * (np.repeat(kk, n) * np.tile(1 + a.rng.normal(0, .055, n), m))[:, None]
    c = mix(c, mix("#6F7F42", "#8E9A55", np.clip(.5 + nz(V[:, 0], V[:, 1], 1.7, 75), 0, 1)) * np.repeat(kk, n)[:, None], np.clip(g, 0, .85))
    a.paint(K.Piece(V, F, None, np.array(uv)), c, "straw", smooth=True, occ=occ)


def stalks(a, P, D, L, W, rgb, nrm, occ=.35):
    """一根根支出来的草茎：每根一片细三角。P 根部、D 朝向、nrm 整片屋面的法线。"""
    g, n = a.rng, len(P)
    D = unit(D)
    S_ = unit(np.cross(D, nrm)) * (np.broadcast_to(np.asarray(W, float), (n,))[:, None] / 2)
    L = np.broadcast_to(np.asarray(L, float), (n,))[:, None]
    V = np.stack([P - S_, P + S_, P + D * L], 1).reshape(-1, 3)
    F = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)]
    f0 = np.cross(V[1] - V[0], V[2] - V[0]) @ np.broadcast_to(nrm, (n, 3))[0]
    F = F if f0 > 0 else [f[::-1] for f in F]
    o = g.uniform(0, 1.5, (n, 2))
    uv = np.stack([o, o + np.column_stack([np.zeros(n), np.full(n, .03)]), o + np.column_stack([L[:, 0], np.full(n, .015)])], 1)
    a.paint(K.Piece(V, F, None, uv.reshape(-1, 2)[[i for f in F for i in f]]), np.repeat(np.asarray(rgb, float), 3, 0) * np.tile([.86, .86, 1.12], n)[:, None], "straw", smooth=True, nrm=np.repeat(np.broadcast_to(nrm, (n, 3)), 3, 0), occ=occ)


EAVE = [(-1.0, -.70, "#8C7A58"), (-.70, -.44, "#CDB988"), (-.44, -.24, "#9C875F"), (-.24, .0, "#BFA878")]                    # 檐口断面自下而上：茅、稻草、麻秆、茅，一层压一层


def thatch(a, hx, hy, ze, zr, hr, th=.38, lay=6, gab=0.0, mx=16, my=10, moss=.45, wall=None, cr=.9, cols=STRAW, ridge="bark", seed=0, seal=None):
    """茅葺屋顶，脊沿 X。hx hy 檐口半长半宽，ze 檐口上沿高，zr 脊高，hr 脊半长；gab>0 时上面那几成是人字顶、两头露出小山墙（入母屋）。
    厚檐口分四层草茎，各有一道细缝；屋面顺坡一整片，只在每层收头处略起一道坎，坎下支出参差的草梢。wall 墙的半长半宽，用来封檐底；seal 墙头的高度，从檐底到墙头再封一圈，抬头看不穿屋顶。返回 top(x, y) 屋面高。"""
    r = a.rng
    tg = 1 - gab
    z_of = lambda t: ze + (zr - ze) * (t + .12 * t * (1 - t))
    P = lambda t: (hx + (hr - hx) * t, hy * (1 - t), z_of(t))
    mx, my = int(mx * 1.05), int(my * 1.05)
    n = 2 * (mx + my) + 12
    wob = lambda x, y: .05 * nz(x + seed, y, .35, 201) + .03 * nz(x, y - seed, 1.1, 202)                              # 屋面不是死平的

    def ring(t, out, dz, jr=0.0, jz=0.0):
        x, y, z = P(t)
        q = ring_rect(x + out, max(y + out, .02), cr * (1 - t) + .06, mx, my)
        return np.column_stack([q + r.normal(0, jr, (n, 2)), z + dz + r.normal(0, jz, n) + wob(q[:, 0], q[:, 1]) * (t > 0) * min(1, 6 * (1 - t))])

    def fringe(R0, R1, dens, L, col, out=.6, down=1.0):
        """沿一圈边支出来的草梢：根在 R0（上），朝 R1（下、外）。"""
        per = np.linalg.norm(np.roll(R0, -1, 0) - R0, axis=1)
        k = r.choice(n, max(8, int(per.sum() * dens)), p=per / per.sum())
        u = r.random(len(k))[:, None]
        p = R0[k] * (1 - u) + R0[(k + 1) % n] * u
        d = unit(R1[k] * (1 - u) + R1[(k + 1) % n] * u - p) * down + r.normal(0, .20, (len(k), 3))
        nn = unit(p - [0, 0, p[:, 2].mean()]) * [1, 1, 0] * out + [0, 0, .7]
        c = BA.shades_of(r, col, len(k), .10)
        for f in np.unique(np.floor(np.arctan2(nn[:, 1], nn[:, 0]) / (pi / 4) + .5)):                                    # 按朝向分批，绕向才统一
            m = np.floor(np.arctan2(nn[:, 1], nn[:, 0]) / (pi / 4) + .5) == f
            stalks(a, p[m] + unit(nn[m]) * .012, d[m], r.uniform(*L, int(m.sum())), r.uniform(.016, .034, int(m.sum())), c[m], unit(nn[m].mean(0)))
    # ---- 檐口
    out_ = [(.02 + .05 * (b0 + 1) + .03 * (i % 2), .028 + .05 * (b1 + 1) + .03 * (i % 2)) for i, (b0, b1, _) in enumerate(EAVE)]
    seam = ring(0, out_[0][0] - .03, -th * .99, .018, .014)                                # 上下两层共用的凹缝，一圈点接到底，不透光
    inner = ring(0, -.30, -th, .02, .02)
    skin_rings(a, [inner, seam], np.array([.40, .56]), EAVE[0][2], moss * .3, seed=seed, occ=.7)
    for i, (b0, b1, col) in enumerate(EAVE):
        o0, o1 = out_[i]
        nx = out_[i + 1][0] if i + 1 < len(EAVE) else .045
        up = ring(0, min(o1, nx) - .035, th * b1, .008, .006)
        skin_rings(a, [seam, ring(0, o0, th * b0 + .014, .014, .008), ring(0, o1, th * b1 - .014, .012, .008), up], np.array([.50, .80, 1.02, .50]), col, moss * .5, uo=.31 * i, seed=seed, occ=.45)
        seam = up
    fringe(ring(0, .055, -th * .86), ring(0, .02, -th * 1.6), 4.8, (.06, .18), ["#B7A272", "#9A8660", "#CDB988"])
    # ---- 屋面：一层层，坎很浅
    dt = tg / lay
    for j in range(lay):
        t0, t1 = j * dt, min(tg, (j + 1) * dt + .035)
        lip = r.uniform(.022, .040)
        if j == 0:
            R_ = [seam, ring(0, .058, .012, .010, .008), ring(0, .0, .06, .010, .010), ring(dt * .5, .0, .045, .008, .006), ring(t1, 0, .006)]
            k = np.array([.55, 1.0, 1.10, 1.02, .95])
        else:
            R_ = [ring(t0, -.01, -.02), ring(t0, .022, lip * .6, .020, .016), ring(t0 + dt * .10, .012, lip + .012, .012, .010), ring(t0 + dt * .55, .004, lip * .7, .008, .006), ring(t1, 0, .006)]
            k = np.array([.60, .88, 1.08, 1.02, .95])
            fringe(ring(t0 + dt * .05, .02, lip + .01), ring(max(t0 - dt * .4, 0), .03, .01), 2.6, (.08, .24), ["#C2AE80", "#A99468", "#8F7D59", "#8E9A5C"])
        skin_rings(a, R_, k, cols[j % len(cols)], moss, uo=.37 * j, seed=seed)
    if wall:
        ring(0, -.30, -th)                                                                # 占住随机数的次序；檐底和檐口共用同一圈点，接缝才不透光
        q, w = inner, ring_rect(wall[0], wall[1], .05, mx, my)
        zw = ze - th + (zr - ze) / hy * min(hy - wall[1], hx - wall[0]) * .72
        V = np.concatenate([q, np.column_stack([w, np.full(n, zw)])])
        a.put(K.Piece(V, [(j, n + j, n + (j + 1) % n, (j + 1) % n) for j in range(n)]).box_uv(r), "straw", "#7D6A4C", 0, occ=.5)
        if seal is not None and seal < zw:
            V = np.concatenate([np.column_stack([w, np.full(n, z)]) for z in (seal, zw + .01)])
            a.put(K.Piece(V, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]).box_uv(r), "straw", "#6E5D43", 0, occ=.45)
        for s in SIDES:                                                                   # 檐下的椽木、横着扎的竹竿
            for x in np.arange(-wall[0], wall[0] + .01, .92):
                PG.bar(a, r, (x, s * wall[1], zw - .06), (x, s * (hy - .34), ze - th + .02), .07, .07, ["#7A6048"], "wood", lite=True)
            for y in np.arange(-wall[1], wall[1] + .01, .92):
                PG.bar(a, r, (s * wall[0], y, zw - .06), (s * (hx - .34), y, ze - th + .02), .07, .07, ["#7A6048"], "wood", lite=True)
            q0 = .5
            a.put(K.tube([(-hx + .5, s * (hy - .42), ze - th - .02), (hx - .5, s * (hy - .42), ze - th - .02)], .032, 6, caps=False), "wood", "#A8905E", .04, smooth=True)
            a.put(K.tube([(s * (hx - .42), -hy + .5, ze - th - .02), (s * (hx - .42), hy - .5, ze - th - .02)], .032, 6, caps=False), "wood", "#A8905E", .04, smooth=True)
    if gab:
        xg, yg, zg = P(tg)
        xg += .10
        l2 = max(2, int(round(lay * gab / (1 - gab))) + 1)
        m = mx + 1
        for s in SIDES:
            for j in range(l2):
                t0, t1 = j / l2, min(1, (j + 1) / l2 + .05)
                f = lambda t, out, dz, jr=0.0: np.column_stack([np.linspace(-1, 1, m) * (xg + .06) * s, np.full(m, -s * (yg * (1 - t) + out)) + r.normal(0, jr, m), zg + (zr - zg) * t + dz + r.normal(0, jr, m)])
                skin_rings(a, [f(t0, .03, -.20) if j == 0 else f(t0, -.01, -.02), f(t0, .03, .02, .016), f(t0 + .12 / l2, .012, .045, .010), f(t1, 0, .012)], np.array([.60, .90, 1.06, .95]), cols[(j + 1) % len(cols)], moss, closed=False, uo=.5 * j, seed=seed)
            # 山墙一头：茅草的断面分两层、里头的木板三角、一扇格子
            x0, x1 = s * (xg + .06), s * (xg - .42)
            sec = lambda k, dz: np.array([(-yg * k - .06 * (k == 1), zg - .18), (0, zr - (1 - k) * 1.35), (yg * k + .06 * (k == 1), zg - .18)])
            for q in SIDES:                                                              # 最外一层：上沿贴着屋面再高一指，下沿插进下面的坡里，不留缝
                V = [(x0, q * (yg + .07), zg + .055), (x0, 0, zr + .06), (x0, 0, zr - .22), (x0, q * yg * .84, zg - .18), (x0, q * (yg + .07), zg - .18)]
                a.put(K.Piece(V, SH.orient(np.array(V), [(0, 1, 2, 3, 4)], (0, 0, zg))).box_uv(r), "straw", "#CDB988", .02, occ=.4)
            for k0, k1, col, dx in ((.92, .72, "#94815C", .03),):
                q0, q1 = sec(k0, 0), sec(k1, .2)
                V = [(x0 - s * dx, *p) for p in q0] + [(x0 - s * dx, *p) for p in q1]
                a.put(K.Piece(V, SH.orient(V, [(0, 1, 4, 3), (1, 2, 5, 4)], (0, 0, zg))).box_uv(r), "straw", col, .02, occ=.4)
            q1 = sec(.72, .2)
            V = [(x0 - s * .03, *p) for p in q1] + [(x1, *p) for p in q1]
            a.put(K.Piece(V, [(3, 4, 1, 0), (4, 5, 2, 1)] if s > 0 else [(0, 1, 4, 3), (1, 2, 5, 4)]).box_uv(r), "straw", "#6F5F45", .02, occ=.6)
            with a.at((x1, 0, 0), yaw=s * pi / 2):
                w, h = yg * .74, zr - .38 - zg
                a.put(K.Piece([(-w * 1.12, 0, zg - .20), (w * 1.12, 0, zg - .20), (0, 0, zr - .30)], [(0, 1, 2)]).box_uv(r), "wood", "#6B5442", 0)
                for u in np.arange(-w * .7, w * .71, .13):
                    wbar(a, u - .02, u + .02, zg + .08, zg + max(.1, h * (1 - abs(u) / w) - .10), .035, .0, ["#8A6E55", "#7C624B"], "kb")
                PG.bar(a, r, (-w * .9, -.05, zg + .06), (w * .9, -.05, zg + .06), .10, .12, ["#5E4A3A"], "wood", lite=True)
                for q in SIDES:                                                          # 博风板
                    PG.bar(a, r, (q * w * 1.02, -.12, zg + .04), (0, -.12, zr - .36), .06, .17, ["#6B5442", "#75604C"], "wood", up=(0, -.0001, 1), bevel=.012)
            a.put(K.Piece([(x0, -yg, zg - .02), (x0, yg, zg - .02), (s * (xg - .9), yg, zg + .02), (s * (xg - .9), -yg, zg + .02)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]).box_uv(r), "straw", cols[0], .02, occ=.6)
    L = (P(tg)[0] + .02) if gab else hr + .28
    ridge_cap(a, L, zr, ridge, moss, (zr - z_of(1 - .90 / hy)) / .90)

    def top(x, y):
        x, y = np.abs(np.asarray(x, float)), np.abs(np.asarray(y, float))
        t = np.minimum((hy - y) / hy, (hx - x) / max(hx - hr, 1e-6) if hr < hx else 1)
        if gab:
            t = np.where((t > tg) | ((x < P(tg)[0]) & ((hy - y) / hy > tg)), (hy - y) / hy, np.minimum(t, tg))
        return z_of(np.clip(t, 0, 1))
    return top


def ridge_cap(a, L, z, kind="bark", moss=.4, slope=.9):
    """屋脊压草：两层厚草鞍骑在脊上，下沿剪成参差的边；每边三道青竹竿横压，绳子扎住，再隔一米多骑一捆草（针目覆い）。
    tile 在草鞍上再压一条瓦脊，board 盖两块折铜板。"""
    r = a.rng
    rise = lambda y, up=0.0, hw=.92: up + .07 + .13 * np.clip(1 - np.abs(y) / hw, 0, 1) - slope * (np.sqrt(np.asarray(y, float) ** 2 + .012) - .11 * np.clip(1 - np.abs(y) / hw, 0, 1))      # 鞍面跟着屋面的坡走，不悬空
    m = max(4, int(L * 2 / .55))
    xs = np.linspace(-L, L, m + 1)
    for i, (hw, dz, col) in enumerate(((.92, .0, "#9A8863"), (.62, .10, "#B8A477"))):
        th = np.linspace(-1, 1, 9)
        y = hw * np.sign(th) * np.abs(th) ** .9
        w = rise(y, dz, hw)
        rows = [np.column_stack([xs, np.full(m + 1, yy), z + ww + .018 * np.sin(xs * 1.3 + i) + r.normal(0, .012, m + 1)]) for yy, ww in zip(y, w)]
        for q, yy in ((0, y[0]), (-1, y[-1])):
            rows[q][:, 1] += r.normal(0, .03, m + 1)
            rows[q][:, 2] += r.normal(0, .03, m + 1)
        lo = [rows[0] - [0, -.04, .11 + dz], rows[-1] - [0, .04, .11 + dz]]
        R_ = [lo[0]] + rows + [lo[1]]
        k = np.array([.55, .92, 1.02, 1.05, 1.0, 1.02, 1.05, 1.02, .98, .92, .55])
        V = np.concatenate(R_)
        F = [(j * (m + 1) + q, j * (m + 1) + q + 1, (j + 1) * (m + 1) + q + 1, (j + 1) * (m + 1) + q) for j in range(10) for q in range(m)]
        arc = np.r_[0, np.cumsum([np.linalg.norm(R_[j + 1] - R_[j], axis=1).mean() for j in range(10)])]
        uv = [(arc[f // (m + 1)], V[f][0]) for g in F for f in g]
        mo = np.clip(.10 + 1.4 * nz(V[:, 0] * .7, V[:, 1] + i, .8, 203), 0, 1) * moss
        c = mix(np.tile(K.srgb(col), (len(V), 1)), "#7E8C4C", np.clip(mo, 0, .7)) * np.repeat(k, m + 1)[:, None]
        a.paint(K.Piece(V, F, None, np.array(uv)), c, "straw", smooth=True, occ=.5)
        for s in SIDES:                                                                   # 两头：草鞍的断面，只有一层草那么厚
            q = [(s * L, yy, z + ww) for yy, ww in zip(y, w)] + [(s * L, yy, z + ww - .13 - dz) for yy, ww in zip(y, w)]
            a.put(K.Piece(q, [(e, 9 + e, 10 + e, e + 1) if s > 0 else (e, e + 1, 10 + e, 9 + e) for e in range(8)]).box_uv(r), "straw", "#C9B684", .02, occ=.4)
        k = int(L * 2 * 5)
        for s in SIDES:
            u = r.uniform(-L, L, k)
            p = np.column_stack([u, np.full(k, s * hw * .97), np.full(k, z + w[0] - .02)])
            stalks(a, p + [0, s * .015, 0], np.column_stack([r.normal(0, .22, k), np.full(k, s * .55), np.full(k, -.85)]), r.uniform(.07, .19, k), .022, BA.shades_of(r, ["#C2AE80", "#A99468", "#8F7D59"], k, .1), unit(A3(0, s, .7)))
    for s in SIDES:                                                                       # 压竹、扎绳
        for yy, up in ((.26, .13), (.50, .13), (.78, .03)):
            h = z + float(rise(yy, up))
            a.put(K.tube([(-L - .03, s * yy, h - .012), (0, s * yy, h + .006), (L + .03, s * yy, h - .012)], .030, 6, r, .02), "wood", ["#A9935F", "#B7A26B", "#9A8656"][int(r.integers(3))], .05, smooth=True)
    y = np.array([-.88, -.60, -.30, 0, .30, .60, .88])
    if kind != "tile":
        for x in np.linspace(-L + .35, L - .35, max(2, int(round(L * 2 / 1.25)))):             # 骑在脊上的草捆
            q = np.column_stack([np.full(7, x) + r.normal(0, .02, 7), y, z + rise(y, .22 - .10 * (np.abs(y) > .7))])
            a.put(K.tube(q, [.075, .10, .115, .12, .115, .10, .075], 7, r, .05), "straw", ["#BCA87B", "#AD996D"][int(r.integers(2))], .05, smooth=True, occ=.4)
            for yy in (-.52, .52):
                a.put(K.lathe([(.105, -.022), (.125, 0), (.105, .022)], 7).turn(pi / 2 - .75 * np.sign(yy), 0, 0).move(x, yy, z + float(rise(yy, .20))), "straw", "#5E5140", 0, smooth=True)
    if kind == "tile":
        sec = [(-.40, .16), (-.30, .30), (-.17, .33), (-.17, .52), (.17, .52), (.17, .33), (.30, .30), (.40, .16)]
        V = [(x, yy, z + w_ - .08) for x in (-L, L) for yy, w_ in sec]
        a.put(K.Piece(V, SH.orient(V, [(j, 8 + j, 9 + j, j + 1) for j in range(7)] + [tuple(range(8)), tuple(range(8, 16))], (0, 0, z))).box_uv(r), "copper", "#565B5E", .02, occ=.5)
        for x in np.arange(-L + .12, L - .05, .26):
            for s in SIDES:
                a.put(K.tube([(x, s * .17, z + .27), (x, s * .42, z + .08)], .050, 6, caps=False), "copper", ["#6B7174", "#5F6568"][int(r.integers(2))], .06, smooth=True)
        a.put(K.tube([(-L - .08, 0, z + .47), (0, 0, z + .485), (L + .08, 0, z + .47)], .095, 8, r), "copper", "#4E5356", .02, smooth=True)
        for s in SIDES:
            a.put(K.lathe([(.16, 0), (.18, .05), (.13, .08), (.02, .09)], 10).turn(0, s * pi / 2, 0).move(s * (L + .06), 0, z + .40), "copper", "#4E5356", 0, smooth=True)
    elif kind == "board":
        for s in SIDES:
            V = [(-L * .82, 0, z + .50), (L * .82, 0, z + .50), (L * .96, s * .56, z + .02), (-L * .96, s * .56, z + .02)]
            a.put(K.Piece(V + [(x_, y_, z_ - .05) for x_, y_, z_ in V], SH.orient(np.array(V + [(x_, y_, z_ - .05) for x_, y_, z_ in V]), [(0, 1, 2, 3), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], (0, s * .2, z + .1))).box_uv(r), "copper", "#8A9A92", .02)
            for u in np.linspace(-L * .8, L * .8, 5):
                PG.bar(a, r, (u, 0, z + .515), (u * 1.17, s * .56, z + .035), .03, .035, ["#76877F"], "copper", lite=True)
            V = [(s * L * .82, 0, z + .47), (s * L * .96, .54, z + .02), (s * L * .96, -.54, z + .02)]
            a.put(K.Piece(V, SH.orient(np.array(V), [(0, 1, 2)], (0, 0, z))).box_uv(r), "wood", "#6B5442", 0)


# ---------------------------------------------------------------------------- 墙面、店里的小件
TIMB, TIMD = ["#7E634C", "#735943", "#8A6D54"], ["#5F4A3A", "#574334"]


def facade(a, hw, z0, z1, posts, parts, beams=(), plaster="#EFE4CB", post=.15, tone=TIMB, fine=False):
    """一面木构墙，局部系 X 沿墙、−Y 朝外。parts = [(种类, u0, u1, v0, v1)]：plaster 白灰、board 竖板、shoji 纸格子、lat 木格子、dark 黑洞口、glass 玻璃。"""
    r = a.rng
    for kind, u0, u1, v0, v1 in parts:
        if kind == "plaster":
            SH.panel(a, r, u0, u1, v0, v1, plaster, "white", step=.55, wob=.004, shade=lambda u, v: (1 - .16 * np.exp(-np.maximum(v - v0, 0) / .16) - .10 * np.clip(K.perlin(u * 1.7 + v1, v * .5, 71) * 1.6, 0, 1))[:, None] * np.array([[1.10, 1.03, .90]]))
        elif kind == "board":
            boards(a, r, u0, u1, v0, v1, .02, cols=tone, w=.27)
        elif kind == "shoji":
            lattice(a, r, u0, u1, v0, v1, -.01, max(2, int(round((u1 - u0) / .29))), max(2, int(round((v1 - v0) / .38))), tone)
        elif kind == "lat":
            a.put(K.Piece([(u0, .03, v0), (u1, .03, v0), (u1, .03, v1), (u0, .03, v1)], [(0, 1, 2, 3)]).box_uv(), "wood", "#3B2F27", 0)
            lattice(a, r, u0, u1, v0, v1, -.01, max(3, int(round((u1 - u0) / .13))), 2, tone, paper=False)
        elif kind == "dark":
            a.put(K.Piece([(u0, .02, v0), (u1, .02, v0), (u1, .02, v1), (u0, .02, v1)], [(0, 1, 2, 3)]).box_uv(), "wood", "#33291F", 0)
        elif kind == "glass":
            a.put(K.Piece([(u0, .02, v0), (u1, .02, v0), (u1, .02, v1), (u0, .02, v1)], [(0, 1, 2, 3)]).box_uv(), "lamp", "#8FA9AC", 0, k=np.array([.75, .8, 1.1, 1.05]))
            lattice(a, r, u0, u1, v0, v1, -.01, max(1, int(round((u1 - u0) / .9))), 2, tone, paper=False)
    for u in posts:
        if fine:
            PG.bar(a, r, (u, -.02, z0), (u, -.02, z1), post, post, tone, "wood", up=(0, -1, 0), bevel=.016, segs=2, warp=.003)
        else:
            wbar(a, u - post / 2, u + post / 2, z0, z1, .02 + post / 2, .0, tone, "ktb")
    for v, h in beams:
        if fine:
            PG.bar(a, r, (-hw - .08, -.045, v), (hw + .08, -.045, v), .11, h, tone, "wood", bevel=.014, segs=3, warp=.004)
        else:
            wbar(a, -hw - .08, hw + .08, v - h / 2, v + h / 2, .10, .0, tone, "k")


def crate(a, x, y, z, w=.62, d=.42, h=.16, cols=("#D9503A", "#E07A3C", "#C9402F"), n=9, wood="#B8946A"):
    """一筐摆出来卖的：木箱，里头堆着两层圆果子（一张鼓包起伏的面，省面又看得出一颗颗）。"""
    a.b(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h * .62, wood, skip="bt")
    g = a.rng
    nx, ny = (4, 3) if n > 7 else (3, 2)
    u, v = np.meshgrid(np.linspace(0, 1, 2 * nx + 1), np.linspace(0, 1, 2 * ny + 1))
    i, j = np.meshgrid(np.arange(2 * nx + 1), np.arange(2 * ny + 1))
    top = np.where((i % 2) * (j % 2), 1.0, np.where((i % 2) + (j % 2) > 0, .38, 0))
    V = np.column_stack([x + (u.ravel() - .5) * (w - .03), y + (v.ravel() - .5) * (d - .03), z + h * .50 + (.075 * top + .045 * np.sin(pi * u) * np.sin(pi * v)).ravel() + g.normal(0, .004, u.size)])
    m = 2 * nx + 1
    F = []
    for b in range(2 * ny):
        for c in range(2 * nx):
            q = (b * m + c, b * m + c + 1, (b + 1) * m + c + 1, (b + 1) * m + c)
            F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (b + c) % 2 == 0 else [(q[1], q[2], q[3]), (q[1], q[3], q[0])]
    pal_ = np.array([K.srgb(c) for c in cols])
    own = pal_[g.integers(0, len(cols), (ny, nx))]
    col = own[np.clip(j // 2, 0, ny - 1), np.clip(i // 2, 0, nx - 1)].reshape(-1, 3) * (.58 + .54 * top.ravel())[:, None]
    a.paint(K.Piece(V, F, None, np.array([V[k][:2] for f in F for k in f])), col, "glaze", smooth=True, nrm=BA.area_normals(V, F), occ=.3)


def boxes(a, x0, x1, y, z, n, h=.14, d=.16, pal=("#B5533F", "#E9DDC2", "#4F6E86", "#CFA453", "#86986A", "#8A5A5E", "#D8C6A0", "#EFE7D4")):
    """一排礼盒、点心袋。"""
    e = np.linspace(x0, x1, n + 1)
    for i in range(n):
        q = h * a.rng.uniform(.7, 1.15)
        a.b(e[i] + .012, e[i + 1] - .012, y - d / 2, y + d / 2, z, z + q, pal[int(a.rng.integers(len(pal)))], "paper", skip="bk", j=.03)


def paperlamp(a, coll, x, y, z, r=.15, h=.40, col="#F3E6C8", word=None, lit=5.0):
    """檐下的纸灯笼。"""
    t = np.linspace(0, 1, 8)
    pr = [(r * (.55 + .45 * math.sin(pi * min(1, max(0, .08 + .84 * q))) ** .55), (q - .5) * h) for q in t]
    a.put(K.lathe(pr, 12).move(x, y, z), "lamp", col, .01, smooth=True)
    for s in SIDES:
        a.put(K.lathe([(.003, -.018), (r * .62, -.018), (r * .62, .018), (.003, .018)], 10).move(x, y, z + s * h / 2), "iron", "#2F2A27", 0)
    a.put(K.tube([(x, y, z + h / 2), (x, y, z + h / 2 + .20)], .006, 4, caps=False), "iron", "#3A3632", 0)
    if word:
        with a.at((x, y, z)):
            words(a, word, (0, 0), .13, "#A5382B", y=-r - .012, vert=True)
    mark(a, coll, "lantern", (x, y, z), 0, r=lit)


def noren(a, x0, x1, y, z, n, h=.62, col="#35567E", word=None):
    """店门口的短布帘。"""
    e = np.linspace(x0, x1, n + 1)
    PG.bar(a, a.rng, (x0 - .08, y, z), (x1 + .08, y, z), .035, .035, ["#8A6E50"], "wood", lite=True)
    for i in range(n):
        f = lambda u, v, i=i: np.stack([e[i] + .01 + (e[i + 1] - e[i] - .02) * u, y - .02 - .03 * v * np.sin(u * 6 + i * 2), z - h * v], 1)
        p = K.sheet(f, 4, 3, e[i + 1] - e[i], h, flip=True)
        a.put(p, "cloth", col, .02, smooth=True, sway=np.repeat(np.linspace(0, .05, 4), 5), occ=.3)
        if word and i < len(word):
            words(a, word[i], ((e[i] + e[i + 1]) / 2, z - h * .5), h * .42, "#F3ECDC", y=y - .055)


def bench(a, coll, x, y, z, yaw=0.0, L=1.7, cols=LOG, sit=True):
    """半圆木长凳。"""
    with a.at((x, y, z), yaw=yaw):
        for v in (-.11, .11):
            PG.bar(a, a.rng, (-L / 2, v, .40), (L / 2, v, .40), .205, .075, ["#B08D66", "#A38260"], "wood", bevel=.016, segs=2)
        for u in (-L * .34, L * .34):
            PG.bar(a, a.rng, (u, -.17, .19), (u, .17, .19), .16, .36, TIMB, "wood", bevel=.014)
        solid(a, coll, "bench", (0, 0, .20), (L, .42, .44))
        if sit:
            mark(a, coll, "seat", (0, 0, .44), 0, n=2, high=.44)


def signpost(a, coll, x, y, z, items, yaw=0.0, h=2.1):
    """指路木桩：几块带尖的板。items = [(字, 朝哪边 ±1)]。"""
    with a.at((x, y, z), yaw=yaw):
        PG.bar(a, a.rng, (0, 0, -.4), (0, 0, h), .12, .12, TIMB, "wood", up=(0, -1, 0), bevel=.016)
        for i, (t, s) in enumerate(items):
            v, w = h - .22 - .27 * i, .17 * len(t) + .30
            P = [(-w / 2 * s, v - .10), (w / 2 * s, v - .10), ((w / 2 + .12) * s, v), (w / 2 * s, v + .10), (-w / 2 * s, v + .10)]
            P = P if s > 0 else P[::-1]
            V = [(u + s * .10, -.085, q) for u, q in P] + [(u + s * .10, -.05, q) for u, q in P]
            a.put(K.Piece(V, SH.orient(V, [tuple(range(5)), tuple(range(5, 10))] + [(j, (j + 1) % 5, 5 + (j + 1) % 5, 5 + j) for j in range(5)])).box_uv(a.rng), "wood", "#C2A077", .02)
            words(a, t, (s * .10, v), .125, y=-.095)
        solid(a, coll, "post", (0, 0, h / 2), (.18, .18, h))


def fish_mesh(L=.42, back="#6E7048", side="#B9A77E", belly="#E9E1CC", band="#C98A78", seed=3):
    """鳟鱼：头朝 +X，身子纺锤形，背上有斑、腰里一道淡红。"""
    a = Asm("TMP", seed)
    xs = np.array([.50, .46, .36, .20, .0, -.20, -.36, -.44])
    hh = np.array([.004, .045, .085, .115, .120, .090, .050, .036]) * .95
    n = 8
    q = np.arange(n) * TAU / n + pi / 2
    V = np.array([(x, .52 * h * cos(t), h * sin(t)) for x, h in zip(xs, hh) for t in q]) * L
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(len(xs) - 1) for j in range(n)]
    F = SH.orient(V, F + [tuple(range((len(xs) - 1) * n, len(xs) * n))])
    s = np.tile(np.sin(q), len(xs))
    c = mix(mix(side, belly, ss(-.1, -.8, s)), back, ss(.15, .85, s))
    c = mix(c, band, .55 * (np.abs(s) < .3))
    c = c * (1 - .32 * ((a.rng.random(len(V)) < .30) & (s > .3)))[:, None]
    a.paint(K.Piece(V, F).box_uv(), c, "tone", smooth=True, occ=0)
    fin = lambda P, k=.8: a.paint(K.Piece(np.array(P) * L, [tuple(range(len(P)))] + [tuple(range(len(P)))[::-1]]).box_uv(), np.tile(K.srgb(back) * k + .05, (len(P), 1)), "tone", occ=0)
    fin([(-.43, 0, .03), (-.43, 0, -.03), (-.60, 0, -.105), (-.555, 0, 0), (-.60, 0, .105)])
    fin([(.06, 0, .11), (-.10, 0, .10), (-.13, 0, .185), (-.02, 0, .195)])
    fin([(-.26, 0, .07), (-.33, 0, .05), (-.36, 0, .10)])
    for e in SIDES:
        fin([(.27, e * .035, -.045), (.18, e * .035, -.055), (.13, e * .13, -.09), (.20, e * .13, -.075)], .95)
        a.paint(K.lathe([(.013, 0), (.010, .006), (.001, .008)], 6).turn(-e * pi / 2, 0, 0).move(.40, e * .031, .030).size(L), np.tile(K.srgb("#23211F"), (18, 1)), "tone", occ=0)
    return a


def school(coll, spots, L=(.34, .50)):
    """spots = [(x, y, z, 朝向, 池名)]。共用两份网格。"""
    protos = {}
    for i, (x, y, z, yaw, pool) in enumerate(spots):
        k = i % 2
        if k not in protos:
            m = fish_mesh(.44, *(("#6E7048", "#B9A77E") if k == 0 else ("#5B6460", "#A9B0A6")), seed=3 + k)
            m.name = "FISH_%d" % (i + 1)
            ob = m.done(coll, occ=0)
            protos[k] = ob
        else:
            ob = bpy.data.objects.new("FISH_%d" % (i + 1), protos[k].data)
            coll.objects.link(ob)
        s = np.random.default_rng(i).uniform(*L) / .44
        ob.location, ob.rotation_euler, ob.scale = (x, y, z), (0, 0, yaw), (s, s, s)
        ob["pool"], ob["roam"] = pool, {"nakaike": 1.5, "wakuike": 1.6, "nakaike_soto": .9, "nigoriike": .8, "choshiike": .9}[pool]
    bpy.context.view_layer.update()


def surface(coll, mat, name, loop, wl, tint, alpha, depth, hole=None, flow=None, **kw):
    """一片平的水面，UV 按米。hole 中间挖掉的一圈（岛）。flow =（x, y）水流方向，静水不给。"""
    loops = {"q": BA.ccw(loop)}
    if hole is not None:
        loops["h"] = BA.ccw(hole)
    lo, hi = loops["q"].min(0), loops["q"].max(0)
    P2, tris, tags = BA.cdt(loops, (), BA.jitter_grid(np.random.default_rng(5), lo[0], hi[0], lo[1], hi[1], 2.4))
    tris = BA.bake2([t for t, g in zip(tris, tags) if g == {"q"}], P2)
    water_obj(coll, mat, name, P2, tris, wl, tint, alpha, depth, flow, **kw)


def water_obj(coll, mat, name, P2, tris, wl, tint, alpha, depth, flow=None, **kw):
    g = K.Geo()
    g.add(K.Piece(np.column_stack([P2, np.zeros(len(P2))]), tris, np.full(len(tris), alpha), np.array([P2[i] for t in tris for i in t])), K.to_lin(tint), 0, True)
    ob = g.to_object("WATER_" + name, coll, [mat])
    ob.location = (0, 0, wl)
    ob["depth"], ob["tint"] = float(depth), tint
    if flow:
        ob["flow_x"], ob["flow_y"] = float(flow[0]), float(flow[1])
    for k, v in kw.items():
        ob[k] = v
    return ob


# ============================================================================ 忍野八海
# +Y 是实际的北。各池按真实的相对方位摆，距离压缩：湧池居中，濁池在它西边的小河上，銚子池在西南，中池（后挖的）紧挨着东边，鏡池在东北，资料馆在西北。
OX, OY = 42.0, 36.0
WAKU = BA.spline_loop(arr2(-15.6, -8.2, -14.6, -11.4, -11.4, -13.2, -7.6, -13.0, -4.4, -11.2, -3.0, -8.0, -3.4, -4.6, -5.6, -2.0, -9.2, -1.2, -12.8, -2.2, -15.0, -4.8), .55)
OUTER = BA.spline_loop(arr2(3.9, -1.0, 4.4, 3.4, 6.6, 7.0, 11.0, 8.9, 17.0, 9.4, 23.4, 8.6, 28.0, 5.2, 29.4, -.6, 28.0, -6.6, 23.6, -10.6, 17.0, -12.0, 10.6, -11.0, 6.0, -7.4), .60)
ISLE, RIN, ROUT = (17.0, -1.0), 4.4, 7.3                                          # 中池：环形小岛的圆心、里圈（深潭）半径、外圈半径
NIGORI = BA.spline_loop(arr2(-29.6, -2.2, -28.2, -5.0, -25.0, -5.8, -22.4, -4.2, -21.8, -1.2, -23.2, 1.6, -26.0, 2.2, -28.8, .8), .55)
CHOSHI = BA.spline_loop(arr2(-32.6, -24.8, -30.2, -28.0, -26.2, -28.4, -23.2, -26.0, -22.4, -23.0, -20.4, -20.8, -18.6, -19.6, -19.2, -18.2, -21.6, -18.8, -24.2, -20.4, -28.4, -20.4, -31.6, -21.8), .5)
KAGAMI = BA.spline_loop((arr2(27.4, 21.8, 30.4, 19.6, 34.6, 19.8, 38.4, 21.6, 39.6, 24.6, 37.8, 27.6, 33.6, 28.8, 29.4, 27.2, 27.0, 24.8) - [33.4, 24.2]) * .88 + [34.2, 28.2], .55)
BROOK = trail([(5.6, 6.2), (2.8, 7.7), (-.6, 8.4), (-4.6, 9.0), (-8.6, 9.2), (-12.6, 9.0), (-17.0, 7.6), (-20.6, 4.6), (-23.2, 1.0)])          # 外池流出来的小河，过水车，进濁池
BROOK_W = trail([(-27.8, -2.6), (-31.4, -3.6), (-34.6, -4.2), (-38.6, -4.6)])       # 濁池往西，钻进路下的涵洞
RILL = trail([(-14.6, -5.0), (-17.4, -4.4), (-20.0, -3.6), (-23.0, -3.0)])           # 湧池溢出来的一股
WLO = dict(waku=-.42, outer=-.46, naka=-.46, brook=-.50, nigori=-.54, brook_w=-.60, choshi=-.52, kagami=-.30)
MILL, WHEEL_AT = (-12.6, 13.9), (-12.6, 10.55, 1.05)
# 从村口往 +Y 看过去是富士山：|x| < 10 这一条只留水面、桥和矮东西，房子和树都让到两边
SHOP_P, MUSE, HALL = (21.8, 19.2), (-25.5, 23.0), (-13.0, -.6)                     # 池畔茅葺店、资料馆、湧池边的茅葺亭
SHOP_A, SHOP_B = (34.2, -30.2), (34.2, -21.2)                                        # 土产店两间：靠东边，正面朝西，门前一片石板小广场
OPATH = [([(2.0, -36.5), (2.0, -26), (1.8, -17), (.6, -10), (.2, -4), (-.2, 2), (.4, 6), (1.6, 10.6)], 4.3), ([(1.6, -14.8), (8, -14.6), (17, -15.2), (25.5, -14.0), (32.6, -10.4), (37.6, -6.2), (38.4, 1.0), (35.6, 8.4), (28, 11.8)], 2.9),
         ([(.6, 11.4), (8, 12.2), (17, 12.4), (27, 11.8), (31.6, 12.5), (34.6, 14.9), (38, 16.6), (42.5, 17.6)], 3.0), ([(1.2, -15.2), (-6.5, -16.4), (-13.5, -15.6), (-17.8, -12), (-18.9, -7.4), (-18.6, -2), (-18.3, 1.5), (-18.2, 4.2), (-18.2, 9.2), (-17.8, 12.4), (-18.6, 15.4)], 2.3),
         ([(-15.5, -15.0), (-17.4, -16.8), (-19.8, -16.6), (-23.6, -18.4), (-29, -18.6), (-34, -20.4), (-39.8, -21)], 1.7), ([(-39.8, -36.5), (-39.8, -12), (-39.8, 12), (-39.8, 36.5)], 3.2), ([(-18.2, 15.2), (-25, 15.8), (-33, 15.4), (-39.8, 14.6)], 2.4),
         ([(-17.6, 13.4), (-15.2, 13.7)], 1.6), ([(-13.0, 1.2), (-6.0, 2.2), (0, 1.9)], 2.2), ([(-13.0, 1.2), (-17.8, 1.8)], 1.8), ([(2.4, -27.2), (12, -26.4), (25.6, -25.8)], 3.2), ([(27.6, -17.4), (27.2, -12.6)], 2.6), ([(33.4, 14.8), (33.0, 21.0)], 1.8)]
OPAVE = [rect(25.2, 30.6, -34.8, -16.4), rect(13.2, 30.2, 11.8, 15.8), rect(-33.6, -17.2, 15.6, 18.6), rect(-15.8, -10.2, -2.0, 2.2), rect(-6.0, 13.2, 13.2, 21.4), rect(11.6, 21.4, -14.6, -12.5), rect(-4.2, -.1, -28.7, -16.4), rect(4.2, 8.4, -34.6, -30.4), rect(4.2, 8.4, -25.3, -17.0)]
OBOX = [rect(30.4, 38.0, -34.4, -16.8), rect(13.8, 29.8, 15.4, 23.4), rect(-34.2, -16.8, 18.4, 27.4), rect(-15.2, -10.0, 11.6, 16.4), rect(-5.6, 9.8, 21.0, 29.6), rect(29.3, 35.8, -4.8, 2.8), rect(-34.2, -27.9, 5.4, 11.2)]
_ring = lambda a0, a1, q, n=24: [(ISLE[0] + q * cos(b), ISLE[1] + q * sin(b)) for b in np.linspace(a0, a1, n)]
# 栏杆：（折线，地面高，栏高，柱距，闭合）。地面高 None 就跟着地走。小岛上两圈栏杆站在步道上，离护岸石半米
ORAIL = [([(-14.4, -13.9), (-12.2, -14.3), (-8.4, -14.3), (-4.0, -13.1), (-2.1, -10.2), (-1.75, -6.0), (-2.6, -2.2), (-4.8, -.5), (-8.2, .0), (-9.9, -.55)], None, .78, 2.0, False), ([(3.1, .3), (3.5, 4.0), (4.5, 5.9)], None, .78, 1.7, False),
         ([(3.2, -2.4), (5.0, -7.6), (9.8, -12.0), (11.7, -12.75)], None, .78, 2.0, False), ([(21.3, -12.6), (24.2, -11.6), (28.6, -7.8), (29.9, -4.7)], None, .78, 2.0, False), ([(29.9, 2.7), (29.3, 5.5), (28.0, 7.2)], None, .78, 1.7, False), ([(26.2, 8.5), (24.2, 9.7), (18.2, 10.3)], None, .78, 2.0, False), ([(15.8, 10.3), (10.6, 9.9), (6.4, 8.6)], None, .78, 2.0, False),
         (_ring(-pi + .17, pi / 2 - .15, ROUT - .62), .03, .74, 1.85, False), (_ring(pi / 2 + .15, pi - .17, ROUT - .62), .03, .74, 1.85, False), (_ring(0, TAU, RIN + .52, 30)[:-1], .03, .74, 1.7, True),
         ([(-20.6, -7.0), (-21.4, -9.6)], None, .7, 1.4, False), ([(-33.0, -21.5), (-31.4, -20.9), (-29.0, -20.0), (-24.5, -19.5), (-21.7, -18.2), (-20.3, -17.7), (-18.5, -17.6)], None, .7, 2.0, False), ([(28.8, 25.4), (31.4, 23.2), (36.4, 23.3), (39.7, 24.9)], None, .7, 2.0, False), ([(-3.2, 11.3), (-6.0, 11.5), (-8.8, 11.9)], None, .7, 1.2, False)]
OBENCH = [(5.6, -27.9, pi), (-1.4, -29.6, pi / 2), (12.0, -17.0, pi), (21.0, -17.0, pi + .1), (40.6, -1.2, -pi / 2), (-15.4, -17.0, .6), (31.6, 19.8, pi / 2), (36.6, 14.4, .3), (-20.1, .2, pi / 2)]
OF = {}


def by_works(x, y):
    """离栏杆、桥、长凳、石碑多远（米）：草木让开它们。"""
    q = arr2(x, y)
    return min(min(float(BA.line_dist(q, np.array(P + P[:1] if c else P, float))[0]) for P, _, _, _, c in ORAIL), min(math.hypot(x - u, y - v) - w for u, v, w in [(u, v, .8) for u, v, _ in OBENCH] + [(-9.4, -21.8, 1.3)]),
               min(float(BA.line_dist(q, np.array(P, float))[0]) - .95 for P in ([(3.0, -1.0), (10.2, -1.0)], [(17, 10), (17, 5.7)], [(-18.2, 4.1), (-18.2, 9.3)], [(-18.7, -5.9), (-18.6, -2.4)])))


def beside(x, y, room):
    """离它们不到 room 就往外挪。"""
    for _ in range(12):
        if by_works(x, y) >= room:
            break
        d = unit(np.array([by_works(x + .05, y) - by_works(x - .05, y), by_works(x, y + .05) - by_works(x, y - .05)]) + 1e-6)
        x, y = x + d[0] * .1, y + d[1] * .1
    return x, y


def ribbon_sdf(Q, P, w):
    return BA.line_dist(Q, P) - np.asarray(w) / 2


def oshino_fields():
    if OF:
        return OF
    def pools(Q):
        r = np.hypot(Q[:, 0] - ISLE[0], Q[:, 1] - ISLE[1])
        wob = .16 * nz(Q[:, 0], Q[:, 1], .8, 91)
        return dict(waku=sdf(Q, WAKU), outer=np.maximum(sdf(Q, OUTER), ROUT - r), naka=r - RIN, brook=np.minimum(ribbon_sdf(Q, BROOK, 2.7) + wob, sdf(Q, rect(WHEEL_AT[0] - 2.4, WHEEL_AT[0] + 2.4, 8.0, 11.45))), nigori=sdf(Q, NIGORI),
                    brook_w=ribbon_sdf(Q, BROOK_W, 2.6) + wob, rill=ribbon_sdf(Q, RILL, 1.5) + wob, choshi=sdf(Q, CHOSHI), kagami=sdf(Q, KAGAMI))
    OF["pools"] = pools
    B4 = (-OX, OX, -OY, OY, .15)
    OF["P"] = BA.Field(lambda Q: np.min(list(pools(Q).values()), 0), *B4)

    def hard(Q):
        d = np.full(len(Q), 9.0)
        for P, w in OPATH:
            d = np.minimum(d, BA.line_dist(Q, trail(P, .8)) - w / 2 + .12 * nz(Q[:, 0], Q[:, 1], .9, 92))
        for P in OPAVE + OBOX:
            d = np.minimum(d, sdf(Q, P))
        r = np.hypot(Q[:, 0] - ISLE[0], Q[:, 1] - ISLE[1])
        d = np.minimum(d, np.abs(r - 5.95) - .95)                                  # 岛上的环形步道
        return d
    OF["D"] = BA.Field(hard, *B4).blur(1)
    return OF


# 池子剖面：离岸线往里多远（米，负数在岸上）→ 比水面低多少
PROF = dict(waku=([-.1, .10, 1.0, 1.8, 3.2, 4.2], [-.02, .34, .62, 1.05, 2.3, 2.58]), outer=([-.1, .08, .7, 1.6, 2.6], [-.02, .42, .80, 1.15, 1.30]), naka=([-.05, .10, .45, .9, 2.0], [-.02, .50, 1.35, 2.25, 2.58]),
            brook=([-.1, .10, .55, 1.3], [-.02, .22, .42, .50]), nigori=([-.1, .10, .9, 2.2], [-.02, .24, .55, .85]), brook_w=([-.1, .10, .55, 1.3], [-.02, .22, .40, .46]), rill=([-.1, .10, .4, .7], [-.02, .12, .22, .24]),
            choshi=([-.1, .10, 1.0, 1.7, 2.6, 3.4], [-.02, .24, .55, 1.0, 2.0, 2.45]), kagami=([-.1, .10, .8, 2.4], [-.02, .18, .34, .46]))
WLO["rill"] = -.48


def oshino_z(x, y, raw=False):
    """地面高，含池底。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    f = oshino_fields()
    d, p = f["D"](x, y), f["P"](x, y)
    k = ss(.0, 1.6, d) * ss(.3, 1.8, p)
    z = .05 * ss(0, .25, d) + k * (.08 + .13 * nz(x, y, .16, 93) + .05 * nz(x, y, .5, 94))
    e = np.minimum(OX - np.abs(x), OY - np.abs(y))
    z = z - .34 * (1 - ss(0, 3.0, e))
    if raw:
        return z
    Q = np.stack([x.ravel(), y.ravel()], 1)
    low = z.ravel().copy()
    for n, s in f["pools"](Q).items():
        lv = WLO[n]
        t, v = PROF[n]
        b = lv - np.interp(-s, t, v)
        g = np.where(s < .1, b, 99)
        g = np.where((s >= .1) & (s < .42), lv + .02 + (z.ravel() - lv - .02) * ss(.05, .42, s), g)
        low = np.minimum(low, g)
    return low.reshape(z.shape)


def oshino_ground(coll, others):
    a = Asm("GROUND_oshino", 1311)
    f = oshino_fields()
    Q = BA.jitter_grid(a.rng, -OX, OX, -OY, OY, 2.0)
    p, d = f["P"](*Q.T), f["D"](*Q.T)
    pts = np.vstack([Q, BA.jitter_grid(a.rng, 3, 30, -13, 11, 1.15), BA.jitter_grid(a.rng, -16, -2, -14, 0, 1.0), BA.jitter_grid(a.rng, -33, -17, -29, 3, 1.3), BA.jitter_grid(a.rng, 28, 41, 22.6, 32.6, 1.4)])
    pp = f["P"](*pts.T)
    pts = np.vstack([Q[p > .6], pts[len(Q):][pp[len(Q):] < -.3], *[np.array([hx, hy]) + hr * k * np.stack([np.cos(q), np.sin(q)], 1) for _, hx, hy, hr in HOLES for k, q in ((1.0, np.arange(9) * TAU / 9), (1.7, np.arange(11) * TAU / 11))]])
    lines = f["P"].contour(.40, .80) + f["P"].contour(.05, .62) + f["P"].contour(-.14, .62) + f["P"].contour(-.75, .9) + f["P"].contour(-1.7, 1.0) + f["P"].contour(-3.0, 1.2)
    lines += [(P, c) for P, c in f["D"].contour(.0, .80) if True] + f["D"].contour(.28, 1.1)
    keep = []
    for i, (P, c) in enumerate(lines):                                              # 路边线碰到水边就断开
        if i >= len(lines) - len(f["D"].contour(.0, .80)) - len(f["D"].contour(.28, 1.1)):
            keep += BA.runs(P, f["P"](*P.T) > .55, c)
        else:
            keep.append((P, c))
    Y = BA.Field(lambda Q: np.maximum(np.min([sdf(Q, q) for q in OPAVE[1:] + OBOX], 0) - .1, f["D"](*Q.T) + .02), -OX, OX, -OY, OY, .2)            # 碎石院子和土路的交界
    for P, c in Y.contour(.0, .9):
        keep += BA.runs(P, (f["D"](*P.T) < -.25) & (f["P"](*P.T) > .55), c)
    P2, tris = plate_mesh(rect(-OX, OX, -OY, OY, 2.4), (), keep, pts, .10)
    V = np.column_stack([P2, oshino_z(*P2.T)])
    wl = -.46
    XY = lambda x, y: np.column_stack([x, y])
    yard = lambda x, y: np.min([sdf(XY(x, y), q) for q in OPAVE[1:] + OBOX], 0) - .1
    flag = lambda x, y: np.minimum(np.maximum(np.abs(x - 2) - 2.5 - .7 * ss(-17.0, -15.8, y), y + 15.42), sdf(XY(x, y), OPAVE[0]))
    # 路边、石板、碎石院子的分界各吸附一遍
    wet = f["P"](*P2.T) < .1
    S1, path_, on1, _ = snap(P2, tris, f["D"], lock=wet, relax=0)
    S2, flag_, on2, _ = snap(S1, tris, flag, lock=wet | (f["D"](*S1.T) > .02), rail=on1, relax=2)
    S3, yard_, on3, _ = snap(S2, tris, yard, lock=wet | (f["D"](*S2.T) > .02), rail=on1 | on2, relax=2)
    VS = np.column_stack([S3, oshino_z(*S3.T)])

    def who(c, n):
        p = f["P"](*c[:, :2].T)
        m = np.where(path_, np.where(flag_, "step", np.where(yard_, "gravel", "earth")), "grass").astype("<U12")
        m = np.where((p < .02) & (p > -.75) & (n[:, 2] < .72), "rock", m)                    # 池壁只到 −.75 那圈线，再往里都是池底
        return np.where((p < .02) & (m != "rock"), "gravel:bed", m)

    def grass(V, N):
        x, y = V[:, 0], V[:, 1]
        n1, n2 = nz(x, y, .22, 95), nz(x, y, .9, 96)
        c = mix("#549B2C", "#68B138", np.clip(.5 + n1 + .4 * n2, 0, 1))
        c = mix(c, "#8CB04A", .40 * ss(.25, .7, n2 - n1))
        c = mix(c, "#4A8A2A", .6 * (1 - ss(.0, .9, f["P"](x, y))))
        return mix(c, "#87904E", .55 * (1 - ss(0, .30, f["D"](x, y))))

    def path(V, N):
        x, y = V[:, 0], V[:, 1]
        c = mix("#A99A80", "#BDAE93", np.clip(.5 + 1.2 * nz(x, y, .35, 97), 0, 1))
        c = mix(c, "#8F8268", .45 * (1 - ss(.45, 1.6, f["P"](x, y))))                        # 靠水的地方潮
        return mix(c, "#8C8A62", .6 * ss(-.45, 0, f["D"](x, y)))

    def under(V, N):
        x, y, z = V.T
        dd = wl - z
        n = nz(x, y, .9, 98)
        c = mix(mix("#8E8F78", "#A6A184", np.clip(.5 + n, 0, 1)), "#5F7F55", .75 * ss(.05, .5, nz(x, y, .55, 99) + .25))
        c = mix(c, mix("#2F7F8C", "#3C8F88", np.clip(.5 + n, 0, 1)), ss(.45, 1.15, dd))
        c = mix(c, "#1C5FA3", ss(1.0, 1.75, dd))
        c = mix(c, "#123F86", ss(1.8, 2.5, dd))
        for _, hx, hy, hr in HOLES:                                                                # 深洞周围往里暗下去
            c = mix(c, "#0A2C52", .85 * (1 - ss(.9, 2.0, np.hypot(x - hx, y - hy) / hr)))
        lip = 1 - ss(-.05, .16, dd)
        return mix(c, "#6B6A5A", .8 * lip)
    lay(a, VS, tris, who, {"grass": grass, "earth": path, "gravel": lambda V, N: mix(path(V, N), "#A9A498", .6), "step": lambda V, N: np.tile(K.srgb("#8E877A"), (len(V), 1)), "gravel:bed": under, "rock": lambda V, N: under(V, N) * .82}, occ=.8)
    return walkable(a.close(coll, occ=1.4, others=others))


def oshino_waters(coll, mat):
    circ = lambda r, n=44: np.stack([ISLE[0] + r * np.cos(np.arange(n) * TAU / n), ISLE[1] + r * np.sin(np.arange(n) * TAU / n)], 1)
    grow = lambda P, g: BA.inset(BA.ccw(P), -g)
    surface(coll, mat, "wakuike", grow(WAKU, .22), WLO["waku"], "#2F86B8", .34, 2.58, pool="湧池")
    surface(coll, mat, "nakaike", circ(RIN + .10), WLO["naka"], "#1F6FB4", .36, 2.58, pool="中池")
    surface(coll, mat, "nakaike_soto", grow(OUTER, .22), WLO["outer"], "#3B8FAE", .32, 1.30, hole=circ(ROUT - .22), pool="中池外圈")
    surface(coll, mat, "nigoriike", grow(NIGORI, .22), WLO["nigori"], "#6E9C92", .46, .85, flow=(-.9, -.3), pool="濁池")
    surface(coll, mat, "choshiike", grow(CHOSHI, .20), WLO["choshi"], "#3A8C9E", .36, 2.45, pool="銚子池")
    surface(coll, mat, "kagamiike", grow(KAGAMI, .22), WLO["kagami"], "#5E8F9C", .52, .46, pool="鏡池")
    band = lambda P, w: BA.ribbon2(P, w)
    B = BROOK[BA.sdf(BROOK, OUTER) > -.6]
    B = B[BA.sdf(B, NIGORI) > -.5]
    f = oshino_fields()
    e = BA.Field(lambda Q: np.maximum.reduce([f["pools"](Q)["brook"] - .22, -(sdf(Q, OUTER) - .16), -(sdf(Q, NIGORI) - .16)]), -26, 8, -2, 13, .12)
    L = max((P for P, c in e.contour(0.0, .5) if c), key=len)
    surface(coll, mat, "kogawa", L, WLO["brook"], "#5FA6B4", .34, .50, flow=(-1, -.15), pool="小河")
    e = BA.Field(lambda Q: np.maximum(f["pools"](Q)["brook_w"] - .22, -(sdf(Q, NIGORI) - .16)), -42, -24, -9, 2, .12)
    L = max((P for P, c in e.contour(0.0, .5) if c), key=len)
    surface(coll, mat, "kogawa_nishi", L, WLO["brook_w"], "#5FA6B4", .34, .46, flow=(-1, -.1), pool="小河")
    e = BA.Field(lambda Q: np.maximum.reduce([f["pools"](Q)["rill"] - .20, -(sdf(Q, WAKU) - .16), -(sdf(Q, NIGORI) - .16)]), -26, -10, -8, 1, .10)
    L = max((P for P, c in e.contour(0.0, .4) if c), key=len)
    surface(coll, mat, "wakimizu", L, WLO["rill"], "#5FA6B4", .34, .24, flow=(-1, .2), pool="湧池出水")


def oshino_banks(coll, others):
    """护岸石、水草、池底的石头、岸边的草木。"""
    a, st = Asm("BANKS_oshino", 1312), Asm("STONES_oshino", 1312)                       # st：石头，踩得上去
    st.rng = a.rng
    g, f = a.rng, oshino_fields()
    near = lambda n: lambda x, y: min(f["pools"](arr2(x, y))[q][0] for q in n) < .4
    gz = lambda x, y: float(oshino_z(x, y, True))
    hall = lambda x, y: abs(x - HALL[0]) < 2.9 and y > HALL[1] - 4.4
    rim(st, WAKU, gz, WLO["waku"], (.70, 1.20), .74, hall, inset=.05)
    rim(st, WAKU, -.22, WLO["waku"], (.55, .95), .66, lambda x, y: not hall(x, y), inset=-.10, rise=(-.06, .10))
    rim(st, OUTER, gz, WLO["outer"], (.74, 1.25), .94, lambda x, y: x < 7.4 and 4.4 < y < 8.2 or (abs(y + 1.0) < 1.4 and x < 6) or (abs(x - 17) < 1.3 and y > 7) or (x > 28 and (abs(y + 1) < 3.2 or abs(y - 3.7) < 1.1)) or (11.6 < x < 21.4 and y < -10) or BA.seg_dist(arr2(x, y), arr2(25.3, 4.7), arr2(27.9, 8.0))[0] < 1.15, inset=.05)
    isle = np.stack([ISLE[0] + ROUT * np.cos(np.linspace(0, TAU, 60)[:-1]), ISLE[1] + ROUT * np.sin(np.linspace(0, TAU, 60)[:-1])], 1)
    rim(st, isle[::-1], .02, WLO["outer"], (.66, 1.05), .90, lambda x, y: (abs(y + 1) < 1.2 and x < 11) or (abs(x - 17) < 1.2 and y > 5), moss=.75, inset=.08)
    rim(st, NIGORI, gz, WLO["nigori"], (.55, .95), 1.25, near(("brook", "brook_w", "rill")), near=9)
    rim(st, CHOSHI, gz, WLO["choshi"], (.55, .95), .95, near=1.1)
    rim(st, KAGAMI, gz, WLO["kagami"], (.50, 1.0), .70, lambda x, y: y > 29.1, inset=.05, near=1.1)
    for P, w, wl in ((BROOK, 1.42, WLO["brook"]), (BROOK_W, 1.38, WLO["brook_w"])):                 # 小河两岸，石头稀一些
        for s in SIDES:
            t = unit(np.gradient(P, axis=0))
            E = P + np.stack([-t[:, 1], t[:, 0]], 1) * s * w
            rim(st, E, gz, wl, (.40, .85), 1.9, lambda x, y: f["P"](x, y) < -.35 or (abs(x - WHEEL_AT[0]) < 2.8 and y > 8) or abs(x + 18.2) < 1.4 or abs(x - .48) < 3.2 or x < -36.6, moss=.6, closed=False, near=9)
    for x, y, s in ((-11.8, -9.6, 1.0), (-6.4, -10.6, .8), (-5.2, -5.4, 1.1), (-12.6, -4.6, .7), (-9.8, -11.2, .6), (7.4, -4.0, .8), (6.4, 2.6, .7), (13.0, 8.0, .6), (26.6, 1.0, .9), (22.4, -9.2, .8), (9.4, -8.6, .7), (-25.4, -3.4, .7), (-27.0, -.6, .6),
                    (-27.6, -25.8, .9), (-24.4, -23.6, .7), (-30.2, -23.6, .7), (32.2, 26.2, .6), (37.0, 28.6, .8), (34.8, 26.0, .5)):                                                 # 池里的石头
        z = float(oshino_z(x, y))
        stone_at(st, x, y, z - .15, s, wl=-.46, moss=.1, base="#7F8A82", n=11)
    for i in range(46):                                                                             # 小河床上露头的石头
        P = BROOK if i % 3 else BROOK_W
        x, y = P[int(g.integers(4, len(P) - 3))] + g.normal(0, .55, 2)
        if abs(x - WHEEL_AT[0]) < 2.4 or f["P"](x, y) > -.25 or x < -36.5:
            continue
        stone_at(st, x, y, float(oshino_z(x, y)) - .08, g.uniform(.28, .55), wl=-.52, moss=.3, n=9)
    # ---- 水草
    n = 0
    while n < 58:
        x, y = [g.uniform(*q) for q in (((-15, -3), (-13, -2)), ((4, 29), (-12, 9)), ((-32, -20), (-28, -19)), ((-29, -22), (-5, 2)))[n % 4]]
        p = f["pools"](arr2(x, y))
        k = min(p, key=lambda q: p[q][0])
        if not -3.2 < p[k][0] < -.45:
            n += p[k][0] < -3 and g.random() < .02
            continue
        n += 1
        z = float(oshino_z(x, y))
        weeds(a, x, y, z, 13, g.uniform(.28, .50), float(np.clip((WLO[k] - z) * .62, .16, .75)), lean=(-.5, -.1) if k in ("nigori", "brook") else tuple(g.normal(0, .25, 2)), pal=[("#4F7F3C", "#6B9A45", "#3F6E3E"), ("#5C8F52", "#86B05A", "#47794E"), ("#7C8F45", "#97A857", "#5E7A3C")][n % 3])
    # ---- 岸边：菖蒲、草丛、灌木
    for x, y, h, fl in ((-15.9, -7.0, .95, None), (-13.4, -12.9, .9, "#6C5FB0"), (-3.2, -11.6, .85, "#6C5FB0"), (-3.0, -3.0, .9, None), (5.2, -9.0, 1.0, "#6C5FB0"), (9.0, 9.0, .95, None), (25.6, -10.2, 1.05, None), (26.6, -9.2, 1.0, "#6C5FB0"), (22.8, 9.6, .9, None), (-22.0, 2.6, 1.0, None), (-29.6, 1.6, 1.1, None),
                        (-28.6, -6.0, 1.0, "#6C5FB0"), (-20.8, -4.6, .9, None), (-33.2, -23.2, 1.2, None), (-24.8, -29.0, 1.2, None), (-29.4, -29.0, 1.1, None), (-20.0, -22.8, 1.0, "#6C5FB0"), (28.2, 29.8, 1.3, None), (32.8, 32.8, 1.4, None), (37.6, 32.4, 1.3, None), (39.9, 30.6, 1.2, None), (-16.2, 10.6, .9, None), (-4.0, 10.8, .9, None), (-21.4, 7.4, .9, None),
                        (-33.4, -1.6, 1.0, None), (-34.0, -6.2, 1.0, None), (11.6, 4.9, .7, None), (22.6, -6.4, .7, None)):
        x, y = beside(x, y, .78)
        reeds(a, x, y, float(oshino_z(x, y)) - .04, 20, h, .38, flower=fl)
    tp = []
    while len(tp) < 190:
        x, y = g.uniform(-OX + 2, OX - 2), g.uniform(-OY + 2, OY - 2)
        p, d = float(f["P"](x, y)), float(f["D"](x, y))
        if d < .12 or p < .12 or (p > 1.1 and g.random() < .82):
            continue
        tp.append((x, y, float(oshino_z(x, y)), g.uniform(.8, 1.7)))
    tp = [q for q in tp if by_works(q[0], q[1]) > .34]
    BA.tufts(a, tp, .23, ("#5F8E38", "#78A446", "#93B858"), 7)
    for x, y, rx, ry, h, fl in ((-5.6, -23.6, .9, .7, .62, 0), (-7.6, -19.8, 1.0, .8, .7, 1), (-19.8, -13.2, .9, .7, .7, 0), (-14.0, -20.6, 1.1, .8, .75, 0), (31.2, 17.4, .8, .6, .6, 0), (-8.0, 20.6, .8, .6, .6, 1), (37.2, 11.6, .9, .7, .7, 0), (40.6, 3.4, 1.0, .9, .85, 1), (40.6, -5.4, 1.0, 1.0, .85, 0), (22.8, -18.6, 1.3, .8, .8, 0), (14.6, -18.8, 1.2, .8, .8, 1),
                                (-8.0, 13.2, .8, .7, .65, 0), (-12.4, 18.2, .9, .7, .7, 0), (-14.6, 21.4, .8, .9, .8, 0), (-35.8, 19.8, .9, 1.2, .9, 0), (-31.4, 12.8, 1.0, .6, .65, 1), (-22.8, 11.8, 1.0, .7, .65, 0), (-36.6, 8.2, .9, 1.1, .85, 0), (-35.2, -11.0, 1.1, 1.0, .85, 0), (-12.6, 5.2, .8, .6, .6, 0), (-22.6, -8.4, .9, .8, .65, 1), (-8.6, 26.4, .9, .8, .7, 0)):
        shrub(a, x, y, float(oshino_z(x, y)) - .05, rx, ry, h, flower=("#D9718C", "#E58FA5") if fl else None)
    fern(a, [(x + g.normal(0, .10), y + g.normal(0, .10), float(oshino_z(x, y, True)) - .03, g.uniform(.7, 1.1)) for x, y in (beside(*q, .62) for q in ((-15.8, -9.6), (-12.2, -13.6), (-16.3, -3.9), (4.0, -4.2), (4.4, 4.2), (13.6, 9.6), (28.6, -4.6), (-22.0, .8), (-9.4, 12.4), (-15.8, 11.3), (24.4, -10.8), (23.4, -12.7), (9.4, -11.2), (-33.0, -24.2), (-26.8, -29.0)))])
    # ---- 水面漂着的叶子（睡莲叶一样的小圆片）
    for i in range(46):
        x, y = g.uniform(28, 40.4), g.uniform(23.6, 31.6)
        if f["pools"](arr2(x, y))["kagami"][0] > -.5:
            continue
        t = np.arange(7) * TAU / 7.6 + g.uniform(0, 6)
        s = g.uniform(.09, .17)
        a.paint(K.Piece(np.column_stack([x + s * np.cos(t), y + s * np.sin(t), np.full(7, WLO["kagami"] + .012)]), [tuple(range(7))], None, np.zeros((7, 2))), np.tile(K.srgb(["#7FA04A", "#93AE57", "#A9A65A"][i % 3]), (7, 1)), "plant", nrm=np.tile(UP, (7, 1)), occ=0)
    stones = st.close(coll, occ=.9, others=others)
    return a.close(coll, occ=.9, others=[*others, stones]), walkable(stones)


def walkable(ob, top=9.0):
    """记下这件照它自己的面走：低于 top 米、朝上的硬面都踩得住（页面 sights.js 的 bed），不用另写 WALK_。"""
    ob["walk"] = float(top)
    return ob


def arch_bridge(a, coll, p0, p1, w=1.7, rise=.55, z0=.03, tag="bridge", h=.82, planks=True, head=None):
    """圆木拱桥：两根弯梁、横铺桥板、弧形的扶手。head：从桥下水里过的人头顶多高，桥底比它低的那几段挡住。"""
    r = a.rng
    p0, p1 = A3(*p0, z0), A3(*p1, z0)
    L = float(np.linalg.norm(p1 - p0))
    yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    with a.at(tuple(p0), yaw=yaw):
        zf = lambda x: rise * math.sin(pi * np.clip(x / L, 0, 1)) ** 1.15 if rise else 0.0
        xs = np.linspace(0, L, 13)
        for s in SIDES:
            a.put(K.tube([(x, s * (w / 2 - .12), zf(x) - .13) for x in xs], .105, 7, r, .02), "bark", LOG[1], .04, smooth=True)
        n = int(L / .30)
        for i in range(n):
            x0, x1 = L * i / n, L * (i + 1) / n
            m, z = (x0 + x1) / 2, (zf(x0) + zf(x1)) / 2
            sl = math.atan2(zf(x1) - zf(x0), x1 - x0)
            p = K.plank(r, w + r.uniform(-.03, .05), L / n * .95, .055, bevel=.012, segs=1, warp=.002).turn(0, 0, pi / 2).turn(0, -sl, 0).move(m, -w / 2, z)
            a.put(p, "wood", ["#A58A68", "#988060", "#B09470"][int(r.integers(3))], .04)
        m = max(2, int(round(L / 1.5)))
        for s in SIDES:
            y = s * (w / 2 - .02)
            for i in range(m + 1):
                x = .10 + (L - .20) * i / m
                a.put(K.tube([(x, y, zf(x) - .30), (x, y, zf(x) + h + .05)], .058, 7, r, .03), "bark", LOG[i % 4], .04, smooth=True)
            for v, q in ((h - .03, .052), (h * .52, .040)):
                a.put(K.tube([(x, y, zf(x) + v) for x in np.linspace(-.12, L + .12, 11)], q, 6, r, .03), "bark", LOG[0], .04, smooth=True)
            solid(a, coll, tag, (L / 2, y, rise * .6 + h / 2 - .1), (L + .24, .12, h + rise + .5))
        deck(a, coll, tag, [[(x, -w / 2, zf(x) + .03), (x, w / 2, zf(x) + .03)] for x in np.r_[-.25, xs, L + .25]])
        if head is not None:
            low = [x for x in np.linspace(0, L, 49) if z0 + zf(x) - .24 < head]
            for run in np.split(np.array(low), np.nonzero(np.diff(low) > L / 40)[0] + 1):
                z1 = min(zf(run[0]), zf(run[-1])) - .10
                solid(a, coll, tag, ((run[0] + run[-1]) / 2, 0, z1 - .58), (run[-1] - run[0] + .1, w - .1, 1.16))


def oshino_works(coll, others):
    """桥、栏杆、石碑、木牌、铺石、长凳、灯柱、涵洞。"""
    a, pv = Asm("WORKS_oshino", 1313), Asm("PAVE_oshino", 1313)                          # pv：踩得上去的铺石、池壁，页面照它的面走
    r = pv.rng = a.rng
    gz = lambda x, y: max(0.0, float(oshino_z(x, y, True)))
    cx, cy = ISLE
    arch_bridge(a, coll, (3.0, cy), (cx - ROUT + .5, cy), 1.7, .62, tag="arch", head=-.05)
    arch_bridge(a, coll, (cx, 10.0), (cx, cy + ROUT - .6), 1.6, .22, tag="flatbr", head=-.05)
    arch_bridge(a, coll, (-18.2, 4.1), (-18.2, 9.3), 1.6, .48, tag="brookbr", head=.40)
    arch_bridge(a, coll, (-18.7, -5.9), (-18.6, -2.4), 1.5, .16, tag="rillbr", head=.65)
    # 主路过小河：石板平桥
    for i in range(6):
        x = -1.55 + .82 * i
        pv.put(stub(r, .79, 4.3, .30, .03).move(x, 7.9, -.07), "step", PG.GRANITE[i % 5], .03)
    for s, x in ((-1, -2.05), (1, 3.02)):
        pv.put(stub(r, .30, 4.5, .34, .04).move(x, 7.9, .20), "step", "#BDB9AC", .02)
    # ---- 栏杆
    for P, z, h, step, closed in ORAIL:
        logs(a, coll, "rail", P, gz if z is None else z, h, step, closed=closed, over=.05)
    # ---- 池里圆井似的石砌内壁（中池）
    for lv, n in ((-.18, 30), (-.52, 28), (-.92, 26)):
        for i in range(n):
            b = (i + .5 * (n % 4 == 0) + r.uniform(-.12, .12)) * TAU / n
            q = RIN + .12
            z = lv + r.uniform(-.03, .03)
            p = stub(r, TAU * q / n * .96, .42, .36, .06, .025).turn(0, 0, b + pi / 2).move(cx + q * cos(b), cy + q * sin(b), z)
            pv.paint(p, mix(np.tile(K.srgb(LAVA[int(r.integers(5))]), (12, 1)), "#6F8450" if lv > -.3 else "#3E7E86", np.full(12, .35 if lv > -.3 else .5)) * r.normal(1, .05), "rock", occ=.8)
    # ---- 石碑、池名
    with a.at((-9.4, -21.8, 0)), pv.at((-9.4, -21.8, 0)):
        for w, d, z0, z1 in ((2.3, 1.5, -.5, .22), (1.7, 1.0, .20, .46)):
            pv.put(SH.block(r, w, d, z1 - z0, .05, .015).move(0, 0, (z0 + z1) / 2), "step", "#A9A79C", .02)
        q = [(-.52, .42), (.50, .42), (.56, 1.5), (.44, 2.62), (.10, 2.86), (-.36, 2.74), (-.60, 1.8)]
        V = [(x, y, z) for y in (-.19, .19) for x, z in q]
        a.put(K.Piece(V, SH.orient(V, [tuple(range(7)), tuple(range(7, 14))] + [(j, (j + 1) % 7, 7 + (j + 1) % 7, 7 + j) for j in range(7)]), [0, 0] + [.6] * 7).box_uv(r), "rock", "#7D8488", 0)
        words(a, "忍野八海", (0, 1.58), .42, "#F1EFE4", y=-.198, vert=True, gap=1.12)
        solid(a, coll, "monument", (0, 0, 1.3), (1.7, 1.0, 2.8))
    for x, y, yaw, t_, s_ in ((-.2, -13.9, -.5, "湧池", "わくいけ"), (4.6, -13.2, .25, "中池", "なかいけ"), (-21.0, -6.6, .9, "濁池", "にごりいけ"), (-23.4, -17.3, pi - .3, "銚子池", "ちょうしいけ"), (35.6, 20.6, .15, "鏡池", "かがみいけ"), (-15.8, 17.4, .0, "榛の木林資料館", "")):
        plaque(a, coll, x, y, gz(x, y), t_, yaw, small=s_)
    signpost(a, coll, 4.8, -16.6, 0, [("湧池", -1), ("中池", 1), ("鏡池", 1)], 0, 2.4)
    signpost(a, coll, 5.2, -29.6, 0, [("みやげ", 1)], 0)
    signpost(a, coll, -16.2, 12.3, 0, [("資料館", -1), ("水車", 1)], 0)
    # ---- 村口的石板、踏脚石、路缘
    for y0, y1, x0, x1, n in ((-35.0, -15.6, -.05, 4.05, 16), (-34.6, -16.6, 25.3, 30.5, 13)):
        e = np.linspace(y0, y1, n + 1)
        for i in range(n):
            u = np.r_[x0, np.sort(x0 + (x1 - x0) * (np.arange(1, 3) / 3 + r.uniform(-.06, .06, 2))) if x1 - x0 > 3 else [(x0 + x1) / 2], x1]
            for j in range(len(u) - 1):
                BA.prism(pv, r, rect(u[j] + .02, u[j + 1] - .02, e[i] + .02, e[i + 1] - .02), .035, .08, side=False, bevel=.03, base=PG.GRANITE[int(r.integers(5))], tilt=.004, mat="step")
    P = trail([(-26.0, 15.9), (-25.8, 17.6)], .85)
    for i, (x, y) in enumerate(np.vstack([P, trail([(-17.2, 13.5), (-15.8, 13.65)], .70), trail([(-12.0, 2.85), (-8.0, 2.9), (-2.4, 2.6)], .8), trail([(-20.8, -17.0), (-22.6, -18.0)], .8)])):
        BA.prism(pv, r, BA.roundish(r, (x, y), .38, .30, r.uniform(0, 3), 7), .075, .12, base=LAVA[i % 5], moss=.2)
    # ---- 长凳、灯柱
    for x, y, yaw in OBENCH:
        bench(a, coll, x, y, gz(x, y), yaw)
    for x, y in ((-.9, -32.4), (-.42, -24.57), (13.0, -28.4), (24.6, -23.4), (24.6, -16.6), (36.3, 4.9), (31.6, 12.0), (13.4, 14.4), (-17.0, -9.4), (-16.75, 14.9), (-34.6, 13.6), (-37.4, -14.0)):
        z = gz(x, y)
        PG.bar(a, r, (x, y, z - .4), (x, y, z + 2.5), .10, .10, ["#4A3F36"], "wood", up=(0, -1, 0), bevel=.012)
        a.put(K.lathe([(.12, 0), (.14, .06), (.14, .42), (.12, .48)], 8).move(x, y, z + 2.45), "lamp", "#F4E7C6", .01, smooth=True)
        a.put(K.lathe([(.005, .02), (.18, 0), (.18, .03), (.005, .145)], 8).move(x, y, z + 2.91), "iron", "#3B3632", 0)
        mark(a, coll, "lantern", (x, y, z + 2.68), 0, r=6.0)
        solid(a, coll, "lamp", (x, y, z + 1.3), (.14, .14, 2.8))
    # ---- 西边的路：小河从涵洞底下穿过去
    for s, x in ((1, -37.5),):
        with a.at((x, -4.55, 0), yaw=s * pi / 2), pv.at((x, -4.55, 0), yaw=s * pi / 2):
            arch = [(u, WLO["brook_w"] + .02 + .46 * math.sqrt(max(0, 1 - (u / .95) ** 2))) for u in np.linspace(-.95, .95, 9)]
            SH.stones(a, r, SH.rubble(r, -2.7, 2.7, -1.25, .10, (.74, .42), holes=[(-.92, .92, -1.4, -.20)]), col=LAVA, depth=.10, bevel=.04, lean=True, moss=lambda u, v: .45)
            SH.panel(a, r, -2.7, 2.7, -1.35, .06, "#55564F", "rock", step=.6, holes=[(-.92, .92, -1.4, -.20)])
            for (u0, v0), (u1, v1) in zip(arch[:-1], arch[1:]):
                PG.bar(a, r, (u0, -.06, v0), (u1, -.06, v1), .24, .22, LAVA, "rock", up=(0, -1, 0), bevel=.03)
            for u in np.arange(-2.55, 2.6, .85):
                pv.put(stub(r, .82, .42, .22).move(u, -.02, .18), "step", "#A9A79C", .03)
    V = [(-41.9, -5.5, -1.15), (-37.5, -5.5, -1.15), (-37.5, -3.6, -1.15), (-41.9, -3.6, -1.15), (-41.9, -5.5, -.02), (-37.5, -5.5, -.02), (-37.5, -3.6, -.02), (-41.9, -3.6, -.02)]
    a.put(K.Piece(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (2, 6, 7, 3)]).box_uv(), "rock", "#3A3B38", 0, occ=.3)
    pv.put(K.Piece([(-41.9, -7.4, .02), (-37.4, -7.4, .02), (-37.4, -1.8, .02), (-41.9, -1.8, .02)], [(0, 1, 2, 3)]).box_uv(), "gravel", "#AFA797", 0)
    works = a.close(coll, occ=.7, others=others)
    return works, walkable(pv.close(coll, occ=.7, others=[*others, works]))


def pent(a, u0, u1, y0, y1, z0, z1, seed, col=("#5A6063", "#6C7376"), ends=True):
    """披檐：局部系里从墙上（y1、z1）斜下来到檐口（y0、z0，y0 更靠外）的一片板瓦，下面露椽。"""
    r = a.rng
    s = SH.Slope(lambda u, q: np.stack([np.broadcast_to(u, np.shape(q + u)) + 0.0, y0 + (y1 - y0) * np.broadcast_to(q, np.shape(q + u)) / abs(y1 - y0), z0 + (z1 - z0) * np.broadcast_to(q, np.shape(q + u)) / abs(y1 - y0)], -1), lambda q: (u1 - u0) / 2, abs(y1 - y0))
    m = (u0 + u1) / 2
    with a.at((m, 0, 0)):
        tone = lambda x, q, t: mix(col[0], col[1], np.clip(.5 + 1.1 * nz(x + seed, q, .7, 60), 0, 1))
        PG.plates(a, r, s, tone, "copper", expo=.36, wid=(.50, .75), th=.022, jit=.05)
        PG.bed(a, s, -.02, "#3B3C3B", "copper", 6, 2)
        h = (u1 - u0) / 2
        a.put(K.Piece([(-h, y0, z0 - .09), (h, y0, z0 - .09), (h, y1, z1 - .09), (-h, y1, z1 - .09)], [(3, 2, 1, 0)]).box_uv(r), "wood", "#7A6048", 0, occ=.5)
        PG.bar(a, r, (-h, y0 + .02, z0 - .04), (h, y0 + .02, z0 - .04), .05, .11, TIMD, "wood", lite=True)
        for x in np.arange(-h + .2, h - .1, .62):
            PG.bar(a, r, (x, y0 + .06, z0 - .13), (x, y1, z1 - .13), .06, .08, TIMB, "wood", lite=True)
        if ends:
            for e in SIDES:
                PG.bar(a, r, (e * h, y0, z0 - .05), (e * h, y1, z1 - .05), .05, .15, TIMD, "wood", lite=True)


def plinth(a, coll, hx, hy, h=.22, col=None, down=1.5, x=0, y=0):
    r = a.rng
    for s in SIDES:
        kerb(a, (x - hx - .15, y + s * hy), (x + hx + .15, y + s * hy), .30, h, 1.1, col)
        kerb(a, (x + s * hx, y - hy + .15), (x + s * hx, y + hy - .15), .30, h, 1.1, col)
    q = rect(x - hx + .05, x + hx - .05, y - hy + .05, y + hy - .05)
    V = [(*p, z) for z in (-down, h - .03) for p in q]
    a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]).box_uv(r), "step", "#99958A", 0)


def oshino_shop(coll):
    """中池边的茅葺土产店：高高的茅草顶，南面和西面一圈板瓦披檐，檐下是敞开的摊子。"""
    a = Asm("HOUSE_ike", 1321)
    r = a.rng
    with a.at((*SHOP_P, 0)):
        hx, hy, z1 = 7.2, 3.4, 3.05
        plinth(a, coll, hx + .15, hy + .15)
        thatch(a, 7.9, 4.15, 3.95, 7.1, 5.0, .42, 6, .0, 19, 10, .40, (hx, hy), 1.0, ["#A8946E", "#B09C75", "#9E8A67", "#B5A27C"], "tile", 1, 3.8)
        P = np.array([-7.2, -5.4, -3.6, -1.8, 0, 1.8, 3.6, 5.4, 7.2])
        with a.at((0, -hy, 0)):                                                                # 南面：三间敞开、两间格子
            kinds = ["lat", "open", "open", "shoji", "open", "open", "lat", "shoji"]
            parts = []
            for k, u0, u1 in zip(kinds, P[:-1], P[1:]):
                u0, u1 = u0 + .07, u1 - .07
                parts += [("plaster", u0, u1, 2.35, z1 + .9)] + ([("dark", u0, u1, .22, 2.3)] if k == "open" else [("board", u0, u1, .22, 1.01), (k, u0, u1, .98, 2.3)])
            facade(a, hx, .15, z1 + .9, P, parts, ((.30, .16), (2.35, .15), (z1 + .1, .16)), fine=True)
            for i, (k, u0, u1) in enumerate(zip(kinds, P[:-1], P[1:])):                           # 开间里头的货架
                if k == "open":
                    for q in range(3):
                        PG.bar(a, r, (u0 + .15, .0 - .05 - .12 * (2 - q), .62 + .46 * q), (u1 - .15, .0 - .05 - .12 * (2 - q), .62 + .46 * q), .30, .035, ["#B8966E"], "wood", lite=True)
                        boxes(a, u0 + .2, u1 - .2, -.05 - .12 * (2 - q), .64 + .46 * q, 7, .20, .20)
        for s in SIDES:
            with a.at((s * hx, 0, 0), yaw=s * pi / 2):
                Q = [-3.4, -1.15, 1.15, 3.4]
                facade(a, hy, .15, z1 + .9, Q, [("plaster", -3.33, 3.33, 1.45, z1 + .9), ("board", -3.33, 3.33, .2, 1.45), ("lat", -.95, .95, 1.55, 2.4)], ((.30, .16), (1.48, .13), (2.62, .14), (z1 + .1, .16)))
        with a.at((0, hy, 0), yaw=pi):
            facade(a, hx, .15, z1 + .9, P, [("plaster", -7.13, 7.13, 1.6, z1 + .9), ("board", -7.13, 7.13, .2, 1.6), ("lat", -5.2, -3.8, 1.75, 2.45), ("lat", 3.8, 5.2, 1.75, 2.45), ("board", -.8, .8, .2, 2.3)], ((.30, .16), (1.62, .13), (2.62, .14), (z1 + .1, .16)))
        # 披檐和檐柱
        pent(a, -8.7, 8.7, -5.75, -hy, 2.62, 3.22, 3.0)
        with a.at((-hx, 0, 0), yaw=-pi / 2):
            pent(a, -3.4, 5.75, -1.5, 0, 2.62, 3.22, 5.0)
        for x in (-8.5, -5.4, -1.8, 1.8, 5.4, 8.5):
            PG.bar(a, r, (x, -5.45, .0), (x, -5.45, 2.60), .13, .13, TIMB, "wood", up=(0, -1, 0), bevel=.014)
            a.put(stub(r, .30, .30, .16).move(x, -5.45, .04), "step", "#B5B1A5", .02)
            solid(a, coll, "shopP", (x, -5.45, 1.3), (.16, .16, 2.6))
        for v, h in ((2.52, .15),):
            PG.bar(a, r, (-8.6, -5.45, v), (8.6, -5.45, v), .11, h, TIMB, "wood")
        # 摊子：斜面的货台，水果、腌菜桶、团子
        for x, pal_, k in ((-4.5, ("#D9503A", "#E07A3C", "#C9402F"), 0), (-2.7, ("#E9C24D", "#D9A441", "#EBD27A"), 0), (.9, ("#8FAF4C", "#7A9A44", "#A9C060"), 1), (2.7, ("#7E5A8E", "#694A7C", "#8E6AA0"), 0), (4.5, ("#F0E3C4", "#E2CFA5", "#D8C092"), 1)):
            a.b(x - .80, x + .80, -4.62, -3.95, .12, .62, "#9C7C5C", "wood")
            for q in range(2):
                crate(a, x - .40 + .80 * q, -4.48, .62, .72, .50, .18, pal_, 12)
                crate(a, x - .40 + .80 * q, -4.06, .74, .72, .34, .18, pal_, 8)
            solid(a, coll, "stall", (x, -4.28, 1.2), (1.65, .95, 2.4))                         # 一直挡到檐下，跳不到果筐上去
        for x in (6.1, 6.75):
            a.put(K.lathe([(.24, 0), (.29, .22), (.27, .50), (.24, .52), (.22, .44), (.01, .44)], 12, r, .01).move(x, -4.2, .1), "wood", "#A07E58", .03, smooth=True)
            solid(a, coll, "tub", (x, -4.2, .35), (.5, .5, .56))
        noren(a, -5.2, -2.0, -5.40, 2.44, 4, .52, "#A83E32", "名物団子")
        noren(a, 2.0, 5.2, -5.40, 2.44, 4, .52, "#35567E", "御休み処")
        for x in (-7.6, -.0, 7.6):
            paperlamp(a, coll, x, -5.15, 2.14, .16, .42, word="茶")
        with a.at((0, -5.85, 3.02)):                                                            # 檐上的横匾
            a.B(-1.7, 1.7, .0, .08, -.02, .62, "#6B4F3A", "wood", b=.02)
            words(a, "池畔茶屋", (0, .30), .42, "#F3E7C8", y=-.012)
        solid(a, coll, "ike", (0, 0, 1.7), (2 * hx + .7, 2 * hy + .7, 3.4))                      # 连墙脚那圈石沿一起挡住
        mark(a, coll, "smoke", (3.6, .5, 7.4), 0, size=.5)
        mark(a, coll, "door", (-3.6, -hy - .1, .2), 0, of="ike")
        for i, x in enumerate((-5.4, 5.4)):
            mark(a, coll, "window", (x + (.9 if i else -.9), -hy, 1.6), 0, w=1.6, h=1.3)
    return a.close(coll, occ=.8)


def oshino_house(coll):
    """榛の木林資料館那样的大茅葺民居：两头开山墙的兜式屋顶，南面一溜缘侧和纸门。"""
    a = Asm("HOUSE_shiryokan", 1322)
    r = a.rng
    with a.at((*MUSE, 0)):
        hx, hy, z1 = 7.8, 4.0, 2.9
        plinth(a, coll, hx + .15, hy + .15, .24)
        thatch(a, 9.3, 5.5, 3.25, 9.0, 6.0, .50, 6, .42, 20, 11, .62, (hx, hy), 1.1, ["#96876A", "#A0906F", "#8E7F62", "#A5967A"], "bark", 7, 3.08)
        P = np.linspace(-hx, hx, 9)
        with a.at((0, -hy, 0)):
            parts = []
            for i, (u0, u1) in enumerate(zip(P[:-1], P[1:])):
                u0, u1 = u0 + .08, u1 - .08
                k = "dark" if i == 6 else "board" if i in (0, 7) else "shoji"
                parts += [("plaster", u0, u1, 2.32, z1 + .25), (k, u0, u1, .52 if k == "shoji" else .22, 2.25)]
            facade(a, hx, .2, z1 + .3, P, parts, ((2.30, .15), (z1 + .05, .18)), fine=True)
            for q in range(4):                                                                   # 缘侧：四条长板
                PG.bar(a, r, (-7.6, -.20 - .24 * q, .47), (P[6] - .1, -.20 - .24 * q, .47), .225, .05, ["#A78661", "#B08F69", "#9C7C59"], "wood", segs=3, bevel=.010)
            for x in np.arange(-7.4, P[6], 1.85):
                PG.bar(a, r, (x, -1.0, .05), (x, -1.0, .44), .11, .11, TIMB, "wood", up=(0, -1, 0), lite=True)
            PG.bar(a, r, (-7.6, -1.02, .40), (P[6] - .1, -1.02, .40), .06, .10, TIMD, "wood", lite=True)
            solid(a, coll, "engawa", ((P[6] - 7.7) / 2, -.52, .24), (P[6] + 7.6, 1.0, .48))
            for x in (-5.0, -1.2):
                mark(a, coll, "seat", (x, -.62, .50), 0, n=2, high=.44)
            a.put(SH.block(r, 1.7, .55, .24, .06, .02).move(-3.0, -1.45, .10), "rock", "#8A8B88", .02)
            deck(a, coll, "engawa", [[(-7.6, -1.1, .50), (P[6] - .1, -1.1, .50)], [(-7.6, 0, .50), (P[6] - .1, 0, .50)]])
            mark(a, coll, "door", ((P[6] + P[7]) / 2, -.05, .2), 0, of="shiryokan")
            for i in (1, 3, 5):
                mark(a, coll, "window", ((P[i] + P[i + 1]) / 2, 0, 1.4), 0, w=1.7, h=1.6)
            for q in range(12):                                                                  # 檐下挂着的玉米串
                x = P[6] - .55 + .0 * q
            for x in np.arange(-6.6, 3.6, .68):
                a.put(K.lathe([(.01, -.26), (.05, -.20), (.062, -.02), (.04, .06), (.01, .10)], 6).move(x, -.62, 2.40), "glaze", ["#D9A53C", "#E0B24A", "#C98F34"][int(r.integers(3))], .05, smooth=True)
            PG.bar(a, r, (-6.9, -.62, 2.50), (3.8, -.62, 2.50), .04, .04, ["#A9905F"], "wood", lite=True)
        for s in SIDES:
            with a.at((s * hx, 0, 0), yaw=s * pi / 2):
                Q = [-4, -2, 0, 2, 4]
                facade(a, hy, .2, z1 + .3, Q, [("plaster", -3.92, 3.92, 1.35, z1 + .3), ("board", -3.92, 3.92, .2, 1.35), ("lat", -1.8, -.2, 1.45, 2.2), ("lat", .2, 1.8, 1.45, 2.2)], ((1.38, .13), (2.30, .14), (z1 + .05, .18)))
        with a.at((0, hy, 0), yaw=pi):
            facade(a, hx, .2, z1 + .3, P, [("plaster", -7.72, 7.72, 1.5, z1 + .3), ("board", -7.72, 7.72, .2, 1.5), ("lat", -5.4, -4.2, 1.6, 2.2), ("lat", 1.2, 2.6, 1.6, 2.2), ("board", 4.2, 5.5, .2, 2.2)], ((1.52, .13), (2.30, .14), (z1 + .05, .18)))
        solid(a, coll, "shiryokan", (0, 0, 1.6), (2 * hx + .7, 2 * hy + .3, 3.2))
        solid(a, coll, "shiryokan", (0, hy + .2, 1.6), (2 * hx + .7, .3, 3.2))
        mark(a, coll, "smoke", (-2.0, 0, 9.3), 0, size=.6)
        # 屋边：柴垛、水缸、农具
        for i in range(5):
            for j in range(9 - i):
                x, z = 8.42 + .0 * j, .14 + .20 * i
                a.put(K.tube([(8.25 + r.uniform(-.03, .03), -3.4 + .22 * j + .11 * i, z), (8.95 + r.uniform(-.03, .03), -3.4 + .22 * j + .11 * i, z)], .10, 6, r, .04), "bark", LOG[int(r.integers(4))], .06)
        solid(a, coll, "wood", (8.6, -2.5, .5), (.8, 2.2, 1.0))
        a.put(K.lathe([(.26, 0), (.38, .18), (.42, .46), (.36, .72), (.32, .74), (.30, .66), (.01, .64)], 14, r, .01).move(6.6, -4.9, 0), "iron", "#6D5140", .02, smooth=True)
        a.put(K.lathe([(.01, 0), (.30, .001)], 14).move(6.6, -4.9, .67), "iron", "#5E93A6", 0)
        solid(a, coll, "jar", (6.6, -4.9, .35), (.8, .8, .7))
    return a.close(coll, occ=.9)


def oshino_hall(coll):
    """湧池边挑出水面的茅葺小亭：四面敞着，里头两张长桌。"""
    a = Asm("HOUSE_tei", 1323)
    r = a.rng
    with a.at((*HALL, 0)):
        hx, hy = 2.55, 2.05
        for i in range(17):                                                                      # 地板往水面挑出一截
            y = -2.55 + .30 * i
            PG.bar(a, r, (-2.8, y, .17), (2.8, y, .17), .285, .06, ["#A08362", "#94785A", "#AC8F6C"], "wood", segs=2, bevel=.010)
        for x in (-2.6, 0, 2.6):
            PG.bar(a, r, (x, -2.6, .06), (x, 2.4, .06), .14, .16, TIMD, "wood")
            for y in (-2.35,):
                PG.bar(a, r, (x, y, -2.2), (x, y, .0), .15, .15, TIMD, "wood", up=(0, -1, 0))
                solid(a, coll, "tei", (x, y, -1.1), (.2, .2, 2.2))
            for y in (-.6, 1.0, 2.2):
                a.put(stub(r, .36, .36, .5, .05).move(x, y, -.22), "rock", "#85867F", .03)
        PG.bar(a, r, (-2.8, -2.62, .10), (2.8, -2.62, .10), .06, .22, TIMB, "wood")
        thatch(a, 3.65, 3.1, 2.95, 5.75, 1.6, .36, 6, .38, 12, 10, .70, (hx, hy), .8, ["#94866A", "#9E9070", "#8B7D61"], "bark", 12, 3.04)
        for i in range(10):                                                                      # 顶棚：竹片编的平顶
            y = (-1 + (i + .5) / 5) * (hy + .10)
            a.b(-hx - .10, hx + .10, y - (hy + .1) / 10 - .004, y + (hy + .1) / 10 + .004, 3.255 + .006 * (i % 2), 3.29, ["#A8925F", "#9A8455", "#B49D68"][i % 3], "wood", skip="tlr")
        for x in np.linspace(-hx + .4, hx - .4, 5):
            a.put(K.tube([(x, -hy, 3.225), (x, hy, 3.225)], .03, 6, caps=False), "wood", "#8E7A4E", .04, smooth=True)
        for x in (-hx, 0, hx):
            for y in (-hy, hy):
                if x == 0 and y > 0:                                                             # 后面正中是进出口
                    continue
                PG.bar(a, r, (x, y, .18), (x, y, 3.05), .16, .16, TIMB, "wood", up=(0, -1, 0), bevel=.016)
                solid(a, coll, "tei", (x, y, 1.4), (.2, .2, 2.8))
        for y in (-hy, hy):
            for v, h in ((2.55, .16), (3.0, .16)):
                PG.bar(a, r, (-hx - .2, y, v), (hx + .2, y, v), .12, h, TIMB, "wood", bevel=.012)
        for x in (-hx, hx):
            for v, h in ((2.45, .14), (2.92, .16)):
                PG.bar(a, r, (x, -hy - .2, v), (x, hy + .2, v), .12, h, TIMB, "wood", bevel=.012)
        for y0, y1, x in ((-hy, hy, -hx), (-hy, hy, hx)):                                          # 两侧矮栏和格子
            with a.at((x, 0, 0), yaw=pi / 2 if x > 0 else -pi / 2):
                boards(a, r, -hy + .08, hy - .08, .22, .85, .0, cols=TIMB, w=.20, both=True)
                PG.bar(a, r, (-hy, 0, .90), (hy, 0, .90), .12, .07, TIMB, "wood")
            solid(a, coll, "tei", (x, 0, .55), (.12, 2 * hy, .8))
        PG.bar(a, r, (-hx, -hy, .92), (hx, -hy, .92), .10, .08, TIMB, "wood")
        PG.bar(a, r, (-hx, -hy, .55), (hx, -hy, .55), .06, .06, TIMB, "wood")
        solid(a, coll, "tei", (0, -hy, .55), (2 * hx, .12, .9))
        for x in (-1.15, 1.15):
            PG.bar(a, r, (x - .85, -.35, .88), (x + .85, -.35, .88), .62, .06, ["#B8966E"], "wood", bevel=.014)
            for u in (-.6, .6):
                PG.bar(a, r, (x + u, -.35, .20), (x + u, -.35, .85), .10, .40, TIMB, "wood", up=(0, -1, 0), lite=True)
            solid(a, coll, "table", (x, -.35, .55), (1.7, .62, .72))
            for y in (-1.1, .45):
                PG.bar(a, r, (x - .8, y, .60), (x + .8, y, .60), .30, .055, ["#A78561"], "wood", bevel=.012)
                for u in (-.6, .6):
                    PG.bar(a, r, (x + u, y, .20), (x + u, y, .58), .08, .24, TIMB, "wood", up=(0, -1, 0), lite=True)
                solid(a, coll, "stool", (x, y, .42), (1.6, .3, .42))
                mark(a, coll, "seat", (x, y, .64), 0 if y > 0 else pi, n=2, high=.44)
        paperlamp(a, coll, 0, 0, 2.30, .20, .46, word="茶")
        deck(a, coll, "tei", [[(-2.8, -2.7, .20), (2.8, -2.7, .20)], [(-2.8, 2.4, .20), (2.8, 2.4, .20)]])
        a.put(SH.block(r, 1.6, .5, .16, .05, .02).move(0, 2.72, .06), "rock", "#8F908B", .02)
        solid(a, coll, "tei", (0, 2.72, .02), (1.6, .5, .24))
        solid(a, coll, "tei", (0, -2.4, -.12), (5.6, .5, .5))                                   # 挑在水上的那一头：水里的人不从地板底下穿
    return a.close(coll, occ=.8)


def oshino_mill(coll):
    """水车小屋：寄栋茅葺，南墙外一架大水车，下沿吃进小河。"""
    a = Asm("HOUSE_suisha", 1324)
    r = a.rng
    wx, wy, wz = WHEEL_AT
    with a.at((*MILL, 0)):
        hx, hy = 2.3, 1.85
        plinth(a, coll, hx + .12, hy + .12, .24, LAVA)
        thatch(a, 3.35, 3.25, 2.95, 5.45, 1.15, .36, 6, .0, 12, 11, .60, (hx, hy), .8, ["#A3906A", "#AC9973", "#998663"], "board", 21, 2.88)
        for yaw, w, y in ((0, hx, -hy), (pi, hx, hy), (pi / 2, hy, 0), (-pi / 2, hy, 0)):
            c = (0, y, 0) if y else (hx if yaw > 0 else -hx, 0, 0)
            with a.at(c, yaw=yaw):
                front = abs(yaw + pi / 2) < .1
                parts = [("board", -w + .07, w - .07, .22, 2.9)] + ([("dark", -.45, .45, .24, 2.05)] if front else [("lat", -.7, .7, 1.25, 1.95)])
                facade(a, w, .2, 3.0, (-w, -.5 if front else 0, .5 if front else 0, w), parts, ((.32, .14), (2.10, .12), (2.86, .15)), tone=["#7A6552", "#6C5847", "#87715B"])
        solid(a, coll, "mill", (0, 0, 1.4), (2 * hx + .6, 2 * hy + .6, 2.9))
        mark(a, coll, "door", (-hx - .05, 0, .2), -pi / 2, of="suisha")
    # 轴承座：两边的木架（实物那样的小屋形护罩）
    for y in (wy - .62, wy + .58):
        for s in SIDES:
            PG.bar(a, r, (wx + s * .62, y, -.95), (wx + s * .10, y, wz - .10), .13, .13, TIMD, "wood", up=(0, -1, 0))
        PG.bar(a, r, (wx - .42, y, wz - .20), (wx + .42, y, wz - .20), .16, .16, TIMB, "wood")
    y = wy - .62
    a.b(wx - .20, wx + .20, y - .17, y + .17, wz - .12, wz + .22, "#8A735C", "wood")
    for s in SIDES:
        V = [(wx, y - .24, wz + .42), (wx, y + .24, wz + .42), (wx + s * .34, y + .24, wz + .18), (wx + s * .34, y - .24, wz + .18)]
        a.put(K.Piece(V, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)] + [(3, 2, 1, 0) if s < 0 else (0, 1, 2, 3)]).box_uv(r), "wood", "#8F7860", .02)
    # 引水槽：从东边架过来，水落在轮子上
    fx = wx + 5.0
    for s in SIDES:
        PG.bar(a, r, (fx, wy + s * .22, 2.72), (wx + .30, wy + s * .22, 2.62), .045, .26, TIMB, "wood")
    PG.bar(a, r, (fx, wy, 2.61), (wx + .30, wy, 2.51), .42, .045, TIMB, "wood")
    a.put(K.Piece([(fx, wy - .19, 2.76), (wx + .28, wy - .19, 2.66), (wx + .28, wy + .19, 2.66), (fx, wy + .19, 2.76)], [(0, 3, 2, 1)]).box_uv(r), "iron", "#7DB7CC", 0)
    for x in (fx - .1, fx - 2.2):
        for s in SIDES:
            PG.bar(a, r, (x + .05, wy + s * .42, -.3 if s > 0 else -.95), (x, wy + s * .20, 2.60), .10, .10, TIMD, "wood", up=(0, -1, 0))
            solid(a, coll, "flume", (x + .03, wy + s * .36, .3), (.16, .2, 2.6))
        PG.bar(a, r, (x, wy - .40, 2.48), (x, wy + .40, 2.48), .09, .10, TIMD, "wood")
    a.put(K.tube([(fx + .05, wy, 2.74), (fx + .5, wy + .35, 2.85), (fx + .7, wy + 1.2, 2.2), (fx + .7, wy + 1.4, -.2)], .085, 7, r), "bark", LOG[1], 0, smooth=True)
    solid(a, coll, "flume", (fx + .7, wy + 1.35, .9), (.24, .4, 2.4))
    solid(a, coll, "wheel", (wx, wy + .95, wz), (1.5, 1.0, .5))                                # 轮轴和里侧的轴承架，接到小屋的墙
    body = a.close(coll, occ=.8)
    Rw = 1.82
    water_wheel(coll, "WHEEL_suisha", 1325, Rw, 20, .33, WHEEL_AT, 0.0, "WATER_kogawa")
    solid(a, coll, "wheel", (wx, wy, wz), (2 * Rw * .92, .95, 2 * Rw))
    solid(a, coll, "wheel", (wx, wy - .62, 0), (1.5, .4, 2.0))                               # 外侧的木架
    mark(a, coll, "splash", (wx - .5, wy, WLO["brook"]), 0, size=1.0)
    bpy.context.view_layer.update()
    return body


def oshino_street(coll):
    """进村路边两间土产店：山墙朝路，白灰和深色木架，铺面敞开。"""
    a = Asm("HOUSE_miyage", 1326)
    r = a.rng
    for (cx, cy), word, tone, cloth, seed, menu in ((SHOP_A, "みやげ", TIMB, "#35567E", 5.0, "山の幸"), (SHOP_B, "名産品", ["#6B5443", "#5E4939", "#77604D"], "#A83E32", 9.0, "名水茶")):
        with a.at((cx, cy, 0)):
            D, W = 3.35, 3.75                                                       # 半进深（X）、半面宽（Y）
            plinth(a, coll, D + .1, W + .1, .18)
            keep = PG.copper
            PG.copper = lambda s_: (lambda x, s, t: mix(*(("#62686A", "#757B7C") if seed < 6 else ("#6D5A4C", "#806A59")), np.clip(.5 + 1.2 * nz(x + s_, s, .6, 60), 0, 1)))
            fr, bk = PG.gable(a, r, D + .95, 0.0, 5.05, [(0.0, W + .85, 2.95), (pi, W + .85, 2.95)], seed, lift=.0, thick=.13, a=.92, expo=.42, wid=(.55, .85), raft=(.065, .08, .55, .80), wood=tone, board=.20)
            PG.copper = keep
            for f_, yaw in ((fr, 0.0), (bk, pi)):                                        # 山面压边：盖住瓦板和博风板之间的缝，屋面底下也封一层
                with a.at(yaw=yaw):
                    q_ = np.linspace(-.02, f_.Q, 5)
                    for e in SIDES:
                        P_ = [f_.top(e * (D + .93), max(v, 0), .016) - [0, .02 * (v < 0), 0] for v in q_]
                        for u, v in zip(P_[:-1], P_[1:]):
                            PG.bar(a, r, u, v, .17, .125, "#4E5254" if seed < 6 else "#5A4A3E", "copper", lite=True)
                    V_ = np.array([f_.top(e * (D + .93), q, -.035) for q in (0, f_.Q / 2, f_.Q) for e in SIDES])
                    a.put(K.Piece(V_, [(2, 3, 1, 0), (4, 5, 3, 2)]).box_uv(r), "wood", "#4A3B30", 0)
            PG.bar(a, r, (-D - 1.0, 0, 5.12), (D + 1.0, 0, 5.12), .34, .16, "#4E5254", "copper", segs=3, bevel=.02)
            roof = lambda y: 5.05 - (5.05 - 2.95) * (np.abs(y) / (W + .85)) ** 1.0
            under = lambda u: roof(u) - .22
            # 正面（朝 −X）
            with a.at((-D, 0, 0), yaw=-pi / 2):
                SH.panel(a, r, -W, W, 2.35, 5.0, "#EFE6D0", "white", step=.7, top=under, wob=.003)
                for u in (-W, -W + 1.35, W - 1.35, W) if seed < 6 else (-W, -1.25, 1.25, W):
                    PG.bar(a, r, (u, -.02, .1), (u, -.02, float(under(u)) - .02), .17, .17, tone, "wood", up=(0, -1, 0), bevel=.014)
                    solid(a, coll, "shopP", (u, -.02, 1.4), (.18, .18, 2.8))
                for v, h, w in ((2.35, .20, W + .1), (3.05, .15, W + .0), (3.85, .13, 2.2)):
                    PG.bar(a, r, (-w, -.05, v), (w, -.05, v), .12, h, tone, "wood", bevel=.012)
                for u in (-.9, .9):
                    PG.bar(a, r, (u, -.03, 3.1), (u, -.03, float(under(u))), .12, .10, tone, "wood", up=(0, -1, 0), lite=True)
                lattice(a, r, -.80, .80, 3.14, 3.76, -.03, 7, 2, tone)
                mark(a, coll, "window", (0, 0, 3.45), 0, w=1.6, h=.6)
                back = 1.75                                                                 # 铺面往里 1.75 m 才是后墙
                a.put(K.Piece([(-W, back, .18), (W, back, .18), (W, back, 2.35), (-W, back, 2.35)], [(0, 1, 2, 3)]).box_uv(r), "white", "#D9C7A2", 0)
                a.put(K.Piece([(-W, 0, 2.30), (W, 0, 2.30), (W, back, 2.30), (-W, back, 2.30)], [(3, 2, 1, 0)]).box_uv(r), "wood", "#6E5846", 0)
                a.put(K.Piece([(-W, 0, .185), (W, 0, .185), (W, back, .185), (-W, back, .185)], [(0, 1, 2, 3)]).box_uv(r), "step", "#A9A498", 0)
                for s in SIDES:
                    a.put(K.Piece([(s * (W - .05), 0, .18), (s * (W - .05), back, .18), (s * (W - .05), back, 2.35), (s * (W - .05), 0, 2.35)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]).box_uv(r), "white", "#D9C7A2", 0)
                for q in range(4):                                                              # 后墙货架
                    PG.bar(a, r, (-W + .2, back - .18, .75 + .42 * q), (W - .2, back - .18, .75 + .42 * q), .30, .035, ["#B8966E"], "wood", lite=True)
                    boxes(a, -W + .3, W - .3, back - .18, .77 + .42 * q, 10, .24, .22)
                for i, u in enumerate((-2.55, -.95, .95, 2.55)):                                  # 前台：斜摆的筐
                    a.b(u - .72, u + .72, .10, .82, .18, .66, "#9C7C5C", "wood")
                    p_ = [("#D9503A", "#E07A3C", "#C9402F"), ("#E9C24D", "#D9A441", "#EBD27A"), ("#8FAF4C", "#7A9A44", "#A9C060"), ("#E9DDC2", "#D8C092", "#C8A878")][(i + int(seed)) % 4]
                    for q in SIDES:
                        crate(a, u + q * .36, .28, .66, .66, .36, .16, p_, 8)
                        boxes(a, u + q * .36 - .30, u + q * .36 + .30, .64, .66, 4, .24, .24)
                noren(a, -W + .3, W - .3, -.17, 2.24, 6, .40, cloth, " 名水の里 " if seed < 6 else " 忍野名物 ")
                for u in (-W + .55, W - .55):
                    paperlamp(a, coll, u, -.62, 2.38, .17, .46, word="酒" if u < 0 else "茶")
                PG.bar(a, r, (-W, -.95, 2.70), (-W + .001, -.05, 2.70), .06, .06, tone, "wood", lite=True)
                with a.at((0, -.16, 2.58)):                                                      # 招牌
                    n = len(word)
                    a.B(-.26 * n - .2, .26 * n + .2, .0, .07, -.02, .58, "#C6A376" if seed < 6 else "#5B4334", "wood", b=.02)
                    words(a, word, (0, .28), .40, "#2B2624" if seed < 6 else "#F1E6CC", y=-.012)
                with a.at((W - .35, -1.05, 0), yaw=.25):                                          # 立在门口的旗
                    a.put(K.tube([(0, 0, 0), (0, 0, 2.7)], .018, 5), "iron", "#E9E6DC", 0)
                    f = lambda u, v: np.stack([.02 + .46 * u, .03 * np.sin(v * 5 + u * 3), 2.62 - 1.75 * v], 1)
                    a.put(K.sheet(f, 3, 6, .46, 1.75, flip=True), "cloth", cloth, .02, smooth=True, sway=np.tile([0, .02, .05, .08], 7), occ=.2)
                    words(a, menu, (.25, 1.76), .30, "#F6F0E2", y=-.05, vert=True, gap=1.25)
                    solid(a, coll, "flag", (0, 0, .4), (.16, .16, .8))
                mark(a, coll, "folk", (-1.7, 1.15, .19), 0, role="shopkeeper")
            for s in SIDES:                                                                       # 两侧墙
                with a.at((0, s * W, 0), yaw=pi if s > 0 else 0.0):
                    facade(a, D, .1, float(under(W)) - .0, (-D, 0, D), [("plaster", -D + .08, D - .08, 1.4, float(under(W))), ("board", -D + .08, D - .08, .16, 1.4), ("lat", .5, 2.3, 1.5, 2.2)], ((1.42, .12), (2.35, .14)), tone=tone)
            with a.at((D, 0, 0), yaw=pi / 2):                                                     # 背面
                SH.panel(a, r, -W, W, .16, 5.0, "#E9DFC6", "white", step=.9, top=under, wob=.003)
                boards(a, r, -W + .08, W - .08, .16, 1.4, .02, cols=tone, w=.30)
                for u in (-W, -1.25, 1.25, W):
                    PG.bar(a, r, (u, -.02, .1), (u, -.02, float(under(u)) - .02), .15, .15, tone, "wood", up=(0, -1, 0), lite=True)
                for v in (1.42, 2.35, 3.05):
                    PG.bar(a, r, (-W, -.05, v), (W, -.05, v), .10, .14, tone, "wood", lite=True)
                boards(a, r, -.5, .5, .2, 2.2, .06, cols=TIMD, w=.2)
                lattice(a, r, 1.7, 3.1, 1.5, 2.2, -.04, 6, 2, tone)
            solid(a, coll, "shop", (1.1, 0, 1.4), (2 * D - 1.45, 2 * W + .1, 2.9))
            solid(a, coll, "shop", (-D + .48, 0, 1.2), (.80, 2 * W - .3, 2.3))
            for s in SIDES:
                solid(a, coll, "shop", (.12, s * (W + .1), 1.4), (2 * D + .5, .5, 2.9))
            bench(a, coll, -D - 1.1, -1.0, .02, -pi / 2, 1.6)
    return a.close(coll, occ=.8)


def oshino(coll):
    parts = [oshino_shop(coll), oshino_house(coll), oshino_hall(coll), oshino_mill(coll), oshino_street(coll)]
    for i in (0, 1, 3, 4):                                                                    # 屋基、门槛石、铺面的地坪也照自己的面走；亭子架在水上，另有 WALK_tei
        walkable(parts[i], .52)
    for ob, z in zip(parts, (3.4, 3.2, 3.0, 2.9, 2.9)):                                       # 屋面照模型量出来登记（页面的 roofGaps），这个高度以上的墙也挡人：站得住、飞不进屋顶
        ob["roof"] = z
    oshino_ground(coll, [*parts, *oshino_works(coll, ()), *oshino_banks(coll, ())])
    oshino_waters(coll, mat_view("MAT_M13_WT_Water", dict(flat="#7FC0CC")))
    t = Asm("TMP", 77)
    # 中轴线两侧空着，树都在边上，最高 9 米：往 +Y 看过去要看得见整座富士山
    for k, x, y, h in (("oak", -21.0, -11.6, 9), ("sakura", -13.6, -24.0, 6.5), ("sakura", -17.0, -31.0, 7), ("birch", -36.0, -10.6, 8), ("oak", -36.0, -17.0, 8.5), ("spruce", -36.6, -31.4, 9), ("spruce", -32.6, -33.6, 8.5), ("sakura", -23.4, 9.6, 6.5), ("oak", -36.4, 4.4, 8.0), ("spruce", -37.0, 27.0, 9), ("spruce", -36.4, 33.0, 9),
                       ("oak", -27.0, 32.4, 8), ("birch", -18.6, 32.0, 7.5), ("sakura", 13.4, 32.4, 6), ("oak", 24.0, 31.6, 8), ("sakura", 39.6, 11.4, 6.0), ("birch", 41.0, 5.6, 7.0), ("oak", 34.6, -14.0, 7.0), ("spruce", 40.0, -13.4, 9), ("sakura", 16.2, -21.4, 6.5), ("oak", 14.2, -32.4, 8.5), ("birch", 21.4, -32.8, 8), ("sakura", 21.6, -20.6, 6)):
        tree(t, coll, k, x, y, float(oshino_z(x, y, True)), h)
    for x, y in ((-2.5, 28.3), (.6, 28.3), (1.7, 28.3), (3.1, 28.25), (7.9, 28.3), (4.4, 26.6)):                             # 展望台顶上看富士山的（台子在 oshino2 包里，页面按脚下的面落地）
        mark(t, coll, "folk", (x, y, 3.63), pi)
    for x, y, yaw, kw in ((2.6, -8.8, -1.9, {}), (-1.4, -4.4, 1.4, {}), (1.2, -24.0, 0, dict(pose="walk")), (3.0, -30.0, 2.8, dict(pose="walk")), (20.6, -5.6, 2.2, {}), (12.0, 2.6, -2.6, {}), (20.6, 12.9, .2, {}), (34.4, 21.0, 2.9, {}), (-17.4, 12.9, 1.8, {}), (-24.0, 15.8, 3.0, {}), (-26.4, -17.9, .2, {}), (28.6, -22.6, 1.5, {}), (27.4, -29.4, 1.7, {}), (-18.4, -4.0, 1.9, {}), (28.6, 13.0, -1.4, dict(pose="walk")),
                         (13.2, -10.4, pi, {}), (14.3, -10.3, pi, {}), (17.2, -10.4, pi - .2, {}), (18.4, -10.3, pi, {}), (20.1, -10.6, 2.8, {}), (12.4, -12.2, -pi / 2, {}), (7.0, -11.5, 2.5, {}), (2.4, -5.2, 1.6, {}), (22.4, 11.0, .3, {}), (15.2, 11.4, .1, {}),       # 木台上、池边扒着栏杆看鱼的
                         (.3, -22.1, -pi / 2, {}), (.2, -26.4, -pi / 2, {}), (3.8, -23.0, pi / 2, {}), (3.9, -18.8, pi / 2, {}), (.4, -18.4, -pi / 2, {}), (9.6, 17.4, pi / 2, {}), (3.6, 18.4, pi, {})):
        mark(t, coll, "folk", (x, y, .05), yaw, **kw)
    w = lambda n, d=0: WLO[n] - d
    school(coll, [(-9.0, -8.0, w("waku", 1.3), .4, "wakuike"), (-7.8, -6.7, w("waku", .8), 2.2, "wakuike"), (-10.4, -7.6, w("waku", 1.6), -1.0, "wakuike"), (-10.2, -10.0, w("waku", .8), 3.0, "wakuike"), (16.2, -.2, w("naka", 1.2), 1.0, "nakaike"), (18.0, -2.2, w("naka", 1.8), -2.0, "nakaike"), (17.4, .8, w("naka", .8), 2.8, "nakaike"),
                  (8.0, -5.6, w("outer", .7), 1.9, "nakaike_soto"), (6.6, 3.6, w("outer", .7), .8, "nakaike_soto"), (26.6, -2.8, w("outer", .75), 1.4, "nakaike_soto"), (20.0, 7.6, w("outer", .6), 3.0, "nakaike_soto"), (-25.0, -1.4, w("nigori", .36), .2, "nigoriike"), (-27.0, -24.8, w("choshi", 1.0), .5, "choshiike"), (-28.8, -25.4, w("choshi", .8), 2.6, "choshiike")])


# ============================================================================ 忍野八海 第二包 oshino2：和 oshino 同一个场地原点，页面把两个包叠在一起
# 展望台、中池边的大水车小屋、水上茅亭、伸进池里的木台、进村路两旁的摊子、名水口、西边的小茅屋和红叶、锦鲤、池底的深洞
TENBO, IKEM, TEI2, HUT2 = (3.0, 25.2), (33.0, -1.0), (25.3, 4.7), (-31.0, 8.0)          # 展望台、大水车小屋、水上茅亭、小茅屋
WHEEL2 = (28.95, -1.0, 1.38)
STALLS = [((-2.35, -26.7), pi / 2, "草もち"), ((-2.35, -22.45), pi / 2, "だんご"), ((-2.35, -18.2), pi / 2, "お茶"), ((6.45, -32.5), -pi / 2, "名水"), ((6.45, -23.35), -pi / 2, "とうもろこし"), ((6.45, -19.1), -pi / 2, "鮎")]       # 正面都朝路
HOLES = [("naka", 17.6, -1.7, 1.25), ("waku", -9.2, -7.4, 1.10)]                        # 池底的深洞：哪个池、中心、半径
PIPE = "#E4E2DA"


def pave2(a, x0, x1, y0, y1, z=.035, size=1.25, skip=None):
    """石板地：大小不一的长方板错缝铺。"""
    r = a.rng
    y = y0
    while y < y1 - .3:
        h = min(y1 - y, size * r.uniform(.75, 1.15))
        if y1 - y - h < .4:
            h = y1 - y
        x = x0
        while x < x1 - .2:
            w = min(x1 - x, size * r.uniform(.9, 1.7))
            if x1 - x - w < .5:
                w = x1 - x
            if skip is None or not skip(x + w / 2, y + h / 2):
                BA.prism(a, r, rect(x + .014, x + w - .014, y + .014, y + h - .014), z, .08, side=False, bevel=.02, base=PG.GRANITE[int(r.integers(5))], tilt=.003, mat="step")
            x += w
        y += h


def pipe_rail(a, coll, P, z, h=1.10, step=1.5, col=PIPE):
    """屋顶平台的白漆钢管栏杆。"""
    Q = BA.resample(np.asarray(P, float), step, False)
    for q in Q:
        a.put(K.tube([(*q, z - .02), (*q, z + h)], .024, 6, caps=False), "iron", col, .02, smooth=True)
    for i in range(len(Q) - 1):
        for v, t in ((h, .026), (h * .72, .016), (h * .44, .016), (h * .16, .016)):
            a.put(K.tube([(*Q[i], z + v), (*Q[i + 1], z + v)], t, 6, caps=False), "iron", col, .02, smooth=True)
        d = Q[i + 1] - Q[i]
        solid(a, coll, "prail", (*((Q[i] + Q[i + 1]) / 2), z + h / 2 + .06), (float(np.hypot(*d)), .08, h + .2), math.atan2(d[1], d[0]))


# ---------------------------------------------------------------------------- 店里、摊上摆的东西：一样一份原型，实例铺开（CLUMP_goods / BED_goods）
def fuji_mark(a, x, y, z, s, blue="#3F6FA8", cap="#FBFBF6"):
    """印在盒子、杯子、牌子上的小富士山，朝 −Y。"""
    P = lambda u, v: (x + u * s, y, z + v * s)
    a.put(K.Piece([P(-.5, 0), P(.5, 0), P(.10, .62), P(-.10, .62)], [(0, 1, 2, 3)]).box_uv(), "tone", blue, 0, occ=0)
    a.put(K.Piece([(x + u * s, y - .001, z + v * s) for u, v in ((-.235, .41), (-.10, .33), (0, .42), (.11, .32), (.235, .41), (.10, .625), (-.10, .625))], [tuple(range(7))]).box_uv(), "tone", cap, 0, occ=0)


def gbox(a, x, y, z, w, d, h, col, mat="paper", skip="kb"):
    a.b(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, col, mat, skip=skip)


def price(a, x, y, z, yen, w=.10):
    """价签：斜立的小白卡，黑字红线。"""
    quad(a, [(x - w / 2, y - .022, z), (x + w / 2, y - .022, z), (x + w / 2, y, z + .058), (x - w / 2, y, z + .058)], (0, -1, .3), "tone", "#FBF8EE", 0, occ=0)
    quad(a, [(x - w / 2, y - .0195, z + .044), (x + w / 2, y - .0195, z + .044), (x + w / 2, y - .005, z + .055), (x - w / 2, y - .005, z + .055)], (0, -1, .3), "tone", "#C8402F", 0, occ=0)
    words(a, yen, (x, z + .024), .034, "#2B2624", y=y - .024, gap=.62)


def pr_sweets(a, k=0):
    """銘菓：左边摞着的礼盒，当中敞着的试看盒，右边立着的印富士山的大盒。"""
    r = a.rng
    A_, B_, C_ = [("#C9483A", "#F4EBD3", "#2F5E8C"), ("#4E7F6A", "#F7F0DC", "#B5402F"), ("#7A4F86", "#F3EAD2", "#D7A23A")][k]
    for i in range(3):
        w = .27 - .012 * i
        gbox(a, -.30 + r.normal(0, .006), .0, .062 * i, w, .19, .058, [A_, B_, A_][i])
        a.b(-.30 - .024, -.30 + .024, -.0965, -.0955, .062 * i + .002, .062 * i + .056, "#E8C66A", "tone")
    a.b(-.324, -.276, -.095, .095, .186, .1868, "#E8C66A", "tone")
    gbox(a, .02, 0, 0, .29, .21, .030, B_, skip="kbt")
    quad(a, [(-.125, -.105, .012), (.165, -.105, .012), (.165, .105, .012), (-.125, .105, .012)], (0, 0, 1), "tone", "#D9CDB2", 0)
    for i in range(4):
        for j in range(3):
            gbox(a, -.085 + .070 * i, -.068 + .066 * j, .012, .056, .052, .034, [A_, "#EFE3C8", C_][(i + j) % 3], "glaze")
    quad(a, [(-.125, .105, .03), (.165, .105, .03), (.165, .15, .20), (-.125, .15, .20)], (0, -1, .2), "paper", A_, 0)
    fuji_mark(a, .02, .122, .075, .13, "#F4EBD3" if k else "#FBF6E6", "#FFFFFF")
    gbox(a, .335, .03, 0, .22, .10, .27, C_)
    a.b(.235, .435, -.0215, -.0205, .13, .25, "#F6F1E2", "tone")
    fuji_mark(a, .335, -.0225, .145, .15)
    words(a, "銘菓", (.335, .075), .075, "#F6F1E2", y=-.0225)
    price(a, .02, -.112, 0, ["800", "980", "1200"][k])


def lathe_uv(a, pr, n, at, col, mat="glaze", j=.0, k=None):
    a.put(K.lathe(pr, n).move(*at), mat, col, j, smooth=True, k=k)


def pr_bottles(a):
    """瓶装水：两排，蓝盖、蓝标签、小富士山。"""
    for j, y in enumerate((.055, -.045)):
        for i in range(8):
            x = -.36 + .103 * i + .02 * j
            lathe_uv(a, [(.030, 0), (.034, .012), (.034, .055), (.031, .066), (.034, .078), (.034, .150), (.014, .196), (.014, .204)], 9, (x, y, 0), "#BFDDE8")
            lathe_uv(a, [(.0345, .078), (.0345, .140)], 9, (x, y, 0), "#2F6FB0" if (i + j) % 4 else "#E9F1F4", "tone")
            lathe_uv(a, [(.0165, .202), (.0165, .224), (.001, .2245)], 8, (x, y, 0), "#F4F6F5", "tone")
            if j:
                fuji_mark(a, x, y - .0355, .088, .050, "#F4F6F5" if (i + j) % 4 else "#2F6FB0", "#FFFFFF" if (i + j) % 4 else "#BFDDE8")
    price(a, 0, -.10, 0, "150")


def pr_cans(a):
    """茶筒、果酱罐一排。"""
    for i in range(6):
        x = -.35 + .14 * i
        c = ["#4F7A4E", "#B5402F", "#C79B4A", "#35567E", "#7E5A3E", "#86995A"][i]
        if i % 3 < 2:
            lathe_uv(a, [(.042, 0), (.044, .004), (.044, .150), (.046, .152), (.046, .186), (.043, .190), (.001, .191)], 12, (x, 0, 0), c, "tone")
            a.b(x - .028, x + .028, -.0465, -.0435, .045, .125, "#F3EAD2", "tone")
            a.b(x - .006, x + .006, -.0475, -.0465, .055, .115, "#2B2624", "tone")
        else:
            lathe_uv(a, [(.040, 0), (.048, .010), (.048, .085), (.036, .100), (.036, .106)], 12, (x, 0, 0), ["#8E2F3A", "#C98A2E"][i // 3])
            lathe_uv(a, [(.041, .100), (.043, .128), (.001, .130)], 12, (x, 0, 0), "#EFE3C8", "tone")
            a.b(x - .026, x + .026, -.0505, -.0480, .025, .070, "#F6F1E2", "tone")
    price(a, 0, -.075, 0, "600")


def pr_cards(a):
    """明信片架：三层阶梯木架，插着印了富士山、鸟居、池子、红叶的卡片。"""
    r = a.rng
    for j in range(3):
        a.b(-.40, .40, -.10 + .085 * j, -.02 + .085 * j, 0, .045 + .085 * j, "#B8966E", "wood", skip="kb")
        for i in range(6):
            x, y, z = -.33 + .132 * i, -.055 + .085 * j, .045 + .085 * j
            sky = ["#8EC4E2", "#F2B48C", "#C9DDE6", "#5F8FC0", "#F0D9A8", "#A9CFA0"][(i * 2 + j) % 6]
            q = lambda u, v, o=0: (x + u, y + .030 * v / .1 - o, z + v)
            quad(a, [q(-.054, 0), q(.054, 0), q(.054, .135), q(-.054, .135)], (0, -1, .2), "tone", "#FBFAF4", 0, occ=0)
            quad(a, [q(-.048, .010, .001), q(.048, .010, .001), q(.048, .127, .001), q(-.048, .127, .001)], (0, -1, .2), "tone", sky, 0, occ=0)
            m = (i + j) % 4
            if m < 2:
                fuji_mark(a, x, y + .008, z + .034, .088, "#46597C" if m else "#6C7FA8")
                a.b(x - .048, x + .048, y + .002, y + .003, z + .012, z + .040, "#3F7F8A" if m else "#5E8F4A", "tone")
            elif m == 2:                                                                 # 鸟居
                for u in (-.022, .022):
                    a.b(x + u - .004, x + u + .004, y + .006, y + .007, z + .02, z + .095, "#C8402F", "tone")
                for v, w in ((.092, .040), (.074, .030)):
                    a.b(x - w, x + w, y + .005, y + .006, z + v, z + v + .008, "#C8402F", "tone")
            else:                                                                        # 茅屋、红叶
                a.put(K.Piece([(x - .036, y + .004, z + .045), (x + .036, y + .004, z + .045), (x + .014, y + .004, z + .085), (x - .014, y + .004, z + .085)], [(0, 1, 2, 3)]).box_uv(), "tone", "#8E7F62", 0, occ=0)
                a.b(x - .026, x + .026, y + .005, y + .006, z + .020, z + .046, "#EDE4CC", "tone")
    price(a, .30, -.112, 0, "120")


def pr_keys(a):
    """钥匙扣挂板：木板上三排钩子，挂着小富士山、锦鲤、水车、达摩。"""
    r = a.rng
    a.b(-.40, .40, .02, .045, 0, .36, "#C9AC80", "wood", skip="kb")
    PG.bar(a, r, (-.42, .025, .365), (.42, .025, .365), .06, .025, ["#8A6E50"], "wood", lite=True)
    for j in range(3):
        z = .325 - .112 * j
        for i in range(8):
            x = -.343 + .098 * i
            a.put(K.tube([(x, .02, z), (x, -.012, z), (x, -.014, z + .012)], .0022, 3, caps=False), "iron", "#C9CDCC", 0)
            a.put(K.tube([(x + .010 * cos(t), -.011, z - .012 + .010 * sin(t)) for t in np.linspace(0, TAU, 7)], .0018, 3, caps=False), "iron", "#D8C27A", 0)
            m, y = (i + 2 * j) % 4, -.010
            if m == 0:
                fuji_mark(a, x, y - .002, z - .062, .058)
                quad(a, [(x - .030, y, z - .064), (x + .030, y, z - .064), (x + .008, y, z - .024), (x - .008, y, z - .024)], (0, -1, 0), "tone", "#26466E", 0, occ=0)
            elif m == 1:
                lathe_uv(a, [(.001, -.026), (.011, -.012), (.013, .002), (.007, .016), (.001, .020)], 6, (x, y, z - .044), ["#E07A3C", "#F4F0E8"][i % 2], "tone")
                quad(a, [(x - .012, y, z - .082), (x + .012, y, z - .082), (x + .003, y, z - .066), (x - .003, y, z - .066)], (0, -1, 0), "tone", "#D2452C", 0, occ=0)
            elif m == 2:
                a.put(K.lathe([(.024, -.003), (.024, .003), (.015, .004), (.015, -.004), (.024, -.003)], 10).turn(pi / 2, 0, 0).move(x, y, z - .050), "tone", "#8A6A4A", 0, smooth=True)
                for t in (0, pi / 3, 2 * pi / 3):
                    PG.bar(a, r, (x - .022 * cos(t), y, z - .050 - .022 * sin(t)), (x + .022 * cos(t), y, z - .050 + .022 * sin(t)), .004, .004, ["#6E5438"], "wood", lite=True)
            else:
                lathe_uv(a, [(.001, -.026), (.019, -.018), (.022, 0), (.014, .018), (.001, .024)], 8, (x, y, z - .050), "#C8322A", "tone")
                a.b(x - .010, x + .010, y - .0235, y - .021, z - .056, z - .040, "#F4E9D2", "tone")
    price(a, .30, -.02, 0, "450")


def pr_towels(a):
    """手巾：叠好的三摞，后面横杆上搭着三条。"""
    r = a.rng
    pal = [("#2F5E8C", "#F2EFE6"), ("#B5402F", "#F6EBD6"), ("#4F7A4E", "#EFE9D2"), ("#F2EFE6", "#35567E"), ("#D7A23A", "#7A3B2E")]
    for i, x in enumerate((-.30, -.02, .26)):
        for q in range(4):
            c, s = pal[(i + q) % 5]
            y0 = -.075 + r.normal(0, .004)
            a.b(x - .105, x + .105, y0, y0 + .16, .030 * q, .030 * q + .028, c, "cloth", skip="kb")
            for u in np.arange(-.085, .09, .034):
                a.b(x + u - .006, x + u + .006, y0 - .0012, y0, .030 * q + .003, .030 * q + .025, s, "tone")
    for x in (-.40, .40):
        a.put(K.tube([(x, .10, 0), (x, .10, .33)], .010, 5), "wood", "#8A6E50", 0)
    a.put(K.tube([(-.41, .10, .325), (.41, .10, .325)], .009, 5), "wood", "#8A6E50", 0)
    for i, x in enumerate((-.25, .0, .25)):
        c, s = pal[(i * 2 + 1) % 5]
        f = lambda u, v: np.stack([x - .095 + .19 * u, .088 - .006 * np.sin(u * 9 + i), .33 - .20 * v], 1)
        a.put(K.sheet(f, 3, 2, .19, .20, flip=True), "cloth", c, 0, smooth=True, occ=.2)
        fuji_mark(a, x, .079, .165, .10, s, "#FFFFFF")
    price(a, .02, -.088, 0, "700")


def pr_fuji(a):
    """富士山摆件：三座大小不一，木座，山腰一圈云；边上一只雪花球。"""
    r = a.rng
    for x, s, c in ((-.29, 1.0, "#3F6FA8"), (-.06, .74, "#7A5F9A"), (.12, .56, "#4E7F6A")):
        lathe_uv(a, [(.105 * s, 0), (.108 * s, .006), (.108 * s, .020), (.100 * s, .024)], 14, (x, 0, 0), "#7A5638", "wood")
        a.put(K.lathe([(.098 * s, .024), (.060 * s, .075 * s + .020), (.036 * s, .125 * s + .020)], 14, r, .03).move(x, 0, 0), "glaze", c, 0, smooth=True)
        a.put(K.lathe([(.042 * s, .112 * s + .020), (.018 * s, .165 * s + .020), (.010 * s, .160 * s + .020), (.001, .158 * s + .020)], 14, r, .10).move(x, 0, 0), "glaze", "#FBFBF8", 0, smooth=True)
        for q in range(4):
            t = q * 1.7
            lathe_uv(a, [(.001, -.008), (.018 * s, 0), (.001, .009)], 6, (x + .070 * s * cos(t), .070 * s * sin(t), .060 * s + .02), "#F6F8F8", "tone")
    x = .315
    lathe_uv(a, [(.052, 0), (.055, .008), (.046, .034), (.040, .040)], 12, (x, 0, 0), "#8E3A30", "glaze")
    lathe_uv(a, [(.040, .038), (.056, .062), (.060, .088), (.050, .118), (.028, .138), (.001, .144)], 12, (x, 0, 0), "#CFE6EE", "glaze")
    fuji_mark(a, x, -.0615, .056, .074)
    price(a, -.06, -.115, 0, "1800")


def pr_daruma(a):
    """达摩和招财的小摆件：红、白、金各一，画着眉眼。"""
    for x, s, c in ((-.33, 1.0, "#C8322A"), (-.16, .8, "#C8322A"), (.0, .66, "#F2ECDC"), (.13, .66, "#D7A23A"), (.29, .9, "#C8322A")):
        lathe_uv(a, [(.045 * s, 0), (.070 * s, .018 * s), (.080 * s, .058 * s), (.070 * s, .100 * s), (.046 * s, .130 * s), (.018 * s, .144 * s), (.001, .146 * s)], 12, (x, 0, 0), c, "glaze")
        y = -.0785 * s
        a.put(K.Piece([(x + .048 * s * cos(t), y - .001 - .004 * s * (abs(cos(t)) < .5), .084 * s + .034 * s * sin(t)) for t in np.arange(10) * TAU / 10], [tuple(range(10))]).box_uv(), "tone", "#F6E9D0", 0, occ=0)
        for e in SIDES:
            a.put(K.Piece([(x + e * .021 * s + .010 * s * cos(t), y - .007, .088 * s + .010 * s * sin(t)) for t in np.arange(7) * TAU / 7], [tuple(range(7))]).box_uv(), "tone", "#2B2624", 0, occ=0)
            quad(a, [(x + e * .008 * s, y - .007, .104 * s), (x + e * .038 * s, y - .006, .108 * s), (x + e * .038 * s, y - .006, .115 * s), (x + e * .008 * s, y - .007, .110 * s)], (0, -1, 0), "tone", "#2B2624", 0, occ=0)
        a.b(x - .010 * s, x + .010 * s, y - .008, y - .006, .062 * s, .066 * s, "#B5402F", "tone")
        for e in SIDES:
            a.b(x + e * .040 * s - .005 * s, x + e * .040 * s + .005 * s, y + .010, y + .014, .012 * s, .050 * s, "#E8C66A", "tone")
    price(a, 0, -.095, 0, "500")


def pr_snack(a):
    """袋装零食：鼓鼓的枕形袋立成一排，袋口压着齿边。"""
    r = a.rng
    for i in range(6):
        x, c = -.36 + .144 * i, ["#D9503A", "#E9C24D", "#4F7A4E", "#F2EFE6", "#35567E", "#C98A2E"][i]
        V, m = [], 5
        for v in range(m):
            q = v / (m - 1)
            b = .040 * math.sin(pi * q) ** .6
            V += [(x - .060, 0, .20 * q), (x - .030, -b, .20 * q), (x + .030, -b, .20 * q), (x + .060, 0, .20 * q)]
        a.put(K.Piece(V, [(4 * v + u, 4 * v + u + 1, 4 * v + u + 5, 4 * v + u + 4) for v in range(m - 1) for u in range(3)]).box_uv(r), "glaze", c, .02, smooth=True)
        a.b(x - .060, x + .060, -.002, .002, .198, .214, c, "glaze", skip="b")
        a.b(x - .034, x + .034, -.0425, -.0405, .062, .140, "#F6F1E2" if i != 3 else "#B5402F", "tone")
        if i % 2:
            fuji_mark(a, x, -.0435, .075, .055)
        else:
            words(a, "塩味蜜"[i // 2], (x, .101), .055, "#2B2624", y=-.0435)
    price(a, .07, -.062, 0, "380")


def pr_mugs(a):
    """马克杯、汤吞茶杯。"""
    for i in range(6):
        x = -.35 + .14 * i
        c = ["#F4F1E6", "#2F5E8C", "#C8D6CE", "#F4F1E6", "#7E5A3E", "#B5402F"][i]
        lathe_uv(a, [(.036, 0), (.041, .006), (.042, .088), (.038, .090), (.036, .020), (.001, .018)], 12, (x, 0, 0), c)
        if i % 3 != 2:
            a.put(K.tube([(x + .041, 0, .070), (x + .066, 0, .064), (x + .066, 0, .034), (x + .041, 0, .024)], .006, 5, caps=False), "glaze", c, 0, smooth=True)
        fuji_mark(a, x, -.0435, .030, .052, "#3F6FA8" if i in (0, 2, 3) else "#F4F1E6", "#FFFFFF" if i in (0, 2, 3) else "#D8DEE2")
    price(a, 0, -.07, 0, "1100")


def pr_register(a):
    """收银台：收银机、刷卡机、零钱托盘、小招财猫。"""
    r = a.rng
    a.B(-.40, -.06, -.14, .16, 0, .11, "#3A4147", "iron", b=.012)
    quad(a, [(-.38, -.135, .112), (-.08, -.135, .112), (-.08, .03, .165), (-.38, .03, .165)], (0, -1, 2), "tone", "#22282C", 0)
    for i in range(6):
        for j in range(3):
            x, q = -.355 + .042 * i, .16 + .27 * j
            y, z = -.135 + .165 * q, .112 + .053 * q
            a.b(x, x + .032, y, y + .030, z + .004, z + .016, "#E9E6DA" if i < 4 else "#C8402F" if j else "#4E93C4", "tone", skip="b")
    a.B(-.36, -.10, .05, .075, .16, .34, "#2C3236", "iron", b=.008)
    a.b(-.345, -.115, .046, .049, .175, .325, "#CFE9F2", "lamp")
    words(a, "¥1,280", (-.23, .25), .055, "#1F3A4C", y=.044, gap=.62)
    a.b(-.03, .13, -.13, -.01, 0, .012, "#5E7F9A", "glaze")
    for q in range(4):
        lathe_uv(a, [(.012, .012), (.012, .016), (.001, .0165)], 8, (.01 + .028 * q, -.07 + .012 * (q % 2), 0), "#D8B45A" if q % 2 else "#C9CDCC", "tone")
    a.B(.18, .26, -.13, .01, 0, .040, "#2C3236", "iron", b=.008)
    a.b(.19, .25, -.055, -.005, .040, .043, "#A9D2C0", "lamp")
    x = .35                                                                                       # 招财猫
    lathe_uv(a, [(.040, 0), (.052, .020), (.050, .060), (.034, .088)], 10, (x, .03, 0), "#F7F3E8")
    lathe_uv(a, [(.030, .084), (.044, .104), (.044, .126), (.028, .150), (.001, .154)], 10, (x, .03, 0), "#F7F3E8")
    for e in SIDES:
        lathe_uv(a, [(.013, 0), (.001, .026)], 4, (x + e * .026, .03, .142), "#C8402F", "tone")
        a.b(x + e * .015 - .004, x + e * .015 + .004, -.0155, -.0145, .116, .126, "#2B2624", "tone")
    a.put(K.tube([(x + .040, .025, .066), (x + .060, .015, .10), (x + .056, .010, .150)], [.012, .012, .014], 6), "glaze", "#F7F3E8", 0, smooth=True)
    a.put(K.tube([(x + .036 * cos(t), .03 + .036 * sin(t), .088) for t in np.linspace(0, TAU, 9)], .006, 4, caps=False), "tone", "#C8402F", 0, smooth=True)
    lathe_uv(a, [(.001, -.009), (.010, 0), (.001, .009)], 6, (x, -.010, .080), "#E2B23C", "tone")


def pr_bags(a):
    """纸袋：一摞平放的，两只撑开的，提手、红印章。"""
    r = a.rng
    for i in range(7):
        a.b(-.34 + r.normal(0, .004), -.12 + r.normal(0, .004), -.10, .10, .006 * i, .006 * i + .005, ["#C9AC80", "#BFA276", "#D2B78C"][i % 3], "paper", skip="kb")
    for x, h in ((.05, .26), (.27, .22)):
        w, d = .085, .045
        for P, n in (([(-w, -d), (w, -d)], (0, -1, 0)), ([(w, -d), (w, d)], (1, 0, 0)), ([(w, d), (-w, d)], (0, 1, 0)), ([(-w, d), (-w, -d)], (-1, 0, 0))):
            (p, q) = P
            quad(a, [(x + p[0], p[1], 0), (x + q[0], q[1], 0), (x + q[0], q[1], h), (x + p[0], p[1], h)], n, "paper", "#CDB286", .01)
            quad(a, [(x + p[0] * .97, p[1] * .97, h * .5), (x + q[0] * .97, q[1] * .97, h * .5), (x + q[0] * .97, q[1] * .97, h), (x + p[0] * .97, p[1] * .97, h)], (-n[0], -n[1], 0), "paper", "#A98F66", .01)
        a.put(K.tube([(x - .035, -d, h), (x - .030, -d - .004, h + .055), (x + .030, -d - .004, h + .055), (x + .035, -d, h)], .003, 4, caps=False), "tone", "#8A6E50", 0)
        a.b(x - .030, x + .030, -d - .0025, -d - .001, h * .42, h * .42 + .060, "#C8402F", "tone")
        words(a, "忍", (x, h * .42 + .030), .045, "#F6F1E2", y=-d - .003)


# ---- 摊子上用的
def pr_trays(a, k=0):
    """食材盘：三格不锈钢盘。k 0 团子的馅料（艾草团、红豆、黄豆粉），1 玉米的酱和黄油，2 鱼的盐和柠檬。"""
    r = a.rng
    a.b(-.36, .36, -.14, .14, 0, .055, "#B9BFC0", "iron", skip="kbt")
    pal = [("#6F9550", "#5B2F2A", "#D9B56A"), ("#5A3323", "#F0D56A", "#E9DDC2"), ("#F6F5EF", "#E7CF4A", "#86A653")][k]
    for i, c in enumerate(pal):
        x = -.24 + .24 * i
        quad(a, [(x - .105, -.125, .030), (x + .105, -.125, .030), (x + .105, .125, .030), (x - .105, .125, .030)], (0, 0, 1), "tone", c, 0)
        for u in (x - .118, x + .118):
            a.b(u - .004, u + .004, -.13, .13, .02, .058, "#D3D8D8", "iron", skip="kb")
        if (k, i) in ((0, 0), (2, 1)):
            for m in range(9):
                lathe_uv(a, [(.030, 0), (.034, .016), (.022, .036), (.001, .042)], 7, (x - .066 + .066 * (m % 3), -.075 + .075 * (m // 3), .028), c, "glaze", .04)
        else:
            a.put(K.lathe([(.095, 0), (.070, .016), (.030, .030), (.001, .034)], 9, r, .10).move(x, 0, .028), "tone", c, .03, smooth=True)
            a.put(K.tube([(x + .03, -.02, .05), (x + .10, -.10, .13)], [.006, .005], 5), "wood", "#C9AE7C", 0)


def pr_sauce(a):
    """蘸料：酱罐插着刷子、两只挤瓶、七味筒、竹签筒。"""
    r = a.rng
    lathe_uv(a, [(.055, 0), (.066, .02), (.066, .10), (.058, .112), (.054, .104), (.052, .085), (.001, .083)], 12, (-.26, 0, 0), "#6E4A34")
    lathe_uv(a, [(.052, .0845), (.001, .0855)], 12, (-.26, 0, 0), "#3A1E16", "tone")
    a.put(K.tube([(-.25, .0, .07), (-.20, .02, .25)], [.007, .006], 5), "wood", "#B8966E", 0)
    for x, c in ((-.13, "#C8402F"), (-.05, "#E2B23C")):
        lathe_uv(a, [(.027, 0), (.029, .01), (.029, .10), (.020, .122), (.007, .150), (.003, .172)], 9, (x, 0, 0), c)
    lathe_uv(a, [(.022, 0), (.022, .075), (.001, .078)], 9, (.04, 0, 0), "#B5402F", "tone")
    lathe_uv(a, [(.0225, .058), (.0225, .076), (.001, .080)], 9, (.04, 0, 0), "#D9C08E", "tone")
    lathe_uv(a, [(.044, 0), (.044, .13), (.038, .13), (.038, .02), (.001, .02)], 10, (.17, 0, 0), "#9DAE66", "wood")
    for i in range(14):
        t, q = r.uniform(0, TAU), r.uniform(0, .026)
        a.put(K.tube([(.17 + q * cos(t), q * sin(t), .03), (.17 + 1.7 * q * cos(t), 1.7 * q * sin(t), .24 + r.uniform(-.02, .02))], .0022, 3, caps=False), "wood", "#D9C08E", 0)
    a.b(.26, .38, -.07, .05, 0, .045, "#F4F1E6", "paper", skip="kb")                               # 纸巾盒
    a.put(K.Piece([(.29, -.02, .045), (.35, -.01, .045), (.345, -.005, .085), (.30, -.018, .090)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "tone", "#FFFFFF", 0, occ=0)


def pr_tea(a):
    """茶摊：铁壶坐在小炉上，热水瓶，倒扣着的茶碗、一只只纸杯。"""
    r = a.rng
    lathe_uv(a, [(.095, 0), (.10, .01), (.10, .07), (.086, .075)], 12, (-.27, 0, 0), "#3A3634", "iron")
    lathe_uv(a, [(.060, .072), (.001, .073)], 10, (-.27, 0, 0), "#E0703A", "lamp")
    lathe_uv(a, [(.050, .078), (.088, .10), (.096, .145), (.074, .185), (.034, .200), (.034, .206), (.012, .212), (.012, .226), (.001, .228)], 12, (-.27, 0, 0), "#4A4643", "iron")
    a.put(K.tube([(-.34, 0, .150), (-.39, 0, .175), (-.40, 0, .200)], [.018, .012, .010], 6), "iron", "#4A4643", 0, smooth=True)
    a.put(K.tube([(-.33, 0, .185), (-.31, 0, .275), (-.23, 0, .275), (-.21, 0, .185)], .006, 5, caps=False), "iron", "#2F2C2A", 0, smooth=True)
    lathe_uv(a, [(.052, 0), (.054, .20), (.040, .235), (.032, .25), (.034, .275), (.001, .278)], 12, (-.09, .04, 0), "#5E8FB4")
    for i in range(5):
        lathe_uv(a, [(.034, 0), (.032, .008), (.018, .040), (.012, .044), (.001, .044)], 10, (.05 + .078 * (i % 3), -.05 + .085 * (i // 3), 0), ["#C8D6CE", "#7E8F6A", "#E9DDC2"][i % 3])
    for i in range(3):
        lathe_uv(a, [(.026, 0), (.034, .080), (.031, .080), (.024, .012), (.001, .012)], 10, (.30 + .07 * (i - 1), -.03, 0), "#F7F4EA", "paper")
        lathe_uv(a, [(.0305, .068), (.001, .069)], 10, (.30 + .07 * (i - 1), -.03, 0), "#8FA24A", "tone")


def pr_corn(a):
    """竹篮里带壳的生玉米。"""
    r = a.rng
    a.put(K.lathe([(.16, 0), (.20, .04), (.215, .12), (.205, .125), (.18, .05), (.001, .045)], 14, r, .02).size(1.35, .85, 1), "wood", "#B8966E", .03, smooth=True)
    for i in range(11):
        x, y = r.uniform(-.17, .17), r.uniform(-.09, .09)
        t = r.uniform(-.5, .5) + (0 if i % 2 else pi)
        c, s_ = cos(t), sin(t)
        z = .085 + .035 * (i % 3)
        q = [np.array([x - .13 * c, y - .05 * s_, z]), np.array([x, y, z + .008]), np.array([x + .13 * c, y + .05 * s_, z])]
        a.put(K.tube(q, [.012, .034, .014], 7), "glaze", ["#E7C24A", "#DDB43A"][i % 2] if i % 3 else "#8DA651", .04, smooth=True)
        for e in SIDES:
            a.put(K.tube([q[0], q[0] * .4 + q[1] * .6 + A3(-s_ * e * .030, c * e * .026, .006), q[1] + A3(-s_ * e * .046, c * e * .040, .0)], [.012, .022, .002], 4), "plant", "#8DA651", .05, smooth=True)


def pr_ice(a):
    """泡沫箱里碎冰上码着的香鱼。"""
    r = a.rng
    a.b(-.34, .34, -.16, .16, 0, .13, "#F1F4F4", "paper", skip="kbt")
    for x0, x1, y0, y1 in ((-.34, .34, -.16, -.135), (-.34, .34, .135, .16), (-.34, -.315, -.14, .14), (.315, .34, -.14, .14)):
        a.b(x0, x1, y0, y1, .10, .135, "#FBFCFB", "paper", skip="b")
    quad(a, [(-.32, -.14, .10), (.32, -.14, .10), (.32, .14, .10), (-.32, .14, .10)], (0, 0, 1), "tone", "#DDE9EE", 0)
    for i in range(22):
        k = r.uniform(.018, .034)
        lathe_uv(a, [(k, 0), (k * .7, k * .7), (.001, k * .8)], 5, (r.uniform(-.29, .29), r.uniform(-.12, .12), .098), "#EEF6F8", "glaze", .03)
    for i in range(7):
        x = -.26 + .087 * i
        q = [(x - .02, -.115, .125), (x - .008, -.04, .135), (x + .004, .05, .130), (x + .010, .10, .122)]
        a.put(K.tube(q, [.010, .024, .017, .005], 7), "glaze", ["#8FA3A0", "#A3B0A4"][i % 2], .03, smooth=True)
        quad(a, [(x + .010, .095, .123), (x + .032, .135, .122), (x + .012, .125, .122), (x - .006, .137, .122)], (0, 0, 1), "tone", "#7C8E86", 0)
        lathe_uv(a, [(.004, 0), (.001, .002)], 6, (x - .010, -.098, .1365), "#1E2422", "tone")


# ---- 屋后、墙根
def pr_wood(a, w=1.7, h=1.0, L=.42):
    """劈柴垛：一根根劈开的木柴横着码，断面朝外，两头立桩拦着，顶上压两块旧木板。"""
    r = a.rng
    z = .05
    while z < h - .06:
        x = -w / 2 + .05
        d = r.uniform(.10, .14)
        while x < w / 2 - .05:
            q = d * r.uniform(.75, 1.25)
            n = int(r.integers(4, 7))
            t = np.sort(r.uniform(0, TAU, n))
            t = np.arange(n) * TAU / n + r.uniform(-.25, .25, n) + r.uniform(0, 1)
            P = np.column_stack([x + q / 2 + q * .52 * np.cos(t), z + d * .5 * np.sin(t) + d * .42])
            y0 = -L / 2 + r.normal(0, .018)
            V = [(*p[:1], y0, p[1]) for p in P] + [(*p[:1], L / 2, p[1]) for p in P]
            a.put(K.Piece(V[:n], [tuple(range(n))]).box_uv(r), "wood", ["#D3AF7F", "#C9A272", "#DDBD90", "#B98F61"][int(r.integers(4))], .05)
            a.put(K.Piece(V, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]).box_uv(r), "bark", ["#6E5B4A", "#7A6552", "#8A725A"][int(r.integers(3))], .06)
            x += q * .98
        z += d * .84
    for x in (-w / 2 - .02, w / 2 + .02):
        PG.bar(a, r, (x, -.10, 0), (x, -.10, h + .06), .07, .07, TIMB, "wood", up=(0, -1, 0), lite=True)
    for i in range(2):
        PG.bar(a, r, (-w / 2 - .12, -.10 + .24 * i, h + .02 + .012 * i), (w / 2 + .12, -.10 + .24 * i, h + .02 + .02 * i), .25, .025, ["#8E7C68", "#7E6D5B"], "wood", segs=2, bevel=.006)
    for x in (-.4, .5):
        stone_at(a, x, 0, h + .035, (.20, .15, .10), moss=.2, near=9)


def pr_tools(a):
    """靠墙立着的农具：锄头、耙子、铁锹、竹扫帚，墙面在 +Y 一侧。"""
    r = a.rng
    def shaft(x, lean, h, c="#A58763"):
        a.put(K.tube([(x, -.34, .02), (x + lean, -.05, h)], [.016, .014], 6, r, .02), "wood", c, .03, smooth=True)
        return A3(x, -.34, .02), unit(A3(lean, .29, h))
    p, d = shaft(-.55, .06, 1.45)                                                                 # 锄头：刃朝下
    a.B(-.62, -.48, -.40, -.375, .0, .20, "#5A5D5E", "iron", b=.006)
    p, d = shaft(-.20, -.05, 1.62)
    PG.bar(a, r, (-.42, -.345, .05), (.02, -.345, .05), .035, .035, ["#8A6E50"], "wood", lite=True)
    for q in range(8):
        a.put(K.tube([(-.40 + .057 * q, -.35, .05), (-.40 + .057 * q, -.41, .0)], .006, 4), "wood", "#7A6048", 0)
    p, d = shaft(.18, .03, 1.30)
    quad(a, [(.08, -.37, .0), (.28, -.37, .0), (.275, -.31, .27), (.085, -.31, .27)], (0, -1, .2), "iron", "#6B6E6E")
    quad(a, [(.08, -.365, .0), (.28, -.365, .0), (.275, -.305, .27), (.085, -.305, .27)], (0, 1, -.2), "iron", "#4A4D4D")
    p, d = shaft(.52, .05, 1.5, "#B49D68")                                                         # 竹扫帚
    for q in range(26):
        t, k = r.uniform(0, TAU), r.uniform(.3, 1)
        a.put(K.tube([(.528, -.30, .52), (.528 + .10 * k * cos(t), -.32 + .06 * k * sin(t), .22), (.528 + .19 * k * cos(t), -.34 + .11 * k * sin(t), .0)], [.006, .004, .002], 3, caps=False), "wood", ["#8E7A4E", "#A08B5A"][q % 2], .05)
    a.put(K.tube([(.528 + .045 * cos(t), -.305 + .045 * sin(t), .46) for t in np.linspace(0, TAU, 9)], .010, 4, caps=False), "bark", "#4A4038", 0)


def pr_pails(a):
    """水桶、木盆、竹篮、斗笠。"""
    r = a.rng
    def pail(x, y, R_, h, water=True, c="#A9855C"):
        for i in range(12):
            t0, t1 = i * TAU / 12, (i + 1) * TAU / 12
            V = [(x + R_ * k * cos(t), y + R_ * k * sin(t), z) for z, k in ((0, .86), (h, 1.0)) for t in (t0 + .02, t1 - .02)]
            a.put(K.Piece(V, [(0, 1, 3, 2)]).box_uv(r), "wood", c, .08)
            a.put(K.Piece([(x + (v[0] - x) * .92, y + (v[1] - y) * .92, v[2]) for v in V], [(2, 3, 1, 0)]).box_uv(r), "wood", "#7E6244", .05)
        lathe_uv(a, [(R_ * .915, h), (R_ * 1.0, h + .001)], 12, (x, y, 0), "#C7A578", "wood")
        for z in (h * .22, h * .76):
            k = .86 + .14 * z / h
            a.put(K.lathe([(R_ * k * 1.012, z - .012), (R_ * k * 1.03, z), (R_ * k * 1.012, z + .012)], 12).move(x, y, 0), "iron", "#8A7A4E", 0, smooth=True)
        if water:
            lathe_uv(a, [(R_ * .88, h * .78), (.001, h * .78)], 12, (x, y, 0), "#4F8A92", "tone")
    pail(-.42, 0, .19, .30)
    a.put(K.tube([(-.42 - .19, 0, .29), (-.42 - .17, 0, .48), (-.42 + .17, 0, .48), (-.42 + .19, 0, .29)], .014, 6, r, .02, caps=False), "wood", "#8A6E50", 0, smooth=True)
    pail(.05, .06, .30, .17, True, "#B08F66")
    pail(.50, .04, .17, .27, False)
    a.put(K.lathe([(.12, 0), (.16, .10), (.17, .22), (.155, .22), (.14, .10), (.001, .03)], 12, r, .03).move(.86, .06, 0), "straw", "#B79C68", .05, smooth=True)
    a.put(K.lathe([(.23, 0), (.12, .07), (.02, .13), (.001, .132)], 14, r, .015).turn(1.25, 0, 0).move(.50, -.14, .16), "straw", "#CDB784", .03, smooth=True)


def pr_sheaves(a):
    """一排扎好的稻草把。"""
    r = a.rng
    for i in range(4):
        x = -.54 + .36 * i + r.normal(0, .02)
        h = r.uniform(.95, 1.15)
        a.put(K.lathe([(.17, 0), (.13, h * .30), (.075, h * .56), (.10, h * .74), (.15, h * .96), (.06, h), (.001, h * .98)], 11, r, .07).turn(-.16, r.normal(0, .05), 0).move(x, -.06, 0), "straw", ["#C9B078", "#BFA56C", "#D2BB86"][i % 3], .04, smooth=True)
        t = np.linspace(0, TAU, 9)
        a.put(K.tube(np.column_stack([x + .082 * np.cos(t), .025 + .082 * np.sin(t), np.full(9, h * .56)]), .014, 4, caps=False), "straw", "#8E7A4E", 0)


def goods():
    """整个场地共用一份。返回 (Clumps, 名字 → 号)。"""
    if "goods" not in OF:
        c = Clumps("goods", 1380)
        OF["goods"] = c, dict(sweets=c.add(pr_sweets, 0), sweets2=c.add(pr_sweets, 1), sweets3=c.add(pr_sweets, 2), bottles=c.add(pr_bottles), cans=c.add(pr_cans), cards=c.add(pr_cards), keys=c.add(pr_keys), towels=c.add(pr_towels), fuji=c.add(pr_fuji), daruma=c.add(pr_daruma), snack=c.add(pr_snack), mugs=c.add(pr_mugs),
                              register=c.add(pr_register), bags=c.add(pr_bags), trays=c.add(pr_trays, 0), trays2=c.add(pr_trays, 1), trays3=c.add(pr_trays, 2), sauce=c.add(pr_sauce), tea=c.add(pr_tea), corn=c.add(pr_corn), ice=c.add(pr_ice), wood=c.add(pr_wood), tools=c.add(pr_tools), pails=c.add(pr_pails), sheaves=c.add(pr_sheaves))
    return OF["goods"]


def lay_out(a, name, x, y, z, yaw=0.0, s=1.0):
    """在 a 当前的局部系里摆一样东西，正面朝局部 −Y。"""
    c, ix = goods()
    c.put(ix[name], *a.world((x, y, z)), SH._yaw(a) + yaw, s)


def wood_window(a, x, z, w=1.1, h=.85, shut=.45, pot=False):
    """带窗框、纸格、一扇拉开的木板窗，窗台上可以放盆花。局部系 X 沿墙、−Y 朝外，贴在 y=0 的墙面上。"""
    r = a.rng
    T_ = ["#8A7058", "#7C634D", "#977C62"]
    quad(a, [(x - w / 2, -.035, z), (x + w / 2, -.035, z), (x + w / 2, -.035, z + h), (x - w / 2, -.035, z + h)], (0, -1, 0), "lamp", "#F2E6C8", 0)
    for u in (-w / 2 - .03, w / 2 + .03):
        PG.bar(a, r, (x + u, -.05, z - .05), (x + u, -.05, z + h + .05), .07, .09, T_, "wood", up=(0, -1, 0), lite=True)
    for v, e in ((z - .04, .12), (z + h + .04, .08)):
        PG.bar(a, r, (x - w / 2 - .12, -.06, v), (x + w / 2 + .12, -.06, v), e, .07, T_, "wood", lite=True)
    for i in range(1, 7):
        PG.bar(a, r, (x - w / 2 + w * i / 7, -.045, z), (x - w / 2 + w * i / 7, -.045, z + h), .022, .022, T_, "wood", up=(0, -1, 0), lite=True)
    for i in (1, 2):
        PG.bar(a, r, (x - w / 2, -.047, z + h * i / 3), (x + w / 2, -.047, z + h * i / 3), .020, .020, T_, "wood", lite=True)
    k = w * shut                                                                                 # 推到一边的板窗，骑在窗槛上
    for i in range(4):
        u = x + w / 2 - k * .15 + k * i / 3.2
        a.b(u, u + k / 3.4, -.115, -.085, z - .01, z + h + .01, ["#A08466", "#93775A", "#AA8E70"][i % 3], "wood", skip="k")
    for v in (z + .12, z + h - .12):
        a.b(x + w / 2 - k * .15, x + w / 2 - k * .15 + k * 1.24, -.130, -.112, v - .025, v + .025, "#7C634D", "wood", skip="k")
    PG.bar(a, r, (x - w / 2 - .1, -.10, z - .075), (x + w / 2 + k + .1, -.10, z - .075), .10, .045, T_, "wood", lite=True)
    if pot:
        lathe_uv(a, [(.055, 0), (.075, .10), (.080, .105), (.070, .105), (.001, .095)], 10, (x - w / 4, -.15, z - .05), "#B5684A", "glaze")
        BA.leaves(a, np.tile((x - w / 4, -.15, z + .06), (22, 1)), np.column_stack([r.normal(0, .7, 22), r.normal(-.2, .6, 22), np.full(22, .9)]), .16, .05, BA.shades_of(r, G3, 22), nrm=np.tile(UP, (22, 1)), sway=.02, fold=.2)


def oshino_tenbo(coll):
    """忍野八海展望台：一层是白墙平顶的铺面，顶上整层是看富士山的平台，西侧一道楼梯上去；檐口一圈白板，正中写字。照片：低平的白房子、满屋顶的人、背后就是富士山。"""
    a = Asm("HOUSE_tenbo", 1361)
    r = a.rng
    H = 3.55
    with a.at((*TENBO, 0)):
        hx, hy = 6.2, 3.7
        plinth(a, coll, hx + .1, hy + .1, .16)
        P = [-6.2, -4.1, -2.05, 0, 2.05, 4.1, 6.2]
        with a.at((0, -hy, 0)):                                                                # 正面六间：展望台入口、土产、两间海报墙、软冰淇淋窗口
            kinds = ["poster", "open", "open", "gate", "open", "poster"]
            parts = [("plaster", -hx + .05, hx - .05, 2.42, H - .60)]
            for k, u0, u1 in zip(kinds, P[:-1], P[1:]):
                u0, u1 = u0 + .08, u1 - .08
                parts += [("plaster", u0, u1, .16, 2.34)] if k == "poster" else [("dark", u0, u1, .16, 2.34)] if k == "gate" else []
            facade(a, hx, .12, H - .6, P, parts, ((2.38, .12),), plaster="#F1EDE2", tone=["#54463B", "#5E4F43", "#4B3F36"])
            for k, u0, u1 in zip(kinds, P[:-1], P[1:]):
                m = (u0 + u1) / 2
                if k == "open":                                                                 # 铺面：里面货架，前面斜台
                    quad(a, [(u0, 1.3, .16), (u1, 1.3, .16), (u1, 1.3, 2.36), (u0, 1.3, 2.36)], (0, -1, 0), "lamp", "#D8C8A4", 0)
                    quad(a, [(u0, 0, 2.34), (u1, 0, 2.34), (u1, 1.3, 2.34), (u0, 1.3, 2.34)], (0, 0, -1), "white", "#CFC7B4", 0)
                    quad(a, [(u0, 0, .17), (u1, 0, .17), (u1, 1.3, .17), (u0, 1.3, .17)], (0, 0, 1), "step", "#A9A498", 0)
                    for e, u in ((1, u0 + .02), (-1, u1 - .02)):
                        quad(a, [(u, 0, .16), (u, 1.3, .16), (u, 1.3, 2.36), (u, 0, 2.36)], (e, 0, 0), "white", "#D9D0BC", 0)
                    bay = {1: ("銘菓", (("sweets", "sweets2"), ("sweets3", "snack"), ("cans", "sweets"))), 2: ("おみやげ", (("fuji", "daruma"), ("cards", "keys"), ("towels", "mugs"))), 4: ("お会計", (("bottles", "bottles"), ("snack", "cans"), ("mugs", "sweets3")))}[P.index(u0)]
                    for q in range(3):
                        PG.bar(a, r, (u0 + .1, 1.12, .95 + .42 * q), (u1 - .1, 1.12, .95 + .42 * q), .30, .035, ["#C2A077"], "wood", lite=True)
                        for e, nm in zip(SIDES, bay[1][q]):
                            lay_out(a, nm, m + e * .455, 1.10, .968 + .42 * q)
                    a.b(u0 + .1, u1 - .1, -.08, .44, .16, .60, "#9C7C5C", "wood")
                    PG.bar(a, r, (u0 + .06, .18, .615), (u1 - .06, .18, .615), .56, .035, ["#C2A077"], "wood", bevel=.008)
                    for v in np.arange(u0 + .25, u1 - .15, .30):                                       # 台子正面的竖缝和踢脚
                        a.b(v - .006, v + .006, -.083, -.079, .20, .585, "#6E5640", "wood", skip="k")
                    for e, nm in zip(SIDES, {"銘菓": ("sweets2", "sweets"), "おみやげ": ("towels", "fuji"), "お会計": ("register", "bags")}[bay[0]]):
                        lay_out(a, nm, m + e * .46, .16, .634)
                    with a.at((m, .10, 2.02)):                                                         # 檐下吊着的木牌
                        w = .15 * len(bay[0]) + .10
                        a.B(-w, w, -.012, .012, 0, .24, "#6B4F3A", "wood", b=.008)
                        words(a, bay[0], (0, .12), .17, "#F3E7C8", y=-.016)
                        for e in SIDES:
                            a.put(K.tube([(e * w * .8, 0, .24), (e * w * .8, 0, .33)], .006, 4, caps=False), "iron", "#3A3632", 0)
                    solid(a, coll, "tenbo", (m, .2, 1.2), (u1 - u0 - .1, .7, 2.3))
                elif k == "poster":                                                              # 富士山海报、价目
                    for j, u in enumerate((m - .48, m + .48)):
                        a.b(u - .40, u + .40, -.055, -.02, .78, 1.98, "#F6F2E6", "tone")
                        a.b(u - .36, u + .36, -.060, -.055, 1.12, 1.94, "#4E93C4" if j == 0 else "#F0B48A", "tone")
                        a.put(K.Piece([(u - .34, -.066, 1.16), (u + .34, -.066, 1.16), (u + .07, -.066, 1.72), (u - .07, -.066, 1.72)], [(0, 1, 2, 3)]).box_uv(), "tone", "#46597C", 0)
                        a.put(K.Piece([(u - .135, -.070, 1.55), (u + .135, -.070, 1.55), (u + .07, -.070, 1.725), (u - .07, -.070, 1.725)], [(0, 1, 2, 3)]).box_uv(), "tone", "#FBFBF6", 0)
                        words(a, "富士山" if j == 0 else "忍野村", (u, .94), .17, "#B5402F" if j else "#2B3E66", y=-.066)
            with a.at((1.02, -.03, 0)):                                                          # 展望台入口：券柜、价目牌、箭头
                a.B(-.44, .44, -.50, -.06, .16, 1.10, "#E9E3D3", "white", b=.02)
                a.B(-.52, .52, -.58, .02, 1.10, 1.15, "#B8966E", "wood", b=.012)
                words(a, "入口", (0, 1.96), .22, "#F6F0DF", y=-.02)
                lay_out(a, "register", .06, -.30, 1.15, 0, .9)
                a.b(-.40, .40, -.512, -.502, .50, .98, "#F6F2E6", "tone")                                   # 券价
                for q, t in enumerate(("展望台入場券", "大人 300円", "小人 150円")):
                    words(a, t, (0, .90 - .14 * q), .095 if q else .115, "#B5402F" if q == 0 else "#2B2624", y=-.515, gap=None)
                for q, (u, c) in enumerate(((-.33, "#4E93C4"), (.0, "#F0B48A"), (.33, "#A9CFA0"))):           # 暗处墙上贴的几张招贴
                    a.b(u - .14, u + .14, -.022, -.018, 1.36, 1.78, "#F6F2E6", "tone")
                    a.b(u - .125, u + .125, -.025, -.022, 1.44, 1.765, c, "tone")
                    fuji_mark(a, u, -.027, 1.47, .22)
                solid(a, coll, "tenbo", (0, -.28, .65), (1.1, .62, 1.1))
        # 山墙和背面
        for s in SIDES:
            with a.at((s * hx, 0, 0), yaw=s * pi / 2):
                facade(a, hy, .12, H - .6, [-hy, -1.25, 1.25, hy], [("plaster", -hy + .05, hy - .05, .16, H - .6)], ((1.0, .10),), plaster="#EEE9DD", tone=["#54463B", "#5E4F43", "#4B3F36"])
        with a.at((0, hy, 0), yaw=pi):
            facade(a, hx, .12, H - .6, P, [("plaster", -hx + .05, hx - .05, .16, H - .6), ("lat", -3.6, -2.4, 1.4, 2.1), ("lat", 2.4, 3.6, 1.4, 2.1), ("board", -.5, .5, .16, 2.2)], ((1.0, .10),), plaster="#EEE9DD", tone=["#54463B", "#5E4F43", "#4B3F36"])
        # 挑檐一圈白板，正面写字
        ex, ey = hx + .55, hy + .75
        for p, q, n in (((-ex, -ey), (ex, -ey), (0, -1, 0)), ((ex, -ey), (ex, ey), (1, 0, 0)), ((ex, ey), (-ex, ey), (0, 1, 0)), ((-ex, ey), (-ex, -ey), (-1, 0, 0))):
            quad(a, [(*p, H - .66), (*q, H - .66), (*q, H + .03), (*p, H + .03)], n, "white", "#F4F1E7", .01)
            m0, m1 = A3(*p, H - .68) , A3(*q, H - .68)
            PG.bar(a, r, m0, m1, .07, .06, ["#54463B"], "wood", lite=True)
            PG.bar(a, r, m0 + UP * .72, m1 + UP * .72, .16, .05, ["#8D9294"], "iron", lite=True)
        quad(a, [(-ex, -ey, H - .66), (ex, -ey, H - .66), (ex, ey, H - .66), (-ex, ey, H - .66)], (0, 0, -1), "white", "#D9D3C4", 0)
        with a.at((0, -ey - .012, 0)):
            words(a, "忍野八海展望台", (.2, H - .31), .56, "#25272B", y=-.004, bold=.02, gap=1.16)
        for x in np.arange(-5.6, 5.7, 1.4):                                                      # 檐下的筒灯
            a.put(K.lathe([(.07, 0), (.07, .03), (.001, .031)], 8).turn(pi, 0, 0).move(x, -ey + .35, H - .66), "lamp", "#FBEFD2", 0)
        for x in (-3.1, 3.1):
            mark(a, coll, "window", (x, -hy - .2, 1.6), 0, w=3.4, h=1.4)
            mark(a, coll, "lantern", (x, -ey - .1, 2.6), 0, r=6.0)
        # 屋顶平台：防腐木板、白钢管栏杆、长凳、说明板、望远镜
        n = 26
        for i in range(n):
            y = -ey + .10 + (2 * ey - .20) * (i + .5) / n
            PG.bar(a, r, (-ex + .08, y, H + .055), (ex - .08, y, H + .055), (2 * ey - .2) / n - .012, .05, ["#A58F75", "#9A846A", "#B19B80"], "wood", segs=2, lite=True)
        Z = H + .08
        deck(a, coll, "tenbo", [[(-ex, -ey, Z), (ex, -ey, Z)], [(-ex, ey, Z), (ex, ey, Z)]])
        pipe_rail(a, coll, [(-ex + .1, ey - 1.55), (-ex + .1, -ey + .1), (ex - .1, -ey + .1), (ex - .1, ey - .1), (-ex + .1, ey - .1)], Z)
        for x in (-2.6, 1.6):
            bench(a, coll, x, -1.2, Z, pi, 2.0)
        with a.at((4.4, ey - .55, Z)):
            a.B(-.9, .9, -.02, .02, .86, 1.36, "#3E5A78", "iron", b=.01)
            a.put(K.Piece([(-.5, -.024, .92), (.5, -.024, .92), (.10, -.024, 1.24), (-.10, -.024, 1.24)], [(0, 1, 2, 3)]).box_uv(), "tone", "#E9F0F4", 0)
            words(a, "富士山", (.62, 1.24), .13, "#FFFFFF", y=-.026)
        for x in (-4.6, 0.2):
            scope(a, coll, x, ey - .62, Z)
            a.B(x + .32, x + .68, ey - 1.02, ey - .72, Z, Z + .16, "#8A7058", "wood", b=.01)                   # 给孩子垫脚的木墩
            solid(a, coll, "stool", (x + .5, ey - .87, Z + .08), (.36, .30, .16))
        for x, y in ((-4.3, -2.5), (4.3, -2.3)):                                                       # 遮阳伞、圆桌、两只圆凳
            BA.parasol(a, x, y, Z, 1.30, 2.45)
            a.put(K.lathe([(.48, .70), (.50, .715), (.50, .745), (.001, .75)], 18).move(x, y, Z), "wood", "#B8966E", .02, smooth=True)
            a.put(K.lathe([(.055, .02), (.05, .70)], 8).move(x, y, Z), "iron", "#6B6F70", 0, smooth=True)
            solid(a, coll, "table", (x, y, Z + .38), (.80, .80, .76))
            solid(a, coll, "pole", (x, y, Z + 1.3), (.12, .12, 2.4))
            for t in (.5, 2.3, 4.3):
                u, v = x + .92 * cos(t), y + .92 * sin(t)
                a.put(K.lathe([(.12, 0), (.14, .02), (.15, .40), (.17, .42), (.17, .455), (.001, .46)], 10).move(u, v, Z), "wood", "#9A7B5C", .04, smooth=True)
                solid(a, coll, "stool", (u, v, Z + .22), (.30, .30, .45))
                mark(a, coll, "seat", (u, v, Z + .46), math.atan2(y - v, x - u) + pi / 2, n=1, high=.44)
            lay_out(a, "tea", x, y, Z + .75, .4, .62)
        with a.at((-1.9, ey - .42, Z)):                                                              # 山座同定盤：斜面上画着富士山和两边的山，写着名字
            for u in (-.75, .75):
                PG.bar(a, r, (u, .05, 0), (u, .05, .86), .09, .09, ["#6B6F70"], "iron", up=(0, -1, 0), lite=True)
            q_ = lambda u, v, o=.0: (u, -.26 + .44 * v - o * .5, .84 + .26 * v + o)
            quad(a, [q_(-.95, 0), q_(.95, 0), q_(.95, 1), q_(-.95, 1)], (0, -.5, 1), "tone", "#DCEAF0", 0, occ=0)
            quad(a, [q_(-.95, 0, -.03), q_(.95, 0, -.03), q_(.95, 1, -.03), q_(-.95, 1, -.03)], (0, .5, -1), "iron", "#6B6F70", 0)
            for p0_, p1_ in ((q_(-.97, 0, -.012), q_(.97, 0, -.012)), (q_(-.97, 1, -.012), q_(.97, 1, -.012)), (q_(-.96, 0, -.012), q_(-.96, 1, -.012)), (q_(.96, 0, -.012), q_(.96, 1, -.012))):
                PG.bar(a, r, p0_, p1_, .04, .05, ["#8A6E50"], "wood", lite=True)
            rd = [(-.93, .30), (-.62, .40), (-.46, .34), (-.24, .44), (-.09, .82), (.09, .82), (.26, .42), (.44, .36), (.62, .46), (.80, .36), (.93, .32)]
            a.put(K.Piece([q_(u, .24, .002) for u, _ in rd] + [q_(u, v, .002) for u, v in rd], [(i, i + 1, 12 + i, 11 + i) for i in range(10)]).box_uv(), "tone", "#5E7FA6", 0, occ=0)
            a.put(K.Piece([q_(*t, .004) for t in ((-.145, .66), (-.07, .60), (0, .67), (.06, .59), (.145, .66), (.09, .825), (-.09, .825))], [tuple(range(7))]).box_uv(), "tone", "#FFFFFF", 0, occ=0)
            with a.at(q_(0, .13, .004), R=np.array([[1, 0, 0], [0, .861, -.509], [0, .509, .861]]) @ K.rot(-pi / 2, 0, 0)):
                for u, t in ((0, "富士山 3776m"), (-.66, "石割山"), (.64, "杓子山")):
                    words(a, t, (u, 0), .055, "#26364A", y=0, gap=None)
            solid(a, coll, "guide", (0, -.02, .5), (2.0, .5, 1.1))
        for x, y, yw, L_ in ((ex - .62, .6, -pi / 2, 1.7), (2.9, ey - 1.0, 0, 1.7)):
            bench(a, coll, x, y, Z, yw, L_)
        for x, y in ((-ex + .55, -ey + .55), (ex - .55, -ey + .55), (ex - .55, ey - .55)):                 # 角上的木花箱
            a.B(x - .30, x + .30, y - .22, y + .22, Z, Z + .38, "#8A7058", "wood", b=.012)
            quad(a, [(x - .27, y - .19, Z + .36), (x + .27, y - .19, Z + .36), (x + .27, y + .19, Z + .36), (x - .27, y + .19, Z + .36)], (0, 0, 1), "earth", "#5E4A38")
            n_ = 60
            BA.leaves(a, np.column_stack([x + r.uniform(-.24, .24, n_), y + r.uniform(-.16, .16, n_), np.full(n_, Z + .36)]), np.column_stack([r.normal(0, .5, (n_, 2)), np.ones(n_)]), r.uniform(.14, .30, n_), .05, BA.shades_of(r, G1, n_), nrm=np.tile(UP, (n_, 1)), sway=.03, fold=.2)
            for q in range(9):
                t = np.arange(5) * TAU / 5
                BA.leaves(a, np.tile((x + r.uniform(-.22, .22), y + r.uniform(-.14, .14), Z + r.uniform(.52, .62)), (5, 1)), np.column_stack([np.cos(t), np.sin(t), np.full(5, .3)]), .055, .040, np.tile(K.srgb(["#E58FA5", "#F4E9D2", "#D9718C"][q % 3]), (5, 1)), nrm=np.tile(UP, (5, 1)), sway=.03, fold=.2)
            solid(a, coll, "box", (x, y, Z + .2), (.6, .44, .4))
        with a.at((-ex + 1.0, .4, Z), yaw=pi / 2):                                                     # 规矩牌
            a.put(K.tube([(0, 0, 0), (0, 0, 1.25)], .022, 6), "iron", PIPE, 0)
            a.B(-.30, .30, -.03, -.005, .82, 1.28, "#F6F2E6", "wood", b=.008)
            for q, t in enumerate(("写真撮影", "譲り合って", "お願いします")):
                words(a, t, (0, 1.19 - .13 * q), .075, "#2B3E66", y=-.036, gap=.98)
            solid(a, coll, "sign", (0, 0, .65), (.5, .12, 1.3))
        # 西侧楼梯：22 级，踏面 30、踢面 16.5
        m, run, w = 22, .30, 1.30
        x0 = -ex - w / 2 - .06
        ys = ey - .10 - 1.40                                                                   # 楼梯顶平台的南沿
        for i in range(m):
            z = Z - (Z - .04) * (i + 1) / m
            y = ys - run * (i + .5)
            PG.bar(a, r, (x0 - w / 2, y, z - .03), (x0 + w / 2, y, z - .03), run + .03, .055, ["#9DA2A2", "#A7ABA9"], "iron", lite=True)
            quad(a, [(x0 - w / 2, y + run / 2, z - .02), (x0 + w / 2, y + run / 2, z - .02), (x0 + w / 2, y + run / 2, z + (Z - .04) / m - .03), (x0 - w / 2, y + run / 2, z + (Z - .04) / m - .03)], (0, -1, 0), "iron", "#7F8584", 0)
        yb = ys - run * m
        for e in SIDES:
            x = x0 + e * (w / 2 + .03)
            PG.bar(a, r, (x, ys, Z - .16), (x, yb, -.06), .05, .26, ["#D8D5CB"], "iron", lite=True)
            for v, t in ((1.0, .026), (.55, .016)):
                a.put(K.tube([(x, ys, Z + v), (x, yb, .06 + v)], t, 6, caps=False), "iron", PIPE, .02, smooth=True)
            for q in np.linspace(0, 1, 6):
                a.put(K.tube([(x, ys + (yb - ys) * q, Z + (.06 - Z) * q - .1), (x, ys + (yb - ys) * q, Z + (.06 - Z) * q + 1.0)], .022, 6, caps=False), "iron", PIPE, .02, smooth=True)
            for i in range(4):
                q = (i + .5) / 4
                solid(a, coll, "stair", (x, ys + (yb - ys) * q, Z + (.06 - Z) * q + .42), (.08, run * m / 4 + .05, 1.9))
        for x in (x0 - w / 2, x0 + w / 2):
            for y, z in ((ys + .65, Z), ((ys + yb) / 2, Z / 2)):
                PG.bar(a, r, (x, y, -.3), (x, y, z - .10), .11, .11, ["#C9C6BC"], "iron", up=(0, -1, 0), lite=True)
        PG.bar(a, r, (x0, ys, Z - .03), (x0, ys + 1.42, Z - .03), w + .1, .055, ["#A7ABA9"], "iron", lite=True)
        pipe_rail(a, coll, [(x0 + w / 2, ys + 1.38), (x0 - w / 2, ys + 1.38), (x0 - w / 2, ys)], Z)
        deck(a, coll, "stair", [[(x0 - w / 2, yb - .05, .03), (x0 + w / 2, yb - .05, .03)], [(x0 - w / 2, ys, Z), (x0 + w / 2, ys, Z)], [(x0 - w / 2, ys + 1.42, Z), (x0 + w / 2, ys + 1.42, Z)]])
        deck(a, coll, "stairtop", [[(x0 - w / 2, ys, Z), (x0 - w / 2, ys + 1.42, Z)], [(-ex + .4, ys, Z), (-ex + .4, ys + 1.42, Z)]])
        solid(a, coll, "tenbo", (0, .9, 1.7), (2 * hx + .2, 2 * hy - 1.7, 3.2))
        for u0, u1 in ((P[0], P[1]), (P[3], P[4]), (P[5], P[6])):
            solid(a, coll, "tenbo", ((u0 + u1) / 2, -hy + .55, 1.6), (u1 - u0, 1.2, 3.0))
        # 门口：贩卖机、旗子、立牌
        vending(a, coll, 5.55, -hy - .50, .035, 0, "#D8D9D4")
        vending(a, coll, 4.62, -hy - .50, .035, 0, "#B9483B")
        banner(a, coll, -5.6, -ey - .75, .03, "展望台", "#2F5E8C")
        banner(a, coll, 6.7, -ey - .5, .03, "富士山", "#B5402F")
    return a.close(coll, occ=.8)


def scope(a, coll, x, y, z, yaw=0.0):
    """投币望远镜，朝 +Y。"""
    with a.at((x, y, z), yaw=yaw):
        a.put(K.lathe([(.24, 0), (.24, .04), (.07, .10), (.06, .95), (.09, 1.0)], 10), "iron", "#56707A", .02, smooth=True)
        a.B(-.13, .13, -.20, .20, 1.04, 1.32, "#6B8791", "iron", b=.04)
        for s in SIDES:
            a.put(K.lathe([(.048, 0), (.055, .16), (.05, .17), (.001, .165)], 8).turn(-pi / 2, 0, 0).move(s * .065, .18, 1.20), "iron", "#3E4E55", 0, smooth=True)
            a.put(K.lathe([(.034, 0), (.030, .09), (.001, .085)], 8).turn(pi / 2, 0, 0).move(s * .065, -.19, 1.20), "iron", "#2E3A40", 0, smooth=True)
        solid(a, coll, "scope", (0, 0, .65), (.32, .42, 1.3))


def vending(a, coll, x, y, z, yaw, col):
    """自动贩卖机：两排饮料，夜里亮着。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        a.B(-.44, .44, -.34, .34, .02, 1.83, col, "glaze", b=.02)
        a.b(-.37, .37, -.352, -.338, .86, 1.70, "#EAF2F4", "lamp")
        for j in range(3):
            for i in range(7):
                u = -.315 + .105 * i
                a.b(u - .034, u + .034, -.375, -.352, .93 + .26 * j, 1.10 + .26 * j, ["#B5402F", "#3F7A4E", "#E7C24A", "#3A6AA0", "#EDEDE6", "#7A4B2E", "#D97F3A"][int(r.integers(7))], "tone")
            a.b(-.36, .36, -.362, -.352, .885 + .26 * j, .905 + .26 * j, "#8E9698", "tone")
        a.b(-.30, .30, -.352, -.338, .22, .46, "#2C3032", "iron")
        a.b(.20, .34, -.352, -.338, .55, .80, "#C9CDCC", "iron")
        solid(a, coll, "vending", (0, 0, .92), (.9, .7, 1.85))
        mark(a, coll, "lantern", (0, -.6, 1.2), 0, r=3.0)


def banner(a, coll, x, y, z, word, col, h=2.6, yaw=0.0):
    """のぼり旗：细杆、竖长的布，风里鼓着。"""
    with a.at((x, y, z), yaw=yaw):
        a.put(K.lathe([(.20, 0), (.18, .10), (.03, .12)], 8), "rock", "#8E8D86", .02)
        a.put(K.tube([(0, 0, .08), (0, 0, h)], .016, 5), "iron", "#E9E6DC", 0)
        a.put(K.tube([(-.01, 0, h - .05), (.50, 0, h - .05)], .010, 4), "iron", "#E9E6DC", 0)
        f = lambda u, v: np.stack([.02 + .46 * u, .03 * np.sin(v * 5 + u * 3), h - .07 - 1.72 * v], 1)
        a.put(K.sheet(f, 3, 6, .46, 1.72, flip=True), "cloth", col, .02, smooth=True, sway=np.tile([0, .02, .05, .08], 7), occ=.2)
        words(a, word, (.25, h - .92), .30, "#F6F0E2", y=-.05, vert=True, gap=1.22)
        with a.at(yaw=pi):                                                                      # 背面也透着字
            words(a, word, (-.25, h - .92), .30, "#F6F0E2", y=-.05, vert=True, gap=1.22)
        solid(a, coll, "flag", (0, 0, .5), (.16, .16, 1.0))


def water_wheel(coll, name, seed, Rw, N, b, at, yaw=0.0, under="", hue=(None, None), spokes=8, axle=(-.78, 1.35), hub=False):
    """木水车：两圈辋、辐条、N 块受水板；轴沿自己的 Y，转轴在原点。"""
    w = Asm(name, seed)
    g = w.rng
    WET, OLD = hue[0] or SH.WET, hue[1] or SH.OLD
    for sy in SIDES:
        y = sy * b
        for i in range(N):
            t0, t1 = i * TAU / N, (i + 1) * TAU / N
            p, q = [A3((Rw - .12) * cos(t), y, (Rw - .12) * sin(t)) for t in (t0 - .01, t1 + .01)]
            PG.bar(w, g, p, q, .055, .24, WET, "wood", up=tuple((p + q) * (1, 0, 1)), lite=False, bevel=.010)
            if i % 5 == 0:
                m = A3((Rw - .12) * cos(t0), y * 1.10, (Rw - .12) * sin(t0))
                PG.bar(w, g, m - A3(-sin(t0), 0, cos(t0)) * .17, m + A3(-sin(t0), 0, cos(t0)) * .17, .04, .26, OLD, "wood", up=(cos(t0), 0, sin(t0)), lite=True)
        for i in range(spokes):
            t = (i + .5) * TAU / spokes
            PG.bar(w, g, (.10 * cos(t), y * .9, .10 * sin(t)), ((Rw - .22) * cos(t), y * .96, (Rw - .22) * sin(t)), .075, .10, OLD, "wood", up=(0, 1, 0), lite=False, bevel=.008)
        for i in range(spokes):                                                                  # 辐条中段一圈拉木
            t0, t1 = (i + .5) * TAU / spokes, (i + 1.5) * TAU / spokes
            k = .43 * Rw
            PG.bar(w, g, (k * cos(t0), y * 1.12, k * sin(t0)), (k * cos(t1), y * 1.12, k * sin(t1)), .045, .085, OLD, "wood", up=(0, 1, 0), lite=True)
    for i in range(N):
        t = i * TAU / N
        e, f = A3(cos(t), 0, sin(t)), A3(-sin(t), 0, cos(t))
        p, q = e * (Rw + .02) + f * .08, e * (Rw - .32) - f * .06
        m = (p + q) / 2
        PG.bar(w, g, m - (0, b, 0), m + (0, b, 0), float(np.linalg.norm(p - q)), .03, WET, "wood", up=tuple(np.cross(p - q, (0, 1, 0))), lite=True)
        m = e * (Rw - .33) + f * (Rw * pi / N)
        PG.bar(w, g, m - (0, b, 0), m + (0, b, 0), TAU * (Rw - .33) / N, .026, WET, "wood", up=tuple(e), lite=True)
    w.put(K.tube([(0, axle[0], 0), (0, -.4, 0), (0, .4, 0), (0, axle[1], 0)], [.085, .12, .12, .085], 10, g, .02), "wood", "#6E5540", 0, smooth=True)
    for s in SIDES:
        w.put(K.lathe([(.12, -.05), (.21, -.05), (.21, .05), (.12, .05)], 10).turn(pi / 2, 0, 0).move(0, s * .30, 0), "iron", "#4E4843", 0)
    if hub:                                                                                       # 轮毂：两面铁盘夹着辐条根，一圈螺帽，轴头箍两道铁、打一根木楔
        for s in SIDES:
            y = s * (b + .055)
            w.put(K.lathe([(.12, -.02), (.33, -.02), (.34, 0), (.33, .02), (.12, .02)], 18).turn(pi / 2, 0, 0).move(0, y, 0), "iron", "#5A4F47", .02, smooth=True)
            for i in range(spokes):
                for q in (.20, .285):
                    t = (i + .5) * TAU / spokes
                    w.put(K.lathe([(.020, -.012), (.022, 0), (.014, .012), (.001, .013)], 6).turn(-s * pi / 2, 0, 0).move(q * cos(t), y + s * .026, q * sin(t)), "iron", "#8A6A52", 0)
        for y in (axle[0] + .05, axle[0] + .16, axle[1] - .07):
            w.put(K.lathe([(.088, -.022), (.104, -.018), (.104, .018), (.088, .022)], 12).turn(pi / 2, 0, 0).move(0, y, 0), "iron", "#6E5A4A", 0, smooth=True)
        w.put(K.lathe([(.075, 0), (.060, .02), (.001, .024)], 12).turn(pi / 2, 0, 0).move(0, axle[0], 0), "iron", "#8A7A62", 0, smooth=True)
        w.b(-.02, .02, axle[0] + .09, axle[0] + .125, -.17, .17, "#A9855C", "wood")
    ob = w.close(coll, occ=.5)
    ob.location, ob.rotation_euler = at, (0, 0, yaw)
    ob["spin"], ob["axis"], ob["speed"], ob["radius"], ob["under"] = .45, "y", -.45, Rw, under             # 水从槽口冲在前半边，轮顶顺着水走
    return ob


def oshino_ikemill(coll):
    """中池边的大水车小屋：高高的茅草顶压得很低，朝池子的西墙外一架四米四的老水车，木水槽从屋后高处架过来；轮子前面一只带小屋顶的木箱，和照片一样。"""
    a = Asm("HOUSE_ikesuisha", 1362)
    r = a.rng
    T_ = ["#6A5545", "#5C4A3C", "#77614F"]
    x, y, wz = WHEEL2
    with a.at((*IKEM, 0)):
        hx, hy = 2.35, 3.0
        plinth(a, coll, hx + .12, hy + .12, .26, LAVA)
        with a.at(yaw=pi / 2):                                                                  # 屋脊顺着池边（Y）
            thatch(a, 4.25, 3.45, 2.95, 6.5, 2.0, .46, 6, .40, 15, 11, .62, (hy, hx), .95, ["#8E7E62", "#9A8A6B", "#837459"], "bark", 33, 2.90)
        for yaw, w, c in ((0, hx, (0, -hy, 0)), (pi, hx, (0, hy, 0)), (pi / 2, hy, (hx, 0, 0)), (-pi / 2, hy, (-hx, 0, 0))):
            with a.at(c, yaw=yaw):
                door = yaw == 0
                parts = [("board", -w + .07, w - .07, .24, 2.35), ("plaster", -w + .07, w - .07, 2.35, 2.95)] + ([("dark", -.5, .5, .26, 2.05)] if door else [] if yaw == pi / 2 else [("lat", -.8, .8, 1.25, 1.95)] if yaw != -pi / 2 else [("lat", 1.3, 2.5, 1.3, 1.95), ("lat", -2.5, -1.3, 1.3, 1.95)])
                facade(a, w, .22, 3.0, (-w, -.55, .55, w), parts, ((.34, .14), (2.35, .14), (2.90, .15)), tone=T_, plaster="#E3D5B6")
        with a.at((0, -hy - .04, 0)):
            noren(a, -.62, .62, -.12, 2.08, 3, .50, "#35567E", "お茶処")
            a.B(-.95, .95, -.10, -.02, 2.42, 2.80, "#5B4334", "wood", b=.015)
            words(a, "水車茶屋", (0, 2.61), .27, "#F1E6CC", y=-.112)
        paperlamp(a, coll, 1.25, -hy - .45, 2.15, .15, .40, word="茶")
        solid(a, coll, "ikemill", (0, 0, 1.5), (2 * hx + .6, 2 * hy + .6, 3.0))
        mark(a, coll, "door", (0, -hy - .05, .2), 0, of="ikesuisha")
        mark(a, coll, "window", (0, hy, 1.6), pi, w=1.6, h=.7)
        bench(a, coll, -1.45, -hy - .62, .04, 0, 1.2)
        with a.at((hx, 0, 0), yaw=pi / 2):                                                          # 背面（朝东边小路）：两扇木窗、柴垛、农具、水桶、梯子
            wood_window(a, -1.55, 1.22, 1.15, .86, .5, True)
            wood_window(a, 1.35, 1.22, 1.15, .86, .5)
            lay_out(a, "wood", 1.55, -.42, .02, 0, .96)
            solid(a, coll, "ikemill", (1.55, -.42, .5), (1.8, .5, 1.05))
            lay_out(a, "tools", -.12, -.06, .02)
            solid(a, coll, "ikemill", (-.12, -.26, .7), (1.2, .30, 1.4))
            lay_out(a, "pails", -1.75, -.50, .02, 0, .95)
            solid(a, coll, "ikemill", (-1.65, -.48, .2), (1.4, .5, .4))
            for e in SIDES:                                                                      # 平挂在墙上的木梯
                PG.bar(a, r, (-2.6, -.10, 2.34 + e * .17), (.6, -.10, 2.34 + e * .17), .06, .05, ["#8A7058"], "wood", segs=2, bevel=.006)
            for q in range(8):
                PG.bar(a, r, (-2.45 + .41 * q, -.10, 2.17), (-2.45 + .41 * q, -.10, 2.51), .035, .035, ["#977C62"], "wood", up=(0, -1, 0), lite=True)
        with a.at((0, hy, 0), yaw=pi):
            lay_out(a, "sheaves", 1.25, -.34, .02)
            solid(a, coll, "ikemill", (1.25, -.34, .55), (1.5, .4, 1.1))
    # 池边的石砌驳岸，顶上压一条长石；轮子两头的木架
    for i, v in enumerate((-.10, -.50, -.92)):
        for j in range(8):
            q = y - 3.0 + 6.0 * (j + .5 * (i % 2)) / 8 + .37
            a.put(stub(r, .42, .73, .40, .06, .02).move(29.72 + .04 * i, min(q, y + 3.0), v - .10), "rock", LAVA[int(r.integers(5))], .05)
        if i == 0:
            solid(a, coll, "quay", (29.80, y, -.55), (.4, 6.2, 1.2))
    for s, xx in ((-1, x - .82), (1, x + .74)):                                                   # 外侧木架、里侧托架
        for e in SIDES:
            PG.bar(a, r, (xx, y + e * .80, -1.75 if s < 0 else -.2), (xx, y + e * .12, wz - .10), .15, .15, T_, "wood", up=(-1, 0, 0))
        PG.bar(a, r, (xx, y - .55, wz - .22), (xx, y + .55, wz - .22), .17, .17, T_, "wood")
        a.b(xx - .16, xx + .16, y - .20, y + .20, wz - .13, wz + .20, "#7C6650", "wood")
        solid(a, coll, "wheel", (xx, y, .2), (.3, 1.7, 2.4))
        for e in SIDES:                                                                       # 轴承：上下两块半圆木瓦，铁箍、油渍
            a.B(xx - .13, xx + .13, y - .17, y + .17, wz + (.10 if e > 0 else -.22), wz + (.21 if e > 0 else -.10), "#5E4C3C", "wood", b=.015)
            a.b(xx - .035, xx + .035, y + e * .175 - .008, y + e * .175 + .008, wz - .24, wz + .23, "#4A4643", "iron")
        a.b(xx - .10, xx + .10, y - .10, y + .10, wz + .205, wz + .225, "#2A2422", "tone")
    solid(a, coll, "wheel", (x, y, wz), (.95, 4.1, 4.3))
    # 轮前的小屋顶木箱（分水箱）：四脚站在水里，两坡板顶
    bx, by = x - 1.75, y - 1.15
    a.b(bx - .42, bx + .42, by - .42, by + .42, .30, 1.02, "#A58763", "wood")
    for u in SIDES:
        for v in SIDES:
            PG.bar(a, r, (bx + u * .36, by + v * .36, -1.7), (bx + u * .36, by + v * .36, .34), .10, .10, T_, "wood", up=(0, -1, 0), lite=True)
        quad(a, [(bx + u * .62, by - .58, .98), (bx + u * .62, by + .58, .98), (bx, by + .58, 1.40), (bx, by - .58, 1.40)], (u, 0, 1), "wood", "#8F7860")
        quad(a, [(bx + u * .62, by - .58, .95), (bx + u * .62, by + .58, .95), (bx, by + .58, 1.37), (bx, by - .58, 1.37)], (-u, 0, -1), "wood", "#5F4F40")
        quad_tri(a, [(bx - .42, by + u * .42, 1.02), (bx + .42, by + u * .42, 1.02), (bx, by + u * .42, 1.33)], (0, u, 0), "wood", "#94785A")
    solid(a, coll, "wbox", (bx, by, .4), (.95, .95, 1.6))
    # 引水槽：从北边高处架过来，水落在轮顶靠外的一侧
    y1, y0, zt = y + 5.0, y + .35, wz + 2.2 + .22
    for e in SIDES:
        PG.bar(a, r, (x + e * .25, y1, zt + .16), (x + e * .25, y0, zt + .06), .05, .30, T_, "wood")
    PG.bar(a, r, (x, y1, zt + .03), (x, y0, zt - .07), .48, .05, T_, "wood")
    a.put(K.Piece([(x - .22, y1, zt + .20), (x + .22, y1, zt + .20), (x + .22, y0 - .02, zt + .10), (x - .22, y0 - .02, zt + .10)], [(3, 2, 1, 0)]).box_uv(r), "iron", "#7DB7CC", 0)
    for q in (y1 - .1, y + 2.7):
        for e in SIDES:
            PG.bar(a, r, (x + e * .52, q, -1.75), (x + e * .24, q, zt), .12, .12, T_, "wood", up=(0, -1, 0), lite=True)
            solid(a, coll, "flume", (x + e * .42, q, .8), (.2, .2, 4.4))
        PG.bar(a, r, (x - .46, q, zt - .13), (x + .46, q, zt - .13), .10, .12, T_, "wood")
        PG.bar(a, r, (x - .46, q, .62), (x + .30, q, 2.2), .06, .09, T_, "wood", lite=True)
    a.put(K.tube([(x, y1 - .05, zt + .16), (x + .2, y1 + .5, zt + .24), (x + 1.2, y1 + 1.0, zt - .7), (x + 1.9, y1 + 1.1, -.2)], .10, 7, r), "bark", LOG[1], 0, smooth=True)
    solid(a, coll, "flume", (x + 1.7, y1 + 1.1, .9), (.5, .3, 2.2))
    body = a.close(coll, occ=.8)
    water_wheel(coll, "WHEEL_ike", 1363, 2.2, 24, .40, WHEEL2, pi / 2, "WATER_nakaike_soto", (["#5A4738", "#4E3D31", "#66523F"], ["#6B5644", "#5E4A3B", "#79624D"]), 8, (-1.35, .98), True)
    return body


def oshino_tei2(coll):
    """水上茅亭：四根柱子立在中池外圈的水里，方攒尖茅草顶，窄板桥连着北岸；照片里池子那头的小茅屋。"""
    a = Asm("HOUSE_mizutei", 1364)
    r = a.rng
    d = unit(np.array([.62, .78]))
    yaw = math.atan2(d[1], d[0]) - pi / 2                                                      # 局部 +Y 朝岸
    with a.at((*TEI2, 0), yaw=yaw):
        h, z = 1.35, .34
        for i in range(9):
            y = -h - .25 + (2 * h + .5) * (i + .5) / 9
            PG.bar(a, r, (-h - .25, y, z - .03), (h + .25, y, z - .03), (2 * h + .5) / 9 - .012, .055, ["#A08362", "#94785A", "#AC8F6C"], "wood", segs=2, bevel=.01)
        for u in SIDES:
            PG.bar(a, r, (u * h, -h - .2, z - .14), (u * h, h + .2, z - .14), .13, .15, TIMD, "wood", lite=True)
            for v in SIDES:
                PG.bar(a, r, (u * h, v * h, -1.75), (u * h, v * h, 2.62), .16, .16, TIMB, "wood", up=(0, -1, 0), bevel=.016)
                solid(a, coll, "mizutei", (u * h, v * h, .6), (.2, .2, 4.2))
        thatch(a, 2.15, 2.15, 2.50, 4.55, .12, .32, 6, .0, 9, 9, .66, (h, h), .7, ["#94866A", "#9E9070", "#8B7D61"], "board", 41, 2.62)
        a.put(K.lathe([(.26, 4.42), (.20, 4.60), (.11, 4.66), (.16, 4.76), (.10, 4.90), (.01, 5.0)], 10), "iron", "#4C4A46", .02, smooth=True)       # 宝顶
        for u in SIDES:
            PG.bar(a, r, (u * h, -h - .15, 2.52), (u * h, h + .15, 2.52), .12, .16, TIMB, "wood", lite=True)
            PG.bar(a, r, (-h - .15, u * h, 2.42), (h + .15, u * h, 2.42), .12, .16, TIMB, "wood", lite=True)
        for x0, y0, x1, y1 in ((-h, -h, h, -h), (-h, -h, -h, h), (h, -h, h, h), (-h, h, -.62, h), (.62, h, h, h)):   # 矮栏，朝岸的一面留口
            for v, t in ((.86, .08), (.50, .05)):
                PG.bar(a, r, (x0, y0, z + v), (x1, y1, z + v), .06, t, TIMB, "wood", lite=True)
            solid(a, coll, "mizutei", ((x0 + x1) / 2, (y0 + y1) / 2, z + .5), (max(abs(x1 - x0), .1), max(abs(y1 - y0), .1), 1.1))
        for x, y, L, w in ((0, -h + .30, 2 * h - .5, 0), (-h + .30, .1, 1.7, pi / 2)):
            bench(a, coll, x, y, z, w, L)
        paperlamp(a, coll, 0, 0, 2.06, .17, .42, word="水")
        deck(a, coll, "mizutei", [[(-h - .25, -h - .25, z), (h + .25, -h - .25, z)], [(-h - .25, h + .25, z), (h + .25, h + .25, z)]])
        L = 1.9                                                                                # 到岸上的板桥，往岸上略低一点
        for i in range(9):
            y = h + .25 + L * (i + .5) / 9
            q = z - .25 * (i + .5) / 9
            PG.bar(a, r, (-.60, y, q - .03), (.60, y, q - .03), L / 9 - .012, .055, ["#A08362", "#94785A", "#AC8F6C"], "wood", lite=True)
        for u in SIDES:
            PG.bar(a, r, (u * .5, h, z - .13), (u * .5, h + .3 + L, z - .36), .10, .13, TIMD, "wood", lite=True)
            PG.bar(a, r, (u * .60, h + .2, z + .82), (u * .60, h + .2 + L, z + .60), .06, .07, TIMB, "wood", lite=True)
            for q in (.35, 1.0):
                y = h + .2 + L * q
                PG.bar(a, r, (u * .60, y, z - .45 - .25 * q), (u * .60, y, z + .86 - .22 * q), .09, .09, TIMB, "wood", up=(0, -1, 0), lite=True)
            solid(a, coll, "mizutei", (u * .60, h + .25 + L / 2, z + .3), (.08, L, 1.3))
        deck(a, coll, "mizubr", [[(-.60, h + .2, z), (.60, h + .2, z)], [(-.60, h + .25 + L, z - .25), (.60, h + .25 + L, z - .25)]])
        mark(a, coll, "seat", (0, -h + .30, z + .44), 0, n=2, high=.44)
    return a.close(coll, occ=.8)


def oshino_boards(coll):
    """中池南岸伸进水里的木台：照片里一圈人扒着栏杆看鱼的地方。"""
    a = Asm("WORKS_oshino2", 1365)
    r = a.rng
    X0, X1, Y0, Y1, z = 11.9, 21.1, -13.55, -9.7, .40
    n = 16
    for i in range(n):
        y = Y0 + (Y1 - Y0) * (i + .5) / n
        PG.bar(a, r, (X0, y, z - .03), (X1, y, z - .03), (Y1 - Y0) / n - .012, .055, ["#A08362", "#94785A", "#AC8F6C", "#8C7156"], "wood", segs=3, bevel=.01)
    for x in np.linspace(X0 + .2, X1 - .2, 6):
        PG.bar(a, r, (x, Y0 + .05, z - .14), (x, Y1 - .05, z - .14), .12, .16, TIMD, "wood", lite=True)
        PG.bar(a, r, (x, Y1 - .25, -1.75), (x, Y1 - .25, z - .1), .15, .15, TIMD, "wood", up=(0, -1, 0), lite=True)
    PG.bar(a, r, (X0, Y1, z - .12), (X1, Y1, z - .12), .06, .20, TIMB, "wood", lite=True)
    for x in (X0, X1):
        PG.bar(a, r, (x, Y0, z - .12), (x, Y1, z - .12), .06, .20, TIMB, "wood", lite=True)
    logs(a, coll, "ikedeck", [(X0 + .08, Y0 + .1), (X0 + .08, Y1 - .1), (X1 - .08, Y1 - .1), (X1 - .08, Y0 + .1)], z, .92, 1.55)
    for i in range(2):                                                                         # 沿路一整排两级木阶
        w = z - .14 * (i + 1)
        PG.bar(a, r, (X0, Y0 - .17 - .34 * i, w - .03), (X1, Y0 - .17 - .34 * i, w - .03), .34, .055, TIMB, "wood", segs=2, lite=True)
        quad(a, [(X0, Y0 - .34 * i, w - .02), (X1, Y0 - .34 * i, w - .02), (X1, Y0 - .34 * i, w + .12), (X0, Y0 - .34 * i, w + .12)], (0, -1, 0), "wood", "#5F4A3A")
    deck(a, coll, "ikedeck", [[(X0, Y0 - .70, .05), (X1, Y0 - .70, .05)], [(X0, Y0, z), (X1, Y0, z)], [(X0, Y1, z), (X1, Y1, z)]])
    with a.at((16.5, Y1 - .16, z + .36)):                                                       # 挂在里侧的牌子：别喂鱼、别投钱
        a.B(-.9, .9, -.02, .02, 0, .30, "#EDE4CC", "wood", b=.01)
        words(a, "コインを投げないで", (0, .15), .15, "#8C2F26", y=-.026)
    # 名水：石槽、三只竹筒、小棚顶
    with a.at((11.3, 18.0, .04), yaw=-pi / 2):                                                  # 背靠茶屋的西墙，朝广场
        a.put(SH.block(r, 2.3, .95, .62, .07, .02).move(0, 0, .31), "rock", "#80817B", .02)
        a.b(-.98, .98, -.33, .33, .621, .626, "#3E6E74", "tone")
        for u0, u1, v0, v1 in ((-1.12, 1.12, -.46, -.32), (-1.12, 1.12, .32, .46), (-1.12, -.97, -.33, .33), (.97, 1.12, -.33, .33)):
            a.b(u0, u1, v0, v1, .60, .72, "#8E8F88", "rock")
        for i, u in enumerate((-.62, 0, .62)):
            BA.bamboo(a, (u, .78, 1.24), (u, .16, 1.12), .040, BA.BAMG, 7, .34)
            BA.ladle(a, (u + .28, -.18, .79), (.25, 1, .10))
        BA.bamboo(a, (-1.05, .80, 1.24), (1.05, .80, 1.24), .055, BA.BAMG, 8, .40)
        for u in (-1.1, 1.1):
            for v in (-.55, .86):
                PG.bar(a, r, (u, v, -.1), (u, v, 2.15), .10, .10, TIMB, "wood", up=(0, -1, 0), lite=True)
        for s, v, w in ((-1, -.95, .16), (1, 1.20, .16)):
            quad(a, [(-1.45, v, 2.06), (1.45, v, 2.06), (1.45, w, 2.70), (-1.45, w, 2.70)], (0, s, 1), "bark", "#8B7660")
            quad(a, [(-1.45, v, 2.01), (1.45, v, 2.01), (1.45, w, 2.65), (-1.45, w, 2.65)], (0, -s, -1), "wood", "#6E5846")
        PG.bar(a, r, (-1.5, .16, 2.72), (1.5, .16, 2.72), .16, .10, TIMD, "wood", lite=True)
        with a.at((0, -1.02, 2.04)):
            a.B(-.95, .95, -.03, .03, -.02, .34, "#5B4334", "wood", b=.012)
            words(a, "富士の名水", (0, .16), .25, "#F1E6CC", y=-.038)
        solid(a, coll, "meisui", (0, .05, .4), (2.4, 1.0, .8))
        for u in (-1.1, 1.1):
            solid(a, coll, "meisui", (u, .15, 1.1), (.14, 1.6, 2.2))
        mark(a, coll, "lantern", (0, -.7, 1.7), 0, r=4.0)
    # 广场和摊子前的石板、长凳、垃圾箱、旗子、指路牌
    for x, y, w in ((-4.2, 15.0, 0), (.6, 15.0, 0)):
        bench(a, coll, x, y, .05, w)
    signpost(a, coll, -5.4, 13.9, 0, [("展望台", 1), ("水車", -1)], 0, 2.3)
    for x, y in ((9.2, 14.3), (7.9, -28.9)):
        for i, c in enumerate(("#6F8B6A", "#7C8791")):
            a.B(x + .5 * i - .21, x + .5 * i + .21, y - .21, y + .21, .03, .86, c, "iron", b=.03)
            a.put(K.lathe([(.10, 0), (.10, .012), (.001, .013)], 10).move(x + .5 * i, y, .86), "iron", "#23282A", 0)
        solid(a, coll, "bin", (x + .25, y, .45), (.95, .44, .9))
    for i, (x, y, w) in enumerate(((4.75, -35.0, "名水百選"), (-.75, -35.0, "忍野八海"), (4.75, -25.6, "草もち"), (-.42, -20.32, "だんご"), (4.55, -21.22, "焼もろこし"), (-.42, -28.95, "甘酒"), (12.4, 14.0, "お休み処"))):
        banner(a, coll, x, y, .04, w, ["#2F5E8C", "#B5402F", "#4F7A4E", "#D08A3A"][i % 4], 2.7, 0 if x > 0 else pi)
    for x, y in ((-5.4, 20.4), (10.2, 20.6), (-5.6, 12.9)):
        lamp_post(a, coll, x, y, .02, 2.5, 6.0)
    # 池底的深洞：一圈黑岩唇，里头黑蓝
    for nm, x, y, R_ in HOLES:
        zf = float(oshino_z(x, y))
        for i in range(13):
            t = i * TAU / 13 + r.normal(0, .10)
            k = r.uniform(.45, .85)
            q = R_ + .28 * k
            stone_at(a, x + q * cos(t), y + q * sin(t), zf - .10 - .25 * k, (k * 1.25, k, k * r.uniform(.5, .75)), moss=.0, base=["#2C4A58", "#35545F", "#25404E"][i % 3], yaw=t + pi / 2, near=9)
        n = 20
        t = np.arange(n) * TAU / n
        wob = 1 + .10 * np.sin(3 * t + x) + .06 * np.sin(5 * t)
        V = np.vstack([np.column_stack([x + R_ * k * wob * np.cos(t), y + R_ * k * wob * np.sin(t), np.full(n, zf + .035)]) for k in (1.05, .70, .30)])
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
        a.paint(K.Piece(V, F).box_uv(), np.repeat([K.srgb("#1A4F7E"), K.srgb("#0B2A52"), K.srgb("#04122B")], n, 0), "tone", smooth=True, nrm=np.tile(UP, (3 * n, 1)), occ=0)
    return a.close(coll, occ=.7)


MENU = {"草もち": ("草もち", "一個 120円", "五個入 550円", "きな粉 150円"), "だんご": ("焼だんご", "しょうゆ 150円", "みたらし 150円", "三色 200円"), "お茶": ("お茶処", "煎茶 200円", "甘酒 300円", "抹茶 400円"), "名水": ("富士の名水", "一本 150円", "二本 280円", "六本 800円"),
        "とうもろこし": ("焼もろこし", "一本 400円", "半分 200円", "バター 450円"), "鮎": ("鮎塩焼", "一尾 600円", "二尾 1100円", "お茶付 750円")}
STAND = {"草もち": (("trays", .28), ("sauce", 1.02)), "だんご": (("trays", .22), ("sauce", .82)), "お茶": (("mugs", .72), ("sauce", 1.28)), "名水": (("snack", 1.18),), "とうもろこし": (("sauce", 1.26),), "鮎": (("trays3", .92),)}
SHELF = {"草もち": (("sweets2", "cans", "sweets"), ("snack", "sweets3", "cans")), "だんご": (("cans", "bags", "sweets3"), ("sweets", "snack", "daruma")), "お茶": (("cans", "mugs", "cans"), ("mugs", "sweets2", "cans")),
         "名水": (("bottles", "bottles", "bottles"), ("cans", "snack", "bottles")), "とうもろこし": (("trays2", "bags", "snack"), ("cans", "bottles", "snack")), "鮎": (("cans", "bottles", "bags"), ("bottles", "daruma", "cans"))}


def stall(a, coll, at, yaw, kind, i):
    """一间摊子：木架、两坡木板顶挂一圈布帘，斜台上摆着卖的，边上支着炉子。正面 −Y，进深两米。"""
    r = a.rng
    cloth = ["#A83E32", "#35567E", "#4F7A4E", "#2F5E8C", "#C98A2E", "#A83E32"][i % 6]
    hx, hy = 1.65, 1.0
    with a.at((*at, .03), yaw=yaw):
        for x in (-hx, hx):
            for y in (-hy, hy):
                PG.bar(a, r, (x, y, -.15), (x, y, 2.35), .10, .10, TIMB, "wood", up=(0, -1, 0), bevel=.01)
        for y, z in ((-hy, 2.32), (hy, 2.32)):
            PG.bar(a, r, (-hx - .25, y, z), (hx + .25, y, z), .09, .12, TIMB, "wood", lite=True)
        for x in (-hx, hx):
            PG.bar(a, r, (x, -hy - .3, 2.40), (x, hy + .3, 2.40), .08, .10, TIMB, "wood", lite=True)
            quad_tri(a, [(x, -hy - .1, 2.44), (x, hy + .1, 2.44), (x, 0, 2.92)], (math.copysign(1, x), 0, 0), "wood", "#8F7860")
            quad_tri(a, [(x, -hy - .1, 2.44), (x, hy + .1, 2.44), (x, 0, 2.92)], (-math.copysign(1, x), 0, 0), "wood", "#5F4F40")
        for s in SIDES:                                                                         # 顶：一条条横搭的木板，压着石头
            for q in range(5):
                v0, v1 = q / 5, (q + 1.18) / 5
                f = lambda v: (s * (hy + .55) * (1 - v), 2.36 + .66 * v)
                (y0, z0), (y1, z1) = f(v0), f(min(v1, 1))
                quad(a, [(-hx - .40, y0, z0 + .035), (hx + .40, y0, z0 + .035), (hx + .40, y1, z1 + .015), (-hx - .40, y1, z1 + .015)], (0, s * .4, 1), "wood", ["#8B7660", "#7E6A56", "#967F68"][int(r.integers(3))], .04)
            quad(a, [(-hx - .40, s * (hy + .55), 2.35), (hx + .40, s * (hy + .55), 2.35), (hx + .40, 0, 3.01), (-hx - .40, 0, 3.01)], (0, -s * .4, -1), "wood", "#6E5846", 0)
            PG.bar(a, r, (-hx - .42, s * (hy + .55), 2.36), (hx + .42, s * (hy + .55), 2.36), .04, .09, TIMD, "wood", lite=True)
            for u in (-1.2, .1, 1.3):
                stone_at(a, u + r.normal(0, .1), s * .75, 2.74, (.26, .20, .13), moss=.2, near=9)
        PG.bar(a, r, (-hx - .44, 0, 3.06), (hx + .44, 0, 3.06), .22, .06, TIMD, "wood", lite=True)
        quad(a, [(-hx, hy, .05), (hx, hy, .05), (hx, hy, 2.3), (-hx, hy, 2.3)], (0, -1, 0), "wood", "#8E7258", 0)          # 背板
        quad(a, [(-hx, hy + .02, .05), (hx, hy + .02, .05), (hx, hy + .02, 2.3), (-hx, hy + .02, 2.3)], (0, 1, 0), "wood", "#7A624C", 0)
        for z in (1.45, 1.85):
            PG.bar(a, r, (-hx + .08, hy - .16, z), (hx - .08, hy - .16, z), .26, .03, ["#B8966E"], "wood", lite=True)
            for u, nm in zip((-1.08, 0.0, 1.08), SHELF[kind][int(z > 1.6)]):
                lay_out(a, nm, u, hy - .17, z + .016)
        noren(a, -hx, hx, -hy - .60, 2.28, max(4, len(kind)), .42, cloth, kind if len(kind) > 3 else (" " + kind if len(kind) == 3 else kind))
        for x in (-hx - .30, hx + .30):                                                          # 两侧也挂布
            with a.at((x, 0, 0), yaw=math.copysign(pi / 2, x)):
                noren(a, -hy - .3, hy + .3, 0, 2.28, 4, .36, cloth)
        for x in (-hx + .85, hx - .2):
            paperlamp(a, coll, x, -hy - .36, 1.70, .13, .34, "#F3E6C8", None)
        a.b(-hx + .06, hx - .06, -hy - .02, -hy + .60, .02, .78, "#A07E5C", "wood")                # 柜台
        PG.bar(a, r, (-hx - .02, -hy + .28, .80), (hx + .02, -hy + .28, .80), .72, .05, ["#C2A077"], "wood", bevel=.01)
        z = .83
        if kind in ("草もち", "だんご"):                                                        # 一盘盘团子、竹串
            col = ("#7FA05A", "#6C8E4B", "#93B06B") if kind == "草もち" else ("#E9D6B0", "#D9A86A", "#F1E4C6")
            for q in range(2):
                u = -1.30 + .60 * q
                a.b(u - .26, u + .26, -hy + .04, -hy + .42, z, z + .035, "#8A6A4A", "wood")
                for m in range(8):
                    x, y = u - .18 + .12 * (m % 4), -hy + .14 + .16 * (m // 4)
                    a.put(K.lathe([(.055, 0), (.062, .03), (.045, .065), (.004, .078)], 7).move(x, y, z + .035), "glaze", col[int(r.integers(3))], .03, smooth=True)
            a.b(1.22, 1.52, -hy + .02, -hy + .52, z, z + .16, "#3A3634", "iron")                   # 小炭炉
            a.b(1.25, 1.49, -hy + .05, -hy + .49, z + .16, z + .165, "#E0703A", "lamp")
            for m in range(4):
                y = -hy + .10 + .11 * m
                a.put(K.tube([(1.12, y, z + .19), (1.56, y, z + .19)], .006, 4), "wood", "#C9AE7C", 0)
                for w in range(3):
                    a.put(K.lathe([(.004, -.03), (.03, 0), (.004, .03)], 6).move(1.27 + .075 * w, y, z + .195), "glaze", "#C98F4E", .04, smooth=True)
        elif kind == "とうもろこし":
            a.b(-1.45, .35, -hy + .02, -hy + .54, z, z + .14, "#3A3634", "iron")
            a.b(-1.41, .31, -hy + .06, -hy + .50, z + .14, z + .145, "#E0703A", "lamp")
            for m in range(9):
                x = -1.30 + .19 * m
                p = K.lathe([(.004, -.13), (.034, -.10), (.040, 0), (.032, .10), (.010, .14)], 8).turn(pi / 2, 0, 0)
                a.put(p.move(x, -hy + .28, z + .185), "glaze", ["#E2B23C", "#D9A030", "#C98A2A"][int(r.integers(3))], .05, smooth=True)
            for m in range(4):                                                                  # 烤架两头支着的铁条
                PG.bar(a, r, (-1.44, -hy + .12 + .11 * m, z + .152), (.34, -hy + .12 + .11 * m, z + .152), .008, .008, ["#6B6E6E"], "iron", lite=True)
            lay_out(a, "corn", .72, -hy + .27, z, .1)
        elif kind == "鮎":                                                                      # 盐烤香鱼：沙盆里一圈竹签
            a.put(K.lathe([(.50, 0), (.56, .10), (.54, .20), (.46, .20), (.44, .14), (.001, .14)], 16).move(-.75, -hy + .30, z), "iron", "#5A4A40", .03, smooth=True)
            a.put(K.lathe([(.16, .14), (.12, .20), (.001, .24)], 9).move(-.75, -hy + .30, z), "lamp", "#E0703A", 0)
            for m in range(9):
                t = m * TAU / 9
                e = A3(cos(t), sin(t), 0)
                c = A3(-.75, -hy + .30, z)
                a.put(K.tube([c + e * .36 + UP * .14, c + e * .24 + UP * .52], .006, 4), "wood", "#C9AE7C", 0)
                a.put(K.tube([c + e * .335 + UP * .22, c + e * .30 + UP * .31, c + e * .265 + UP * .43], [.010, .032, .008], 6), "glaze", "#B79A6A", .04, smooth=True)
            lay_out(a, "ice", .28, -hy + .27, z)
        else:                                                                                   # 茶、名水：一排瓶子和茶筒
            if kind == "名水":
                for u in (-1.12, -.22):
                    lay_out(a, "bottles", u, -hy + .24, z, 0, 1.12)
                with a.at((.62, -hy + .30, z)):                                                  # 竹筒接着的小水缸，冰着瓶子
                    a.put(K.lathe([(.20, 0), (.25, .06), (.26, .20), (.235, .215), (.215, .16), (.001, .155)], 14, r, .01), "wood", "#A9855C", .03, smooth=True)
                    a.put(K.lathe([(.216, .165), (.001, .166)], 14), "tone", "#5E9DB0", 0)
                    for m in range(5):
                        t = m * TAU / 5
                        a.put(K.lathe([(.032, 0), (.033, .10), (.013, .145), (.013, .165), (.001, .166)], 8).turn(.25 * sin(t), .25 * cos(t), 0).move(.11 * cos(t), .11 * sin(t), .11), "glaze", "#BFDDE8", 0, smooth=True)
            else:
                lay_out(a, "tea", -1.02, -hy + .26, z, 0, 1.05)
                lay_out(a, "cans", -.10, -hy + .25, z)
        for nm, u in STAND[kind]:                                                               # 台面上的食材、蘸料、纸袋
            lay_out(a, nm, u, -hy + .27, z, 0, .92)
        if kind == "とうもろこし":
            lay_out(a, "corn", .9, .55, .02, .4, 1.1)
        for u, h in ((-1.25, .34), (-.78, .34)) if i % 2 else ((1.2, .34),):                      # 台子后面地上的啤酒箱
            a.B(u - .21, u + .21, .30, .62, .02, .02 + h, ["#D7A23A", "#4F7A4E", "#B5402F"][(i + int(u > 0)) % 3], "glaze", b=.012)
            a.b(u - .17, u + .17, .27, .30, .02 + h * .55, .02 + h * .80, "#2B2624", "tone")
        with a.at((-hx + .02, -hy - .10, 0), yaw=.0):                                            # 挂在柱上的价目牌
            a.B(-.25, .25, -.02, .02, .98, 1.60, "#2F3A33", "wood", b=.01)
            for v in (.975, 1.605):
                PG.bar(a, r, (-.27, -.01, v), (.27, -.01, v), .05, .03, ["#8A6E50"], "wood", lite=True)
            for q, t in enumerate(MENU[kind]):
                wd = sum(1.02 if ord(c) > 0x2E80 else .5 for c in t)
                words(a, t, (0, 1.52 - .125 * q), min(.078 if q else .095, .45 / wd), "#F0C84A" if q == 0 else "#F3EEDD", y=-.024, gap=None)
        solid(a, coll, "stall", (0, -.72, 1.15), (2 * hx + .1, .66, 2.3))                          # 柜台一直挡到檐下；背板、两侧各一道，里头留给看摊的人
        solid(a, coll, "stall", (0, hy, 1.15), (2 * hx + .1, .14, 2.3))
        for e in SIDES:
            solid(a, coll, "stall", (e * hx, .3, 1.15), (.14, 1.5, 2.3))
        mark(a, coll, "window", (0, -hy, 1.7), 0, w=2.8, h=.9)
        fire = {"だんご": 1.37, "とうもろこし": -.55, "鮎": -.75}.get(kind)                                      # 炉子正上方一缕细烟
        if fire is not None:
            mark(a, coll, "smoke", (fire, -hy + .28, z + .24), 0, w=.35)


def oshino_stalls(coll):
    a = Asm("HOUSE_yatai", 1366)
    for i, (at, yaw, kind) in enumerate(STALLS):
        stall(a, coll, at, yaw, kind, i)
    return a.close(coll, occ=.7)


def oshino_hut(coll):
    """西边小茅屋：低矮的农具房，墙边柴垛、挂着干菜；和水车小屋、资料馆的茅草顶叠成一群。"""
    a = Asm("HOUSE_koya", 1367)
    r = a.rng
    T_ = ["#7A6552", "#6C5847", "#87715B"]
    with a.at((*HUT2, 0), yaw=.12):
        hx, hy = 2.7, 2.0
        plinth(a, coll, hx + .1, hy + .1, .22, LAVA)
        thatch(a, 3.75, 3.25, 2.55, 5.75, 1.9, .44, 6, .36, 14, 10, .70, (hx, hy), .85, ["#96876A", "#8A7B60", "#A0906F"], "bark", 51, 2.50)
        for yaw, w, c in ((0, hx, (0, -hy, 0)), (pi, hx, (0, hy, 0)), (pi / 2, hy, (hx, 0, 0)), (-pi / 2, hy, (-hx, 0, 0))):
            with a.at(c, yaw=yaw):
                parts = [("plaster", -w + .07, w - .07, 1.25, 2.55), ("board", -w + .07, w - .07, .2, 1.25)] + ([("dark", -.75, .75, .22, 1.98)] if yaw == 0 else [("lat", -.6, .6, 1.4, 1.95)] if yaw == pi / 2 else [])
                facade(a, w, .2, 2.6, (-w, -.82, .82, w), parts, ((.30, .13), (1.27, .11), (2.05, .12), (2.50, .14)), tone=T_, plaster="#DCCBA6")
        solid(a, coll, "koya", (0, 0, 1.3), (2 * hx + .5, 2 * hy + .5, 2.7))
        for x in np.arange(-2.3, 2.4, .42):
            if abs(x) > .9:
                a.put(K.lathe([(.01, -.30), (.045, -.22), (.055, -.03), (.02, .06)], 6).move(x, -hy - .55, 2.12), "glaze", ["#D9A53C", "#E9E2C8", "#C98F34"][int(r.integers(3))], .05, smooth=True)
        PG.bar(a, r, (-2.6, -hy - .55, 2.20), (2.6, -hy - .55, 2.20), .035, .035, ["#A9905F"], "wood", lite=True)
        with a.at((0, hy, 0), yaw=pi):                                                              # 背面：木窗、柴垛、农具、水桶、稻草把
            wood_window(a, -.9, 1.32, 1.05, .74, .5, True)
            lay_out(a, "wood", 1.55, -.50, .02)
            solid(a, coll, "koya", (1.55, -.50, .55), (1.9, .5, 1.1))
            lay_out(a, "tools", .10, -.06, .02)
            solid(a, coll, "koya", (.10, -.26, .7), (1.2, .30, 1.4))
            lay_out(a, "pails", -1.75, -.62, .02, 0, .95)
            solid(a, coll, "koya", (-1.65, -.60, .2), (1.4, .5, .4))
        with a.at((hx, 0, 0), yaw=pi / 2):
            lay_out(a, "sheaves", .55, -.34, .02)
            solid(a, coll, "koya", (.55, -.34, .55), (1.5, .4, 1.1))
        with a.at((-hx, 0, 0), yaw=-pi / 2):
            wood_window(a, .2, 1.34, .9, .66, .5)
        mark(a, coll, "door", (0, -hy - .05, .2), 0, of="koya")
    return a.close(coll, occ=.8)


def koi(a, L, base, spots):
    """锦鲤：头朝 +X，身子比鳟鱼厚，白底红斑、金、昭和黑。"""
    xs = np.array([.50, .45, .34, .18, .0, -.20, -.36, -.44])
    hh = np.array([.010, .060, .100, .128, .130, .098, .054, .036])
    n = 8
    q = np.arange(n) * TAU / n + pi / 2
    V = np.array([(x, .80 * h * cos(t), h * sin(t)) for x, h in zip(xs, hh) for t in q]) * L
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(len(xs) - 1) for j in range(n)]
    F = SH.orient(V, F + [tuple(range((len(xs) - 1) * n, len(xs) * n))])
    c = np.tile(K.srgb(base), (len(V), 1)) * np.where(np.tile(np.sin(q), len(xs)) < -.3, .80, 1.0)[:, None]
    for x, w, col in spots:
        c = mix(c, col, 1.0 * ((np.abs(np.repeat(xs, n) - x) < w) & (np.tile(np.sin(q), len(xs)) > -.2)))
    a.paint(K.Piece(V, F).box_uv(), c, "tone", smooth=True, occ=0)
    fin = lambda P: a.paint(K.Piece(np.array(P) * L, [tuple(range(len(P))), tuple(range(len(P)))[::-1]]).box_uv(), np.tile(np.clip(K.srgb(base) * .92, 0, 1), (len(P), 1)), "tone", occ=0)
    fin([(-.42, 0, .03), (-.42, 0, -.03), (-.66, 0, -.14), (-.58, 0, 0), (-.66, 0, .14)])
    fin([(.10, 0, .12), (-.16, 0, .10), (-.12, 0, .19), (.04, 0, .20)])
    for e in SIDES:
        fin([(.28, e * .07, -.04), (.17, e * .07, -.05), (.08, e * .24, -.08), (.20, e * .24, -.07)])


KOI = [("#F4F0E8", [(.36, .10, "#D2452C"), (-.05, .14, "#D2452C")]), ("#E0862E", []), ("#F4F0E8", [(.20, .16, "#D9502F"), (-.34, .08, "#D9502F")]), ("#E9C24E", []), ("#2E3338", [(.10, .10, "#D2452C"), (-.25, .08, "#EDE8DE")]), ("#F6F3EC", []), ("#C9D3D8", [(.30, .06, "#4A5862")])]


def koi_schools(coll):
    """一群群锦鲤：四五条一组烘成一个物体，页面让整组绕着圈游。"""
    g = np.random.default_rng(77)
    w = lambda n, d: WLO[n] - d
    spots = [(9.6, -5.4, w("outer", .42), .9), (13.6, -9.0, w("outer", .40), .9), (18.4, -9.6, w("outer", .46), .9), (23.0, -7.6, w("outer", .42), .9), (26.6, -3.8, w("outer", .40), .7), (8.2, 3.2, w("outer", .40), .8), (13.2, 7.0, w("outer", .42), .7), (20.0, 7.4, w("outer", .40), .7),
             (15.6, .4, w("naka", .70), 1.4), (18.6, -2.4, w("naka", 1.25), 1.5), (17.0, -.6, w("naka", 1.9), 1.2), (-8.2, -8.6, w("waku", .70), 1.6), (-10.4, -6.0, w("waku", 1.2), 1.6), (-8.0, -4.6, w("waku", 1.7), 1.3), (-25.6, -2.0, w("nigori", .34), .7)]
    for i, (x, y, z, roam) in enumerate(spots):
        h = Asm("FISH_koi_%d" % (i + 1), 600 + i)
        for j in range(5 if i < 10 else 4):
            base, sp = KOI[int(g.integers(len(KOI)))]
            with h.at((g.normal(0, .55), g.normal(0, .42), g.normal(0, .07)), yaw=float(g.normal(0, .35))):
                koi(h, float(g.uniform(.42, .74)), base, sp)
        ob = h.close(coll, occ=0)
        ob.location, ob.rotation_euler = (x, y, z), (0, 0, float(g.uniform(-pi, pi)))
        ob["pool"], ob["roam"] = "koi", float(roam)


def oshino2(coll):
    parts = [oshino_tenbo(coll), oshino_ikemill(coll), oshino_tei2(coll), oshino_stalls(coll), oshino_hut(coll)]
    for ob, z in zip(parts[1:], (2.9, 2.55, 2.38, 2.5)):                                       # 屋面登记，同 oshino
        ob["roof"] = z
    oshino_boards(coll)
    p = Asm("PAVE_oshino2", 1368)
    pave2(p, -6.0, 13.2, 13.55, 20.7)
    pave2(p, 8.4, 24.0, -15.9, -14.35)
    p.close(coll, occ=.4)
    t = Asm("TMP", 1369)
    deck(t, coll, "plaza", [[(-6.0, 13.55, .04), (13.2, 13.55, .04)], [(-6.0, 20.7, .04), (13.2, 20.7, .04)]])
    m = Asm("PLANTS_oshino2", 1370)                                                             # 红叶：小茅屋和资料馆边上、池边各几棵，矮灌木填在屋脚
    for i, (x, y, h) in enumerate(((-27.6, 11.6, 3.6), (-35.6, 11.4, 3.2), (-22.2, 12.6, 3.0), (-7.0, 17.9, 3.2), (28.4, -17.0, 3.2), (40.6, -3.2, 3.2), (11.4, -21.6, 3.2))):
        BA.maple(m, (x, y, float(oshino_z(x, y, True))), h, 620, [("#C9492F", "#DB6A35", "#B53A2C", "#E08A3E"), ("#D8752F", "#E59A3E", "#C95A2C", "#EBB04A")][i % 2], 60 + i)
        solid(t, coll, "maple", (x, y, .9), (.28, .28, 1.8))
    for x, y, rx, h in ((-34.6, 5.2, .8, .7), (-27.2, 4.8, .7, .55), (33.0, 3.9, .7, .55), (-7.0, 23.0, .9, .8), (10.6, 23.4, .8, .7), (-4.4, 29.8, .9, .8), (4.0, 30.6, 1.0, .9), (9.6, 30.2, .8, .7), (-4.6, -29.0, .7, .55), (-4.9, -19.8, .7, .6), (9.2, -21.0, .8, .6), (9.0, -34.4, .8, .6)):
        shrub(m, x, y, float(oshino_z(x, y, True)) - .05, rx, rx * .8, h)
    m.close(coll, occ=.6)
    G, g = new_sheet(), np.random.default_rng(1371)                                             # 水槽落在轮子上的水、三只竹筒的水
    x, y, wz = WHEEL2
    def drop(P0, d, w, h, kind=THREAD, dense=1, cut=0):
        """从 P0 往 d 方向冲出去再落下 h 米的一小股。"""
        t_ = np.linspace(0, 1, 7)
        o = np.array([-d[1], d[0]])
        V = np.array([[(*(np.array(P0[:2]) + np.array(d) * (.10 + .42 * math.sqrt(max(h, .05)) * q ** .55) + o * e * w), P0[2] - h * q ** 1.4) for e in (-.5, .5)] for q in t_])
        add_sheet(G, V, g.uniform(0, 30) + np.array([-.5, .5]) * w, np.maximum.accumulate(np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(V.mean(1), axis=0), axis=1), .055))]), kind, dense, cut)
    drop((x, y + .36, wz + 2.2 + .30), (0, -1), .42, .55)                                         # 槽口冲出来的两层
    drop((x, y + .40, wz + 2.2 + .26), (0, -1), .36, .62)
    def around(R_, w, t0, t1, kind, dense, cut, dx=0.0):
        """贴着轮子外缘淌下来的一层水：从轮顶（90°）沿 −Y 那一侧往下。"""
        t = np.linspace(t0, t1, 12)
        V = np.array([[(x + dx + e * w, y - R_ * sin(q), wz + R_ * cos(q)) for e in (-.5, .5)] for q in t])
        add_sheet(G, V, g.uniform(0, 30) + np.array([-.5, .5]) * w, R_ * (t - t0) + 1e-3 * np.arange(12), kind, dense, cut)
    def billow(c, n, w, h):
        """一团溅起来的水花：竖着的一片，朝向 n。"""
        n = unit(np.array([*n, 0.0]))
        o = np.array([-n[1], n[0], 0.0])
        zz = np.linspace(h, 0, 5)
        V = np.array([[np.array(c) + o * e * w + UP * q for e in (-.5, -.17, .17, .5)] for q in zz])
        add_sheet(G, V, g.uniform(0, 30) + np.array([-.5, -.17, .17, .5]) * w, h - zz, VEIL, 1, 1)
    around(2.26, .74, .05, 2.13, THREAD, .8, .45)
    around(2.33, .50, .20, 2.05, THREAD, .5, .7, .08)
    top_, foot_ = (x, y - .18, wz + 2.12), (x, y - 1.35, -.52)
    for n_ in ((-1, 0), (-.3, 1), (-.4, -1)):
        billow(top_, n_, 1.05, .62)
        billow(foot_, n_, 2.0, 1.25)
    rapid(G, g, [(x - .1, y - .9), (x - .3, y - 2.2), (x - .9, y - 3.6)], 1.3, WLO["outer"] + .03, .85, 0)
    rapid(G, g, [(x - .5, y - .6), (x - 1.0, y - 1.6), (x - 1.9, y - 2.4)], .8, WLO["outer"] + .032, .7, 0)
    for u in (-.62, 0, .62):                                                                    # 名水：局部 (u, .14) → 转过 −90°
        drop((11.3 + .14, 18.0 - u, .04 + 1.13), (-1, 0), .055, .50)
    close_sheet(G, coll, mat_view("MAT_M13_WT_Fall", dict(flat="#EAF5F7", side="double"), 1), "oshino2", "thin")
    goods()[0].close(coll, at=(0, 30, -3), occ=.16)
    koi_schools(coll)


# ============================================================================ 崖上的水和绿（白糸ノ滝、音止の滝共用）
class Wall:
    """一道崖：沿崖脚走线的里程 s、高 z → 崖面上的点。P 平面走线（朝谷里的一侧在行进方向右手），H(s) 崖高，off(s, z) 崖面往谷里凸出多少，floor(x, y) 崖脚的地面。"""

    def __init__(self, on, nm, H, off, L, floor):
        self.on, self.nm, self.H, self.off, self.L, self.floor = on, nm, H, off, L, floor

    def at(self, s, z, d=0.0):
        s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float))
        return np.concatenate([self.on(s) + self.nm(s) * (self.off(s, z) + d)[..., None], z[..., None]], -1)

    def yaw(self, s):
        """让物体的 −Y 朝谷里。"""
        n = self.nm(s)
        return math.atan2(n[1], n[0]) + pi / 2


THREAD, VEIL, MAIN_, RAPID = 1, 2, 3, 4                                            # 水的四种画法，和 roam/falls.js 的 aK.x 一致


def new_sheet():
    return dict(g=K.Geo(), foot=[], top=0.0)


def add_sheet(G, P, us, vs, kind, dense, cut):
    """一片规整的水：P (排, 列, 3) 从上往下；us 横向、vs 往下，都按米。画法、浓淡、断续写进顶点色（见 falls.js 开头）。"""
    n, m = P.shape[:2]
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(n - 1) for i in range(m - 1)]
    uv = np.stack([np.tile(us, n), np.repeat(vs, m)], 1)
    tag = np.array([.6 + .1 * kind, np.clip(dense, 0, 1), np.clip(cut, 0, 1)])
    G["g"].add(K.Piece(P.reshape(-1, 3), F, None, np.array([uv[i] for x in F for i in x])), 4 * tag ** 2, 0, True)
    G["foot"].append(P[-1].mean(0))
    G["top"] = max(G["top"], float(P[0, 0, 2]))


def straight(zs, o):
    """水离了岩就直着落：崖面凸出量 o（列是一条条水丝，行从上往下）换成刚好包在它外面的凸折线，只在顶着石头的地方折一下。"""
    out = np.empty_like(o)
    t = zs[0] - zs
    for k in range(o.shape[1]):
        h = []
        for i in range(len(t)):
            while len(h) > 1 and (o[h[-1], k] - o[h[-2], k]) * (t[i] - t[h[-2]]) <= (o[i, k] - o[h[-2], k]) * (t[h[-1]] - t[h[-2]]):
                h.pop()
            h.append(i)
        out[:, k] = np.maximum.accumulate(np.interp(t, t[h], o[h, k]))                         # 不缩回去
    return out


def fall_strip(W, G, g, q, w, z1, z0=None, kind=THREAD, dense=.7, cut=.4, spread=1.3, sway=.02, lift=.10, wide=.5, ds0=0.0, lean=0.0, crest=0.0):
    """一层水：q 沿崖的位置，w 宽，z1 出水口高，z0 落脚处高（不给就到地面），spread 到底下宽几倍。sway 左右游移多少米（水是直着落的，只给一两厘米）；lean 刚出口就岔开多少米，岔完照旧直落；
    crest 水从崖口里面多远处就开始拱着往下弯。"""
    end = 0.0 if z0 is None else z0
    n = max(4, int((z1 - end) / 1.05))
    zs = np.linspace(z1, end, n + 1)
    t = np.linspace(0, 1, n + 1)
    nu = max(1, int(round(w * max(1, spread) / wide)))
    e = np.linspace(-.5, .5, nu + 1)
    k = g.uniform(0, 90)
    ds = sway * (nz(zs * .30, 0 * zs + k, 1, 163) - nz(z1 * .30, k, 1, 163)) + ds0 + lean * ss(0, .14, t)
    c0, n0 = W.on(q), W.nm(q)
    t0 = np.array([-n0[1], n0[0]])
    if t0 @ (W.on(min(q + .1, W.L)) - W.on(max(q - .1, 0))) < 0:
        t0 = -t0
    ww = w * (1 + (spread - 1) * t ** 1.5)
    off = straight(zs, np.array([W.off(q + ds[j] + e * ww[j], np.full(nu + 1, z)) for j, z in enumerate(zs)])) + lift
    P = [np.column_stack([c0 + (ds[j] + e * ww[j])[:, None] * t0 + n0 * off[j][:, None], np.full(nu + 1, z)]) for j, z in enumerate(zs)]
    P = np.array(P)
    if z0 is None:
        gz = float(W.floor(*P[-1].mean(0)[:2]))
        P[:, :, 2] = gz + (P[:, :, 2] - end) * (z1 - gz) / (z1 - end)
    if crest:
        back = [P[0] + [*(-n0 * crest * k_), h_] for k_, h_ in ((1.0, .20), (.55, .17), (.20, .08))]
        P = np.concatenate([back, P])
    arc = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1), .06))]
    add_sheet(G, P, g.uniform(0, 30) + e * w, arc, kind, dense, cut)


def rapid(G, g, P, w, z, dense=.6, drop=.0):
    """顺着水道铺的一片白沫：P 平面走线（上游在前），贴着水面。"""
    P = trail(P, .7)
    t = unit(np.gradient(P, axis=0))
    o = np.stack([-t[:, 1], t[:, 0]], 1)
    n = len(P)
    ww = w * (1 + .35 * nz(np.arange(n) * .5, g.uniform(0, 9), 1, 165))
    m = max(2, int(round(w / .8)))
    e = np.linspace(-.5, .5, m + 1)
    V = np.array([np.column_stack([P[i] + o[i] * (e * ww[i])[:, None], np.full(m + 1, z + drop * (1 - i / (n - 1)))]) for i in range(n)])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    add_sheet(G, V, g.uniform(0, 30) + e * w, arc, RAPID, dense, .5)


def close_sheet(G, coll, mat, name, kind):
    ob = G["g"].to_object("FALL_" + name, coll, [mat])
    ob["kind"], ob["strips"], ob["top"] = kind, len(G["foot"]), float(G["top"])
    return np.array(G["foot"])


class Clumps:
    """重复的花木、石头只存一份原型 CLUMP_<类>_<号>，摆在哪儿写进 BED_<类> 的 at：[x, y, z, 朝向, 缩放, 原型号]。页面用实例画，一包里才放得下几百丛。"""

    def __init__(self, kind, seed=0):
        self.kind, self.seed, self.fn, self.at = kind, seed, [], []

    def add(self, fn, *p, **k):
        self.fn.append((fn, p, k))
        return len(self.fn) - 1

    def put(self, i, x, y, z, yaw=0.0, s=1.0):
        self.at.append([round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(yaw), 2), round(float(s), 2), int(i)])

    def close(self, coll, at=(0, 0, 0), occ=.5):
        used = sorted({q[5] for q in self.at})
        n = {}
        for i in used:
            fn, p, k = self.fn[i]
            a = Asm("CLUMP_%s_%d" % (self.kind, i), self.seed + 7 * i + 1)
            fn(a, *p, **k)
            ob = a.close(coll, occ=occ)
            n[i] = K.tris_of(ob)
            ob.location = at
        a = Asm("BED_" + self.kind, 1)                                             # 物体本身得有一片面才会导出：埋在地里的一小块
        x, y, z = at
        a.put(K.Piece([(x, y, z), (x + .02, y, z), (x, y + .02, z)], [(0, 1, 2)]).box_uv(), "rock", "#777777", 0)
        ob = a.close(coll, occ=0)
        ob["at"], ob["count"] = json.dumps(self.at, separators=(",", ":")), len(self.at)
        print("   %-10s %d 丛，%d 种，铺开 %d 面" % (ob.name, len(self.at), len(used), sum(n[q[5]] for q in self.at)), flush=True)


# ---- 原型：局部系里崖面是 XZ 平面，−Y 朝外，原点在根部
G1, G2, G3, G4 = ("#54823A", "#6C9A44", "#456F33", "#83AC50"), ("#42703A", "#578540", "#365F30"), ("#7C9F45", "#94B252", "#648B3D"), ("#3F6B38", "#5A8641", "#355C32", "#719A4A")


def cl_bush(a, w=1.1, drop=1.5, pal=G1, n=112, size=(.24, .46)):
    """从崖口、岩缝里探出来往下垂的一丛灌木。"""
    g = a.rng
    m = 3
    for i in range(m):
        q = i / (m - 1)
        k = w * (.62 - .24 * q)
        BA.puff(a, (g.normal(0, .22) * w, .10 * w, .12 * w - q * (drop - k * .6)), (k * 1.05, k * .62, k * .80), K.srgb(pal[int(g.integers(2))]) * .74, 7, 3, .18, "moss", k0=.55, lo=-1.2)
    u = g.random(n) ** .9
    x = g.normal(0, .42, n) * w * (1.05 - .35 * u)
    P = np.column_stack([x, -(w * (.44 - .20 * u)) * np.sqrt(np.clip(1 - (x / w / 1.15) ** 2, .05, 1)) + g.uniform(-.06, .12, n), .34 * w - u * (drop + .1 * w)])
    D = np.column_stack([g.normal(0, .55, n) + x / w * .5, -g.uniform(.3, 1.0, n), .35 - 1.25 * u])
    BA.leaves(a, P, D, g.uniform(*size, n), g.uniform(.10, .18, n), BA.shades_of(g, pal, n, .08) * (1.14 - .34 * u)[:, None], nrm=np.column_stack([D[:, 0] * .4, np.full(n, -.7), np.full(n, .75)]) + g.normal(0, .15, (n, 3)), sway=.02, fold=.18)


def cl_vine(a, w=1.5, drop=3.2, pal=G3, n=11):
    """一帘垂藤：十来根藤，叶子一对对往下排。"""
    g = a.rng
    P, D, C, L = [], [], [], []
    for i in range(n):
        x, l_ = g.uniform(-.5, .5) * w, drop * g.uniform(.35, 1.0)
        c = K.srgb(pal[int(g.integers(len(pal)))]) * g.normal(1, .07)
        k = max(4, int(l_ / .15))
        for j in range(k):
            q = j / k
            P.append((x + .05 * math.sin(q * 7 + i), -.10 - .16 * math.sin(min(q * 5, pi / 2)) + g.normal(0, .025), .10 - q * l_))
            D.append((g.normal(0, .75), -.45, -.8))
            C.append(c * (1.10 - .28 * q))
            L.append(g.uniform(.15, .25) * (1.05 - .35 * q))
    n_ = len(P)
    BA.leaves(a, np.array(P), np.array(D), np.array(L), np.array(L) * .62, np.array(C), nrm=np.tile((0, -.75, .65), (n_, 1)) + g.normal(0, .2, (n_, 3)), sway=np.linspace(.01, .035, n_), fold=.12)
    BA.puff(a, (0, .08, .06), (w * .52, .24, .20), K.srgb(pal[0]) * .8, 7, 2, .16, "moss", k0=.6, lo=-1.2)


def cl_fern(a, n=5, w=1.0, s_=.62):
    """崖缝里一窝蕨，底下垫着苔。"""
    g = a.rng
    fern(a, [(g.uniform(-.5, .5) * w, -.02 - .10 * g.random(), g.uniform(-.35, .3) * w, g.uniform(.75, 1.25)) for _ in range(n)], s_)
    cl_pad(a, 2, w * .8)


def cl_pad(a, n=4, w=1.0, pal=("#557A34", "#66893C", "#4A6E30")):
    """贴在岩面上鼓起来的苔垫，几块叠着，下沿挂着短须。"""
    g = a.rng
    for i in range(n):
        k = w * g.uniform(.30, .58)
        c = A3(g.uniform(-.45, .45) * w, .06 * k, g.uniform(-.4, .4) * w)
        d = K.lathe([(1.0, 0), (.80, .52), (.34, .86), (.01, .95)], 8, g, .14)
        d.V = d.V * [k * g.uniform(.7, 1.0), k * g.uniform(.95, 1.5), k * .20]
        d.turn(pi / 2, 0, 0).move(*c)
        N_ = unit(d.V - c + A3(0, -1, .2) * k * .3)
        a.paint(d.box_uv(g), mix(np.tile(K.srgb(pal[i % 3]), (len(d.V), 1)), "#304A28", np.clip(.45 - 1.2 * (d.V[:, 2] - c[2]) / k, 0, .7)), "moss", smooth=True, nrm=N_, occ=.6)


def cl_tress(a, n=4, w=.9, L=(.5, 1.3), pal=G3):
    """岩缝里拱出来又垂下去的长草，几绺。"""
    for i in range(n):
        tresses(a, (a.rng.uniform(-.5, .5) * w, -.02, a.rng.uniform(-.2, .2)), A3(0, -1, 0), 9, L, pal)


def cl_mound(a, r_=1.0, h=.8, pal=G1, n=96, flower=None):
    """地上一丛圆灌木（原点在地面）。"""
    g = a.rng
    BA.puff(a, (0, 0, h * .30), (r_ * .92, r_ * .86, h * .66), K.srgb(pal[1]) * .72, 9, 3, .14, "moss", k0=.5, lo=-.5)
    q, u = g.uniform(0, TAU, n), np.arccos(g.uniform(.02, 1, n))
    d = np.column_stack([np.cos(q) * np.sin(u), np.sin(q) * np.sin(u), np.cos(u)])
    BA.leaves(a, d * [r_ * .82, r_ * .78, h * .72] + [0, 0, h * .24], d + g.normal(0, .35, (n, 3)) + [0, 0, .25], g.uniform(.20, .38, n), g.uniform(.10, .18, n), BA.shades_of(g, pal, n, .08) * (.82 + .30 * d[:, 2])[:, None], nrm=d + [0, 0, .5], sway=.02, fold=.2)


def cl_bough(a, pal=G4, reach=3.4, rise=1.5):
    """崖口斜着探出来的一棵小树：干从崖顶往外伸，枝叶一大团压在崖沿上，往下垂着遮住水帘的上头。原点在根部，−Y 朝外。"""
    g = a.rng
    Q = branch_(a, [(0, 1.0, -.5), (.1, .3, .4), (g.normal(0, .3), -.9, rise * .75), (g.normal(0, .5), -reach * .62, rise * .8)], .16, .05)
    T_ = [(Q[-1], 1.15), (Q[int(len(Q) * .7)] + A3(.9, 0, .1), 1.2), (Q[int(len(Q) * .7)] + A3(-1.0, .1, .0), 1.15), (Q[int(len(Q) * .5)] + A3(.2, .3, .7), 1.25), (Q[-1] + A3(.5, .35, -.75), .85), (Q[-1] + A3(-.7, .5, -.65), .8)]
    for i, (c, k) in enumerate(T_):
        k *= g.uniform(.9, 1.1)
        BA.puff(a, c, (k * .84, k * .76, k * .58), K.srgb(pal[i % 3]) * .88, 8, 3, .24, "moss", k0=.55, lo=-1.0)
        n = 64
        q, u = g.uniform(0, TAU, n), np.arccos(g.uniform(-.75, 1, n))
        d = np.column_stack([np.cos(q) * np.sin(u), np.sin(q) * np.sin(u), np.cos(u)])
        BA.leaves(a, c + d * [k * .92, k * .84, k * .66], d + g.normal(0, .4, (n, 3)) - [0, 0, .35], g.uniform(.30, .56, n), g.uniform(.17, .27, n), BA.shades_of(g, pal, n, .09) * (.80 + .32 * np.clip(d[:, 2] + .25, 0, 1))[:, None], nrm=d + [0, 0, .5], sway=.03, fold=.25)


def branch_(a, P, r0, r1):
    return BA.branch(a, [A3(*p) for p in P], r0, r1, "#6E5E50", 6, .5, .04)


def cl_knot(a, w=2.2, h=1.3, d=1.1, pal=G1, n=230):
    """长在陡坡上的一簇灌木：好几团高低前后错开挤在一起，叶子包住每一团，侧着、仰着看都有厚度。原点贴坡面，−Y 朝外。"""
    g = a.rng
    T_ = [(0, -.30 * d, .15 * h, .50)] + [(g.uniform(-.42, .42) * w, -g.uniform(.10, .55) * d, g.uniform(-.40, .55) * h, g.uniform(.30, .46)) for _ in range(6)]
    for i, (x, y, z, k) in enumerate(T_):
        c, R_ = A3(x, y, z), np.array([k * w * .52, k * d * .72, k * h * .72])
        BA.puff(a, c, R_ * .82, K.srgb(pal[i % len(pal)]) * .80, 8, 3, .22, "moss", k0=.62, lo=-1.2)
        m = int(n * k / sum(t[3] for t in T_))
        q, u = g.uniform(0, TAU, m), np.arccos(g.uniform(-.8, 1, m))
        e = np.column_stack([np.cos(q) * np.sin(u), np.sin(q) * np.sin(u), np.cos(u)])
        BA.leaves(a, c + e * R_ * .92, e + g.normal(0, .35, (m, 3)) + [0, -.15, .05], g.uniform(.20, .38, m), g.uniform(.11, .19, m), BA.shades_of(g, pal, m, .09) * (.80 + .34 * np.clip(e[:, 2] + .25, 0, 1))[:, None], nrm=e + [0, -.1, .45], sway=.02, fold=.22)
    for _ in range(4):
        tresses(a, (g.uniform(-.5, .5) * w, -.05, -.35 * h), A3(0, -1, 0), 7, (.4, 1.0), G3)


def cl_boulder(a, s=(1.6, 1.2, .9), moss=.8, base="#6F736C", n=2, fern_=True):
    """水里、岸边长满青苔的大石：上半截是苔，水线一圈深色，缝里一两丛蕨。原点在水面。"""
    g = a.rng
    V = stone_at(a, 0, 0, -s[2] * .45, s, wl=0.0, moss=moss, base=base, yaw=0.0, n=14, near=.5, fine=.4)
    top = float(V[:, 2].max())
    for i in range(4):
        x, y = g.uniform(-.28, .28) * s[0], g.uniform(-.26, .26) * s[1]
        BA.puff(a, (x, y, top - .16 * s[2]), (s[0] * .30, s[1] * .30, s[2] * .17), ["#6E8A3E", "#7C9145", "#87A04A"][i % 3], 8, 2, .16, "moss", under=False, k0=.70)
    if fern_:
        fern(a, [(.18 * s[0], -.12 * s[1], top - .10 * s[2], .9), (-.22 * s[0], .10 * s[1], top - .14 * s[2], .7)], .46)


def cliff_clumps(kind, seed):
    """崖壁用的一套原型，返回 (Clumps, 名字 → 号)。"""
    c = Clumps(kind, seed)
    ix = dict(bush=c.add(cl_bush, 1.35, 1.9, G1), bush2=c.add(cl_bush, 1.15, 3.0, G2, 132), bush3=c.add(cl_bush, .85, 1.1, G3, 84, (.20, .36)), vine=c.add(cl_vine, 1.6, 3.4, G3), vine2=c.add(cl_vine, 1.2, 2.2, G1, 9), fern=c.add(cl_fern, 5, 1.0), fern2=c.add(cl_fern, 3, .7, .8),
              pad=c.add(cl_pad, 3, 1.15), tress=c.add(cl_tress, 4, .9), mound=c.add(cl_mound, 1.05, .85, G1), mound2=c.add(cl_mound, .8, .55, G3, 72), bough=c.add(cl_bough, G4), bough2=c.add(cl_bough, G1, 2.6, .9),
              rock=c.add(cl_boulder), rock2=c.add(cl_boulder, (1.1, .9, .7), .9, "#62665F"), rock3=c.add(cl_boulder, (.62, .5, .4), .5, "#6E7476", 2, False), knot=c.add(cl_knot), knot2=c.add(cl_knot, 1.5, 1.5, 1.0, G2, 170), knot3=c.add(cl_knot, 2.9, 1.0, 1.0, G4, 250))
    return c, ix


def green_wall(W, c, ix, g, s0, s1, dry, lines, thick, lush=lambda s: 1.0, rim_z=None, foot=True, bough=5.0, keep=lambda s: False):
    """把一段崖铺绿：崖口一排灌木、探出去的小树，岩层线上垂藤和长草，水帘之间的干处蕨、苔垫、灌木，崖脚一溜矮丛。
    dry(s, z, r) 这一处半径 r 米里没有水；lines 几道岩层线的函数；thick 每平米几丛；keep(s) 这一段崖口不种（水口）。"""
    def put(k, s, z, d=.0, sc=1.0, dy=.18):
        p = W.at(s, z, d)
        c.put(ix[k], *p, W.yaw(s) + g.normal(0, dy), sc)
    s = s0
    while s < s1:                                                                  # 崖口
        H = float(W.H(s))
        if not keep(s) and H > 2.5:
            put(["bush", "bush2", "bush3", "bush"][int(g.integers(4))], s, H * .99 - g.uniform(0, .5), g.uniform(-.25, .05), g.uniform(.85, 1.45) * min(1, .5 + H / 16))
        s += g.uniform(.9, 1.7)
    s = s0 + 1.5
    while s < s1 - 1:
        H = float(W.H(s))
        if not keep(s) and H > 7:
            put(["bough", "bough2"][int(g.integers(2))], s, H + .05, -.4, g.uniform(.85, 1.25), .4)
        s += bough * g.uniform(.6, 1.6)
    for i, ln in enumerate(lines):                                                 # 岩层线
        s = s0 + g.uniform(0, 1)
        while s < s1:
            H, z = float(W.H(s)), float(ln(s)) + g.uniform(.15, .8)
            if H > 4 and 1.2 < z < H - .6 and dry(s, z + .1, .10):
                k = ["vine", "vine2", "tress", "fern", "bush3", "bush2"][int(g.choice(6, p=[.18, .16, .26, .20, .12, .08]))]
                if k == "tress" or dry(s, z - (2.4 if k in ("vine", "bush2") else 1.2), .45):
                    put(k, s, z, -.02, g.uniform(.7, 1.15))
                else:
                    put("tress", s, z, .02, g.uniform(.8, 1.2))
            s += g.uniform(.7, 1.6)
    got = []
    for _ in range(int((s1 - s0) * thick * 60)):                                   # 干处：一丛挨一丛，大的先占
        s = g.uniform(s0, s1)
        H = float(W.H(s))
        z = H * g.uniform(.05, .95)
        if H < 3.5 or g.random() > lush(s) or keep(s) and z > H - 3:
            continue
        k = ["fern", "fern2", "pad", "bush3", "bush", "vine2", "bush2"][int(g.choice(7, p=[.23, .14, .13, .16, .17, .09, .08]))]
        sc = g.uniform(.75, 1.35)
        r = dict(fern=.50, fern2=.40, pad=.50, bush3=.65, bush=.95, vine2=.60, bush2=.85)[k] * sc
        dn = dict(bush2=2.7, vine2=2.0, bush=1.6, bush3=.9).get(k, .35) * sc             # 垂下来多长
        if z < dn or any(abs(s - a) < (r + b) * .72 and abs(z - dn * .4 - e) < (r + b) * .80 for a, e, b in got) or not all(dry(s, z - dn * q, r * (.8 if q else 1)) for q in (0, .5, 1)):
            continue
        got.append((s, z - dn * .4, r))
        put(k, s, z, -.04, sc)
    if foot:
        s = s0
        while s < s1:
            if dry(s, .6, .5) and float(W.H(s)) > 2:
                p = W.at(s, .3, g.uniform(.2, 1.1))
                z = float(W.floor(p[0], p[1]))
                if z > .06:
                    c.put(ix[["mound", "mound2", "fern", "mound2"][int(g.integers(4))]], p[0], p[1], z, W.yaw(s) + g.normal(0, .5), g.uniform(.6, 1.15))
            s += g.uniform(.8, 1.7)


# ============================================================================ 白糸ノ滝
# 从下游（−Y）往上看：主瀑在弧底偏左，右边一整面水帘，再往右是向 −Y 伸过来的长臂，左边是没有水的苔壁。
CLIFF = trail([(-45, -41.5), (-43.5, -34), (-39.5, -25), (-32, -13.5), (-21.5, -3.5), (-10, 4.6), (1, 9.8), (12, 12.2), (22.5, 10.4), (32, 3.4), (39, -8), (44.5, -21), (48.5, -33), (50, -41.5)], .5)
C_S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(CLIFF, axis=0), axis=1))]
_t = unit(np.gradient(CLIFF, axis=0))
for _ in range(12):
    _t = unit(np.vstack([_t[:1], (_t[:-2] + 2 * _t[1:-1] + _t[2:]) / 4, _t[-1:]]))
C_N = np.stack([_t[:, 1], -_t[:, 0]], 1)                                          # 朝谷里
C_L = float(C_S[-1])
on_c = lambda s: np.stack([np.interp(s, C_S, CLIFF[:, k]) for k in (0, 1)], -1)
nm_c = lambda s: unit(np.stack([np.interp(s, C_S, C_N[:, k]) for k in (0, 1)], -1))
s_near = lambda x, y: float(C_S[np.argmin((CLIFF[:, 0] - x) ** 2 + (CLIFF[:, 1] - y) ** 2)])
S_MAIN = s_near(-11.6, 3.6)
POOL = BA.spline_loop(arr2(-19.0, -5.0, -15.6, -1.4, -10.8, 2.6, -5.0, 5.6, 1.0, 8.2, 6.0, 8.8, 8.4, 6.0, 6.2, 1.6, 2.6, -2.6, -1.4, -6.8, -6.0, -10.0, -12.0, -10.2, -17.2, -8.6), .6)
SHIBA = trail([(-6.0, -8.4), (-4.4, -14), (-5.8, -21), (-4.6, -28), (-5.2, -35), (-4.4, -42)])
RUNNEL = trail([(42.6, -26), (37.4, -13.6), (30.4, -1.6), (21.4, 6.6), (12.4, 8.6), (5.0, 7.4)])
UPPER = trail([(-11.7, 3.4), (-13.0, 8), (-11.0, 15), (-13.5, 23), (-12.5, 31)])
SPATH = [([(-27.5, -41, 1.6), (-26.0, -34, 1.75), (-22.6, -26, 1.45), (-20.2, -19.6, 1.15), (-17.6, -14.0, .95)], 2.5), ([(-26.0, -34.4, 1.75), (-19, -34.6, 1.95), (-13.6, -34.4, 2.05)], 2.2), ([(4.2, -34.4, 2.05), (9.6, -31.4, 1.7), (13.2, -25, 1.3), (14.6, -18.4, 1.05)], 1.9)]
VIEWP = BA.spline_loop(arr2(-20.4, -14.8, -20.2, -11.6, -17.6, -10.0, -13.6, -11.2, -12.4, -13.6, -14.6, -16.0, -18.2, -16.6), .5)
SF = {}


def top_z(x, y):
    """崖顶高：y ≥ −8 是 +20，往 −Y 平缓降到 2.2（两臂收低）。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return 2.2 + 17.8 * ss(-41, -8, y) + .30 * nz(x, y, .13, 111) * ss(-36, -20, y)


def notch(s):
    """主瀑出口：崖沿切下去一道口子。"""
    return 1.25 * np.exp(-(np.abs(np.asarray(s, float) - S_MAIN) / 1.7) ** 4)


def spring_v(s):
    """出水的层面在崖高的几成处：熔岩底面高低不平，水从它和砾岩之间的缝里挤出来。"""
    s = np.asarray(s, float)
    return .655 + .060 * nz(s * .20, 0 * s, 1, 116) + .045 * nz(s * .62, 0 * s + 3, 1, 117) + .022 * nz(s * 1.9, 0 * s + 5, 1, 118)


def cliff_off(s, z, H):
    """崖面在平面上往谷里凸出多少：下层砾岩有坡脚，出水层往里凹，上层熔岩挑出来，再叠上大小起伏。"""
    s, z = np.asarray(s, float), np.asarray(z, float)
    v = np.clip(z / np.maximum(H, 1), 0, 1.05)
    k = np.clip(H / 14, .25, 1)
    dv = v - spring_v(s)
    o = 1.5 * k * (1 - ss(0, .34, v)) + .10 - .55 * k * ss(-.20, -.05, dv) - .30 * k * np.exp(-(dv / .016) ** 2) + 1.05 * k * ss(-.004, .030, dv)
    o = o + k * (1.25 * nz(s * .10, z * .035, 1, 112) + .75 * nz(s * .30, z * .10, 1, 113) + .30 * nz(s * .95, z * .42, 1, 114))
    arm = ss(S_MAIN + 40, S_MAIN + 56, s)                                               # 右臂：一根根鼓出来的苔柱
    o = o + arm * k * .85 * np.maximum(0, nz(s * .42, z * .02, 1, 115) * 2.0) * ss(.72, .5, v)
    return o - .9 * ss(.93, 1.02, v)


def c_at(s, z, d=0.0):
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float))
    c = on_c(s)
    H = top_z(c[..., 0], c[..., 1])
    p = c + nm_c(s) * (cliff_off(s, z, H) + d)[..., None]
    return np.concatenate([p, z[..., None]], -1)


def shira_fields():
    if SF:
        return SF
    B4 = (-56, 56, -41, 31, .2)
    SF["W"] = BA.Field(lambda Q: np.minimum.reduce([sdf(Q, POOL), ribbon_sdf(Q, SHIBA, 5.6) + .5 * nz(Q[:, 0], Q[:, 1], .35, 121), ribbon_sdf(Q, RUNNEL, 1.9) + .3 * nz(Q[:, 0], Q[:, 1], .6, 122)]), *B4)
    SF["U"] = BA.Field(lambda Q: ribbon_sdf(Q, UPPER, 2.3) + .15 * nz(Q[:, 0], Q[:, 1], .6, 123), *B4)
    L = [(trail([q[:2] for q in P], .5), np.array([q[2] for q in P]), np.array([q[:2] for q in P]), w) for P, w in SPATH]

    def pz(Q):
        d, z = np.full(len(Q), 99.0), np.zeros(len(Q))
        for T_, zz, C, w in L:
            e = BA.line_dist(Q, T_) - w / 2
            a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
            i = np.argmin(((Q[:, None] - T_[None]) ** 2).sum(2), 1)
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T_, axis=0), axis=1))]
            q = np.interp(s[i] / s[-1] * a[-1], a, zz)
            z, d = np.where(e < d, q, z), np.minimum(d, e)
        e = sdf(Q, VIEWP)
        return np.minimum(d, e), np.where(e < d, .95, z)
    SF["pz"] = pz
    SF["D"] = BA.Field(lambda Q: np.concatenate([pz(Q[i:i + 20000])[0] for i in range(0, len(Q), 20000)]), *B4)
    return SF


def valley_z(x, y):
    """谷底：水面在 0，潭深 1.6，河 0.5，两岸慢慢抬到 1–2 米。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    f = shira_fields()
    Q = np.stack([x.ravel(), y.ravel()], 1)
    w = f["W"](x, y).ravel()
    land = .10 + .38 * ss(0, 3.5, w) + .75 * ss(4, 18, w) + (.16 * nz(x, y, .22, 124) + .08 * nz(x, y, .8, 125)).ravel() * ss(.2, 2.5, w)
    land = land + (1.95 - land) * (ss(-24, -38, y) * 1.0).ravel() * ss(1.2, 8, w)
    d, z = f["pz"](Q)
    land = land + (z - land) * (1 - ss(-.1, 1.7, d))
    p = -sdf(Q, POOL)
    deep = np.where(p > 0, -np.interp(p, [0, .25, 1.2, 3.2, 5.0], [.02, .30, .75, 1.35, 1.60]), -np.interp(-w, [0, .2, .9, 2.0], [.02, .22, .42, .50]))
    g = np.where(w < 0, np.minimum(deep, -.02), land)
    g = np.where((w >= 0) & (w < .5), -.02 + (land + .02) * ss(0, .5, w), g)
    g = g - (.35 * (1 - ss(0, 3, y.ravel() + 40)) * (w > 0))
    return g.reshape(x.shape)


def plateau_z(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    u = shira_fields()["U"](x, y)
    z = top_z(x, y)
    z = np.where(u < .5, z - 1.25 * (1 - ss(-.5, .5, u)), z)
    e = np.minimum(55 - np.abs(x), 30 - y)
    return z - 1.1 * (1 - ss(0, 3.0, e))


def cobble(a, q, z, w, h, dep, col, wetk, mo):
    """嵌在砾岩里、露出半个身子的卵石：贴着崖面的一个扁圆包。q 沿崖的位置，z 高。"""
    r = a.rng
    n = 7 if max(w, h) > .16 else 5
    t = np.arange(n) * TAU / n + r.uniform(0, 1)
    k = r.uniform(.82, 1.12, n)
    c, s_ = np.cos(t) * k, np.sin(t) * k
    tl = r.normal(0, .25, 2)
    P = [c_at(q + c * w, z + s_ * h, -.03), c_at(q + c * w * .74, z + s_ * h * .74, dep * (.72 + tl[0] * c * .5 + tl[1] * s_ * .5)), c_at(np.array([q]), np.array([z]), np.array([dep]))]
    V = np.concatenate(P)
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    if np.cross(V[F[-1][1]] - V[F[-1][0]], V[F[-1][2]] - V[F[-1][0]])[:2] @ nm_c(q) < 0:
        F = [f[::-1] for f in F]
    N = BA.area_normals(V, F)
    c3 = np.tile(K.srgb(col) * r.normal(1, .05), (2 * n + 1, 1)) * np.r_[np.full(n, .50), np.full(n, .98), 1.10][:, None] * (1 - .22 * wetk)
    c3 = mix(c3, "#6A8440", np.clip(mo * ss(.0, .7, N[:, 2]) * 1.1, 0, .8))
    uv = np.concatenate([np.column_stack([c * w, s_ * h]), np.column_stack([c * w, s_ * h]) * .74, [[0, 0]]]) + r.uniform(0, 2, 2)
    a.paint(K.Piece(V, F, None, uv[[i for f in F for i in f]]), c3, "rock", smooth=True, nrm=N, occ=.8)


def column(a, m, w, z0, z1, dep, dep1, moss_, tone):
    """一截熔岩柱：断面五六边、正面两三个棱面，上下口斜着断开。m 沿崖的位置，dep 凸出多少，dep1 上口凸出多少。"""
    r = a.rng
    x = np.array([-.5, -.5 + r.uniform(.03, .08), r.uniform(-.30, -.08), r.uniform(.08, .30), .5 - r.uniform(.03, .08), .5]) * w
    f = np.array([-9, 1 - r.uniform(.15, .55), 1 + r.uniform(-.05, .22), 1 + r.uniform(-.10, .20), 1 - r.uniform(.15, .55), -9])
    g = r.normal(0, .10, 2)
    rows, kk = [], []
    b = min(.07, .16 * (z1 - z0))
    sh = r.normal(0, .05) * w
    tb, tt = r.normal(0, .16, 2), r.normal(0, .24, 2)
    for z, ins, d, k, tl in ((z0, .10, dep, .50, tb), (z0 + b, 0, dep, .86, tb), (z1 - b, 0, dep1, 1.04, tt), (z1, .10, dep1, 1.20, tt)):
        q = 1 - ins * min(1, .5 / w)
        dd = np.where(f < -1, -.40, np.maximum(d * f + g[0] * x, .03) - ins * .45)
        zz = z + np.clip(tl[0] * x + tl[1] * .10 * f * (f > -1), -.32, .32)
        rows.append(c_at(m + x * q + sh * (z > (z0 + z1) / 2), zz, dd))
        kk.append(k * np.array([.80, .90, 1.05, 1.0, .88, .78]))
    V = np.concatenate(rows)
    F = [(i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1, (i + 1) * 6 + j) for i in range(3) for j in range(5)] + [tuple(18 + j for j in range(6)), tuple(range(5, -1, -1))]
    if np.cross(V[F[7][1]] - V[F[7][0]], V[F[7][2]] - V[F[7][0]])[:2] @ nm_c(m) < 0:
        F = [q[::-1] for q in F]
    N = BA.area_normals(V, F)
    c = np.tile(tone, (24, 1)) * np.concatenate(kk)[:, None]
    gk = np.clip(.95 * ss(.35, .85, N[:, 2]) + .55 * max(0, moss_ - .30) + .35 * nz(V[:, 0], V[:, 2], .9, 146), 0, .85)
    c = mix(c, mix("#5F7C38", "#86A048", np.clip(.5 + nz(V[:, 0], V[:, 2], 1.7, 148), 0, 1)), gk)
    arc = np.r_[0, np.cumsum(np.abs(np.diff(x)) + .06)]
    uv = np.column_stack([np.tile(arc, 4) + m, np.repeat([z0, z0 + b, z1 - b, z1], 6)])
    a.paint(K.Piece(V, F, None, uv[[i for q in F for i in q]]), c, "lava", smooth=True, occ=.8)
    return V[18:24].mean(0), dep1


def shira_wall():
    if "wall" not in SF:
        SF["wall"] = Wall(on_c, nm_c, lambda s: top_z(on_c(s)[..., 0], on_c(s)[..., 1]), lambda s, z: cliff_off(s, z, top_z(on_c(s)[..., 0], on_c(s)[..., 1])), C_L, lambda x, y: max(0.0, float(valley_z(x, y))))
    return SF["wall"]


# 三道出水的岩层线（占崖高几成）：最下面、熔岩底下、熔岩中间。水只从这三道线上高低错落地渗出来
SPRINGS = (lambda s: spring_v(s) - .20 + .07 * nz(np.asarray(s, float) * .33, 0 * np.asarray(s, float), 1, 161), spring_v, lambda s: spring_v(s) + .15 + .05 * nz(np.asarray(s, float) * .45, 0 * np.asarray(s, float), 1, 162))


def shira_plan():
    """排水：一簇一簇。每簇是一两层水丝（一层里上百根极细的直丝，页面画），当中几股实心的水，宽窄差五倍，下半截再罩一层雾。每条 = dict(q, w, z1, z0, kind, dense, cut, spread, sway, ds0, lean)；cut 写 0 是实心的水股。"""
    if "plan" in SF:
        return SF["plan"]
    g, W = np.random.default_rng(1333), shira_wall()
    H = lambda q: float(W.H(q))
    ln = lambda q, i: H(q) * float(SPRINGS[i](q))
    L = []
    def add(q, w, z1, z0=None, kind=THREAD, dense=.7, cut=.4, spread=1.3, sway=.2, **k):
        if 2 < q < C_L - 2 and z1 > 1.0:
            L.append(dict(q=float(q), w=float(w), z1=float(z1), z0=z0, kind=kind, dense=float(dense), cut=float(cut), spread=float(spread), sway=float(sway), **k))

    def lead(q, w, z1):
        """当中有实心水股的一缕，直着落；有的半路顶着石坎，两边从坎下另起一两股窄的。"""
        add(q, w, z1, dense=1, cut=0, spread=g.uniform(1.15, 1.6), sway=.02)
        if z1 > 7 and g.random() < .36:
            z0 = z1 * g.uniform(.34, .66)
            SF["steps"].append((q, max(.7, w * 1.7), z0))
            for d in ((-1, 1) if g.random() < .4 else (g.choice([-1, 1]),)):
                add(q + d * (w * .5 + g.uniform(.12, .5)), w * g.uniform(.35, .7), z0 - g.uniform(.1, 1.2), dense=g.uniform(.6, 1), cut=0, spread=g.uniform(1.2, 1.7), sway=.02)

    def silk(q, w, z1, dense):
        add(q, w, z1, dense=dense, cut=g.uniform(.3, .85), spread=g.uniform(1.03, 1.16) if w > 1.2 else g.uniform(1.1, 1.5), sway=.0)
    SF["steps"] = []
    # 主瀑：从崖顶的口子直落下来的一大股，左边挨着一股小的；两股之间、两边都垫着水丝和雾，脚下一大团翻起来的白沫
    add(S_MAIN, 2.7, H(S_MAIN) - 1.05, kind=MAIN_, dense=1, cut=0, spread=1.45, sway=.0)
    add(S_MAIN - 2.7, 1.05, H(S_MAIN) * .86, kind=MAIN_, dense=1, cut=0, spread=1.6, sway=.0)
    add(S_MAIN - 1.7, 2.6, H(S_MAIN) * .82, dense=.85, cut=.4, spread=1.2, sway=0)
    add(S_MAIN + .3, 5.0, H(S_MAIN) * .60, kind=VEIL, dense=.75, spread=1.35, sway=0)
    for d, w, z, k in ((-.4, 6.6, 4.6, 1.0), (.2, 5.0, 3.0, 1.0), (-1.6, 4.4, 2.2, 1.0)):                    # 白沫：三层矮的，一层比一层密
        add(S_MAIN + d, w, z, kind=VEIL, dense=k, spread=1.25, sway=0, puff=True)
    silk(S_MAIN - 4.4, 1.5, ln(S_MAIN - 4.4, 1) + .8, .6)
    silk(S_MAIN + 2.7, 1.3, ln(S_MAIN + 2.7, 1) + .6, .8)
    e = s_near(22.0, 10.4)
    for a, b, rich in ((S_MAIN + 3.4, e, 1.0), (e + 1.8, s_near(47.0, -28), .78)):
        q = a
        while q < b:
            span = g.uniform(1.5, 5.6)
            m = q + span / 2
            z = ln(m, 1)
            silk(m, span * g.uniform(.95, 1.15), z - .02, g.uniform(.55, 1.0) * rich)                  # 整簇一层
            if g.random() < .75:                                                                     # 从另一道岩层线再出一层，高低就错开了
                k = int(g.choice([0, 2], p=[.72, .28]))
                i = m + span * g.uniform(-.22, .22)
                silk(i, span * g.uniform(.35, .75), ln(i, k) - g.uniform(0, .3), g.uniform(.5, 1.0) * rich)
            for _ in range(int(g.choice(3, p=[.30, .48, .22])) if span < 3.4 else int(g.integers(1, 4))):    # 领头的几股，宽窄差五倍
                i = m + span * float(np.clip(g.normal(0, .26), -.42, .42))
                lead(i, float(np.clip(g.lognormal(math.log(.42), .55), .22, 1.15)), ln(i, 1 if g.random() < .8 else 0) - g.uniform(0, .25))
            for _ in range(int(span * g.uniform(.2, .8))):                                              # 簇边上零星的窄条
                i = m + span * g.uniform(-.62, .62)
                silk(i, g.uniform(.28, .8), ln(i, int(g.integers(2))) - g.uniform(0, .6), g.uniform(.4, .9))
            add(m + g.normal(0, .2), span * g.uniform(1.0, 1.3), z * g.uniform(.42, .66), kind=VEIL, dense=g.uniform(.45, .85) * rich, spread=1.2, sway=0)      # 下半截散成雾
            q += span + (g.uniform(.2, .8) if g.random() < .50 else g.uniform(1.6, 3.6))
    for x, y in ((-24.6, -6.2), (-31.0, -12.4), (-37.6, -21.0)):                                       # 左壁只有几处渗水
        q = s_near(x, y)
        silk(q, g.uniform(.9, 1.8), ln(q, 1), g.uniform(.4, .7))
        silk(q + g.normal(0, .6), g.uniform(.3, .6), ln(q, 0), .8)
    L.sort(key=lambda d: d["q"])
    SF["plan"] = L
    SF["pq"] = np.array([(d["q"], d["w"] * max(1, d["spread"]) * (.5 if d["cut"] == 0 else .42) + abs(d.get("lean", 0)) * .5, d["z1"], d["z0"] or 0.0, d["kind"]) for d in L])
    return L


def bare(s, z):
    """离水多近（1 在水道上，0 干的）：水道两侧露黑石头，别处是苔和草木。雾纱不算。"""
    shira_plan()
    T = SF["pq"][SF["pq"][:, 4] != VEIL]
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float))
    d = np.full(s.shape, 9.0)
    for q, w, z1, z0, _ in T:
        d = np.minimum(d, np.maximum.reduce([np.abs(s - q) - w * .92, (z - z1) * .8, (z0 - z) * .8]))
    return 1 - ss(-.02, .55, d + .40 * nz(s * .9, z * .7, 1, 166))


def mossy_k(s, z, H, wet):
    """这一处有多绿（1 全是苔和草木）：水道上没有；干处也零星露几片岩，都在上层熔岩里。"""
    n = .5 * nz(s * .22, z * .30, 1, 126) + .35 * nz(s * .8, z * .9, 1, 127)
    return np.clip(1.0 - 1.15 * wet - .9 * ss(.16, .38, n) * ss(-.02, .06, z / np.maximum(H, 1) - spring_v(s)), 0, 1)


def shira_dry(s, z, r):
    T = SF["pq"]
    k = np.where(T[:, 4] == VEIL, -.35, .10)
    return not np.any((np.abs(T[:, 0] - s) < T[:, 1] + k + r) & (T[:, 2] > z - .15) & (T[:, 3] < z + .3))


def shira_cliff(coll):
    a = Asm("CLIFF", 1331)
    r = a.rng
    ns = int(C_L / .46)
    s = np.linspace(0, C_L, ns + 1)
    c = on_c(s)
    H = top_z(c[:, 0], c[:, 1])
    sp = spring_v(s)
    # 行距跟着出水线走：线上下各加密几行，岩缝才是一道利落的黑缝
    vs = [np.linspace(0, 1, 21)[i] * (sp - .035) for i in range(21)] + [sp - .018, sp - .004, sp + .010, sp + .032] + [sp + .032 + (1 - sp - .032) * q for q in np.linspace(0, 1, 13)[1:]]
    nk = len(vs) - 1
    rows = []
    for j, v_ in enumerate(vs):
        z = v_ * H - 1.9 * (1 - min(1, j / 10))
        p = c_at(s, z)
        if j == nk:                                                                       # 顶边和崖顶地面接上
            p[:, 2] = plateau_z(p[:, 0], p[:, 1])
        rows.append(p)
    G = np.array(rows)
    SF["rim"] = G[-1]
    V = G.reshape(-1, 3)
    m = ns + 1
    inner = np.repeat([(1 <= j < 20) or (24 < j < nk) for j in range(nk + 1)], m)
    V[:, :2] += r.normal(0, .06, (len(V), 2)) * inner[:, None]
    F = []
    for j in range(nk):
        for i in range(ns):
            q = (j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i)
            F += [(q[0], q[2], q[1]), (q[0], q[3], q[2])] if (i + j) % 2 else [(q[0], q[3], q[1]), (q[1], q[3], q[2])]
    S_, H_ = np.tile(s, nk + 1), np.tile(H, nk + 1)
    T_ = np.array(F)
    fn = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]])
    if (fn[:, :2] * nm_c(S_[T_[:, 0]])).sum(1).mean() < 0:
        F = [f[::-1] for f in F]
        T_ = np.array(F)
    N = BA.area_normals(V, F)
    v = V[:, 2] / np.maximum(H_, 1)
    dv = v - spring_v(S_)
    wet = bare(S_, V[:, 2])
    moss = mossy_k(S_, V[:, 2], H_, wet)
    n1, n2 = nz(S_ * .5, V[:, 2] * .5, 1, 128), nz(S_ * 1.6, V[:, 2] * 1.6, 1, 129)
    lava = mix(mix("#4A5053", "#61656A", np.clip(.5 + 1.3 * n1, 0, 1)), "#383E42", np.clip(n2 * 1.4, 0, .5))
    grav = mix(mix("#4F524F", "#676659", np.clip(.5 + 1.3 * n1, 0, 1)), "#3E4342", np.clip(n2 * 1.2, 0, .6))
    c_ = mix(grav, lava, ss(-.03, .02, dv))
    c_ = c_ * (1 - .46 * wet)[:, None] * (1 - .55 * np.exp(-((dv - .002) / .016) ** 2))[:, None]                # 水道上湿得发黑
    c_ = mix(c_, "#42572F", .55 * np.clip(1 - 1.3 * wet, 0, 1) + .30 * ss(.05, .4, n2))
    green = mix(mix("#40602E", "#6A873D", np.clip(.42 + 1.4 * n1, 0, 1)), "#2E4A26", np.clip(n2 * 1.9, 0, .7)) * (1 - .34 * ss(0, .5, wet))[:, None]
    mt = moss[T_].mean(1)
    dt = dv[T_].mean(1)
    ar = np.linalg.norm(np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]), axis=1) * (V[T_][:, :, 2].min(1) > 0)
    who = np.where(mt > .50, "moss", np.where((dt > -.02) | (wet[T_].mean(1) > .55), "lava", "conglo"))
    print("   崖面：苔和草木 %.0f%%，露岩 %.0f%%" % (100 * ar[who == "moss"].sum() / ar.sum(), 100 * ar[who != "moss"].sum() / ar.sum()), flush=True)
    col = mix(c_, green, .60 * ss(.30, .55, moss) * (np.abs(dv) > .015))
    for q in ("moss", "lava", "conglo"):
        t = T_[who == q]
        if not len(t):
            continue
        u, inv = np.unique(t, return_inverse=True)
        P = V[u]
        uv = np.stack([S_[u], P[:, 2]], 1)
        f = [tuple(int(i) for i in w) for w in inv.reshape(-1, 3)]
        a.paint(K.Piece(P, f, None, np.array([uv[i] for w in f for i in w])), (green if q == "moss" else col)[u], q, smooth=True, nrm=N[u], occ=.7)
    # ---- 上层熔岩：柱状节理只在露岩的地方看得见，一片一片，旁边都让草木盖着
    ledge = SF["ledge"] = []
    q = .4
    while q < C_L - 1:
        w = r.choice([.32, .50, .78, 1.15, 1.7], p=[.18, .27, .28, .18, .09]) * r.uniform(.85, 1.2)
        m_ = q + w / 2
        h = float(np.interp(m_, s, H))
        q += w * r.uniform(.84, 1.0)
        if h < 5 or abs(m_ - S_MAIN) < 1.8 + w * .4 or abs(m_ - S_MAIN + 2.7) < .7 + w * .5:
            continue
        z = h * float(spring_v(m_)) + r.uniform(-.10, .28) + .55 * (r.random() < .12)
        top = h * r.uniform(.90, .99)
        out = .12 + .75 * max(0, float(nz(m_ * .17, 5, 1, 144)) + .28) + r.normal(0, .10)                 # 一片一片地进退
        tone0 = mix("#4C5153", "#6F6E66", np.clip(.5 + 1.1 * float(nz(m_ * .16, 2, 1, 145)) + r.normal(0, .16), 0, 1))
        last = None
        while z < top - .25:
            hh = min(top - z, r.choice([.45, .85, 1.5, 2.5, 3.8], p=[.18, .26, .28, .19, .09]) * r.uniform(.8, 1.25))
            if top - z - hh < .35:
                hh = top - z
            dep = float(np.clip(out + r.normal(0, .15), .05, 1.25))
            mid = z + hh / 2
            if float(mossy_k(m_, mid, h, float(bare(m_, mid)))) < .62 and r.random() > .10:
                p, d1 = column(a, m_, w, z, z + hh, dep, max(.05, dep + r.normal(0, .06)), .75, np.clip(tone0 * r.normal(1, .06), 0, 1) * (1 - .30 * float(bare(m_, mid))))
                last = (p, d1)
            elif last is not None:
                ledge.append((last[0], m_, w))
                last = None
            z += hh * .985
    # ---- 水道上：嵌在湿岩里的卵石、一道道挑出来的石坎
    k = 0
    for _ in range(6000):
        if k > 190:
            break
        q = r.uniform(2.5, C_L - 2.5)
        h = float(np.interp(q, s, H))
        z = h * r.uniform(.03, float(spring_v(q)) - .02)
        if h < 3.5 or r.random() > float(bare(q, z)) ** 2:
            continue
        k += 1
        w = float(np.clip(r.lognormal(-1.75, .50), .10, .42))
        cobble(a, q, z, w, w * r.uniform(.5, .8), min(w * r.uniform(.30, .55), .13), ["#4E504C", "#5B5A53", "#43484A", "#64614F", "#555B52"][int(r.integers(5))], 1.0, float(r.uniform(0, .7)))
    for q, w, z in SF["steps"]:
        slab(a, shira_wall(), q, z, w)
    for i, ln in enumerate(SPRINGS):
        q = 3.0
        while q < C_L - 3:
            h = float(np.interp(q, s, H))
            z = h * float(ln(q))
            if h > 5 and abs(q - S_MAIN) > 2.6 and abs(q - S_MAIN + 2.7) > 1.2 and float(bare(q, z - .4)) > .4 and r.random() < (.45, .55, .3)[i]:
                slab(a, shira_wall(), q, z + .12, r.uniform(.9, 2.6))
            q += r.uniform(1.2, 3.0)
    a.close(coll, occ=1.2)


def slab(a, W, q, z, w):
    """从岩层线上挑出来的一片石坎：扁、边角破碎，顶上长苔，底下是阴影。水从它底下或边上流出来。"""
    r = a.rng
    d, h = r.uniform(.6, 1.0), r.uniform(.24, .46)
    p, n_ = W.at(q, z, .20 - .5 * d), W.nm(q)
    stone_at(a, p[0], p[1], p[2] - .75 * h, (w, d, h), moss=.8, base=["#444A4A", "#4F514B", "#3D4345"][int(r.integers(3))], yaw=math.atan2(n_[1], n_[0]) + pi / 2 + r.normal(0, .12), wet=.5, near=.8, lean=(r.normal(0, .08), r.normal(0, .14)))


SHIRA_GRIT = (92, 18)                                                             # 滩线上的小石子、草撮


def shira_ground(coll, others):
    a = Asm("GROUND_shiraito", 1332)
    r, f = a.rng, shira_fields()
    s = np.linspace(0, C_L, int(C_L / 1.3) + 1)
    foot = c_at(s, 0.0, -1.0)[:, :2]
    inside = foot[(foot[:, 1] > -40)]
    outer = np.vstack([inside, np.column_stack([np.linspace(inside[-1, 0], inside[0, 0], 40), np.full(40, -40.0)])[0:]])
    outer = BA.resample(outer, 1.4, True)
    lines = f["W"].contour(.02, .85) + f["W"].contour(.5, 1.1) + f["W"].contour(-1.0, 1.2) + f["D"].contour(.0, .9)
    keep = []
    for i, (P, c) in enumerate(lines):
        keep += BA.runs(P, (f["W"](*P.T) > .8) | (f["D"](*P.T) > .05), c)
    P2, tris = plate_mesh(outer, (), keep, BA.jitter_grid(r, -50, 52, -40, 14, 1.75), .14)
    V = np.column_stack([P2, valley_z(*P2.T)])

    def beach(x, y):
        """碎石滩的外沿（<0 是滩）：宽窄随水边慢慢变，到右边的小水沟口收成零。"""
        q = 1.1 + .9 * nz(x, y, .25, 131)
        return f["W"](x, y) - (q - (q + .6) * ss(8.0, 12.5, x))
    # 看得见的地面把分界两侧的点吸附到线上；可站面和水面仍按吸附前的网格算
    wet = f["W"](*P2.T) < .1
    S1, path_, on1, _ = snap(P2, tris, f["D"], lock=wet, relax=0)
    S2, shore_, on2, edge = snap(S1, tris, beach, lock=wet | (f["D"](*S1.T) < -.02), rail=on1)
    VS = np.column_stack([S2, valley_z(*S2.T)])

    def who(c, n):
        m = np.where(path_, "earth", np.where(shore_, "gravel:shore", "grass")).astype("<U12")
        return np.where(f["W"](*c[:, :2].T) < .05, "gravel:bed", m)

    def grass(V, N):
        x, y = V[:, 0], V[:, 1]
        n1, n2 = nz(x, y, .2, 132), nz(x, y, .8, 133)
        c = mix("#549B2C", "#68B138", np.clip(.5 + n1 + .4 * n2, 0, 1))
        c = mix(c, "#4A8A2A", .6 * (1 - ss(.4, 2.2, f["W"](x, y))))
        c = mix(c, "#7F8A4C", .55 * (1 - ss(0, .7, beach(x, y))))                                # 挨着碎石的草稀，透出土色
        return mix(c, "#87904E", .5 * (1 - ss(0, .5, f["D"](x, y))))

    def shingle(V, N):
        x, y = V[:, 0], V[:, 1]
        c = mix("#76746C", "#96948B", np.clip(.5 + nz(x, y, .7, 137), 0, 1)) * (1 - .48 * (1 - ss(.15, .95, f["W"](x, y))))[:, None]
        return mix(c, "#767250", .55 * (1 - ss(0, .45, -beach(x, y))))

    def bed(V, N):
        x, y, z = V.T
        n = nz(x, y, .8, 134)
        c = mix(mix("#6F7468", "#8A8976", np.clip(.5 + n, 0, 1)), "#55704F", .5 * ss(.1, .6, nz(x, y, .5, 135) + .15))
        return mix(mix(c, "#2F6F78", ss(.35, 1.0, -z)), "#1C4E66", ss(1.0, 1.55, -z))
    lay(a, VS, tris, who, {"grass": grass, "earth": lambda V, N: mix("#A3957C", "#B8AA8F", np.clip(.5 + nz(V[:, 0], V[:, 1], .4, 136), 0, 1)), "gravel:shore": shingle, "gravel:bed": bed}, occ=.8)
    strew(a, VS, tris, edge, 13321, SHIRA_GRIT[0], SHIRA_GRIT[1], pick=lambda x, y: ss(12, 8, x) * ss(-40, -30, y) * (f["D"](x, y) > .1) * (BA.line_dist(np.column_stack([x, y]), CLIFF) > 2.4))
    wt = [t for t in tris if V[list(t), 2].min() < -.015 or f["W"](*P2[list(t)].mean(0)) < .1]
    u = np.unique(np.array(wt))
    re = np.full(len(V), -1)
    re[u] = np.arange(len(u))
    SF["water"] = (P2[u], [tuple(int(re[i]) for i in t) for t in wt])
    walk_lite(coll, "valley", V, tris, thin_loop(outer, .10), tol=.07, limit=620, weight=lambda x, y: np.where(f["W"](x, y) < .1, .3, 1.0))
    # ---- 崖顶
    rim_ = SF["rim"]
    rim2 = rim_[(rim_[:, 1] > -39.9)][:, :2]
    rim2 = np.vstack([rim2[::2], rim2[-1:]])
    outer = np.vstack([rim2, arr2(rim2[-1, 0] + .4, -40, 55, -40), BA.resample(arr2(55, -40, 55, 30, -55, 30, -55, -40), 2.6, False)[1:], arr2(rim2[0, 0] - .4, -40)])
    G = BA.jitter_grid(r, -55, 55, -40, 30, 2.9)
    G2 = BA.jitter_grid(r, -18, -7, 3, 30, 1.2)                                              # 溪边那片密点只给可站面用；看得见的地面省下来的面给滩线上的石子和草

    def top(G):
        P3, tr3 = plate_mesh(outer, (), [(P, c) for lv in (.5, .1, -.4) for P, c in f["U"].contour(lv, 1.1)], G, .25)
        V3 = np.column_stack([P3, plateau_z(*P3.T)])
        near = BA.line_dist(P3, rim2) < .02
        V3[near, 2] = np.array([rim_[np.argmin(((rim_[:, :2] - q) ** 2).sum(1)), 2] for q in P3[near]])
        return V3, tr3

    def floor(V, N):
        x, y = V[:, 0], V[:, 1]
        n1, n2 = nz(x, y, .15, 138), nz(x, y, .6, 139)
        c = mix("#4F9029", "#63A636", np.clip(.5 + 1.2 * n1, 0, 1))
        return mix(c, "#84804C", .50 * ss(.05, .5, n2 + .3 * n1))
    lay(a, *top(G), lambda c, n: np.where(f["U"](*c[:, :2].T) < .1, "gravel:bed", "grass"), {"grass": floor, "gravel:bed": lambda V, N: mix("#6F7468", "#8A8976", np.clip(.5 + nz(V[:, 0], V[:, 1], .8, 134), 0, 1))}, occ=.6)
    walk_lite(coll, "plateau", *top(np.vstack([G, G2])), thin_loop(outer, .14), tol=.16, limit=420)
    lip = rim_[::2]                                                                          # 崖顶地面往下翻一道边，塞住接缝
    k = len(lip)
    dn = np.column_stack([lip[:, :2] - nm_c(np.linspace(0, C_L, len(rim_))[::2]) * .25, lip[:, 2] - .8])
    a.put(K.Piece(np.vstack([lip, dn]), [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)] + [(k + i, k + i + 1, i + 1, i) for i in range(k - 1)]).box_uv(), "rock", "#5E5A4C", 0, occ=.4)
    return a.close(coll, occ=1.4, others=others)


RAPIDS = [([(-6.2, -9.4), (-5.2, -12.4), (-5.0, -15.2)], 3.4, .75), ([(-5.6, -17.4), (-6.0, -20.0), (-5.6, -22.6)], 3.0, .60), ([(-3.4, -18.6), (-3.6, -21.6)], 1.3, .8), ([(-5.2, -24.6), (-4.5, -27.6), (-4.7, -30.2)], 3.2, .72), ([(-6.4, -27.2), (-6.3, -29.6)], 1.2, .8), ([(-5.0, -32.4), (-5.3, -35.6), (-4.7, -38.8)], 3.2, .66),
          ([(12.0, 8.4), (9.4, 8.3), (6.6, 7.6)], 1.3, .7), ([(24.6, 4.0), (21.6, 6.4), (18.0, 7.7)], 1.2, .55), ([(36.2, -11.2), (33.6, -7.0)], 1.1, .55)]      # 急流：几道石坎下面


def shira_falls(coll, mat, wmat):
    """水帘。画法、浓淡、断续写在顶点色里，页面 falls.js 照它画；分成十来片，一片十三米宽，半透明的前后次序才对。"""
    g, W = np.random.default_rng(1334), shira_wall()
    L = shira_plan()
    hm = Asm("TMP", 1)
    G = new_sheet()
    for d in [d for d in L if d["kind"] == MAIN_]:
        fall_strip(W, G, g, d["q"], d["w"], d["z1"], None, MAIN_, 1, 0, d["spread"], d["sway"], .34, .42, crest=1.0 if d["w"] > 2 else 0)
    F_ = close_sheet(G, coll, mat, "main", "main")
    q = S_MAIN
    mark(hm, coll, "splash", tuple(F_[0]), math.atan2(nm_c(q)[1], nm_c(q)[0]) + pi / 2, w=3.0, h=float(L[0]["z1"]))
    for dx, dy, h, r_ in ((.0, -.8, .5, 2.6), (-1.6, -1.8, .3, 2.0), (1.6, -1.6, .3, 2.0), (.2, -2.6, .2, 2.4)):
        mark(hm, coll, "mist", (float(F_[0][0]) + dx, float(F_[0][1]) + dy, h), 0, r=r_)
    G = new_sheet()                                                                         # 主瀑脚下翻起来的白沫，画在水股前面（页面按名字先后画）
    for i, d in enumerate(d for d in L if d.get("puff")):
        fall_strip(W, G, g, d["q"], d["w"], d["z1"], None, VEIL, d["dense"], 1, d["spread"], 0, .75 + .30 * i, .9)
    close_sheet(G, coll, mat, "main_foam", "thin")
    SF["feet"] = []
    grp, span, n = [], None, 0
    for d in [d for d in L if d["kind"] != MAIN_ and not d.get("puff")] + [dict(q=1e9)]:
        if span is None or d["q"] - span > 13:
            if grp:
                G = new_sheet()
                grp.sort(key=lambda o: (o["kind"] == VEIL, o["cut"] == 0, -o["w"]))                              # 从里往外：水丝、实心的水股、罩在最外头的雾
                for o in grp:
                    k = {q_: o[q_] for q_ in ("ds0", "lean") if q_ in o}
                    fall_strip(W, G, g, o["q"], o["w"], o["z1"], o["z0"], o["kind"], o["dense"], o["cut"], o["spread"], o["sway"], .34 if o["kind"] == VEIL else .20 if o["cut"] == 0 else .10, .9 if o["kind"] == VEIL else .5, **k)
                n += 1
                F_ = close_sheet(G, coll, mat, str(n), "thin")
                SF["feet"].append(np.array([p for p, o in zip(F_, grp) if o["kind"] == THREAD and o["z0"] is None]).reshape(-1, 3))
            grp, span = [], d["q"]
        grp.append(d)
    for F_ in SF["feet"]:
        if len(F_):
            m = F_.mean(0)
            mark(hm, coll, "mist", (float(m[0]), float(m[1]), .4), 0, r=float(min(2.4, np.ptp(F_[:, 0]) / 2 + 1)))
    G = new_sheet()
    for P, w, dense in RAPIDS:
        rapid(G, g, P, w, .035, dense, .0)
    close_sheet(G, coll, mat, "rapid", "rapid")
    w_, v_ = [np.array([d["w"] for d in L if d["kind"] == THREAD and (d["cut"] == 0) == k]) for k in (True, False)]
    print("   水：水丝 %d 层共宽 %.0f 米（每米 5 + 13 + 31 根），实心水股 %d 条宽 %.2f–%.2f 米，雾 %d 层，主瀑 2" % (len(v_), v_.sum(), len(w_), w_.min(), w_.max(), sum(d["kind"] == VEIL for d in L)), flush=True)
    P2, tris = SF["water"]
    water_obj(coll, wmat, "shiraito_fuchi", P2, tris, 0.0, "#43AB95", .42, 1.6, (0, -1), pool="白糸ノ滝")
    U2 = BA.ccw(np.vstack([UPPER + [1.25, 0], (UPPER - [1.25, 0])[::-1]]))
    U2[:, 1] = np.clip(U2[:, 1], float(c_at(S_MAIN, H_MAIN())[1]) - .35, 29.6)
    surface(coll, wmat, "shiraito_ue", U2, 20 - .78, "#5FA6B4", .40, .4, flow=(0, -1), pool="崖上の流れ")


def H_MAIN():
    return float(shira_wall().H(S_MAIN))


def shira_rocks(coll):
    a = Asm("ROCKS_shiraito", 1334)
    r, f = a.rng, shira_fields()
    gz = lambda x, y: float(valley_z(x, y))
    t = trail([(-19.0, -8.6), (-15.2, -10.6), (-11.4, -11.6), (-8.6, -12.4), (-7.8, -16), (-8.8, -22), (-7.8, -28), (-8.2, -33)], 1.25)
    for x, y in t:                                                                            # 左岸：一溜大石，靠水的一面长苔
        w = r.uniform(.8, 2.1)
        x, y = x + r.normal(0, .5), y + r.normal(0, .4)
        if f["D"](x, y) < w * .55:
            continue
        stone_at(a, x, y, sit(gz, x, y, w) - w * .16, (w * 1.3, w, w * r.uniform(.5, .75)), wl=.0, moss=.62, base=["#8D8B83", "#7F7E77", "#757570", "#97938A"][int(r.integers(4))], n=14, bevel=.07, fine=.6)
        if w > 1.2:
            solid(a, coll, "rock", (x, y, gz(x, y) + w * .2), (w * 1.0, w * .8, w * .5))
    for F_ in SF["feet"]:                                                                       # 水帘落脚处：乱石堆
        for p in np.concatenate([F_, F_ + r.normal(0, 1.0, F_.shape) * [1, 1, 0]]):
            n_ = nm_c(s_near(p[0], p[1]))
            w = r.uniform(.5, 1.5)
            x, y = p[:2] + n_ * r.uniform(.2, 2.2) + r.normal(0, .5, 2)
            z = gz(x, y)
            stone_at(a, x, y, min(z, .1) - w * .30 if z < .3 else z - w * .3, (w * 1.2, w, w * .8), wl=.0, moss=.6, base=["#555A58", "#5F5C54"][int(r.integers(2))], wet=.65, near=.95)
    # 崖口两边夹水的石头
    for dx, dy, w in ((-2.2, .4, 1.4), (2.1, .5, 1.5), (-2.4, 2.4, 1.1), (1.9, 3.0, 1.2), (-1.6, 5.4, .9), (1.2, 7.0, .9), (.3, 1.4, .5)):
        p = c_at(S_MAIN, 19.0)
        x, y = p[0] + dx, p[1] + dy
        stone_at(a, x, y, float(plateau_z(x, y)) - w * .35, (w * 1.1, w, w * .85), moss=.7, n=12, bevel=.06)
    return a.close(coll, occ=1.0)


def tresses(a, P, o, n=11, L=(.45, 1.1), pal=("#7FA648", "#93B653", "#6A9440", "#A7BC5E")):
    """一绺从石缝里垂下来的长草：先往外拱，再贴着崖往下挂。P 根部，o 朝外的方向。"""
    g = a.rng
    t = np.array([-o[1], o[0], 0.0])
    V, F, C, N, W = [], [], [], [], []
    for i in range(n):
        l_, w = g.uniform(*L), g.uniform(.012, .022)
        d = o * g.uniform(.5, 1.0) + t * g.normal(0, .55)
        b = np.asarray(P) + t * g.normal(0, .10)
        q = [b, b + d * l_ * .28 + UP * l_ * .10, b + d * l_ * .46 - UP * l_ * .28, b + d * l_ * .50 - UP * l_ * .85]
        s_ = unit(np.cross(d, UP))
        c = K.srgb(pal[int(g.integers(len(pal)))]) * g.normal(1, .07)
        k = len(V)
        for j, (p, ww, m) in enumerate(zip(q, (.8, 1, .75, 0), (.60, .92, 1.10, 1.18))):
            V += [p - s_ * w * ww, p + s_ * w * ww] if ww else [p]
            C += [c * m] * (2 if ww else 1)
            N += [unit(o * .5 + UP * .8)] * (2 if ww else 1)
            W += [.02 * j] * (2 if ww else 1)
        F += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 6)]
    a.paint(K.Piece(np.array(V), F, None, np.zeros((11 * n, 2))), np.array(C), "plant", nrm=np.array(N), sway=np.array(W), occ=.4)


def shira_green(coll):
    a = Asm("PLANTS_shiraito", 1335)
    r, f, W = a.rng, shira_fields(), shira_wall()
    c, ix = cliff_clumps("shiraito", 1340)
    main = lambda s: abs(s - S_MAIN) < 2.4 or abs(s - S_MAIN + 2.7) < .9
    green_wall(W, c, ix, r, 2.5, C_L - 2.5, lambda s, z, k: shira_dry(s, z, k), [lambda s, i=i: float(W.H(s)) * float(SPRINGS[i](s)) for i in (1, 2, 0)], .9, lambda s: 1.0, bough=7.5, keep=main)
    # ---- 潭里、河里的大石：一块块长满青苔，几道石坎横过河心
    def rock(k, x, y, s, z=0.0):
        c.put(ix[k], x, y, z, r.uniform(-pi, pi), s)
        if s * (1.6, 1.1, .62)[("rock", "rock2", "rock3").index(k)] > 1.0:
            solid(a, coll, "rock", (x, y, z), (1.15 * s, .95 * s, 1.0 * s) if k == "rock" else (.8 * s, .7 * s, .8 * s))
    for k, x, y, s in (("rock", -2.6, -4.6, 1.35), ("rock2", -.6, -3.2, 1.0), ("rock", 3.4, 1.4, 1.1), ("rock2", 4.6, 3.4, 1.2), ("rock3", 2.0, -.2, 1.2), ("rock", -13.6, -8.6, 1.2), ("rock2", -11.6, -9.6, 1.1), ("rock3", -9.4, -8.8, 1.3), ("rock", 5.6, 7.2, .9), ("rock2", -14.6, -3.2, .9), ("rock3", -8.2, 1.4, 1.2), ("rock2", -3.4, 4.8, .8),
                       ("rock3", -5.0, -6.4, 1.3), ("rock", 7.0, 4.6, 1.05), ("rock2", 1.4, 6.6, .8)):
        rock(k, x, y, s)
    for y0, xs in ((-11.6, (-7.8, -6.7, -4.0, -2.9)), (-16.6, (-8.0, -6.6, -4.6, -3.0)), (-23.8, (-7.2, -5.9, -3.4, -2.4)), (-31.6, (-7.4, -6.2, -3.6, -2.6))):
        for x in xs:
            rock(["rock", "rock2", "rock2", "rock3"][int(r.integers(4))], x + r.normal(0, .25), y0 + r.normal(0, .5), r.uniform(.7, 1.15))
    n = 0
    while n < 34:                                                                             # 河里、小水沟里零散的
        P = (SHIBA[int(r.integers(2, len(SHIBA) - 4))] if n % 3 else RUNNEL[int(r.integers(4, len(RUNNEL) - 2))]) + r.normal(0, 1.5, 2)
        if abs(f["W"](*P)) > 2.4 or any(math.hypot(P[0] - q[0], P[1] - q[1]) < 1.1 for q in c.at):
            n += r.random() < .05
            continue
        n += 1
        rock(["rock3", "rock2", "rock3"][n % 3], *P, r.uniform(.6, 1.1))
    # ---- 岸上：蕨、矮灌木一团挨一团，漏出来的才是草
    n = 0
    for _ in range(4000):
        if n > 250:
            break
        x, y = r.uniform(-44, 46), r.uniform(-38, 9)
        w, d = float(f["W"](x, y)), float(f["D"](x, y))
        e = BA.line_dist(arr2(x, y), CLIFF)[0]
        if w < .55 or d < .95 or sdf(arr2(x, y), CLIFF)[0] > -1.6 or r.random() > .25 + .9 * math.exp(-e / 5) + .5 * math.exp(-w / 2.5) or any(math.hypot(x - q[0], y - q[1]) < .95 for q in c.at if q[2] < 3):
            continue
        n += 1
        c.put(ix[["mound", "mound2", "mound2", "fern", "fern2"][int(r.integers(5))]], x, y, float(valley_z(x, y)) - .05, r.uniform(-pi, pi), r.uniform(.6, 1.2))
    for _ in range(300):                                                                     # 崖顶上的灌木
        x, y = r.uniform(-52, 52), r.uniform(-14, 28)
        q = BA.line_dist(arr2(x, y), CLIFF)[0]
        if sdf(arr2(x, y), CLIFF)[0] < 1.4 or q > 9 or f["U"](x, y) < 1.5 or r.random() < q / 10 or any(math.hypot(x - p[0], y - p[1]) < 1.3 for p in c.at if p[2] > 10):
            continue
        c.put(ix[["mound", "mound2"][int(r.integers(2))]], x, y, float(plateau_z(x, y)) - .06, r.uniform(-pi, pi), r.uniform(.8, 1.5))
    c.close(coll, at=(0, -20, -6))
    tp = []
    while len(tp) < 170:                                                                       # 湿草地
        x, y = r.uniform(-44, 48), r.uniform(-39, 8)
        w, d = float(f["W"](x, y)), float(f["D"](x, y))
        if w < .5 or d < .25 or sdf(arr2(x, y), np.vstack([CLIFF]))[0] > -2.2:
            continue
        tp.append((x, y, float(valley_z(x, y)), r.uniform(1.0, 2.3)))
    BA.tufts(a, tp, .30, ("#52922E", "#66A83A", "#82BC4A"), 7)
    for x, y, h in ((9.0, -9.6, 1.3), (11.4, -6.4, 1.1), (1.6, -13.8, 1.2), (.4, -20.4, 1.3), (1.4, -27.6, 1.4), (18.4, -12.4, 1.2), (22.8, -8.0, 1.2), (28.0, -14.6, 1.3), (-10.8, -19.4, 1.2), (-11.8, -26.6, 1.3), (-22.6, -11.0, 1.1), (34.6, -26.8, 1.3), (12.8, -.6, 1.3), (16.0, 2.4, 1.2), (24.6, -1.0, 1.4), (6.4, -14.6, 1.3), (5.0, -22.0, 1.2), (28.0, -8.8, 1.3), (-9.8, -14.6, 1.1), (7.6, -28.2, 1.3)):
        reeds(a, x, y, float(valley_z(x, y)) - .05, 26, h, .45, ("#7FA64A", "#93B453", "#6C9443", "#B4C46C"))
    return a.close(coll, occ=.8)


def shira_works(coll):
    """步道、看台、桥、栏杆、牌子。"""
    a = Asm("WORKS_shiraito", 1336)
    r, f = a.rng, shira_fields()
    gz = lambda x, y: float(valley_z(x, y))
    IR = "#4E4038"

    def rail(P, h=1.02, step=1.8, z=gz, closed=False):
        """深褐色的钢栏杆：方立柱、三道横管。"""
        Q = BA.resample(np.asarray(P, float), step, closed)
        zz = [z(*q) for q in Q]
        for i, (q, w) in enumerate(zip(Q, zz)):
            PG.bar(a, r, (*q, w - .2), (*q, w + h), .07, .07, [IR], "iron", up=(0, -1, 0), lite=True)
        for i in range(len(Q) - 1):
            p, q = A3(*Q[i], zz[i]), A3(*Q[i + 1], zz[i + 1])
            for v, t in ((h, .035), (h * .66, .020), (h * .34, .020)):
                a.put(K.tube([p + UP * v, q + UP * v], t, 5, caps=False), "iron", IR, 0, smooth=True)
            m, d = (p + q) / 2, q - p
            solid(a, coll, "rail", (m[0], m[1], m[2] + h / 2), (float(np.hypot(*d[:2])), .10, h + .3), math.atan2(d[1], d[0]))
    # 左岸看台：石板铺地，朝潭一圈栏杆
    lo, hi = VIEWP.min(0), VIEWP.max(0)
    for p in BA.voronoi(BA.jitter_grid(r, *lo, *hi, 1.0)[:, [0, 1]] if False else BA.jitter_grid(r, lo[0], hi[0], lo[1], hi[1], .95, .22), lo - 1, hi + 1):
        if len(p) < 3 or sdf(p.mean(0)[None], VIEWP)[0] > -.25:
            continue
        q = BA.shrink(p, .03)
        BA.prism(a, r, q, 1.0, .08, side=False, bevel=.03, base=PG.GRANITE[int(r.integers(5))], tilt=.006, mat="step")
    i0 = np.argmin(((VIEWP - [-20.3, -13.4]) ** 2).sum(1))
    V_ = np.roll(VIEWP, -i0, 0)
    side = [q for q in V_ if q[1] > -14.6]
    side = np.array(sorted(side, key=lambda q: math.atan2(q[1] + 14.0, -(q[0] + 16.4))))
    rail(side[np.argsort(-np.arctan2(side[:, 1] + 15.0, side[:, 0] + 16.4))], z=lambda x, y: .96)
    rail([(-15.4, -15.6), (-17.6, -19.4), (-20.0, -25.2), (-23.4, -32.2)])
    rail([(-21.4, -15.4), (-22.6, -20.0), (-25.2, -27.0), (-28.2, -34.4), (-29.4, -39.4)])
    rail([(-22.4, -33.2), (-14.2, -33.1)])
    # 瀑见桥：两根钢梁、木桥板
    x0, x1, y0, yw, zb = -13.8, 4.4, -34.4, 1.15, 2.16
    zf = lambda x: zb + .34 * math.sin(pi * (x - x0) / (x1 - x0))
    xs = np.linspace(x0, x1, 11)
    for s in SIDES:
        for u, v in zip(xs[:-1], xs[1:]):
            PG.bar(a, r, (u, y0 + s * .85, zf(u) - .32), (v, y0 + s * .85, zf(v) - .32), .16, .46, ["#5B4A40"], "iron", lite=True)
        for u, v in zip(np.linspace(x0 + .1, x1 - .1, 11)[:-1], np.linspace(x0 + .1, x1 - .1, 11)[1:]):
            PG.bar(a, r, (u, y0 + s * 1.1, zf(u)), (u, y0 + s * 1.1, zf(u) + 1.08), .08, .08, [IR], "iron", up=(0, -1, 0), lite=True)
            for v_, t in ((1.08, .045), (.74, .022), (.40, .022)):
                a.put(K.tube([(u, y0 + s * 1.1, zf(u) + v_), (v, y0 + s * 1.1, zf(v) + v_)], t, 5, caps=False), "iron", IR, 0, smooth=True)
        PG.bar(a, r, (x1 - .1, y0 + s * 1.1, zf(x1)), (x1 - .1, y0 + s * 1.1, zf(x1) + 1.08), .08, .08, [IR], "iron", up=(0, -1, 0), lite=True)
        solid(a, coll, "bridge", ((x0 + x1) / 2, y0 + s * 1.1, zb + .7), (x1 - x0, .12, 1.9))
    for i in range(64):
        x = x0 + (x1 - x0) * (i + .5) / 64
        PG.bar(a, r, (x, y0 - yw, zf(x) - .035), (x, y0 + yw, zf(x) - .035), (x1 - x0) / 64 - .02, .07, ["#A08567", "#937859", "#AD9170"], "wood", lite=True)
    deck(a, coll, "bridge", [[(x, y0 - yw, zf(x)), (x, y0 + yw, zf(x))] for x in np.r_[x0 - .7, xs, x1 + .7]])
    for x in (x0 + .1, x1 - .1):                                                                 # 桥台
        for q in range(3):
            a.put(stub(r, 1.0, 2.7, .75, .06, .02).move(x + (-.25 if x < 0 else .25), y0, 1.55 - .72 * q), "step", PG.GRANITE[q], .03)
    # 右岸木看台
    X0, X1, Y0, Y1, z = 11.4, 17.8, -18.0, -13.2, 1.42
    for i in range(24):
        y = Y0 + (Y1 - Y0) * (i + .5) / 24
        PG.bar(a, r, (X0, y, z - .03), (X1, y, z - .03), (Y1 - Y0) / 24 - .015, .06, ["#A08567", "#937859", "#AD9170"], "wood", lite=True)
    for x in np.linspace(X0 + .2, X1 - .2, 4):
        PG.bar(a, r, (x, Y0 + .05, z - .14), (x, Y1 - .05, z - .14), .12, .16, TIMD, "wood", lite=True)
        for y in (Y0 + .3, Y1 - .3):
            PG.bar(a, r, (x, y, -.4), (x, y, z - .2), .16, .16, TIMD, "wood", up=(0, -1, 0), lite=True)
    PG.bar(a, r, (X0, Y0, z - .12), (X1, Y0, z - .12), .06, .18, TIMB, "wood", lite=True)
    logs(a, coll, "deck", [(X0 + .1, Y0 + 2.2), (X0 + .1, Y1 - .1), (X1 - .1, Y1 - .1), (X1 - .1, Y0 + .1), (X1 - 1.9, Y0 + .1)], z, .95, 1.55)
    deck(a, coll, "deck", [[(X0, Y0, z), (X1, Y0, z)], [(X0, Y1, z), (X1, Y1, z)]])
    deck(a, coll, "deckstep", [[(12.6, -19.6, 1.0), (15.6, -19.6, 1.0)], [(12.6, -17.9, z), (15.6, -17.9, z)]])
    for i in range(2):
        PG.bar(a, r, (12.7, -18.25 - .38 * i, z - .15 - .14 * i), (15.5, -18.25 - .38 * i, z - .15 - .14 * i), .38, .10, TIMB, "wood", lite=True)
    # 长凳、牌子、石碑、灯
    for x, y, yaw in ((-19.3, -12.7, 2.4), (-14.4, -15.3, 3.0), (13.0, -16.6, pi), (-26.5, -30.2, 1.9)):
        bench(a, coll, x, y, 1.42 if x > 0 else max(.98, gz(x, y)), yaw)
    with a.at((-22.2, -17.0, gz(-22.2, -17.0)), yaw=-.35):
        a.put(stub(r, 1.9, 1.1, .7, .06, .02).move(0, 0, .0), "rock", "#8D8E88", .02)
        q = [(-.72, .3), (.70, .3), (.78, 1.2), (.52, 1.98), (-.10, 2.14), (-.62, 1.86), (-.82, 1.0)]
        V = [(x, y, z_) for y in (-.17, .17) for x, z_ in q]
        a.put(K.Piece(V, SH.orient(V, [tuple(range(7)), tuple(range(7, 14))] + [(j, (j + 1) % 7, 7 + (j + 1) % 7, 7 + j) for j in range(7)]), [0, 0] + [.6] * 7).box_uv(r), "rock", "#767C7E", 0)
        words(a, "白糸ノ滝", (0, 1.22), .32, "#F1EFE4", y=-.178)
        solid(a, coll, "monument", (0, 0, 1.0), (1.8, .8, 2.3))
    signpost(a, coll, -23.2, -33.0, gz(-23.2, -33.0), [("滝見橋", 1), ("白糸ノ滝", 1)], -.2)
    for x, y in ((-21.6, -13.0), (-19.4, -21.4), (-23.4, -29.4), (-15.0, -36.0), (6.0, -32.6), (15.4, -20.6)):
        z_ = gz(x, y)
        PG.bar(a, r, (x, y, z_ - .4), (x, y, z_ + 2.6), .09, .09, [IR], "iron", up=(0, -1, 0), lite=True)
        a.put(K.lathe([(.10, 0), (.13, .05), (.13, .36), (.10, .42)], 8).move(x, y, z_ + 2.55), "lamp", "#F4E7C6", .01, smooth=True)
        a.put(K.lathe([(.17, 0), (.17, .03), (.02, .12)], 8).move(x, y, z_ + 2.97), "iron", "#3B332E", 0)
        mark(a, coll, "lantern", (x, y, z_ + 2.76), 0, r=6.5)
        solid(a, coll, "lamp", (x, y, z_ + 1.3), (.14, .14, 2.8))
    mark(a, coll, "lantern", (-9.0, -6.0, 1.2), 0, reach=14.0)
    return a.close(coll, occ=.7)


def shiraito(coll):
    shira_cliff(coll)
    ob = shira_ground(coll, ())
    shira_falls(coll, mat_view("MAT_M13_WT_Fall", dict(flat="#EAF5F7", side="double"), 1), mat_view("MAT_M13_WT_Water", dict(flat="#7FC0CC")))
    shira_rocks(coll)
    shira_green(coll)
    shira_works(coll)
    t = Asm("TMP", 78)
    r, f = t.rng, shira_fields()
    n = 0
    ring = []
    while n < 80:                                                                               # 崖顶的林子：贴着崖口最密
        x, y = r.uniform(-52, 52), r.uniform(-30, 27)
        d = sdf(arr2(x, y), CLIFF)[0]
        z = float(plateau_z(x, y))
        if d < 1.7 or f["U"](x, y) < 2.2 or z < 6 or any(math.hypot(x - u, y - v) < 4.2 for u, v in ring) or (d > 8 and r.random() < .75):
            continue
        ring.append((x, y))
        n += 1
        k = "spruce" if x < -24 and r.random() < .7 else ["oak", "oak", "birch", "sakura", "spruce"][int(r.integers(5))]
        tree(t, coll, k, x, y, z, dict(spruce=r.uniform(13, 18), oak=r.uniform(9, 14), birch=r.uniform(9, 12), sakura=r.uniform(6, 9))[k])
    for k, x, y, h in (("spruce", -33.6, -27.0, 15), ("spruce", -35.8, -34.0, 14), ("spruce", -30.8, -36.6, 13), ("oak", -28.6, -19.0, 9), ("sakura", -11.6, -23.2, 7), ("oak", 22.6, -33.0, 9), ("birch", 30.0, -29.4, 9), ("oak", 37.0, -36.0, 10), ("sakura", 18.6, -22.4, 6)):
        tree(t, coll, k, x, y, float(valley_z(x, y)), h)
    for x, y, z, yaw in ((-15.0, -12.2, .98, pi - .4), (-17.6, -11.6, .98, pi), (-18.8, -17.4, 1.05, .3), (13.6, -14.2, 1.42, pi + .3), (16.2, -14.0, 1.42, pi + .6), (-4.0, -34.1, 2.5, pi), (-24.4, -29.0, 1.5, 2.9), (9.4, -31.0, 1.7, 2.2)):
        mark(t, coll, "folk", (x, y, z), yaw)
    s = np.linspace(0, C_L, int(C_L / 2.2))                                                       # 崖壁的碰撞盒：贴着坡脚一段一段
    for q0, q1 in zip(s[:-1], s[1:]):
        m = (q0 + q1) / 2
        c, n_, H = on_c(m), nm_c(m), float(top_z(*on_c(m)))
        if c[1] < -39.5:
            continue
        for z0, z1 in ((-1.5, min(4.5, H - .6)), (4.5, H - .6)):
            if z1 - z0 < 1:
                continue
            o = float(np.min(cliff_off(np.linspace(q0, q1, 4), np.full(4, z0 + 1.6), H))) - 1.5
            p = c + n_ * o
            solid(t, coll, "cliff", (p[0], p[1], (z0 + z1) / 2), (q1 - q0 + .35, 3.0, z1 - z0), math.atan2(n_[1], n_[0]) + pi / 2)


# ============================================================================ 音止の滝
# 白糸ノ滝东边两百来米、芝川本流上的一整道水柱：高约 25 m、宽约 5 m（静冈县水纪行、るるぶ；宽度只有观光资料一处）。人在对岸崖顶的观瀑台上看，下不到潭边。
# 场地是台地上挖下去的一口深谷：z=0 是潭面，台地在 +OTOP。瀑布在北，观瀑台在南，左边是护坡和茶屋，水从东南角的石缝流走。
OTOP, OX2, OY0, OY1 = 25.2, 32.0, -36.0, 32.0
ORIM = BA.spline_loop(arr2(9.0, -21.6, 0.0, -22.4, -9.0, -21.2, -16.4, -16.6, -20.4, -9.0, -21.0, 0.0, -18.6, 8.0, -13.4, 14.0, -5.0, 16.8, 4.0, 16.6, 11.6, 13.0, 17.0, 6.6, 20.0, -1.4, 23.4, -7.2, 24.4, -12.8, 21.6, -17.6, 16.0, -20.4), .5)      # 谷口一圈，顺时针（谷在右手边）
ORIM = ORIM if np.sum(ORIM[:, 0] * np.roll(ORIM[:, 1], -1) - ORIM[:, 1] * np.roll(ORIM[:, 0], -1)) < 0 else ORIM[::-1]
O_FALL = np.array([-5.0, 16.8])
ORIM = np.roll(ORIM, -int(np.argmin(np.hypot(*(ORIM - [21.6, -17.6]).T))), 0)                  # 里程从东南角的水口起
O_C = np.vstack([ORIM, ORIM[:1]])
O_S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O_C, axis=0), axis=1))]
O_L = float(O_S[-1])
_t = unit(np.roll(ORIM, -1, 0) - np.roll(ORIM, 1, 0))
for _ in range(14):
    _t = unit(np.roll(_t, 1, 0) + 2 * _t + np.roll(_t, -1, 0))
O_N = np.stack([_t[:, 1], -_t[:, 0]], 1)
O_N = np.vstack([O_N, O_N[:1]])
o_on = lambda s: np.stack([np.interp(np.mod(s, O_L), O_S, O_C[:, k]) for k in (0, 1)], -1)
o_nm = lambda s: unit(np.stack([np.interp(np.mod(s, O_L), O_S, O_N[:, k]) for k in (0, 1)], -1))
o_near = lambda x, y: float(O_S[np.argmin((O_C[:, 0] - x) ** 2 + (O_C[:, 1] - y) ** 2)])
O_MAIN, O_W, O_SOUTH = o_near(*O_FALL), o_near(-21.0, -2.0), o_near(0.0, -22.4)
OFF = {}
OSTREAM = trail([(-5.0, 14.4), (-5.3, 19.0), (-7.0, 23.5), (-6.0, 28.0), (-7.4, 32.4)])
OPLAT = arr2(-12.0, -22.9, -12.0, -28.4, 11.0, -28.4, 11.0, -22.9)                             # 观瀑台
O_PATHS = [([(-4.0, -36.5), (-4.0, -28.0)], 3.4), ([(-32.5, -31.6), (-24.0, -31.4), (-12.0, -26.6)], 2.6), ([(-23.6, -31.0), (-27.6, -24.0), (-28.4, -12.0), (-27.4, 2.0), (-24.6, 6.4)], 1.9), ([(11.0, -26.8), (17.6, -28.6)], 2.2)]
O_TEA = (-25.2, 12.4)


def o_bank(s):
    """1 = 斜坡（西边护坡、南边观瀑台脚下），0 = 直立的熔岩崖（北、东）。"""
    d = lambda a, b: np.minimum(np.abs(np.mod(s, O_L) - a), O_L - np.abs(np.mod(s, O_L) - a)) / b
    return np.maximum(1 - ss(.62, 1.0, d(O_W + 2, 17.0)), .62 * (1 - ss(.70, 1.0, d(O_SOUTH, 22.0))))


def o_top(s):
    """崖口高：水口那里切下去一米。"""
    s = np.asarray(s, float)
    return OTOP + .10 * nz(s * .3, 0 * s, 1, 171) - 1.15 * np.exp(-(np.abs(np.mod(s, O_L) - O_MAIN) / 3.0) ** 6)


def o_line(s, i):
    """出水的岩层线（绝对高）：0 下、1 熔岩底、2 熔岩中间。"""
    s = np.asarray(s, float)
    return OTOP * ((.40, .66, .82)[i] + .05 * nz(s * .22, 0 * s + i * 7, 1, 172) + .02 * nz(s * .8, 0 * s + i * 3, 1, 173))


def o_off(s, z):
    s, z = np.asarray(s, float), np.asarray(z, float)
    v = np.clip(z / OTOP, -.2, 1.02)
    b = o_bank(s)
    dv = v - o_line(s, 1) / OTOP
    cliff = 1.1 * (1 - ss(0, .30, v)) + .20 - .9 * ss(-.24, -.05, dv) - .35 * np.exp(-(dv / .016) ** 2) + 1.05 * ss(-.004, .030, dv) + 1.1 * nz(s * .11, z * .035, 1, 174) + .55 * nz(s * .34, z * .12, 1, 175) + .22 * nz(s * 1.0, z * .5, 1, 176)
    # 坡：竖着的冲沟和山脊、一道道露出来的岩坎（坎上平一点、坎下往里吃进去），再叠碎起伏
    ledge = np.mod(z / 4.6 + .55 * nz(s * .10, 0 * s, 1, 194) + .3 * nz(s * .35, 0 * s, 1, 195), 1.0)
    slope = 8.2 * np.clip(1 - v, 0, 1.2) ** 1.15 + 1.5 * nz(s * .24, z * .045, 1, 177) + .55 * nz(s * .55, z * .30, 1, 178) + o_crag(s, z) * 1.25 * (ss(0, .16, ledge) * (1 - .75 * ss(.16, 1.0, ledge)) - .25)
    return (cliff * (1 - b) + slope * b) * (1 - ss(.94, 1.0, v)) - .25 * ss(.94, 1.0, v)


def o_crag(s, z):
    """坡上哪儿露岩（0–1）：成片，顺着岩坎横着走，沟里多、脊上少；坡顶一两米和坡脚都是土。"""
    s, z = np.asarray(s, float), np.asarray(z, float)
    n = nz(s * .26, z * .17, 1, 196) + .55 * nz(s * .62, z * .46, 1, 197)
    return ss(.02, .26, n) * ss(.5, 2.0, z) * (1 - ss(OTOP - 2.6, OTOP - 1.2, z))


def oto_wall():
    if "wall" not in OFF:
        OFF["wall"] = Wall(o_on, o_nm, o_top, o_off, O_L, lambda x, y: 0.0)
        s = np.linspace(0, O_L, 200)[:-1]
        OFF["foot"] = OFF["wall"].at(s, 0 * s - .0)[:, :2]
        B4 = (-OX2, OX2, OY0, OY1, .25)
        OFF["U"] = BA.Field(lambda Q: ribbon_sdf(Q, OSTREAM, 5.4) + .25 * nz(Q[:, 0], Q[:, 1], .6, 179), *B4)

        def hard(Q):
            d = np.minimum(sdf(Q, OPLAT), sdf(Q, rect(O_TEA[0] - 5.6, O_TEA[0] + 6.0, O_TEA[1] - 5.6, O_TEA[1] + 4.6)))
            for P, w in O_PATHS:
                d = np.minimum(d, BA.line_dist(Q, trail(P, .8)) - w / 2 + .12 * nz(Q[:, 0], Q[:, 1], .9, 180))
            return np.minimum(d, sdf(Q, rect(14.6, 21.4, -33.8, -28.0)))
        OFF["D"] = BA.Field(hard, *B4)
    return OFF["wall"]


def oto_z(x, y):
    """台地面高（谷口以外）。溪床挖下去一米三。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    oto_wall()
    u, d = OFF["U"](x, y), OFF["D"](x, y)
    z = OTOP + ss(.2, 2.4, d) * (.10 + .22 * nz(x, y, .12, 181) + .07 * nz(x, y, .5, 182))
    return np.where(u < .8, z - 1.55 * (1 - ss(-1.0, .8, u)) * (1 - ss(28.6, 31.2, y)), z)               # 溪床到场地边上抬平，接得住外面的地


def oto_plan():
    if "plan" in OFF:
        return OFF["plan"]
    g, L = np.random.default_rng(1701), []
    def add(q, w, z1, z0=None, kind=THREAD, dense=.7, cut=.4, spread=1.3, sway=.15, **k):
        L.append(dict(q=float(q), w=float(w), z1=float(z1), z0=z0, kind=kind, dense=dense, cut=cut, spread=spread, sway=sway, **k))
    add(O_MAIN, 5.0, OTOP - .95, kind=MAIN_, spread=1.42, sway=0, dense=1, cut=0)
    add(O_MAIN - 3.6, 2.4, OTOP * .52, kind=VEIL, dense=.9, spread=1.5, sway=0)
    add(O_MAIN + 3.7, 2.6, OTOP * .58, kind=VEIL, dense=.9, spread=1.5, sway=0)
    # 左边两股长的，从崖口下五六米的石缝里出来；右边暗壁上两三道细的
    for dq, w, z, sp in ((-7.4, .60, 18.6, 1.8), (-8.6, .34, 17.4, 1.6), (7.9, .36, 16.6, 1.6), (12.6, .70, 18.0, 1.6), (13.7, .30, 17.2, 1.4)):
        add(O_MAIN + dq, w, z, dense=1, cut=0, spread=sp, sway=.02)
    for dq, w, z, k in ((-7.9, 2.4, 18.0, .8), (-4.0, 2.0, 15.0, .6), (4.1, 1.8, 15.6, .6), (8.3, 1.5, 16.4, .6), (12.8, 2.6, 17.4, .85), (17.6, .9, 15.6, .5), (21.0, .7, 14.4, .4)):      # 水丝
        add(O_MAIN + dq, w, z, dense=k, cut=.5, spread=1.12, sway=0)
    for dq, w, z in ((-8.0, 2.0, 9.0), (12.6, 2.2, 8.0)):
        add(O_MAIN + dq, w, z, kind=VEIL, dense=.55, spread=1.4, sway=0)
    for d, w, z in ((0, 9.0, 6.0), (.4, 7.4, 4.0), (-.6, 6.4, 2.8)):                      # 脚下翻起来的白沫
        add(O_MAIN + d, w, z, kind=VEIL, dense=1.0, spread=1.25, sway=0, puff=True)
    for i in range(9):                                                               # 零星渗水
        q = O_MAIN + g.uniform(6, 30)
        add(q, g.uniform(.3, .7), float(o_line(q, int(g.integers(2)))), dense=g.uniform(.3, .6), cut=g.uniform(.4, .9), spread=1.3, sway=0)
    OFF["plan"] = L
    OFF["pq"] = np.array([(d["q"], d["w"] * max(1, d["spread"]) * .5 + d["sway"] * .5, d["z1"], d["z0"] or 0.0, d["kind"]) for d in L])
    return L


def oto_bare(s, z):
    oto_plan()
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float))
    d = np.full(s.shape, 9.0)
    for q, w, z1, z0, k in OFF["pq"]:
        if k != VEIL:
            d = np.minimum(d, np.maximum(np.abs(s - q) - (w * .60 + .5 if k == MAIN_ else w * 1.1), (z - z1) * .8))
    wet = 1 - ss(-.02, .60, d + .45 * nz(s * .7, z * .5, 1, 183))
    east = (1 - o_bank(s)) * ss(.70, .52, z / OTOP) * ss(.30, .05, nz(s * .16, z * .10, 1, 184) + .3 * nz(s * .5, z * .3, 1, 193))               # 右壁下半截是背阴的黑岩
    return np.maximum(wet, .9 * east * (np.mod(s, O_L) > O_MAIN))


def oto_dry(s, z, r):
    T = OFF["pq"]
    k = np.where(T[:, 4] == VEIL, -.5, .12)
    return not np.any((np.abs(T[:, 0] - s) < T[:, 1] + k + r) & (T[:, 2] > z - .15)) and float(oto_bare(s, z)) < .45


def oto_cliff(coll):
    a, W = Asm("CLIFF_otodome", 1702), oto_wall()
    r = a.rng
    oto_plan()
    ns = int(O_L / .50)
    s = np.linspace(0, O_L, ns + 1)[:-1]
    ln = o_line(s, 1)
    rows = [(-3.6, 0), (-1.4, 0), (-.3, 0)] + [(q, 1) for q in np.linspace(.02, .985, 27)] + [(1.0, 1), (1.012, 1), (1.03, 1)]
    H = W.H(s)
    zs = [np.full(ns, q) if k == 0 else q * ln for q, k in rows] + [ln * 1.03 + (H - ln * 1.03) * q for q in np.linspace(0, 1, 15)[1:]]
    nk = len(zs)
    G = np.array([W.at(s, z) for z in zs])
    OFF["rim"] = G[-1]
    V = G.reshape(-1, 3)
    inner = np.repeat([3 <= j < 27 or 32 < j < nk - 1 for j in range(nk)], ns)
    V[:, :2] += r.normal(0, .07, (len(V), 2)) * inner[:, None]
    F = []
    for j in range(nk - 1):
        for i in range(ns):
            i1 = (i + 1) % ns
            q = (j * ns + i, j * ns + i1, (j + 1) * ns + i1, (j + 1) * ns + i)
            F += [(q[0], q[2], q[1]), (q[0], q[3], q[2])] if (i + j) % 2 else [(q[0], q[3], q[1]), (q[1], q[3], q[2])]
    T_ = np.array(F)
    S_ = np.tile(s, nk)
    fn = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]])
    if (fn[:, :2] * o_nm(S_[T_[:, 0]])).sum(1).mean() < 0:
        F = [f[::-1] for f in F]
        T_ = np.array(F)
    N, z = BA.area_normals(V, F), V[:, 2]
    dv = (z - o_line(S_, 1)) / OTOP
    wet, b = oto_bare(S_, z), o_bank(S_)
    crag = o_crag(S_, z) * ss(.45, .8, b)
    moss = np.clip(1 - 1.15 * wet - 1.05 * crag - .8 * (1 - b) * ss(.14, .36, .5 * nz(S_ * .2, z * .25, 1, 185) + .35 * nz(S_ * .8, z * .8, 1, 186)), 0, 1) * (z > -.5)
    n1, n2 = nz(S_ * .5, z * .5, 1, 187), nz(S_ * 1.6, z * 1.6, 1, 188)
    rock = mix(mix("#4A5053", "#62665F", np.clip(.5 + 1.3 * n1, 0, 1)), "#363C40", np.clip(n2 * 1.4, 0, .5)) * (1 - .42 * wet)[:, None] * (1 - .5 * np.exp(-(dv / .016) ** 2))[:, None]
    dry_ = mix(mix("#7B7565", "#948B76", np.clip(.5 + 1.2 * n1, 0, 1)), "#5C5A50", np.clip(n2 * 1.6, 0, .7))                   # 坡上晒着的岩石和土：褐灰，坎下发暗
    rock = mix(rock, dry_ * (1 - .30 * ss(.1, .6, nz(S_ * 1.1, z * .25, 1, 198)))[:, None], .85 * crag * (1 - wet))
    rock = mix(rock, "#42572F", np.clip((.5 * np.clip(1 - 1.3 * wet, 0, 1) + .25 * ss(.05, .4, n2)) * (1 - .55 * crag), 0, 1))
    rock = np.where((z < -.5)[:, None], K.srgb("#25454A"), rock)
    green = mix(mix("#40602E", "#6A873D", np.clip(.42 + 1.4 * n1, 0, 1)), "#2E4A26", np.clip(n2 * 1.9, 0, .7))
    green = mix(green, mix("#8C8E50", "#A39C5E", np.clip(.5 + n2, 0, 1)), .62 * ss(.55, .9, b) * ss(-.15, .35, n1 + .5 * n2))                 # 护坡上的草晒得发黄
    ar = np.linalg.norm(np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]), axis=1) * (V[T_][:, :, 2].min(1) > 0)
    who = np.where(moss[T_].mean(1) > .5, "moss", np.where((dv[T_].mean(1) > -.02) | (crag[T_].mean(1) > .45), "lava", "conglo"))
    print("   崖面：草木和苔 %.0f%%" % (100 * ar[(who == "moss") | (who == "grass")].sum() / ar.sum()), flush=True)
    col = mix(rock, green, .60 * ss(.30, .55, moss))
    for q in ("moss", "grass", "lava", "conglo"):
        t = T_[who == q]
        if not len(t):
            continue
        u, inv = np.unique(t, return_inverse=True)
        P = V[u]
        f = [tuple(int(i) for i in w) for w in inv.reshape(-1, 3)]
        uu = S_[u].copy()
        uv = np.array([(uu[i], P[i, 2]) for w in f for i in w])
        for k in range(0, len(uv), 3):                                              # 绕回起点的那一列
            if np.ptp(uv[k:k + 3, 0]) > O_L / 2:
                uv[k:k + 3, 0] = np.where(uv[k:k + 3, 0] < O_L / 2, uv[k:k + 3, 0] + O_L, uv[k:k + 3, 0])
        a.paint(K.Piece(P, f, None, uv), (green if q in ("moss", "grass") else col)[u], q, smooth=True, nrm=N[u], occ=.7)
    for i in range(3):                                                               # 岩层线上的石坎、熔岩断块
        q = 0.0
        while q < O_L:
            z_ = float(o_line(q, i))
            if float(o_bank(q)) < .3 and abs(q - O_MAIN) > 4.6 and float(oto_bare(q, z_ - .5)) > .35 and r.random() < .7:
                slab(a, W, q, z_ + .12, r.uniform(.9, 2.8))
            q += r.uniform(1.0, 2.6)
    for _ in range(150):
        q, z_ = r.uniform(0, O_L), r.uniform(.3, 15)
        if float(o_bank(q)) < .25 and abs(q - O_MAIN) > 4 and r.random() < float(oto_bare(q, z_)):
            p, n_ = W.at(q, z_, -.10), W.nm(q)
            k = r.uniform(.35, 1.1)
            stone_at(a, p[0], p[1], p[2] - .4 * k, (k * 1.3, k * .8, k * .8), moss=.5, base=["#444A4A", "#4F514B", "#3D4345"][int(r.integers(3))], yaw=math.atan2(n_[1], n_[0]) + pi / 2, wet=.6, near=9)
    a.close(coll, occ=1.3)
    return oto_bank(coll)


def oto_bank(coll):
    """左脚下的石砌挡墙：贴着水边弯过来，挨着瀑布收高。错缝砌的毛石，缝里长苔和小蕨，隔两米多一个排水孔，孔下拖一道锈色和青苔的水渍，水线以下发黑；压顶石上也长苔。墙后填土接上斜坡。"""
    a, W = Asm("WALL_otodome", 1714), oto_wall()
    r = a.rng
    q0, q1 = o_near(-20.6, -9), o_near(-12.2, 14.8)
    n = 90
    qs = np.linspace(q0, q1, n)
    top = 1.15 + 3.3 * ss(.55, 1.0, np.linspace(0, 1, n)) + .10 * nz(np.linspace(0, 4, n), 0 * qs, 1, 199)
    P = W.at(qs, 0 * qs, 1.05)[:, :2]                                                            # 墙面线，先抹平斜坡脚的起伏
    for _ in range(30):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    back = -W.nm(q1)                                                                             # 挨着瀑布的那一头折回去，插进坡里收口
    P, top, qs = np.vstack([P, [P[-1] + back * k for k in (.5, 1.1, 1.8, 2.6)]]), np.r_[top, [top[-1]] * 4], np.r_[qs, [q1] * 4]
    n += 4
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = lambda u: np.array([np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])])
    tp = lambda u: float(np.interp(u, L, top))
    side = lambda d: np.array([d[1], -d[0]])
    sgn = np.sign(side(P[46] - P[44]) @ W.nm(float(qs[45])))
    def nm(u):
        return sgn * side(unit(at(min(u + .25, L[-1])) - at(max(u - .25, 0))))
    holes = np.arange(1.6, L[-1] - 3.4, 2.35)
    batter = .10                                                                                 # 往后收分
    for i in range(n - 1):                                                                       # 石头后面的暗底、墙顶到斜坡的填土
        f = [np.array([*(P[k] - nm(L[k]) * (.13 + batter * z)), z]) for k in (i, i + 1) for z in (-2.7, top[k] - .02)]
        quad(a, [f[0], f[2], f[3], f[1]], [*nm(L[i]), 0], "rock", "#34372F", 0)
    m_ = n - 4                                                                                   # 墙后的填土：从墙顶平着接到坡上，长满草
    rows = []
    for k in range(5):
        t = k / 4
        e = np.array([(1 - t) * np.array([*(P[i] - nm(L[i]) * (.20 + batter * top[i])), top[i] - .03]) + t * W.at(qs[i], top[i] + .75, -.45) for i in range(m_)])
        e[:, 2] += .12 * math.sin(pi * t) + .10 * nz(e[:, 0] * 1.1, e[:, 1] * 1.1, 1, 205) * (0 < k < 4)
        rows.append(e)
    V = np.concatenate(rows)
    F = [(k * m_ + i, k * m_ + i + 1, (k + 1) * m_ + i + 1, (k + 1) * m_ + i) for k in range(4) for i in range(m_ - 1)]
    if np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])[2] < 0:
        F = [f[::-1] for f in F]
    a.paint(K.Piece(V, F, None, np.array([V[i][:2] for f in F for i in f])), mix(np.tile(K.srgb("#4C6832"), (len(V), 1)), "#71893F", np.clip(.45 + 1.2 * nz(V[:, 0], V[:, 1], .8, 206), 0, 1)), "moss", smooth=True, nrm=BA.area_normals(V, F), occ=.7)
    row, z = 0, -.62
    while z < 4.6:
        h = r.uniform(.30, .44)
        u = -.3 * (row % 2)
        while u < L[-1] - .1:
            w = r.uniform(.42, .95)
            m = u + w / 2
            if 0 < m < L[-1] and z + .11 < tp(m):
                hh = min(h, tp(m) - z)
                o, c = nm(m), at(m)
                y = r.uniform(-.02, .05)
                with a.at((*(c - o * batter * (z + hh / 2)), z + hh / 2), yaw=math.atan2(o[1], o[0]) + pi / 2):
                    p = SH.block(r, w - .035, .34, hh - .035, .045, .014).move(0, .10 - y, 0)
                    V = p.V
                    N = BA.area_normals(V, p.F)
                    base = K.srgb(["#7E7B72", "#8B877A", "#716F69", "#96907F", "#6A6B68"][int(r.integers(5))]) * r.normal(1, .05)
                    zz, uu = V[:, 2] + z + hh / 2, V[:, 0] + m
                    k = np.tile(base, (len(V), 1)) * (1 - .52 * (1 - ss(.02, .50, zz + .10 * nz(uu * 1.3, 0 * uu, 1, 200))))[:, None]                # 水线一带发黑
                    dh = np.min(np.abs(uu[:, None] - holes[None]), 1)
                    st = (1 - ss(.05, .26, dh + .05 * nz(uu * 3, zz * 2, 1, 201))) * (zz < .98) * (1 - .5 * ss(.6, -.4, zz))                         # 排水孔下的水渍
                    k = mix(k, "#3E4431", .72 * st)
                    k = mix(k, "#6E4A30", .45 * st * (1 - ss(.0, .10, dh)))
                    g_ = np.clip(.80 * ss(.35, .9, N[:, 2]) + .75 * ss(.02, .32, nz(uu * .8, zz * .9, 1, 202) + .25 * ss(.6, 0, zz)) + .5 * ss(.35, .0, np.interp(uu, L, top) - zz), 0, .86)
                    k = mix(k, mix("#4E6B31", "#7C9746", np.clip(.5 + nz(uu * 2, zz * 2, 1, 203), 0, 1)), g_ * (.45 + .55 * (zz > -.1)))
                    a.paint(p.box_uv(r), k, "rock", smooth=False, occ=.9)
            u += w
        z += h
        row += 1
    u = 0.0
    while u < L[-1] - .3:                                                                        # 压顶石
        w = r.uniform(.7, 1.25)
        m = min(u + w / 2, L[-1] - .1)
        o, c = nm(m), at(m)
        with a.at((*(c - o * (batter * tp(m) + .02)), tp(m) + .02), yaw=math.atan2(o[1], o[0]) + pi / 2):
            sl = (tp(min(m + .3, L[-1])) - tp(max(m - .3, 0))) / .6
            p = SH.block(r, w - .03, .52, .16, .035, .012).turn(0, -math.atan(sl) * (1 if np.array([-o[1], o[0]]) @ (at(min(m + .2, L[-1])) - at(max(m - .2, 0))) > 0 else -1), 0).move(0, .10, 0)
            N = BA.area_normals(p.V, p.F)
            a.paint(p.box_uv(r), mix(np.tile(K.srgb(["#8E897B", "#9A9484", "#7F7C72"][int(r.integers(3))]), (len(p.V), 1)), "#667F3A", .75 * ss(.2, .8, N[:, 2]) * r.uniform(.4, 1)), "rock", occ=.8)
        u += w
    for u in holes:                                                                              # 排水孔：陶管伸出来一点，里头是黑的，孔沿滴水长苔
        z = min(1.0, tp(u) - .35)
        o, c = nm(u), at(u)
        with a.at((*(c - o * batter * z), z), yaw=math.atan2(o[1], o[0]) + pi / 2):
            a.put(K.lathe([(.055, 0), (.075, 0), (.075, .22)], 12).turn(-pi / 2, 0, 0).turn(0, 0, pi).move(0, -.20, 0), "rock", "#7A6456", .03, smooth=True)
            a.put(K.Piece([(.058 * cos(t), -.17, .058 * sin(t)) for t in np.arange(10) * TAU / 10], [tuple(range(10)), tuple(range(9, -1, -1))]).box_uv(), "tone", "#14150F", 0, occ=0)
            BA.puff(a, (0, -.10, -.10), (.13, .08, .10), "#4E6B31", 7, 2, .2, "moss", k0=.6, lo=-1.2)
            tresses(a, (0, -.12, -.06), A3(0, -1, 0), 6, (.2, .5), G3)
    pts = []
    for _ in range(46):                                                                          # 石缝里的蕨和草
        u = r.uniform(.3, L[-1] - .3)
        z = r.uniform(.45, tp(u) + .02)
        o, c = nm(u), at(u)
        p = np.array([*(c - o * (batter * z - .04)), z])
        if r.random() < .55:
            pts.append((*p, r.uniform(.45, .9)))
        else:
            tresses(a, p, np.array([*o, 0.0]), 6, (.25, .7), G3)
    fern(a, pts, .50)
    for u0, u1 in zip(np.linspace(0, L[-1], 14)[:-1], np.linspace(0, L[-1], 14)[1:]):
        m = (u0 + u1) / 2
        o, c = nm(m), at(m)
        solid(a, coll, "bank", (*(c - o * .75), tp(m) / 2 - .8), (u1 - u0 + .3, 1.5, tp(m) + 1.6), math.atan2(o[1], o[0]) + pi / 2)
    return a.close(coll, occ=.7)


def quad(a, P, n, mat, col, j=.03, **k):
    """一片四边形，朝向 n。"""
    P = np.array(P, float)
    if np.cross(P[1] - P[0], P[2] - P[0]) @ np.asarray(n, float) < 0:
        P = P[::-1]
    a.put(K.Piece(P, [(0, 1, 2, 3)]).box_uv(a.rng), mat, col, j, **k)


def oto_ground(coll):
    """谷口四周的台地（溪床在里头）和潭底。"""
    a, W = Asm("GROUND_otodome", 1703), oto_wall()
    r, f = a.rng, OFF
    rim_ = f["rim"]
    hole = rim_[:, :2]
    outer = rect(-OX2, OX2, OY0, OY1, 2.4)
    lines = [q for c in (.8, .2, -.6) for q in f["U"].contour(c, 1.0)] + f["D"].contour(.0, .9)
    keep = []
    for P, c in lines:
        keep += BA.runs(P, sdf(P, hole) > .5, c)
    G = BA.jitter_grid(r, -OX2, OX2, OY0, OY1, 2.4)

    def top(G):
        P2, tris = plate_mesh(outer, [BA.ccw(hole)], keep, G, .22)
        V = np.column_stack([P2, oto_z(*P2.T)])
        e = np.array([np.argmin(((rim_[:, :2] - q) ** 2).sum(1)) for q in P2])
        near = np.hypot(*(rim_[e, :2] - P2).T) < .03
        V[near, 2] = rim_[e[near], 2]
        return V, tris
    V, tris = top(G)
    S1, path_, _, _ = snap(V[:, :2], tris, f["D"], lock=(sdf(V[:, :2], hole) < .3) | (f["U"](*V[:, :2].T) < .9), relax=0)
    VS = np.column_stack([S1, V[:, 2]])

    def who(c, n):
        u = f["U"](*c[:, :2].T)
        return np.where(u < .3, "gravel:bed", np.where(path_, "earth", "grass")).astype("<U12")

    def grass(V, N):
        x, y = V[:, 0], V[:, 1]
        n1, n2 = nz(x, y, .15, 189), nz(x, y, .7, 190)
        c = mix("#4F9029", "#63A636", np.clip(.5 + 1.2 * n1, 0, 1))
        return mix(mix(c, "#84804C", .45 * ss(.05, .5, n2 + .3 * n1)), "#87904E", .5 * (1 - ss(0, .5, f["D"](x, y))))
    lay(a, VS, tris, who, {"grass": grass, "earth": lambda V, N: mix("#A3957C", "#B8AA8F", np.clip(.5 + nz(V[:, 0], V[:, 1], .4, 136), 0, 1)), "gravel:bed": lambda V, N: mix("#5F645A", "#7C7B6A", np.clip(.5 + nz(V[:, 0], V[:, 1], .8, 134), 0, 1))}, occ=.6)
    # 台地和潭底照这件自己的面走（页面 sights.js 的 bed）；另给场地边上一圈窄条，m5_fuji.py 的 rim 靠它知道外面的地要接多高
    ring = np.vstack([outer, outer[:1]])
    c = ring * [1 - 1.0 / OX2, 1 - 1.0 / 34.0]
    zr, zc = oto_z(*ring.T), oto_z(*c.T)
    walkmesh(coll, "edge", [[(*ring[i], zr[i]), (*ring[i + 1], zr[i + 1]), (*c[i + 1], zc[i + 1]), (*c[i], zc[i])] for i in range(len(ring) - 1)])
    # 潭底：往当中深下去三米
    foot = W.at(np.linspace(0, O_L, 90)[:-1], np.full(89, -1.4), -.5)[:, :2]
    P2, tr = plate_mesh(BA.ccw(foot), (), (), BA.jitter_grid(r, -24, 26, -24, 18, 1.8), .2)
    d = -sdf(P2, foot)
    V = np.column_stack([P2, -.95 - 2.2 * ss(0, 7, d) + .25 * nz(*P2.T, .3, 191) * ss(0, 2, d)])
    lay(a, V, tr, lambda c, n: np.full(len(c), "gravel:bed", "<U12"), {"gravel:bed": lambda V, N: mix(mix("#4C5C50", "#5F6A5A", np.clip(.5 + nz(V[:, 0], V[:, 1], .6, 192), 0, 1)), mix("#1E4F4C", "#123A44", ss(-2.0, -3.1, V[:, 2])), ss(-1.1, -2.2, V[:, 2]))}, occ=.6)
    f["water"] = W.at(np.linspace(0, O_L, 121)[:-1], np.zeros(120), -.35)[:, :2]
    return walkable(a.close(coll, occ=1.4), OTOP + 9)


def oto_falls(coll, mat, wmat):
    g, W = np.random.default_rng(1704), oto_wall()
    L, hm = oto_plan(), Asm("TMP", 1)
    G = new_sheet()
    for d in [d for d in L if d["kind"] == VEIL and not d.get("puff")]:
        fall_strip(W, G, g, d["q"], d["w"], d["z1"], None, VEIL, d["dense"], .3, d["spread"], d["sway"], .50, .9)
    close_sheet(G, coll, mat, "veil", "thin")
    G = new_sheet()                                                                    # 水柱叠三层：里面一整幅，外面两股往前鼓，侧着看才有厚度
    m = L[0]
    fall_strip(W, G, g, m["q"], m["w"], m["z1"], None, MAIN_, 1, 0, m["spread"], 0, .30, .45, crest=1.3)
    fall_strip(W, G, g, m["q"] + .35, m["w"] * .62, m["z1"] - .15, None, MAIN_, 1, 0, 1.45, 0, .72, .45)
    fall_strip(W, G, g, m["q"] - 1.1, m["w"] * .30, m["z1"] - .6, None, MAIN_, 1, 0, 1.7, .05, .98, .45)
    F_ = close_sheet(G, coll, mat, "main", "main")
    G = new_sheet()
    for i, d in enumerate(d for d in L if d.get("puff")):
        fall_strip(W, G, g, d["q"], d["w"], d["z1"], None, VEIL, d["dense"], 1, d["spread"], 0, 1.15 + .30 * i, .9)
    close_sheet(G, coll, mat, "main_foam", "thin")
    G = new_sheet()
    for d in sorted((d for d in L if d["kind"] == THREAD), key=lambda d: d["cut"] == 0):
        fall_strip(W, G, g, d["q"], d["w"], d["z1"], None, THREAD, d["dense"], d["cut"], d["spread"], d["sway"], .20 if d["cut"] == 0 else .10, .5)
    close_sheet(G, coll, mat, "side", "thin")
    G = new_sheet()
    for P, w, z, drop, dense in (([(-6.6, 27.0), (-7.0, 24.0), (-5.9, 21.0)], 2.6, OTOP - .72, .10, .75), ([(-5.5, 20.6), (-5.2, 18.6), (-5.0, 16.9)], 3.6, OTOP - .74, .16, .9), ([(-3.6, 23.0), (-4.3, 20.4), (-4.0, 18.2)], 1.3, OTOP - .72, .08, .8)):
        rapid(G, g, P, w, z, dense, drop)
    close_sheet(G, coll, mat, "rapid", "rapid")
    p = F_.mean(0)
    mark(hm, coll, "splash", tuple(p), 0, w=4.5, h=float(m["z1"]))
    for dx, dy, h, r_ in ((0, -1.0, .8, 3.4), (-2.6, -2.4, .4, 2.6), (2.6, -2.2, .4, 2.6), (.3, -4.2, .3, 3.0), (-.6, -1.0, 3.6, 2.6)):
        mark(hm, coll, "mist", (float(p[0]) + dx, float(p[1]) + dy, h), 0, r=r_)
    surface(coll, wmat, "otodome_fuchi", BA.ccw(OFF["water"]), 0.0, "#2F8576", .42, 3.0, flow=(.4, -.5), pool="音止の滝")
    U2 = BA.ccw(np.vstack([OSTREAM + [2.6, 0], (OSTREAM - [2.6, 0])[::-1]]))
    U2[:, 1] = np.clip(U2[:, 1], float(W.at(O_MAIN, OTOP - 1)[1]) + .10, OY1 - 1.6)
    surface(coll, wmat, "otodome_ue", U2, OTOP - .78, "#5FA6A0", .40, .5, flow=(0, -1), pool="芝川")


def oto_green(coll):
    a, W = Asm("PLANTS_otodome", 1705), oto_wall()
    r, f = a.rng, OFF
    c, ix = cliff_clumps("otodome", 1710)
    main = lambda s: abs(s - O_MAIN) < 3.6
    ln = [lambda s, i=i: float(o_line(s, i)) for i in (1, 2, 0)]
    e0 = O_MAIN + 1
    green_wall(W, c, ix, r, 1.0, O_L - 1.0, oto_dry, ln, .50, lambda s: 1.0 if float(o_bank(s)) < .5 or abs((s - O_SOUTH + O_L / 2) % O_L - O_L / 2) < 22 else .0, foot=False, bough=8.0, keep=lambda s: main(s) or abs(s - o_near(-19.6, 7.0)) < 4.6 or abs((s - O_SOUTH + O_L / 2) % O_L - O_L / 2) < 13.5)
    s = 0.0
    while s < O_L:                                                                     # 观瀑台脚下的坡：只种矮的，不挡人往下看
        if abs((s - O_SOUTH + O_L / 2) % O_L - O_L / 2) < 13.5:
            c.put(ix[["fern2", "fern", "tress"][int(r.integers(3))]], *W.at(s, OTOP - r.uniform(1.8, 3.4), -.1), W.yaw(s), r.uniform(.7, 1.1))
        s += r.uniform(.9, 1.7)
    def rock(k, x, y, s, z=0.0):
        c.put(ix[k], x, y, z, r.uniform(-pi, pi), s)
        solid(a, coll, "rock", (x, y, z), (1.1 * s, .9 * s, 1.0 * s))
    # 西岸的坡：灌木成簇长在岩坎上沿和沟里，露岩处挂藤、长蕨，坡上嵌着大石；疏密跟着岩坎走，不均匀撒
    s0, s1 = o_near(-19.6, -11.5), o_near(-14.6, 13.2)
    got = []
    for _ in range(1500):
        q, z = r.uniform(s0, s1), r.uniform(1.8, OTOP - .8)
        if float(o_bank(q)) < .45 or not oto_dry(q, z - .8, .9):
            continue
        cr, wv = float(o_crag(q, z)), float(nz(q * .20, z * .14, 1, 204))
        k = "knot" if wv > .06 and cr < .5 else "vine" if cr > .55 and r.random() < .5 else "fern" if cr > .3 else "tress"
        if k == "knot":
            k, R_ = [("knot", 1.05), ("knot2", .8), ("knot3", 1.3)][int(r.integers(3))]
        else:
            R_ = dict(vine=.8, fern=.55, tress=.45)[k]
            if k == "vine" and r.random() < .4:
                k = "vine2"
        sc = r.uniform(.75, 1.3)
        if any(math.hypot(q - a_, (z - b_)) < (R_ * sc + c_) * (.62 if "knot" in k else .85) for a_, b_, c_ in got):
            continue
        got.append((q, z, R_ * sc))
        c.put(ix[k], *W.at(q, z, -.10 if "knot" in k else -.02), W.yaw(q) + r.normal(0, .25), sc)
    for _ in range(300):
        q, z = r.uniform(s0, s1), r.uniform(1.6, OTOP - 3)
        if float(o_crag(q, z)) < .55 or float(o_bank(q)) < .5 or any(math.hypot(q - a_, z - b_) < c_ + .7 for a_, b_, c_ in got) or not oto_dry(q, z, .9):
            continue
        sc = r.uniform(.7, 1.35)
        got.append((q, z, 1.0 * sc))
        c.put(ix[["rock", "rock2"][int(r.integers(2))]], *W.at(q, z, -.30 * sc), W.yaw(q) + r.uniform(-.5, .5), sc)
    # 潭边的落石，东南角水口的一堆
    for q in np.arange(0, O_L, 2.1):
        if abs(q - O_MAIN) < 3.4 or r.random() < .30:
            continue
        p = W.at(q, 0.0, r.uniform(1.5, 2.3) if s0 < q < s1 else r.uniform(.1, 1.0))                     # 西岸的让出石墙
        rock(["rock", "rock2", "rock3"][int(r.integers(3))], p[0], p[1], r.uniform(.6, 1.4), -.05)
    for x, y, s in ((20.6, -11.6, 1.5), (21.8, -13.8, 1.7), (19.4, -14.6, 1.3), (18.0, -10.2, 1.0), (22.4, -10.4, 1.4), (17.2, -13.2, .9)):
        rock("rock", x, y, s)
    # 溪上的石头
    for x, y, s in ((-8.4, 16.5, 1.5), (-1.5, 16.6, 1.5), (-8.2, 18.6, 1.1), (-1.6, 18.8, 1.1), (-6.4, 30.6, 1.5), (-8.6, 30.4, 1.4), (-4.4, 30.8, 1.4), (-10.2, 29.6, 1.1), (-2.4, 19.8, 1.1), (-8.6, 21.4, 1.2), (-7.4, 19.8, .8), (-4.6, 21.8, 1.0), (-9.6, 24.8, 1.2), (-4.2, 25.2, 1.1), (-6.0, 24.8, .7), (-9.0, 28.0, 1.2), (-3.4, 28.4, 1.2), (-7.0, 29.4, .8), (-4.9, 18.4, .5)):
        c.put(ix["rock" if s > 1 else "rock2"], x, y, OTOP - .72, r.uniform(-pi, pi), s)
    n = 0
    for _ in range(3000):                                                              # 台地上的矮木
        if n > 120:
            break
        x, y = r.uniform(-30.5, 30.5), r.uniform(-34.5, 31)
        e, d, u = float(sdf(arr2(x, y), ORIM)[0]), float(f["D"](x, y)), float(f["U"](x, y))
        if e < .8 or d < .9 or u < .5 or r.random() > .22 + math.exp(-e / 4) + .6 * (y > 16) or any(math.hypot(x - q[0], y - q[1]) < 1.0 for q in c.at if q[2] > 20):
            continue
        n += 1
        c.put(ix[["mound", "mound2", "mound2", "fern"][int(r.integers(4))]], x, y, float(oto_z(x, y)) - .05, r.uniform(-pi, pi), r.uniform(.65, 1.35))
    c.close(coll, at=(0, 0, -5))
    tp = []
    while len(tp) < 150:
        x, y = r.uniform(-31, 31), r.uniform(-35, 31)
        if sdf(arr2(x, y), ORIM)[0] < .4 or f["D"](x, y) < .15 or f["U"](x, y) < .5:
            continue
        tp.append((x, y, float(oto_z(x, y)), r.uniform(.9, 2.0)))
    BA.tufts(a, tp, .28, ("#52922E", "#66A83A", "#82BC4A"), 7)
    return a.close(coll, occ=.8)


def steel_rail(a, coll, P, zf, h=1.05, step=1.8, col="#4E4038", tag="rail"):
    """深褐色钢栏杆：方立柱、三道横管，柱脚一块钢板带四颗螺栓。"""
    r = a.rng
    Q = BA.resample(np.asarray(P, float), step, False)
    zz = [float(zf(*q)) for q in Q]
    for q, w in zip(Q, zz):
        PG.bar(a, r, (*q, w - .05), (*q, w + h), .07, .07, [col], "iron", up=(0, -1, 0), lite=True)
        a.b(q[0] - .10, q[0] + .10, q[1] - .10, q[1] + .10, w, w + .015, col, "iron")
    for i in range(len(Q) - 1):
        p, q = A3(*Q[i], zz[i]), A3(*Q[i + 1], zz[i + 1])
        for v, t in ((h, .038), (h * .66, .020), (h * .34, .020)):
            a.put(K.tube([p + UP * v, q + UP * v], t, 6, caps=False), "iron", col, 0, smooth=True)
        m, d = (p + q) / 2, q - p
        solid(a, coll, tag, (m[0], m[1], m[2] + h / 2), (float(np.hypot(*d[:2])), .10, h + .3), math.atan2(d[1], d[0]))


def lamp_post(a, coll, x, y, z, h=2.6, reach=6.5, col="#4A3F36"):
    r = a.rng
    PG.bar(a, r, (x, y, z - .4), (x, y, z + h), .10, .10, [col], "wood", up=(0, -1, 0), bevel=.012)
    a.put(K.lathe([(.12, 0), (.14, .06), (.14, .42), (.12, .48)], 8).move(x, y, z + h - .05), "lamp", "#F4E7C6", .01, smooth=True)
    a.put(K.lathe([(.005, .02), (.18, 0), (.18, .03), (.005, .145)], 8).move(x, y, z + h + .41), "iron", "#3B3632", 0)
    mark(a, coll, "lantern", (x, y, z + h + .18), 0, r=reach)
    solid(a, coll, "lamp", (x, y, z + h / 2), (.14, .14, h + .2))


def info_board(a, coll, x, y, z, yaw, title, lines=5, w=1.5, h=.9, pic=None):
    """带小檐的说明牌：标题、几行小字（一道道短线）、一小幅示意图。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        for s in SIDES:
            PG.bar(a, r, (s * (w / 2 - .08), .02, -.35), (s * (w / 2 - .08), .02, .85 + h), .09, .09, ["#5E4A3A"], "wood", up=(0, -1, 0), bevel=.01)
        a.B(-w / 2, w / 2, -.04, .02, .80, .80 + h, "#EDE4CC", "wood", b=.015)
        for v in (.78, .82 + h):
            PG.bar(a, r, (-w / 2 - .04, -.01, v), (w / 2 + .04, -.01, v), .08, .05, ["#6B5240"], "wood", lite=True)
        for s in SIDES:
            quad(a, [(-w / 2 - .18, s * .26, .93 + h), (w / 2 + .18, s * .26, .93 + h), (w / 2 + .18, 0, 1.08 + h), (-w / 2 - .18, 0, 1.08 + h)], (0, s * .3, 1), "wood", "#5E4A3A")
            quad(a, [(-w / 2 - .18, s * .26, .90 + h), (w / 2 + .18, s * .26, .90 + h), (w / 2 + .18, 0, 1.05 + h), (-w / 2 - .18, 0, 1.05 + h)], (0, -s * .3, -1), "wood", "#4A3A2E")
        words(a, title, (0, .80 + h - .15), .15, "#2B2624", y=-.046)
        x0 = -w / 2 + .1 if pic is None else -.02
        for i in range(lines):
            v = .80 + h - .32 - i * (h - .42) / max(1, lines - 1)
            a.b(x0, w / 2 - .1 - (.3 * r.random() if i == lines - 1 else 0), -.046, -.041, v - .011, v + .011, "#6F6759", "tone")
        if pic:
            a.b(-w / 2 + .09, -.10, -.046, -.041, .88, .80 + h - .26, pic, "tone")
            a.b(-w / 2 + .30, -w / 2 + .40, -.050, -.045, .94, .80 + h - .34, "#F2F7F7", "tone")
        solid(a, coll, "board", (0, 0, .95), (w, .16, 1.9))


def oto_works(coll):
    """观瀑台：石板铺地、钢栏杆、投币望远镜、名碑、说明牌、长凳、灯，边上一间卖冰淇淋和茶的小木亭。"""
    a = Asm("WORKS_otodome", 1706)
    r = a.rng
    zt = lambda x, y: float(oto_z(x, y))
    Z = OTOP + .06
    lo, hi = OPLAT.min(0), OPLAT.max(0)
    # 台面：石板，靠谷一侧挑出去半米多，底下是混凝土挡墙
    e = np.linspace(lo[0], hi[0], 17)
    for i in range(16):
        v = np.r_[lo[1], np.sort(lo[1] + (hi[1] - lo[1]) * (np.arange(1, 4) / 4 + r.uniform(-.05, .05, 3))), hi[1] + 1.2]
        for j in range(4):
            BA.prism(a, r, rect(e[i] + .012, e[i + 1] - .012, v[j] + .012, v[j + 1] - .012), Z, .10, side=False, bevel=.02, base=PG.GRANITE[int(r.integers(5))], tilt=.003, mat="step")
    y1 = hi[1] + 1.2
    a.b(lo[0], hi[0], y1 - .25, y1 + .02, Z - .55, Z - .02, "#A29C8E", "step")
    for x in np.arange(lo[0] + 1, hi[0], 2.75):
        a.b(x - .16, x + .16, y1 - 1.0, y1 - .02, Z - .95, Z - .40, "#8F897C", "step")
    a.b(lo[0], hi[0], lo[1] + .02, y1 - .24, Z - .30, Z - .07, "#8B867A", "step", skip="t")
    deck(a, coll, "platform", [[(lo[0], lo[1], Z), (hi[0], lo[1], Z)], [(lo[0], y1, Z), (hi[0], y1, Z)]])
    steel_rail(a, coll, [(lo[0] + .1, lo[1] + 2.2), (lo[0] + .1, y1 - .12), (hi[0] - .1, y1 - .12), (hi[0] - .1, lo[1] + 3.4)], lambda x, y: Z)
    # 栏杆外侧挂的木牌
    with a.at((4.6, y1 - .20, Z + .40)):
        a.B(-.85, .85, -.03, .02, 0, .32, "#C9A878", "wood", b=.012)
        words(a, "音止の滝", (0, .16), .22, "#2B2624", y=-.036)
    for x in (-8.4, 7.4):                                                             # 投币望远镜
        a.put(K.lathe([(.26, 0), (.26, .04), (.07, .10), (.06, .95), (.09, 1.0)], 12).move(x, y1 - .75, Z), "iron", "#56707A", .02, smooth=True)
        with a.at((x, y1 - .75, Z + 1.18)):
            a.B(-.13, .13, -.20, .20, -.14, .14, "#6B8791", "iron", b=.04)
            for s in SIDES:
                a.put(K.lathe([(.048, 0), (.055, .16), (.05, .17), (.001, .165)], 9).turn(-pi / 2, 0, 0).move(s * .065, .18, .02), "iron", "#3E4E55", 0, smooth=True)
                a.put(K.lathe([(.034, 0), (.030, .09), (.001, .085)], 8).turn(pi / 2, 0, 0).move(s * .065, -.19, .02), "iron", "#2E3A40", 0, smooth=True)
            a.b(-.05, .05, -.215, -.20, -.10, -.02, "#C9B26A", "iron")
        solid(a, coll, "scope", (x, y1 - .75, Z + .65), (.34, .44, 1.3))
    for x, yaw in ((-10.4, .0), (8.4, .0), (2.0, .0)):
        bench(a, coll, x, lo[1] + 1.5 if x != 2.0 else lo[1] + 1.4, Z, yaw)
    # 名碑
    with a.at((-15.4, -23.4, zt(-15.4, -23.4)), yaw=.35):
        a.put(stub(r, 2.0, 1.1, .6, .06, .02).move(0, 0, .0), "rock", "#8D8E88", .02)
        q = [(-.78, .25), (.74, .25), (.84, 1.1), (.60, 1.84), (-.06, 2.02), (-.66, 1.74), (-.88, .95)]
        V = [(x, y, z_) for y in (-.17, .17) for x, z_ in q]
        a.put(K.Piece(V, SH.orient(V, [tuple(range(7)), tuple(range(7, 14))] + [(j, (j + 1) % 7, 7 + (j + 1) % 7, 7 + j) for j in range(7)]), [0, 0] + [.6] * 7).box_uv(r), "rock", "#6F7577", 0)
        words(a, "音止の滝", (0, 1.14), .32, "#F1EFE4", y=-.178)
        solid(a, coll, "monument", (0, 0, 1.0), (1.9, .8, 2.2))
    info_board(a, coll, -9.0, -29.3, zt(-9.0, -29.3), 0, "音止の滝  曽我の伝説", 6, 1.7, 1.0, "#4F7A6B")
    info_board(a, coll, 5.8, -29.3, zt(5.8, -29.3), 0, "名勝 天然記念物", 5, 1.5, .9)
    signpost(a, coll, -6.4, -31.4, zt(-6.4, -31.4), [("白糸ノ滝", -1), ("音止の滝", 1), ("売店", 1)], 0, 2.4)
    for x, y in ((-12.7, -28.9), (11.6, -28.9), (-22.0, -29.2), (-26.6, -20.0), (-26.0, -5.0), (13.6, -30.6)):
        lamp_post(a, coll, x, y, zt(x, y))
    # 护坡边的木栏
    for P in ([(-22.6, -28.6), (-25.6, -23.6), (-26.4, -12.0), (-25.6, 1.0), (-23.2, 4.6)],):
        logs(a, coll, "fence", P, zt, .95, 1.9)
    kiosk(a, coll, (18.0, -30.9, zt(18.0, -30.9)), pi)
    return a.close(coll, occ=.7)


def kiosk(a, coll, at, yaw=0.0, word="滝見売店", w=2.3, d=1.55):
    """小木亭：四面坡铁皮顶，前面一扇翻起来的窗板、柜台、价目牌、冰淇淋灯箱。正面 −Y。"""
    r, TIM_ = a.rng, ["#8E7258", "#80664E", "#9B7E62"]
    with a.at(at, yaw=yaw):
        plinth(a, coll, w + .05, d + .05, .16, down=.6)
        for x in (-w, w):
            for y in (-d, d):
                PG.bar(a, r, (x, y, .14), (x, y, 2.55), .13, .13, TIMB, "wood", up=(0, -1, 0), bevel=.012)
        for y, yw, hw in ((d, pi, w), (-d, 0, w), (0, pi / 2, d), (0, -pi / 2, d)):
            c = (0, y, 0) if y else ((w if yw > 0 else -w), 0, 0)
            with a.at(c, yaw=yw):
                front = y == -d
                boards(a, r, -hw + .06, hw - .06, .16, 1.02 if front else 2.5, .0, TIM_, .2, both=False)
                if front:
                    boards(a, r, -hw + .06, hw - .06, 2.28, 2.5, .0, TIM_, .2)
                    a.put(K.Piece([(-hw, .75, 1.0), (hw, .75, 1.0), (hw, .75, 2.3), (-hw, .75, 2.3)], [(0, 1, 2, 3)]).box_uv(r), "lamp", "#D9C08E", 0)
                    for q in range(2):
                        PG.bar(a, r, (-hw + .15, .62, 1.35 + .42 * q), (hw - .15, .62, 1.35 + .42 * q), .26, .03, ["#B8966E"], "wood", lite=True)
                        boxes(a, -hw + .2, hw - .2, .62, 1.37 + .42 * q, 9, .18, .18)
                    PG.bar(a, r, (-hw - .05, -.12, 1.04), (hw + .05, -.12, 1.04), .46, .05, ["#B8966E"], "wood", bevel=.012)
                    quad(a, [(-hw, -.05, 2.30), (hw, -.05, 2.30), (hw, -.85, 2.52), (-hw, -.85, 2.52)], (0, 0, 1), "wood", "#7A6048")
                    quad(a, [(-hw, -.05, 2.28), (hw, -.05, 2.28), (hw, -.85, 2.50), (-hw, -.85, 2.50)], (0, 0, -1), "wood", "#9B7E62")
                    noren(a, -hw + .1, hw - .1, -.88, 2.46, 5, .34, "#35567E", None)
                    with a.at((0, -.90, 2.56)):
                        a.B(-.95, .95, 0, .06, 0, .42, "#6B4F3A", "wood", b=.015)
                        words(a, word, (0, .21), .30, "#F3E7C8", y=-.010)
        E = [(s * (w + .55), t * (d + .55), 2.52) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        T_ = [(-.75, 0, 3.55), (.75, 0, 3.55)]
        for P, n in (([E[0], E[1], T_[1], T_[0]], (0, -1, 1)), ([E[2], E[3], T_[0], T_[1]], (0, 1, 1)), ([E[1], E[2], T_[1], T_[1]], (1, 0, 1)), ([E[3], E[0], T_[0], T_[0]], (-1, 0, 1))):
            P = P[:3] if P[2] == P[3] else P
            V = np.array(P, float)
            f = tuple(range(len(V)))
            up_ = np.cross(V[1] - V[0], V[2] - V[0]) @ np.array(n, float) > 0
            a.put(K.Piece(V, [f if up_ else f[::-1]]).box_uv(r), "copper", "#5E6B66", .02)
            a.put(K.Piece(V - [0, 0, .07], [f[::-1] if up_ else f]).box_uv(r), "wood", "#6E5846", .02)
        for p, q in ((E[0], E[1]), (E[1], E[2]), (E[2], E[3]), (E[3], E[0])):
            PG.bar(a, r, A3(*p) - UP * .03, A3(*q) - UP * .03, .06, .13, TIMD, "wood", lite=True)
        for p, q in ((E[0], T_[0]), (E[1], T_[1]), (E[2], T_[1]), (E[3], T_[0]), (T_[0], T_[1])):
            PG.bar(a, r, A3(*p) + UP * .03, A3(*q) + UP * .03, .12, .07, ["#4E5A56"], "copper", lite=True)
        for x in (-w + .3, w - .3):
            paperlamp(a, coll, x, -d - .75, 2.02, .14, .36, word="茶")
        with a.at((w + .55, -d - .35, 0), yaw=-.3):                                       # 冰淇淋灯箱
            a.put(K.lathe([(.18, 0), (.18, .06), (.04, .08), (.04, .5)], 10), "iron", "#5A5A58", 0)
            a.put(K.lathe([(.02, .48), (.15, .95), (.17, .97)], 10), "lamp", "#D9A860", .02, smooth=True)
            a.put(K.lathe([(.20, .95), (.21, 1.05), (.15, 1.14), (.16, 1.2), (.10, 1.28), (.10, 1.33), (.01, 1.47)], 10), "lamp", "#F7F1E2", .02, smooth=True)
            solid(a, coll, "cone", (0, 0, .7), (.4, .4, 1.4))
        solid(a, coll, "kiosk", (0, 0, 1.25), (2 * w + .4, 2 * d + .5, 2.5))
        mark(a, coll, "window", (0, -d - .1, 1.7), 0, w=3.6, h=1.0)


def oto_tea(coll):
    """护坡顶上的滝見茶屋：两层，下面奶黄灰墙、上面深色竖板，铁灰瓦两坡顶，临谷一圈木栏的平台。"""
    a = Asm("HOUSE_takimi", 1707)
    r = a.rng
    z0 = OTOP
    with a.at((O_TEA[0], O_TEA[1], z0), yaw=pi / 2 - .35):                                     # 正面朝谷（东偏南）
        hx, hy, z1, z2 = 4.0, 2.9, 2.75, 5.3
        plinth(a, coll, hx + .1, hy + .1, .22, down=1.2)
        P = np.linspace(-hx, hx, 5)
        with a.at((0, -hy, 0)):
            parts = [("plaster", -hx + .08, hx - .08, 2.30, z1)]
            for i, (u0, u1) in enumerate(zip(P[:-1], P[1:])):
                k = ["shoji", "dark", "shoji", "shoji"][i]
                parts += [("board", u0 + .08, u1 - .08, .22, .62)] if k == "shoji" else []
                parts += [(k, u0 + .08, u1 - .08, .62 if k == "shoji" else .22, 2.22)]
            facade(a, hx, .18, z1, P, parts, ((.30, .14), (2.28, .14), (z1, .18)), plaster="#EAD9A8")
            with a.at((0, 0, z1 + .1)):
                facade(a, hx, 0, z2 - z1 - .1, P, [("board", -hx + .08, hx - .08, 0, .75), ("board", -hx + .08, hx - .08, 1.95, z2 - z1 - .1)] + [("shoji", u0 + .10, u1 - .10, .80, 1.90) for u0, u1 in zip(P[:-1], P[1:])], ((.78, .12), (1.93, .12), (z2 - z1 - .12, .16)), tone=["#6E5038", "#5F442F", "#7A5B42"])
            for i in range(4):
                mark(a, coll, "window", ((P[i] + P[i + 1]) / 2, -.05, 4.2), 0, w=1.6, h=1.0)
            noren(a, P[1] + .1, P[2] - .1, -.16, 2.20, 3, .55, "#7A3B2E", None)
        for s in SIDES:
            with a.at((s * hx, 0, 0), yaw=s * pi / 2):
                Q = [-hy, 0, hy]
                facade(a, hy, .18, z1, Q, [("plaster", -hy + .08, hy - .08, .95, z1), ("board", -hy + .08, hy - .08, .2, .95), ("lat", .5, 2.0, 1.2, 2.1)], ((.97, .12), (z1, .18)), plaster="#EAD9A8")
                with a.at((0, 0, z1 + .1)):
                    facade(a, hy, 0, z2 - z1 - .1, Q, [("board", -hy + .08, hy - .08, 0, z2 - z1 - .1), ("lat", -1.9, -.6, .9, 1.8), ("lat", .6, 1.9, .9, 1.8)], ((.78, .12), (z2 - z1 - .12, .16)), tone=["#6E5038", "#5F442F", "#7A5B42"])
        with a.at((0, hy, 0), yaw=pi):
            facade(a, hx, .18, z1, P, [("plaster", -hx + .08, hx - .08, .95, z1), ("board", -hx + .08, hx - .08, .2, .95), ("board", -1.0, 0.0, .2, 2.1)], ((.97, .12), (z1, .18)), plaster="#EAD9A8")
            with a.at((0, 0, z1 + .1)):
                facade(a, hx, 0, z2 - z1 - .1, P, [("board", -hx + .08, hx - .08, 0, z2 - z1 - .1), ("lat", -2.6, -1.2, .9, 1.8), ("lat", 1.2, 2.6, .9, 1.8)], ((.78, .12), (z2 - z1 - .12, .16)), tone=["#6E5038", "#5F442F", "#7A5B42"])
        # 两坡瓦顶，山墙在两头；二层腰上一圈小披檐
        keep = PG.copper
        PG.copper = lambda s_: (lambda x, s, t: mix("#7F8587", "#9A9E9C", np.clip(.5 + 1.2 * nz(x + s_, s, .6, 60), 0, 1)))
        PG.gable(a, r, hx + .7, 0.0, z2 + 1.55, [(0.0, hy + .75, z2 - .02), (pi, hy + .75, z2 - .02)], 4.0, lift=.0, thick=.12, a=.92, expo=.42, wid=(.55, .85), raft=(.065, .08, .55, .80), wood=TIMB, board=.18)
        PG.copper = keep
        PG.bar(a, r, (-hx - .75, 0, z2 + 1.62), (hx + .75, 0, z2 + 1.62), .32, .17, "#6D7376", "copper", segs=3, bevel=.02)
        for s in SIDES:                                                                      # 山尖
            quad_tri(a, [(s * hx, -hy, z2 - .05), (s * hx, hy, z2 - .05), (s * hx, 0, z2 + 1.42)], (s, 0, 0), "wood", "#6A4D37")
        for yw, c, hw in ((0, (0, -hy, 0), hx + .5), (pi / 2, (hx, 0, 0), hy + .5), (-pi / 2, (-hx, 0, 0), hy + .5)):
            with a.at(c, yaw=yw):
                pent(a, -hw, hw, -.85, 0, z1 + .02, z1 + .32, 7.0, ("#7F8587", "#9A9E9C"))
        # 临谷的平台
        yb = -hy - 2.3
        for i in range(9):
            y = -hy - .12 - .25 * i
            PG.bar(a, r, (-hx - .2, y - .1, .20), (hx + .2, y - .1, .20), .235, .05, ["#A08362", "#94785A", "#AC8F6C"], "wood", segs=2, bevel=.01)
        for x in np.linspace(-hx, hx, 5):
            PG.bar(a, r, (x, -hy, .10), (x, yb, .10), .10, .14, TIMD, "wood", lite=True)
            PG.bar(a, r, (x, yb + .15, -1.6), (x, yb + .15, .10), .13, .13, TIMD, "wood", up=(0, -1, 0), lite=True)
        deck(a, coll, "takimi", [[(-hx - .2, yb - .05, .225), (hx + .2, yb - .05, .225)], [(-hx - .2, -hy, .225), (hx + .2, -hy, .225)]])
        logs(a, coll, "takimi", [(-hx - .1, -hy - .1), (-hx - .1, yb + .1), (hx + .1, yb + .1), (hx + .1, -hy - 1.0)], .225, .92, 1.6)
        for x in (-2.4, .9):
            bench(a, coll, x, -hy - .55, .225, 0, 1.5)
        for x in (-3.2, 3.2):
            paperlamp(a, coll, x, -hy - .55, 2.1, .16, .42, word="茶")
        with a.at((1.0, -hy - .92, z1 - .02)):
            a.B(-1.25, 1.25, .0, .07, -.02, .50, "#5B4334", "wood", b=.02)
            words(a, "滝見茶屋", (0, .23), .36, "#F1E6CC", y=-.012)
        solid(a, coll, "takimi", (0, 0, 2.7), (2 * hx + .4, 2 * hy + .4, 5.4))
        mark(a, coll, "smoke", (2.4, .6, z2 + 1.8), 0, size=.4)
        mark(a, coll, "folk", (-1.0, yb + .7, .225), 0)
    ob = a.close(coll, occ=.8)
    ob["roof"] = OTOP + 5.2
    return ob


def quad_tri(a, P, n, mat, col):
    V = np.array(P, float)
    a.put(K.Piece(V, [(0, 1, 2) if np.cross(V[1] - V[0], V[2] - V[0]) @ np.array(n, float) > 0 else (2, 1, 0)]).box_uv(a.rng), mat, col, 0)


def otodome(coll):
    oto_cliff(coll)
    oto_ground(coll)
    oto_falls(coll, mat_view("MAT_M13_WT_Fall", dict(flat="#EAF5F7", side="double"), 1), mat_view("MAT_M13_WT_Water", dict(flat="#7FC0CC")))
    oto_green(coll)
    oto_works(coll)
    oto_tea(coll)
    t, W, f = Asm("TMP", 79), oto_wall(), OFF
    r = t.rng
    ring, n = [], 0
    for _ in range(4000):                                                                       # 谷口的林子：北、东两面最密，正对观瀑台的右后方留一道看富士山的缺口
        if n > 62:
            break
        x, y = r.uniform(-30, 30), r.uniform(-34, 30.5)
        e, d, u = float(sdf(arr2(x, y), ORIM)[0]), float(f["D"](x, y)), float(f["U"](x, y))
        if e < 1.6 or d < 2.0 or u < 1.9 or any(math.hypot(x - a, y - b) < 4.0 for a, b in ring) or (y < -18 and abs(x) < 15) or math.hypot(x - O_TEA[0], y - O_TEA[1]) < 9 or BA.seg_dist(arr2(x, y), arr2(-20.5, 2.0), arr2(-23.0, 9.0))[0] < 5 or (e > 8 and r.random() < .5) or (-1.5 < x < 9 and y > 14 and r.random() < .8):
            continue
        ring.append((x, y))
        n += 1
        k = ["oak", "oak", "birch", "sakura", "spruce"][int(r.choice(5, p=[.34, .22, .14, .12, .18]))]
        tree(t, coll, k, x, y, float(oto_z(x, y)), dict(spruce=r.uniform(11, 15), oak=r.uniform(8, 12), birch=r.uniform(8, 11), sakura=r.uniform(5, 8))[k])
    for x, y, yaw in ((-6.6, -22.7, pi), (1.0, -22.6, pi), (1.9, -22.7, pi + .2), (5.4, -22.8, pi - .2), (9.6, -23.2, pi), (-10.4, -24.4, 2.4), (15.2, -27.2, .3), (-4.6, -32.6, pi)):
        mark(t, coll, "folk", (x, y, OTOP + .06), yaw)
    s = np.linspace(0, O_L, int(O_L / 2.2))                                                       # 谷壁的碰撞：一段一段、每四米一层，斜坡也跟着往里收
    for q0, q1 in zip(s[:-1], s[1:]):
        m = (q0 + q1) / 2
        c, n_ = o_on(m), o_nm(m)
        for z0 in np.arange(-3.4, OTOP - 1.0, 4.1):
            z1 = min(z0 + 4.1, OTOP - .5)
            o = float(np.min(o_off(np.linspace(q0, q1, 4), np.full(4, (z0 + z1) / 2)))) - 1.5
            p = c + n_ * o
            solid(t, coll, "cliff", (p[0], p[1], (z0 + z1) / 2), (q1 - q0 + .5, 3.0, z1 - z0), math.atan2(n_[1], n_[0]) + pi / 2)


def otodome_far(coll):
    a, W = Asm("OTODOME_far", 1794), oto_wall()
    ns = 44
    s = np.linspace(0, O_L, ns + 1)
    k = np.array([-.04, .15, .35, .55, .70, .85, 1.0])
    V = np.array([W.at(s, np.where(q < 1, q * OTOP, W.H(s))) for q in k]).reshape(-1, 3)
    m = ns + 1
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(len(k) - 1) for i in range(ns)]
    if (np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])[:2] @ o_nm(0.0)) < 0:
        F = [q[::-1] for q in F]
    S_ = np.tile(s, len(k))
    n1 = nz(S_ * .5, V[:, 2] * .5, 1, 187)
    a.paint(K.Piece(V, F).box_uv(), mix(mix("#40602E", "#6A873D", np.clip(.42 + 1.4 * n1, 0, 1)), "#3D4340", .9 * oto_bare(S_, V[:, 2])), "tone", smooth=True, occ=.5)
    for d in oto_plan():
        if d["kind"] == VEIL or d["w"] < .25:
            continue
        z = np.array([d["z1"], d["z1"] * .6, d["z1"] * .3, .05])
        o = np.maximum.accumulate(o_off(np.full(4, d["q"]), z) + 1.0)
        n_, c0 = o_nm(d["q"]), o_on(d["q"])
        t = np.array([-n_[1], n_[0]])
        for i in range(3):
            P = [(*(c0 + n_ * o[i + b] + e * t * d["w"] * (1.0 + .1 * (i + b)) / 2), z[i + b]) for b, e in ((0, -1), (0, 1), (1, 1), (1, -1))]
            quad(a, P, (*n_, 0), "tone", "#E6F0F2" if d["kind"] == MAIN_ else "#CBDBDD", 0, occ=0)
    w = W.at(np.linspace(0, O_L, 25)[:-1], np.zeros(24), 0)[:, :2]
    a.put(K.Piece(np.column_stack([w, np.zeros(24)]), [tuple(range(24)) if np.sum(w[:, 0] * np.roll(w[:, 1], -1) - w[:, 1] * np.roll(w[:, 0], -1)) > 0 else tuple(range(23, -1, -1))]).box_uv(), "tone", "#2C6F68", 0, occ=0)
    hole = W.at(s[:-1], W.H(s[:-1]))[:, :2]
    far_plate(a, rect(-OX2, OX2, OY0, OY1, 9), oto_z, lambda x, y, u, v: np.where((OFF["U"](x, y) < .1)[:, None], K.srgb("#5D8F9A"), np.where((OFF["D"](x, y) < 0)[:, None], K.srgb("#A9A193"), mix("#4F9029", "#63A636", np.clip(.5 + nz(u, v, .15, 189), 0, 1)))), [], 8.0, [BA.ccw(hole)])
    far_house(a, O_TEA, 4.0, 2.9, OTOP + 5.2, 4.7, 3.6, OTOP + 5.2, OTOP + 6.8, 4.5, "#7A5F45", "#8A8F90", "#D9C89A", True, pi / 2 - .35)
    a.b(-13, 11, -30.6, -24.0, OTOP - .4, OTOP + .06, "#B5B0A2", "tone")
    a.close(coll, occ=2.0)


# ============================================================================ 鳴沢氷穴
# 树海的熔岩地上一个竖坑，石阶往北（+Y）下到坑底，坑壁上的洞口通进熔岩隧道，拐两个弯到冰室。
HX = 22.0
HY0, HY1 = -20.0, 24.0
PIT_Z = -4.5
STAIR_X, STAIR_W = -1.3, 1.9                                                       # 石阶中线、净宽
FLIGHT = [(-4.0, 0.0), (.10, -2.10), (1.5, -2.10), (6.0, PIT_Z)]                    # 石阶侧面：(y, z)，中间一段平台
RIM = BA.spline_loop(arr2(-3.6, -4.1, .9, -4.3, 3.6, -2.4, 6.2, .8, 6.9, 4.4, 5.4, 7.6, 2.6, 9.0, -.6, 9.2, -3.9, 8.5, -6.3, 6.0, -6.6, 2.2, -5.4, -1.6), .55)
FLOOR = BA.spline_loop(arr2(-2.6, 5.7, .1, 5.6, 2.2, 4.4, 3.8, 3.4, 4.8, 4.8, 4.2, 7.4, 2.4, 9.3, -.4, 9.7, -3.2, 9.0, -5.0, 7.0, -4.7, 5.2), .55)
MOUTH_X = .6
TUNNEL = [((.6, 9.45), 2.7, 2.35, -4.50), ((.7, 10.6), 2.6, 2.25, -4.56), ((1.2, 12.2), 2.5, 2.10, -4.64), ((1.9, 13.8), 2.35, 2.02, -4.74), ((2.0, 15.4), 2.2, 1.96, -4.84), ((1.2, 16.9), 2.2, 1.95, -4.92), ((-.3, 17.9), 2.4, 2.02, -4.98),
          ((-1.9, 18.3), 3.1, 2.25, -5.02), ((-3.3, 18.4), 4.6, 2.75, -5.05), ((-4.8, 18.4), 5.9, 3.10, -5.06), ((-6.4, 18.3), 6.1, 3.15, -5.06), ((-7.9, 18.2), 5.2, 2.85, -5.06), ((-9.1, 18.1), 3.3, 2.20, -5.06)]          # (中心, 宽, 净高, 地面)
HUT = (5.6, -11.6)
HPATH = [([(0, -20.6), (.2, -15), (-.3, -10), (-1.0, -6.6), (-1.3, -4.0)], 2.7), ([(.2, -14.6), (3.0, -15.0), (8.6, -15.2)], 2.2), ([(-1.2, -6.4), (-6.0, -6.0), (-9.4, -2.6), (-10.4, 3.0)], 1.5)]
HF = {}


def hyo_fields():
    if HF:
        return HF
    B4 = (-HX, HX, HY0, HY1, .12)
    def hard(Q):
        d = np.full(len(Q), 9.0)
        for P, w in HPATH:
            d = np.minimum(d, BA.line_dist(Q, trail(P, .5)) - w / 2 + .14 * nz(Q[:, 0], Q[:, 1], 1.0, 151))
        d = np.minimum(d, sdf(Q, rect(-2.6, 9.4, -14.6, -8.8)))
        return d
    HF["D"] = BA.Field(hard, *B4).blur(1)
    HF["R"] = BA.Field(lambda Q: sdf(Q, RIM), *B4)
    return HF


def hyo_z(x, y):
    """树海的地：熔岩一垄一垄拱起来，路和小屋那片是平的。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    f = hyo_fields()
    d, p = f["D"](x, y), f["R"](x, y)
    k = ss(.1, 2.6, d)
    n = .5 + nz(x, y, .19, 152)
    z = k * (.86 * np.clip(n, 0, 1.2) ** 1.5 + .62 * np.maximum(0, nz(x, y, .50, 153)) + .16 * nz(x, y, 1.3, 154))
    z = z * (.35 + .65 * ss(.0, 2.4, p)) + .10 * ss(.0, .25, d)
    north = ss(8, 12, y) * ss(9, 5, np.abs(x + 1.5)) * .45                              # 隧道顶上那一块略鼓
    e = np.minimum(HX - np.abs(x), np.minimum(y - HY0, HY1 - y))
    k2 = ss(0, 3.0, e)
    return (z + north) * k2 - .34 * (1 - k2)


def basalt(V, N, seed=0, wet=0.0):
    n1, n2 = nz(V[:, 0] + V[:, 2], V[:, 1] - V[:, 2] * .6, .7, 155 + seed), nz(V[:, 0] - V[:, 2], V[:, 1] + V[:, 2], 2.2, 156 + seed)
    c = mix("#55585A", "#76736C", np.clip(.5 + 1.3 * n1, 0, 1)) * (1 + .12 * n2)[:, None]
    return mix(c, "#6B5548", .30 * ss(.1, .5, n2)) * (1 - wet * .35)


def mossy(V, N, seed=0):
    x, y, z = V.T
    n1, n2 = nz(x, y, .5, 157 + seed), nz(x, y, 1.7, 158 + seed)
    c = mix(mix("#58733A", "#86A04C", np.clip(.5 + 1.1 * n1 + .4 * n2, 0, 1)), "#A3A25A", .35 * ss(.25, .7, n2 - n1))
    return mix(c, "#44592F", .5 * ss(.2, .6, -n2))


def hyo_pit(a, coll):
    """竖坑：坑沿 RIM、坑底 FLOOR 之间的壁面，北壁留出洞口。返回洞口一圈点（和隧道第一圈共用，不漏缝）。"""
    r = a.rng
    n = 96
    Rm = BA.resample(BA.ccw(RIM), .1, True)
    c0 = np.array([0.0, 4.2])
    ang = lambda P: np.unwrap(np.arctan2(P[:, 1] - c0[1], P[:, 0] - c0[0]))
    Fl = BA.resample(BA.ccw(FLOOR), .1, True)
    c1 = np.array([-.2, 7.0])

    def ray(P, c, t):
        """从 c 沿方向 t 打到折线 P 上的点。"""
        d = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])
        i = np.argsort(d)
        d, Q = d[i], P[i]
        t = (np.asarray(t) + pi) % TAU - pi
        return np.stack([np.interp(t, d, Q[:, k], period=TAU) for k in (0, 1)], -1)
    # 洞口落在 floor 的哪几个角度上
    (mx, my), mw, mh, _ = TUNNEL[0]
    half = np.arctan2(mw / 2, 9.55 - c1[1])
    tm = float(np.arctan2(9.55 - c1[1], mx - c1[0]))
    t = np.linspace(tm + half, tm - half + TAU, n + 1)                                   # 从洞口左边转一圈到右边
    rimP = lambda q: ray(Rm, c0, q)
    flP = lambda q: ray(Fl, c1, q)

    def wall(u, v):
        """u 角度，v 0 坑沿 → 1 坑底。"""
        u, v = np.asarray(u, float), np.clip(np.asarray(v, float), 0, 1)
        A, B = rimP(u), flP(u)
        za = hyo_z(A[..., 0], A[..., 1])
        south = np.clip(-np.sin(u), 0, 1) ** .8                                            # 南面是缓坡，别处近乎直立
        e = v ** (1 + .9 * (1 - south)) * (1 - south) + v * south
        bulge = np.sin(v * pi)
        w = (.50 * nz(u * 2.6, v * 2.0, 1, 161) + .24 * nz(u * 7, v * 5, 1, 162)) * bulge * (1 - .45 * south)
        P = A + (B - A) * e[..., None]
        o = unit(P - c1)
        P = P + o * (w + .35 * bulge * (1 - south))[..., None]
        z = za + (PIT_Z - za) * v + .22 * nz(u * 5, v * 6, 1, 163) * bulge
        zs = np.interp(P[..., 1], [q for q, _ in FLIGHT], [q for _, q in FLIGHT]) - .34      # 石阶底下让出来
        z = z - np.maximum(0, z - zs) * ss(1.75, 1.15, np.abs(P[..., 0] - STAIR_X)) * ss(6.9, 6.2, P[..., 1]) * (v > .01)
        return np.concatenate([P, z[..., None]], -1)
    # 洞口轮廓：(u, v) 上一圈拱
    m = 13
    q = np.linspace(pi, 0, m)
    arch_u = tm - half * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .55 * 1.0
    hv = mh / 4.5
    arch_v = 1 - hv * np.sin(q) ** .55
    arch_v[[0, -1]] = 1.0
    # 展开成平面多边形：u 从 tm−half−… 绕一圈；洞口那段的下边沿拱走
    K_ = 5.2                                                                              # u 换算成米，剖分才匀
    us = np.linspace(tm - half, tm - half + TAU, n + 1)
    bottom = np.linspace(tm + half, tm - half + TAU, n - 6)
    poly = [(u * K_, 0.0) for u in us] + [(us[-1] * K_, 1 * 4.5)]
    # 顶边 us[0]→us[-1]（v=0），右边 u=us[-1] 从 v=0 到 v=1，底边倒着走回洞口左缘，再沿拱回到 us[0]，左边上去
    side = np.linspace(0, 1, 8)[1:-1]
    top = [(u * K_, 0.0) for u in us]
    rgt = [(us[-1] * K_, v * 4.5) for v in side]
    bot = [(u * K_, 4.5) for u in bottom[::-1]]
    ar = [(u * K_, v * 4.5) for u, v in zip(arch_u[::-1], arch_v[::-1])][1:-1]
    if ar[0][0] < ar[-1][0]:
        ar = ar[::-1]
    lft = [(us[0] * K_, v * 4.5) for v in side[::-1]]
    P0 = np.array(top + rgt + bot + ar + [(us[0] * K_, 4.5)] + lft)
    G = BA.jitter_grid(r, us[0] * K_, us[-1] * K_, 0, 4.5, .52)
    G = G[(sdf(G, P0) < -.22)]
    P2, tris, tags = BA.cdt({"T": P0}, (), G)
    tris = BA.bake2([t_ for t_, g in zip(tris, tags) if g], P2)
    V = wall(P2[:, 0] / K_, P2[:, 1] / 4.5)
    seam = np.abs(P2[:, 0] - us[-1] * K_) < 1e-4                                          # 接缝两边取同一处的值
    V[seam] = wall(np.full(seam.sum(), us[0]), P2[seam, 1] / 4.5)
    T_ = np.array(tris)
    fn = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]])
    inward = np.array([0, 5.5, -2.0]) - V[T_].mean(1)
    if (fn * inward).sum(1).mean() < 0:
        tris = [t_[::-1] for t_ in tris]
        T_ = np.array(tris)
    N = BA.area_normals(V, tris)
    nn = unit(np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]))
    mm = N[:, 2] * .9 + .7 * nz(V[:, 0], V[:, 1] + V[:, 2], .9, 164) + .10 * (V[:, 2] + 2.5)
    who = np.where(mm[T_].mean(1) > .52, "moss", "lava")
    col = mix(basalt(V, N), "#5F7A3C", .7 * ss(.20, .55, mm)) * (.74 + .26 * ss(-4.6, -1.0, V[:, 2]))[:, None]
    for w in ("moss", "lava"):
        t_ = T_[who == w]
        u_, inv = np.unique(t_, return_inverse=True)
        f = [tuple(int(i) for i in q_) for q_ in inv.reshape(-1, 3)]
        a.paint(K.Piece(V[u_], f).box_uv(), (mossy(V, N) * (.8 + .2 * ss(-4.6, -1, V[:, 2]))[:, None] if w == "moss" else col)[u_], w, smooth=True, nrm=N[u_], occ=.9)
    HF["wall"], HF["wall_tm"] = wall, tm
    HF["slope"] = [V[list(t_)] for t_, z_ in zip(tris, nn[:, 2]) if z_ > .42]
    # 坑底
    ring = np.vstack([wall(bottom, np.ones(len(bottom)))[:, :2]])
    mo = np.array([wall(np.array([u]), np.array([1.0]))[0] for u in (tm + half, tm - half)])
    fl = BA.ccw(np.vstack([ring]))
    H2 = BA.jitter_grid(r, -6, 6, 3, 11, .8)
    H2 = H2[sdf(H2, fl) < -.3]
    Pf, tf, tg = BA.cdt({"T": fl}, (), H2)
    tf = BA.bake2([t_ for t_, g in zip(tf, tg) if g], Pf)
    inner = sdf(Pf, fl) < -.15
    Vf = np.column_stack([Pf, PIT_Z + np.where(inner, .05 * nz(Pf[:, 0], Pf[:, 1], .9, 165), 0)])
    a.paint(K.Piece(Vf, tf, None, np.array([Pf[i] for t_ in tf for i in t_])), basalt(Vf, None) * .92, "gravel", smooth=True, occ=.7)
    HF["floor"] = [Vf[list(t_)] for t_ in tf]
    # 洞口一圈（拱 + 地面线），给隧道第一圈用
    order = [(u, v) for u, v in zip(arch_u, arch_v)]
    loop = wall(np.array([u for u, _ in order]), np.array([v for _, v in order]))
    HF["rimpts"] = wall(us[:-1], np.zeros(n))
    return loop


def hyo_tunnel(a, coll, loop):
    """隧道加冰室：断面一圈 13 点拱 + 地面 4 点，面朝里，首圈就是坑壁上的洞口，末端封死。"""
    r = a.rng
    C = np.array([(*c, z) for c, _, _, z in TUNNEL], float)
    W, H = np.array([w for _, w, _, _ in TUNNEL]), np.array([h for _, _, h, _ in TUNNEL])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[:, :2], axis=0), axis=1))]
    nq = int(s[-1] / .55)
    q = np.linspace(0, s[-1], nq + 1)
    f = lambda v: BA.spline_open(np.column_stack([s, v]), .02)
    P = np.stack([np.interp(q, s, C[:, k]) for k in range(3)], 1)
    for _ in range(3):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    w, h = np.interp(q, s, W), np.interp(q, s, H)
    t = unit(np.gradient(P[:, :2], axis=0))
    t[0] = [0, 1]
    m = len(loop)
    ph = np.linspace(pi, 0, m)
    rings = []
    left = loop[0][0] < loop[-1][0]
    for i in range(nq + 1):
        lat = np.array([t[i][1], -t[i][0]])                                              # 右手边
        grow = .22 * min(1, i / 4)                                                        # 底子往外让出一掌，留给贴在上面的岩块，净空不变
        x = np.sign(np.cos(ph)) * np.abs(np.cos(ph)) ** .62 * (w[i] / 2 + grow)
        z = np.sin(ph) ** .70 * (h[i] + grow * .8)
        k = 1 + r.uniform(0, .07, m) * (i > 2) * (np.sin(ph) > .05)
        ring = np.column_stack([P[i, 0] + lat[0] * x * k, P[i, 1] + lat[1] * x * k, P[i, 2] + z * k])
        L0 = loop if left else loop[::-1]
        if i == 0:
            ring = L0
        elif i < 4:                                                                       # 头几圈从洞口的形状过渡过来
            f0 = (1 - i / 4) ** 1.5
            ring = ring * (1 - f0) + (L0 + np.append(P[i, :2] - P[0, :2], P[i, 2] - P[0, 2])) * f0
        rings.append(ring)
    R_ = np.array(rings)
    HF["path"], HF["w"], HF["h"], HF["tan"], HF["q"], HF["ring"] = P, w, h, t, q, R_
    V = R_.reshape(-1, 3)
    n = nq + 1
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(nq) for j in range(m - 1)]
    mid = V[list(F[(m - 1) * (nq // 3) + m // 2])]
    flip = np.dot(np.cross(mid[1] - mid[0], mid[2] - mid[0]), np.append(P[nq // 3, :2], P[nq // 3, 2] + 1) - mid.mean(0)) < 0
    F = [q_[::-1] for q_ in F] if flip else F
    sq = np.repeat(q, m)
    dim = lambda s_: 1 - .30 * ss(-.2, 1.2, s_)

    def tone(s_, a_, jit=0.0):
        """洞里的岩色：深灰到近黑，略偏冷。"""
        k = np.clip(.42 + 1.1 * nz(np.asarray(s_) * .45, np.asarray(a_) * .5, 1, 171) + jit, 0, 1)
        return mix("#2B2F34", "#4D535A", k) * dim(np.asarray(s_))[..., None]
    base = tone(sq, np.tile(np.arange(m) * .5, n)) * .80                                    # 底子只在岩块的缝里露出来，压到最暗
    a.paint(K.Piece(V, F, None, np.array([(sq[i], (i % m) * .5) for g in F for i in g])), base, "basalt", smooth=False, occ=.8)
    # 尽头
    last, cm = R_[-1], R_[-1].mean(0)
    cap = cm + [0, 0, .2] + np.append(t[-1] * .8, 0)
    in1 = cm + (last - cm) * .62 + np.append(t[-1] * .55, 0) + r.normal(0, .09, last.shape)
    Vc = np.vstack([last, in1, [cap]])
    Fc = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [(m + j, m + (j + 1) % m, 2 * m) for j in range(m)]
    if np.dot(np.cross(Vc[Fc[0][1]] - Vc[Fc[0][0]], Vc[Fc[0][2]] - Vc[Fc[0][0]]), P[-2] + [0, 0, 1.2] - last[0]) < 0:
        Fc = [q_[::-1] for q_ in Fc]
    a.paint(K.Piece(Vc, Fc).box_uv(r), np.tile(K.srgb("#33383E"), (len(Vc), 1)), "basalt", smooth=False, occ=.7)

    def at(s_, a_, d=0.0):
        """洞壁上的点：s_ 沿隧道多远，a_ 绕断面第几号点（0 左脚 → 12 右脚），d 往洞里凸多少。"""
        s_, a_, d = np.broadcast_arrays(np.asarray(s_, float), np.asarray(a_, float), np.asarray(d, float))
        fi, fa = np.clip(np.interp(s_, q, np.arange(n)), 0, n - 1.001), np.clip(a_, 0, m - 1.001)
        i0, j0 = fi.astype(int), fa.astype(int)
        u, v = (fi - i0)[..., None], (fa - j0)[..., None]
        p = (R_[i0, j0] * (1 - v) + R_[i0, j0 + 1] * v) * (1 - u) + (R_[i0 + 1, j0] * (1 - v) + R_[i0 + 1, j0 + 1] * v) * u
        c_ = np.stack([np.interp(s_, q, P[:, 0]), np.interp(s_, q, P[:, 1]), np.interp(s_, q, P[:, 2] + .46 * h)], -1)
        return p + unit(c_ - p) * d[..., None]
    HF["at"] = at
    # ---- 岩块：横着拉长的多边形，深浅不一地凸出来，面上再剥开几个棱面；洞壁是它们，不是一根光管子
    pts = []
    for row, a_ in enumerate(np.arange(.35, 11.8, .78)):
        for s_ in np.arange(.55, q[-1] - .1, .82):
            pts.append((s_ + .41 * (row % 2) + r.uniform(-.30, .30), a_ * .5 + r.uniform(-.13, .13)))
    pts = np.array(pts)
    for c0, poly in zip(pts, BA.voronoi(pts, (.40, .02), (q[-1] - .02, 5.98))):
        if len(poly) < 3 or r.random() < .03:
            continue
        A_ = BA.shrink(BA.ccw(poly), r.uniform(.004, .020))
        k = len(A_)
        roof = 3.6 < c0[1] * 2 < 8.4
        B_ = BA.shrink(A_, r.uniform(.035, .07))
        cen = B_.mean(0) + r.normal(0, .18, 2) * np.ptp(B_, 0)
        dep = r.uniform(.04, .16) if roof else r.uniform(.06, .24)
        g = r.normal(0, .16, 2)
        top = np.clip(dep + (B_ - B_.mean(0)) @ g, .03, .27)
        W3 = np.concatenate([at(A_[:, 0], A_[:, 1] * 2, -.06), at((A_ * .7 + B_ * .3)[:, 0], (A_ * .7 + B_ * .3)[:, 1] * 2, top * .72), at(B_[:, 0], B_[:, 1] * 2, top), at(cen[:1], cen[1:] * 2, min(dep + r.uniform(.0, .06), .28))])
        G_ = [(e * k + j, e * k + (j + 1) % k, (e + 1) * k + (j + 1) % k, (e + 1) * k + j) for e in range(2) for j in range(k)] + [(2 * k + j, 2 * k + (j + 1) % k, 3 * k) for j in range(k)]
        inn = np.append([np.interp(c0[0], q, P[:, 0]), np.interp(c0[0], q, P[:, 1])], np.interp(c0[0], q, P[:, 2]) + 1.0) - W3.mean(0)
        if np.dot(np.cross(W3[G_[-1][1]] - W3[G_[-1][0]], W3[G_[-1][2]] - W3[G_[-1][0]]), inn) < 0:
            G_ = [f_[::-1] for f_ in G_]
        c3 = np.tile(tone(np.array([c0[0]]), np.array([c0[1] * 2]), r.normal(0, .22)), (3 * k + 1, 1)) * np.r_[np.full(k, .45), np.full(k, 1.45), np.full(k, 1.0), 1.10][:, None]                       # 棱上磕得发亮
        room = float(ss(8.4, 10.0, c0[0]))
        low = ss(1.4, .1, W3[:, 2] - np.interp(c0[0], q, P[:, 2]))
        c3 = mix(c3, "#8FB3C6", .55 * room * low * np.clip(.6 + nz(W3[:, 0] * 2, W3[:, 2] * 2, 1, 174), 0, 1))                      # 冰室：墙脚结霜
        uv = np.concatenate([A_, A_ * .7 + B_ * .3, B_, cen[None]])
        a.paint(K.Piece(W3, G_, None, uv[[i for f_ in G_ for i in f_]]), glow(W3, c3), "basalt", smooth=False, occ=.75)
    # ---- 绳状熔岩：一组并排的粗纹，贴着墙脚和半腰，中间往前拱
    for _ in range(26):
        s0, L, right = r.uniform(.9, q[-1] - 1.2), r.uniform(.8, 1.7), r.random() < .5
        a0, bow, k = r.uniform(.25, 2.4), r.uniform(.15, .40), int(r.integers(4, 7))
        u = np.linspace(-.5, .5, 7)
        for j in range(k):
            aa = a0 + j * .17 + bow * (1 - 4 * u * u)
            sec = at(np.clip(s0 + u * L * (1 - .05 * j), .5, q[-1] - .1), 12 - aa if right else aa, .21 + .02 * np.cos(u * 6))
            rr = r.uniform(.034, .052) * (1 - 1.1 * u * u)
            tb = K.tube(sec, rr, 6, r, .05, caps=False)
            c3 = np.repeat(tone(s0 + u * L, aa, .10), 6, 0) * np.tile([1.25, 1.1, .75, .6, .8, 1.1], 7)[:, None]
            a.paint(tb, glow(tb.V, c3), "basalt", smooth=True, occ=.6)
    # ---- 地面：每圈两脚之间铺 6 段，起伏的熔岩面，湿的
    e = np.linspace(0, 1, 7)
    G = np.array([[ring[0] * (1 - x) + ring[-1] * x for x in e] for ring in R_])
    G[1:, 1:-1, 2] += .045 * nz(G[1:, 1:-1, 0], G[1:, 1:-1, 1], 1.6, 175) + r.normal(0, .012, G[1:, 1:-1, 2].shape)
    Vg = G.reshape(-1, 3)
    Fg = [(i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j) for i in range(nq) for j in range(6)]
    k1 = len(Vg)
    Vg = np.vstack([Vg, [[*cap[:2], P[-1, 2]]]])
    Fg += [(nq * 7 + j, nq * 7 + j + 1, k1) for j in range(6)]
    if np.cross(Vg[Fg[0][1]] - Vg[Fg[0][0]], Vg[Fg[0][2]] - Vg[Fg[0][1]])[2] < 0:
        Fg = [q_[::-1] for q_ in Fg]
    sg = np.append(np.repeat(q, 7), q[-1])
    cg = tone(sg, Vg[:, 0] * 2) * 1.05
    cg = mix(cg, "#9CBFD0", .60 * ss(8.6, 10.2, sg) * np.clip(.45 + 1.2 * nz(Vg[:, 0], Vg[:, 1], .9, 176), 0, 1))
    a.paint(K.Piece(Vg, Fg, None, np.array([Vg[i][:2] for g in Fg for i in g])), glow(Vg, cg, gain=.7), "basalt", smooth=True, occ=.7)
    walkmesh(coll, "cave", [np.round(Vg[list(g)], 2) for g in Fg])
    # ---- 熔岩滴：洞顶上短短的、圆头的石滴，一片片地长
    for _ in range(46):
        s0, a0 = r.uniform(.8, q[-1] - .6), r.uniform(4.0, 8.0)
        for _ in range(int(r.integers(3, 9))):
            p = at(np.clip(s0 + r.normal(0, .22), .6, q[-1] - .2), a0 + r.normal(0, .5), .07)
            L, ww = r.uniform(.05, .14), r.uniform(.016, .032)
            d = K.lathe([(ww * 1.5, .07), (ww, 0), (ww * .75, -L * .55), (ww * .85, -L * .82), (.002, -L)][::-1], 5, r, .06).move(*p)
            a.paint(d, glow(d.V, np.tile(K.srgb("#3A4046"), (len(d.V), 1)) * np.repeat([1.7, 1.35, 1.0, .85, .6], 5)[:, None]), "basalt", smooth=True, occ=.4)
    # 碰撞：两侧、天顶、尽头
    mk = Asm("TMP", 2)
    for i in range(0, nq - 1, 2):
        i1 = min(i + 2, nq)
        for j0, sgn in ((0, 1), (m - 1, -1)):
            p, u = R_[i][j0], R_[i1][j0]
            mm, d = (p + u) / 2, u - p
            L = float(np.hypot(d[0], d[1]))
            if L < .08:
                continue
            o = unit(np.append(mm[:2] - (P[i, :2] + P[i1, :2]) / 2, 0))
            solid(mk, coll, "cave", (mm[0] + o[0] * .02, mm[1] + o[1] * .02, mm[2] + 1.3), (L + .30, .40, 3.2), math.atan2(d[1], d[0]))
        mm, d = (P[i] + P[i1]) / 2, P[i1] - P[i]
        solid(mk, coll, "caveroof", (mm[0], mm[1], mm[2] + min(h[i], h[i1]) + .52), (float(np.hypot(d[0], d[1])) + .2, float(max(w[i], w[i1])) + .3, .75), math.atan2(d[1], d[0]))
    e_ = P[-1] + np.append(t[-1] * .75, 0)
    solid(mk, coll, "cave", (e_[0], e_[1], e_[2] + 1.2), (.4, 4.0, 3.0), math.atan2(t[-1][1], t[-1][0]))
    return R_


CAVE_LAMPS = ((2.4, 1, 1.50), (5.4, -1, 1.42), (8.4, 1, 1.50), (12.3, -1, 2.05))                        # 沿隧道多远、哪一侧、离地多高；最后一盏照着冰室


def lamp_spots():
    """洞里每盏灯挂在哪儿：(墙上的点, 灯的中心)。"""
    if "lamps" not in HF:
        out, P, q = [], HF["path"], HF["q"]
        for u, s, v in CAVE_LAMPS:
            j = int(np.argmin(np.abs(q - u)))
            ring = HF["ring"][j]
            side = ring[:5] if s > 0 else ring[-5:][::-1]
            z = P[j, 2] + v
            p = np.array([np.interp(z, side[:, 2], side[:, k]) for k in (0, 1)] + [z])
            out.append((p, p + unit(np.append(P[j, :2] - p[:2], 0)) * .34))
        HF["lamps"] = out
    return HF["lamps"]


def glow(V, c, warm="#E4EEF8", gain=.95, reach=1.35):
    """灯附近的岩面抬亮一点，冷白：洞里没有天光，这点明暗要自己带着。"""
    k = np.zeros(len(V))
    for _, m in lamp_spots():
        k += np.exp(-(np.linalg.norm(V - m, axis=1) / reach) ** 1.6)
    k = np.clip(k, 0, 1.2)[:, None]
    return np.clip(c * (1 + gain * k) * (1 + (K.srgb(warm) / K.srgb(warm).mean() - 1) * np.minimum(k, 1) * .8), 0, 1)


def icicle(a, p, L, w, up=False, n=6, col="#D6EDF5"):
    """一根冰柱：上粗下尖，中间几处鼓节。up 从地上往上长（冰笋）。"""
    r = a.rng
    k = np.linspace(0, 1, 6)
    rr = w * (1 - k ** 1.6) * (1 + .16 * np.sin(k * 9 + r.uniform(0, 6))) + .004
    d = -1 if not up else 1
    P = np.column_stack([np.full(6, p[0]) + k * r.normal(0, .02), np.full(6, p[1]) + k * r.normal(0, .02), p[2] + d * k * L])
    tb = K.tube(P, rr, n, caps=False)
    a.put(tb, "ice", col, .02, smooth=True, k=np.repeat(np.linspace(.92, 1.16, 6), n), occ=.25)


ICE_C = ["#E2F2FA", "#CDE7F4", "#D8EEF8", "#BBDDF0"]


def ice_wall(a, at_, yaw, L, rows, coll=None, frame=True):
    """一块块码起来的冰墙：冰砖切得方正、边角融圆，砖缝后头衬一层深蓝，缝里就发蓝光。局部系 X 沿墙、−Y 朝外。"""
    r = a.rng
    with a.at(at_, yaw=yaw):
        H = .30 * rows
        a.put(K.Piece([(-L / 2 + .04, .06, 0), (L / 2 - .04, .06, 0), (L / 2 - .04, .06, H - .05), (-L / 2 + .04, .06, H - .05)], [(0, 1, 2, 3)]).box_uv(), "ice", "#2F86CC", 0, occ=0)
        for j in range(rows):
            u = -L / 2 - (.22 if j % 2 else 0)
            while u < L / 2 - .12:
                ww = r.uniform(.38, .52)
                x0, x1 = max(u, -L / 2), min(u + ww, L / 2)
                if x1 - x0 > .12:
                    q = K.stone(r, x1 - x0 - .028, .36, .272, n=1, corner=.16, rough=.022, cuts=1, wear=0, skew=.03)
                    z = q.V[:, 2]
                    q.box_uv(r)
                    a.paint(q.turn(0, 0, r.normal(0, .03)).move((x0 + x1) / 2, r.normal(-.04, .035), .15 + .30 * j), np.tile(K.srgb(ICE_C[int(r.integers(4))]), (len(z), 1)) * (.93 + .5 * z)[:, None] * [1 - .10 * (j == 0), 1, 1], "ice", occ=.9)
                u += ww
        for k in range(int(L * 5)):                                                               # 墙头化了又冻：一溜小冰挂
            icicle(a, (r.uniform(-L / 2, L / 2), -.22 + r.normal(0, .02), .30 * r.integers(1, rows + 1) - .01), r.uniform(.08, .24), r.uniform(.012, .022), n=4, col="#E6F4FB")
        if frame:
            for u in np.linspace(-L / 2 - .05, L / 2 + .05, max(2, int(L / 1.25) + 1)):
                PG.bar(a, r, (u, -.42, -.05), (u, -.42, H + .30), .08, .08, ["#6A4A34", "#5E412E"], "wood", up=(0, -1, 0), lite=True)
            for v in (.50, H + .14):
                PG.bar(a, r, (-L / 2 - .1, -.47, v), (L / 2 + .1, -.47, v), .05, .09, ["#6A4A34"], "wood", lite=True)
        if coll is not None:
            solid(a, coll, "ice", (0, -.08, H / 2 + .1), (L + .2, .80, H + .4))


def ice_curtain(a, s0, s1, side, top, amp=.10):
    """冰瀑：水顺着洞壁淌下来冻成的帘子，一道道竖棱，下脚摊开。side 0 左壁 / 1 右壁，top 从断面第几号点挂下来。"""
    r, at = a.rng, HF["at"]
    nu, nv = max(8, int((s1 - s0) / .10)), 9
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    ph = r.uniform(0, 6)
    rib = np.abs(np.sin(u * (s1 - s0) * 9 + ph + .6 * np.sin(v * 3 + u * 5))) ** .7
    edge = np.minimum(1, np.minimum(u, 1 - u) * 6)
    crest = top * (.62 + .38 * np.sin(pi * np.clip(u, .02, .98)) ** .5 + .10 * nz(u * 4 + ph, 0 * u, 1, 197))               # 上沿参差成拱，藏进岩缝里
    al = crest * (1 - v) ** .92 + .02
    d = (.24 + (amp * rib + .05 + .16 * v ** 4) * edge) * (.25 + .75 * ss(0, .16, v))
    p = at(s0 + u * (s1 - s0) + .03 * np.sin(v * 7 + u * 9), 12 - al if side else al, d)
    zf = np.interp(s0 + u * (s1 - s0), HF["q"], HF["path"][:, 2]) + .012
    k_ = ss(.66, 1, v)
    p[..., 2] = p[..., 2] * (1 - k_) + zf * k_                                             # 下脚一定落到地上
    V = p.reshape(-1, 3)
    m = nu + 1
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(nv) for i in range(nu)]
    mid = V[len(V) // 2]
    k = int(np.argmin(((HF["path"][:, :2] - mid[:2]) ** 2).sum(1)))
    if np.dot(np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]]), np.append(HF["path"][k, :2], mid[2]) - mid) < 0:
        F = [f[::-1] for f in F]
    c = mix(mix("#8CC4E6", "#EDF7FC", rib.ravel()), "#6FB2DC", .35 * v.ravel() * (1 - rib.ravel()))
    a.paint(K.Piece(V, F, None, np.array([((s0 + u.ravel()[i] * (s1 - s0)), v.ravel()[i] * 2.2) for f in F for i in f])), c, "ice", smooth=True, nrm=BA.area_normals(V, F), occ=.35)


def ice_sheet(a, cx, cy, z, rx, ry, col="#CFE8F4", h=.05):
    """地上一摊冰（或水渍，h 给 0）：边缘不规则，中间略鼓。"""
    r = a.rng
    n = 16
    th = np.arange(n) * TAU / n
    k = 1 + .22 * np.sin(th * 2 + r.uniform(0, 6)) + .12 * np.sin(th * 5 + r.uniform(0, 6)) + r.normal(0, .04, n)
    o = np.column_stack([rx * np.cos(th) * k, ry * np.sin(th) * k])
    V = np.vstack([np.column_stack([o + [cx, cy], np.full(n, z + .010)]), np.column_stack([o * .86 + [cx, cy], np.full(n, z + .012 + h)]), [[cx, cy, z + .014 + h * 1.4]]])
    F = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)]
    a.put(K.Piece(V, F).box_uv(r), "ice", col, .02, smooth=True, occ=0)


def hyo_ice(coll):
    """冰从洞口进去三四步就有：右壁一挂冰瀑、墙脚一排冰笋、顶上成片的冰溜子；到冰室是冰砖墙、顶天立地的冰柱和结冰的地面。"""
    a = Asm("ICE", 1341)
    r = a.rng
    P, w, h, t, q, R_, at = (HF[k] for k in ("path", "w", "h", "tan", "q", "ring", "at"))
    floor = lambda s_: float(np.interp(s_, q, P[:, 2]))
    zf = -5.06
    # ---- 隧道段
    for s0, s1, side, top in ((2.9, 4.9, 1, 4.6), (4.7, 6.3, 0, 3.4), (6.3, 7.9, 1, 4.0), (8.3, 9.9, 0, 3.8), (13.9, 16.0, 1, 4.4)):
        ice_curtain(a, s0, s1, side, top)
    for i in range(46):                                                                       # 墙脚的冰笋：挨着栈道两边
        s_, side = r.uniform(2.3, 9.0), int(r.integers(2))
        p = at(s_, 11.9 if side else .1, r.uniform(.26, .44))
        L = r.uniform(.12, .46)
        icicle(a, (p[0], p[1], floor(s_) + .0), L, .045 + .10 * L, up=True, n=7, col=ICE_C[i % 4])
    # ---- 顶上的冰溜子，一簇一簇
    for _ in range(38):
        s_, a_ = r.uniform(2.0, q[-1] - .8), r.uniform(3.8, 8.2)
        for _ in range(int(r.integers(3, 8))):
            u = np.clip(s_ + r.normal(0, .20), 1.8, q[-1] - .4)
            p = at(u, a_ + r.normal(0, .35), -.05)
            room = p[2] - np.interp(u, q, P[:, 2])
            mid = abs(a_ - 6) < 1.6
            L = r.uniform(.14, .55 if room > 2.5 else .22 if mid else .42)
            icicle(a, (p[0], p[1], p[2] + .04), L + .24, r.uniform(.024, .050), n=5, col=ICE_C[int(r.integers(3))])
    # ---- 冰室：冰砖墙
    ice_wall(a, (-5.6, 20.45, zf), 0.0, 4.4, 6, coll)
    ice_wall(a, (-8.60, 18.15, zf), pi / 2, 2.7, 5, coll)

    def ceil_z(x, y):
        j = int(np.argmin(np.abs(P[len(P) // 2:, 0] - x))) + len(P) // 2
        g = R_[j][2:-2]
        o_ = np.argsort(g[:, 1])
        return float(np.interp(y, g[o_, 1], g[o_, 2]))
    # ---- 顶天立地的冰柱：两股从上下长到一处，腰细两头粗，一圈圈的节
    for i in range(24):
        x = -7.9 + 4.7 * (i + r.uniform(-.3, .3)) / 23
        y = 16.45 + .22 * math.sin(x * 2) + r.normal(0, .17)
        z1 = ceil_z(x, y) + .06
        L = z1 - zf
        k = np.linspace(0, 1, 10)
        rr = r.uniform(.050, .115) * (.62 + 1.5 * (k - .45) ** 2 + .75 * np.exp(-k * 9)) * (1 + .13 * np.sin(k * r.uniform(16, 26) + r.uniform(0, 6)))
        p = np.column_stack([x + .03 * np.sin(k * 3 + i), np.full(10, y), zf - .03 + k * L])
        if i % 4 == 3:                                                                          # 有几根还没接上
            icicle(a, (x, y, z1), L * r.uniform(.35, .6), .06, n=8, col=ICE_C[i % 4])
            icicle(a, (x, y, zf), L * r.uniform(.12, .25), .10, up=True, n=8, col=ICE_C[i % 4])
            continue
        tb = K.tube(p, rr, 8, r, .04, caps=False)
        a.paint(tb, mix(np.tile(K.srgb(ICE_C[i % 4]), (80, 1)), "#7DBDE4", np.repeat(.45 * np.abs(np.sin(k * 9 + i)), 8)), "ice", smooth=True, occ=.3)
    solid(a, coll, "ice", (-5.6, 16.15, zf + 1.1), (4.8, .75, 2.4))
    for x, y, L, ww in ((-7.0, 19.5, .62, .15), (-6.4, 19.6, .40, .11), (-3.1, 19.5, .46, .12), (-2.6, 17.1, .34, .10), (-7.9, 17.0, .70, .16), (-7.5, 16.9, .48, .11), (-3.3, 17.0, .42, .11), (-4.5, 19.6, .32, .10), (-5.4, 17.05, .55, .13), (-6.2, 17.0, .30, .09)):
        icicle(a, (x, y, zf), L, ww, up=True, n=8, col=ICE_C[int(L * 100) % 4])
    # ---- 地面：薄冰一摊摊，冰边上是湿的水渍
    for cx, cy, rx, ry in ((-6.4, 19.35, 1.7, .62), (-3.4, 19.45, 1.0, .55), (-7.5, 17.4, .9, .7), (-4.4, 17.05, 1.6, .42), (-2.2, 17.3, .6, .35)):
        ice_sheet(a, cx, cy, zf, rx * 1.18, ry * 1.25, "#33505F", 0)
        ice_sheet(a, cx, cy, zf + .004, rx, ry)
    for s_, side, rx in ((3.4, 1, .55), (4.4, 0, .42), (5.6, 0, .55), (7.1, 1, .55), (8.8, 0, .50)):
        p = at(s_, 11.9 if side else .1, .42)
        ice_sheet(a, p[0], p[1], floor(s_) + .02, rx * 1.25, .46, "#33505F", 0)
        ice_sheet(a, p[0], p[1], floor(s_) + .026, rx, .30, "#C8E4F2", .035)
    return a.close(coll, occ=.35)


def hyo_works(coll):
    """石阶、木栏杆、洞里的木栈道和灯、标牌。"""
    a = Asm("WORKS_hyoketsu", 1342)
    r = a.rng
    x0, x1 = STAIR_X - STAIR_W / 2, STAIR_X + STAIR_W / 2
    for (y0, z0), (y1, z1), n in ((FLIGHT[0], FLIGHT[1], 13), (FLIGHT[2], FLIGHT[3], 15)):      # 两跑石阶
        for i in range(n):
            u, v = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            z = z0 + (z1 - z0) * (i + 1) / n
            c = np.r_[x0, x0 + STAIR_W * (np.arange(1, 3) / 3 + r.normal(0, .05, 2)), x1] if i % 2 else np.r_[x0, x0 + STAIR_W * (.5 + r.normal(0, .06)), x1]
            for p, w in zip(c[:-1], c[1:]):
                a.put(stub(r, w - p - .012, (v - u) + .06, .42, .025, .008).move((p + w) / 2, (u + v) / 2, z - .21), "rock", ["#8E8D87", "#83837F", "#999790", "#7B7C7A", "#A09D93"][int(r.integers(5))], .04)
    for i in range(3):
        for j in range(2):
            a.put(stub(r, STAIR_W / 2 - .012, .47, .42, .025, .008).move(x0 + STAIR_W * (j + .5) / 2, FLIGHT[1][0] + .235 + .467 * i, FLIGHT[1][1] - .21), "rock", ["#8E8D87", "#999790"][(i + j) % 2], .04)
    deck(a, coll, "stairs", [[(x0 - .02, y, z), (x1 + .02, y, z)] for y, z in [(FLIGHT[0][0] - .35, .03)] + FLIGHT + [(FLIGHT[3][0] + .4, PIT_Z)]])
    zs = lambda y: float(np.interp(y, [q for q, _ in FLIGHT], [z for _, z in FLIGHT]))
    for s, x in ((-1, x0 - .12), (1, x1 + .12)):                                                 # 两侧的圆木扶手，跟着石阶走
        ys = np.r_[np.linspace(-4.0, .1, 4), 1.5, np.linspace(1.5, 6.0, 4)[1:]]
        for y in ys:
            a.put(K.tube([(x, y, zs(y) - .5), (x, y, zs(y) + .95)], .055, 6, r, .03), "bark", LOG[int(r.integers(4))], .04, smooth=True)
        for u, v in zip(ys[:-1], ys[1:]):
            for h, t in ((.90, .050), (.46, .036)):
                a.put(K.tube([(x, u - .05, zs(u) + h), (x, v + .05, zs(v) + h)], t, 6, caps=False), "bark", "#B08D5C" if h > .5 else LOG[0], .04, smooth=True)
            solid(a, coll, "handrail", (x, (u + v) / 2, (zs(u) + zs(v)) / 2 + .35), (.12, v - u + .05, 1.5 + abs(zs(u) - zs(v))))
        kerb(a, (x - .02 * s, -4.1), (x - .02 * s, -4.0), .2, .1) if False else None
    # 坑沿一圈木栏杆（石阶口留着）
    Q = BA.inset(BA.ccw(RIM), -.62)
    i0 = int(np.argmin(np.hypot(Q[:, 0] - (x1 + .75), Q[:, 1] + 4.8)))
    Q = np.roll(Q, -i0, 0)
    keep = [p for p in Q if not (x0 - .6 < p[0] < x1 + .5 and p[1] < -3.4)]
    logs(a, coll, "rail", keep, lambda x, y: float(hyo_z(x, y)), .92, 1.6)
    # ---- 洞里：木栈道，两边压条，冰室里一段扶手
    P, w, t, q = HF["path"], HF["w"], HF["tan"], HF["q"]
    L = q[-1] - 1.7
    step = .30
    top = []
    for u in np.arange(.55, L, step):
        c = np.array([np.interp(u, q, P[:, k]) for k in range(3)])
        d = unit(np.array([np.interp(u, q, t[:, k]) for k in range(2)]))
        o = np.array([-d[1], d[0]])
        hw = .62 if u < 8.4 else .78
        A_, B_ = c + np.append(o * hw, .13), c - np.append(o * hw, -.13)
        PG.bar(a, r, tuple(A_), tuple(B_), step - .025, .05, ["#8F7358", "#7E644C", "#9C7F61"], "wood", lite=True)
        top.append([tuple(A_ + [0, 0, .028]), tuple(B_ + [0, 0, .028])])
    for s in SIDES:
        E = np.array([np.asarray(k_[0 if s > 0 else 1]) for k_ in top[::4]])
        for u, v in zip(E[:-1], E[1:]):
            PG.bar(a, r, tuple(u - [0, 0, .10]), tuple(v - [0, 0, .10]), .09, .12, TIMD, "wood", lite=True)
    p0 = np.asarray(top[0])
    d0 = np.append(t[0], 0) * .5
    deck(a, coll, "boards", [[tuple(p0[0] - d0 - [0, 0, .15]), tuple(p0[1] - d0 - [0, 0, .15])]] + top)
    for u in np.arange(9.0, L - .1, 1.15):                                                        # 冰室里的木扶手，只在冰墙那一侧
        c = np.array([np.interp(u, q, P[:, k]) for k in range(3)])
        d = unit(np.array([np.interp(u, q, t[:, k]) for k in range(2)]))
        o = np.array([-d[1], d[0]]) * (1 if np.array([-d[1], d[0]])[1] > 0 else -1)
        m = c + np.append(o * .74, 0)
        PG.bar(a, r, tuple(m + [0, 0, .0]), tuple(m + [0, 0, 1.0]), .07, .07, ["#7C4F33"], "wood", up=(1, 0, 0), lite=True)
        if u + 1.15 < L - .1:
            c2 = np.array([np.interp(u + 1.15, q, P[:, k]) for k in range(3)])
            m2 = c2 + np.append(o * .74, 0)
            for v in (.95, .52):
                PG.bar(a, r, tuple(m + [0, 0, v]), tuple(m2 + [0, 0, v]), .05, .07, ["#8A5A3A"], "wood", lite=True)
    # ---- 灯：一只只罩着铁网的矿灯
    for p, m in lamp_spots():
        a.put(K.lathe([(.02, -.13), (.070, -.10), (.080, .02), (.055, .10), (.02, .12)], 8).move(*m), "cold", "#EAF3FB", 0, smooth=True, occ=0)
        for g in range(4):                                                                       # 铁网罩
            a.put(K.tube([(m[0] + .088 * cos(g * pi / 2), m[1] + .088 * sin(g * pi / 2), m[2] + v) for v in (-.11, .0, .10)], .006, 4, caps=False), "iron", "#4A4E52", 0)
        a.put(K.lathe([(.090, 0), (.100, .02), (.05, .08), (.01, .10)], 8).move(m[0], m[1], m[2] + .09), "iron", "#4A4E52", 0)
        a.put(K.tube([tuple(p), tuple(m + [0, 0, .17])], .014, 4, caps=False), "iron", "#4A4E52", 0)
        mark(a, coll, "lantern", tuple(m), 0, reach=3.5, always=1)
    # ---- 牌子
    with a.at((-3.4, -5.6, float(hyo_z(-3.4, -5.6)) - .1), yaw=.18):                              # 白底竖牌
        PG.bar(a, r, (0, 0, -.3), (0, 0, 2.35), .30, .10, ["#F1EEE4"], "white", up=(0, -1, 0), lite=True)
        words(a, "天然記念物", (0, 2.06), .10, "#2B2624", y=-.056, vert=False, gap=.52) if False else None
        words(a, "鳴沢氷穴", (0, 1.38), .27, "#26221F", y=-.056, vert=True, gap=1.30)
        solid(a, coll, "sign", (0, 0, 1.1), (.34, .16, 2.3))
    with a.at((.55, -4.6, float(hyo_z(.55, -4.6))), yaw=-.22):
        PG.bar(a, r, (0, 0, -.3), (0, 0, 1.45), .08, .08, TIMD, "wood", up=(0, -1, 0), lite=True)
        PG.bar(a, r, (-.36, -.06, 1.18), (.36, -.06, 1.18), .035, .42, ["#5B4636"], "wood", lite=True)
        words(a, "入口", (0, 1.18), .24, "#F3ECDC", y=-.084)
    with a.at((mx := -2.9, 7.0, PIT_Z), yaw=-.5):                                                  # 坑底的告示
        for u in SIDES:
            PG.bar(a, r, (u * .42, 0, -.2), (u * .42, 0, 1.55), .06, .06, TIMD, "wood", up=(0, -1, 0), lite=True)
        PG.bar(a, r, (-.55, -.04, 1.25), (.55, -.04, 1.25), .03, .56, ["#EFEBDF"], "white", lite=True)
        words(a, "頭上注意", (0, 1.36), .17, "#B23A2A", y=-.062)
        words(a, "足元注意", (0, 1.14), .17, "#B23A2A", y=-.062)
        solid(a, coll, "sign", (0, 0, .8), (1.1, .12, 1.6))
    signpost(a, coll, 1.9, -17.4, float(hyo_z(1.9, -17.4)), [("氷穴入口", -1), ("売店", 1)], 0)
    for x, y, yaw in ((2.4, -7.4, pi + .2), (-3.6, -12.6, .9), (-10.0, 5.0, -pi / 2 - .2)):
        bench(a, coll, x, y, float(hyo_z(x, y)), yaw)
    return a.close(coll, occ=.8)


def hyo_hut(coll):
    """售票小屋：原木横拼的矮屋、很缓的人字顶、绿铁皮收边，西头连一段敞开的过厅，人从底下穿过去进林子。"""
    a = Asm("HUT", 1343)
    r = a.rng
    LG = ["#5A4538", "#66503F", "#4F3D32", "#6E5746"]
    with a.at((*HUT, 0)):
        hx, hy = 3.0, 2.2
        for s in SIDES:
            kerb(a, (-hx - .1, s * hy), (hx + .1, s * hy), .34, .16, .9, LAVA, "rock")
            kerb(a, (s * hx, -hy), (s * hx, hy), .34, .16, .9, LAVA, "rock")
        def logwall(u0, u1, z0, z1, holes=()):
            for i in range(int((z1 - z0) / .185)):
                z = z0 + .0925 + .185 * i
                spans = [(u0, u1)]
                for a0, a1, b0, b1 in holes:
                    if b0 < z < b1:
                        spans = [q for p in spans for q in ((p[0], min(p[1], a0)), (max(p[0], a1), p[1])) if q[1] - q[0] > .05]
                for p, q in spans:
                    a.put(K.tube([(p, 0, z), (q, 0, z)], .098, 8, caps=True), "bark", LG[int(r.integers(4))], .05, smooth=True)
        roof = lambda y: 3.42 - .62 * abs(y) / 2.9
        for yaw, w, c, holes in ((0, hx, (0, -hy), [(-2.3, -.5, 1.05, 2.05), (.6, 2.4, 1.05, 2.05)]), (pi, hx, (0, hy), [(-1.0, .6, 1.3, 2.0)]), (-pi / 2, hy, (-hx, 0), [(-.45, .45, .1, 2.1), (.9, 1.8, 1.05, 1.95)]), (pi / 2, hy, (hx, 0), [(-.8, .8, 1.2, 2.0)])):
            with a.at((*c, 0), yaw=yaw):
                logwall(-w - .12, w + .12, .12, 2.55, holes)
                a.put(K.Piece([(-w, .07, .1), (w, .07, .1), (w, .07, 2.6), (-w, .07, 2.6)], [(0, 1, 2, 3)]).box_uv(r), "wood", "#3F3229", 0)
                for a0, a1, b0, b1 in holes:
                    if b0 < .5:
                        boards(a, r, a0, a1, b0, b1, .0, cols=["#7A5C46", "#86674F"], w=.2)
                    else:
                        a.put(K.Piece([(a0, .02, b0), (a1, .02, b0), (a1, .02, b1), (a0, .02, b1)], [(0, 1, 2, 3)]).box_uv(r), "lamp", "#D9CFAE", 0)
                        lattice(a, r, a0, a1, b0, b1, -.03, max(2, int((a1 - a0) / .6)), 1, ["#B79A5E"], paper=False)
                    mark(a, coll, "window" if b0 > .5 else "door", ((a0 + a1) / 2, -.06, (b0 + b1) / 2 if b0 > .5 else .1), 0, w=a1 - a0, h=b1 - b0) if yaw != pi / 2 else None
        with a.at((0, -hy, 0)):                                                                 # 售票口的台面、雨篷、价目板
            PG.bar(a, r, (-2.4, -.22, 1.02), (-.4, -.22, 1.02), .36, .06, ["#A98C68"], "wood", bevel=.012)
            a.b(.75, 2.25, -.62, -.12, .1, .98, "#6B5443", "wood")
            boxes(a, .8, 2.2, -.40, .98, 8, .22, .22)
            for x in (-1.4,):
                a.b(x - .55, x + .55, -.10, -.06, 2.12, 2.42, "#F0ECE0", "white")
                words(a, "観覧券売場", (x, 2.27), .17, "#26221F", y=-.112)
        # 屋面：缓坡两面，瓦楞铁皮，绿边
        for s in SIDES:
            y1 = s * 2.95
            for i in range(9):
                x_, xx = -hx - .75 + (2 * hx + 1.5) * i / 9, -hx - .75 + (2 * hx + 1.5) * (i + 1) / 9
                V = [(x_ + .01, 0, 3.46), (xx - .01, 0, 3.46), (xx - .01, y1, roof(y1) + .04), (x_ + .01, y1, roof(y1) + .04)]
                a.put(K.Piece(V, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)] if False else [SH.orient(np.array(V), [(0, 1, 2, 3)], (0, 0, 0))[0]]).box_uv(r), "copper", ["#6F7D72", "#66746A", "#78867A"][i % 3], .03)
                PG.bar(a, r, (x_, 0, 3.49), (x_, y1, roof(y1) + .07), .035, .05, ["#5C6A60"], "copper", lite=True)
            a.put(K.Piece([(-hx - .75, 0, 3.38), (hx + .75, 0, 3.38), (hx + .75, y1, roof(y1) - .04), (-hx - .75, y1, roof(y1) - .04)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)] if False else [SH.orient(np.array([(-hx - .75, 0, 3.38), (hx + .75, 0, 3.38), (hx + .75, y1, roof(y1) - .04), (-hx - .75, y1, roof(y1) - .04)]), [(0, 1, 2, 3)], (0, 0, 9))[0]]).box_uv(r), "wood", "#5F4A3B", 0)
            PG.bar(a, r, (-hx - .78, y1, roof(y1)), (hx + .78, y1, roof(y1)), .05, .16, ["#3E6B4E"], "copper", lite=True)
            for x in np.arange(-hx - .5, hx + .6, .8):
                PG.bar(a, r, (x, s * .1, 3.31), (x, y1 * .985, roof(y1) - .11), .08, .12, LG, "wood", lite=True)
            for e in SIDES:
                PG.bar(a, r, (e * (hx + .78), 0, 3.43), (e * (hx + .78), y1, roof(y1)), .05, .17, ["#3E6B4E"], "copper", lite=True)
                V = [(e * hx, s * .0, 2.5), (e * hx, s * hy, 2.5), (e * hx, s * hy, roof(hy) - .1), (e * hx, 0, 3.35)]
                a.put(K.Piece(V, [SH.orient(np.array(V), [(0, 1, 2, 3)], (0, 0, 2.6))[0]]).box_uv(r), "bark", LG[1], .02)
        PG.bar(a, r, (-hx - .8, 0, 3.52), (hx + .8, 0, 3.52), .26, .07, ["#4E5C52"], "copper", lite=True)
        with a.at((-.6, -2.98, 3.02), yaw=0):                                                      # 屋顶上的大招牌
            for x in (-1.9, 1.9):
                PG.bar(a, r, (x, .04, -.2), (x, .04, .55), .07, .07, LG, "wood", up=(0, -1, 0), lite=True)
            a.b(-2.35, 2.35, -.03, .03, .06, .84, "#F4F1E8", "white")
            words(a, "天然記念物", (0, .70), .15, "#26221F", y=-.045)
            words(a, "鳴沢氷穴入口", (0, .36), .42, "#26221F", y=-.045)
        solid(a, coll, "hut", (0, 0, 1.5), (2 * hx + .3, 2 * hy + .3, 3.0))
        solid(a, coll, "hut", (1.5, -hy - .4, .5), (1.6, .6, 1.0))
        # 过厅：从屋檐西头伸出去的平顶棚
        X0, X1 = -hx - 4.9, -hx - .1
        for x in (X0 + .2, X1 - .05):
            for y in (-2.0, 0, 2.0):
                if x > X1 - .2 and abs(y) < 1:
                    continue
                PG.bar(a, r, (x, y, -.2), (x, y, 2.62), .16, .16, LG, "wood", up=(0, -1, 0), bevel=.014)
                solid(a, coll, "porch", (x, y, 1.3), (.2, .2, 2.6))
        for y in (-2.0, 2.0):
            PG.bar(a, r, (X0, y, 2.60), (X1, y, 2.70), .14, .18, LG, "wood", lite=True)
        for x in np.linspace(X0 + .1, X1 - .1, 7):
            PG.bar(a, r, (x, -2.5, 2.78), (x, 2.5, 2.78), .09, .11, LG, "wood", lite=True)
        a.B(X0 - .15, X1 + .1, -2.65, 2.65, 2.84, 2.90, "#6F7D72", "copper", b=.01)
        for y in (-2.67, 2.67):
            PG.bar(a, r, (X0 - .18, y, 2.85), (X1 + .1, y, 2.85), .05, .16, ["#3E6B4E"], "copper", lite=True)
        a.b(X0 + .9, X0 + 3.9, -2.62, -2.56, 2.30, 2.64, "#E9F0F2", "white")
        words(a, "ようこそ 青木ヶ原樹海へ", ((X0 * 2 + 4.8) / 2, 2.47), .17, "#2F5C86", y=-2.635)
        for y in (-.9, .9):                                                                       # 入口的矮闸
            pass
        paperlamp(a, coll, (X0 + X1) / 2, 0, 2.35, .14, .34)
        mark(a, coll, "lantern", (-1.4, -hy - .5, 2.2), 0, r=5.0)
        mark(a, coll, "folk", (-1.4, -hy - 1.3, .05), pi)
    return a.close(coll, occ=.8)


def hyo_wood(coll):
    """树海的地表：苔石、盘在石头上的树根、倒木、蕨。"""
    a = Asm("FOREST", 1344)
    r, f = a.rng, hyo_fields()
    ok = lambda x, y, m=.5: f["D"](x, y) > m and f["R"](x, y) > m and not (abs(x - HUT[0]) < 3.9 and abs(y - HUT[1]) < 3.2)
    n = 0
    while n < 215:
        x, y = r.uniform(-HX + 1.5, HX - 1.5), r.uniform(HY0 + 1.5, HY1 - 1.5)
        w = r.uniform(.45, 1.0) if r.random() < .72 else r.uniform(1.0, 2.1)
        if not ok(x, y, w * .5):
            continue
        n += 1
        z = sit(hyo_z, x, y, w)
        stone_at(a, x, y, z - w * .20, (w * r.uniform(1.0, 1.5), w * r.uniform(.8, 1.1), w * r.uniform(.6, .85)), moss=1.0, base=["#5F6264", "#6B6963", "#575A5C"][n % 3], near=.80)
        if w > 1.15:
            solid(a, coll, "rock", (x, y, z + w * .18), (w * .95, w * .8, w * .55))
    # 坑沿和石阶两边的石头
    Q = BA.resample(BA.ccw(RIM), .80, True)
    for x, y in Q:
        if STAIR_X - 1.35 < x < STAIR_X + 1.35 and y < -2.5:
            continue
        w = r.uniform(.45, .95)
        stone_at(a, x + r.normal(0, .12), y + r.normal(0, .12), float(hyo_z(x, y)) - w * .52, (w * 1.3, w, w * .75), moss=.95, base="#5F6264", n=11)
    zs = lambda y: float(np.interp(y, [q for q, _ in FLIGHT], [z for _, z in FLIGHT]))
    for s, x in ((-1, STAIR_X - 1.55), (1, STAIR_X + 1.55)):
        for y in np.arange(-3.4, 5.6, .72):
            for k in range(2):
                w = r.uniform(.45, .85)
                stone_at(a, x + s * (.10 + .75 * k) + r.normal(0, .08), y + r.normal(0, .12), zs(y) - w * .42 + .10 * k, (w, w * 1.1, w * .8), moss=.75 - .5 * (y > 3), base="#66686A", n=10)
    for i in range(22):                                                                         # 坑底散石
        q = BA.resample(BA.ccw(FLOOR), .1, True)
        x, y = q[int(r.integers(len(q)))]
        c = np.array([-.2, 7.0])
        x, y = c + (np.array([x, y]) - c) * r.uniform(.84, .97)
        if abs(x - STAIR_X) < 1.4 and y < 6.4 or (abs(x - MOUTH_X) < 1.7 and y > 8.2):
            continue
        w = r.uniform(.28, .75)
        stone_at(a, x, y, PIT_Z - w * .2, w, moss=.35, base="#5B5E60", n=10)
    # 坑壁：一层层摊开又冻住的熔岩，厚薄不一的扁块错着凸出来
    wall, tm = HF["wall"], HF["wall_tm"]
    pts, row, v = [], 0, .05
    while v < .97:
        hh = r.uniform(.055, .13)
        for u in np.arange(tm - 2.35, tm + 2.35, .27):
            pts.append((u * 5.2 + r.uniform(-.35, .35) + .6 * (row % 2), (v + r.uniform(-.012, .012)) * 4.5))
        v, row = v + hh, row + 1
    pts = np.array(pts)
    half = np.arctan2(TUNNEL[0][1] / 2, 2.55)
    for q, poly in zip(pts, BA.voronoi(pts, (pts[:, 0].min() - .3, .02), (pts[:, 0].max() + .3, 4.48))):
        u, v = q[0] / 5.2, q[1] / 4.5
        if len(poly) < 3 or r.random() < .34 or (abs(u - tm) < half + .20 and v > .38):
            continue
        cen, th = np.mean(poly, 0), r.normal(0, .20)                                       # 歪一点、大小各异，互相压着，别拼成石墙的样子
        A_ = cen + (BA.ccw(poly) - cen) @ np.array([[cos(th), sin(th)], [-sin(th), cos(th)]]) * r.uniform(.72, 1.18, 2)
        n = len(A_)
        B_ = BA.shrink(A_, .09)
        dep = r.uniform(.03, .20) + .34 * (r.random() < .25) * r.random() + .14 * max(0, float(nz(u * 1.6, v * 2.2, 1, 196)))
        g = r.normal(0, .10, 2)
        def f3(Q, d):
            P_ = wall(Q[:, 0] / 5.2, Q[:, 1] / 4.5)
            o = unit((P_[:, :2] - [0, 5.4]))
            return P_ - np.column_stack([o * np.asarray(d)[:, None], np.zeros(len(Q))])
        V = np.concatenate([f3(A_, np.full(n, -.10)), f3(A_ + (B_ - A_) * .25, np.full(n, dep * .62)), f3(B_, np.maximum(dep + (B_ - B_.mean(0)) @ g, .02))])
        F = [(e * n + k, e * n + (k + 1) % n, (e + 1) * n + (k + 1) % n, (e + 1) * n + k) for e in range(2) for k in range(n)] + [tuple(2 * n + k for k in range(n))]
        c0 = V[2 * n:].mean(0)
        if np.dot(np.cross(V[F[-1][1]] - V[F[-1][0]], V[F[-1][2]] - V[F[-1][1]]), [0 - c0[0], 5.4 - c0[1], 0]) < 0:
            F = [k[::-1] for k in F]
        N = BA.area_normals(V, F)
        b = mix(mix("#565A5C", "#7A766E", np.clip(.5 + 1.2 * float(nz(u * 2.2, v * 3, 1, 193)) + r.normal(0, .12), 0, 1)), "#6A5446", .28 * (r.random() < .25)) * (.80 + .22 * (1 - v))
        gk = np.clip(.85 * ss(.30, .85, N[:, 2]) + (.55 - .6 * v) * .6 + .5 * nz(V[:, 0] + V[:, 1], V[:, 2], 1.0, 194), 0, .85)
        c = mix(np.tile(b, (3 * n, 1)) * np.repeat([.52, .92, 1.05], n)[:, None], mix("#58733A", "#86A04C", np.clip(.5 + nz(V[:, 0] - V[:, 1], V[:, 2], 1.6, 195), 0, 1)), gk)
        uv = np.concatenate([A_, A_, B_])
        a.paint(K.Piece(V, F, None, uv[[k for f_ in F for k in f_]]), c, "lava", smooth=True, nrm=N, occ=.85)
    # 嵌着的大块、石缝里的蕨、从坑沿垂下来的细根
    fp = []
    for i in range(34):
        u, v = tm + r.uniform(-2.3, 2.3), r.uniform(.10, .93)
        if abs(u - tm) < .80 and v > .20:
            continue
        p, q = wall(np.array([u, u]), np.array([v, min(v + .03, 1)]))
        o = unit(np.append(p[:2] - [0, 5.4], 0))
        w = r.uniform(.45, 1.15)
        c = p + o * w * .22
        stone_at(a, c[0], c[1], c[2] - w * .4, (w * 1.35, w * .75, w * .85), moss=.55 if v < .6 else .15, base=["#5B5E60", "#67655F", "#545759"][i % 3], n=12, yaw=math.atan2(o[1], o[0]) + pi / 2 + r.normal(0, .15))
        if i % 2:
            fp.append((*(p - o * .12 + [0, 0, w * .22]), r.uniform(.8, 1.3)))
    fern(a, fp, .46)
    for i in range(44):
        u = tm + r.uniform(-2.2, 2.2)
        p = wall(np.array([u]), np.array([.02]))[0]
        o = unit(np.append(p[:2] - [0, 5.4], 0))
        L = r.uniform(.5, 1.7)
        k = np.linspace(0, 1, 5)
        q = p - np.outer(.10 + .10 * np.sin(k * 5 + i), o) - np.outer(k * L, UP) + np.outer(r.normal(0, .05, 5), [-o[1], o[0], 0])
        a.put(K.tube(q, .020 * (1 - .7 * k), 4, caps=False), "bark", "#6B584A", .06, smooth=True)
    for x, y, w in ((MOUTH_X - 1.75, 9.05, .95), (MOUTH_X + 1.75, 8.95, 1.05), (MOUTH_X + 2.4, 8.5, .6)):
        stone_at(a, x, y, PIT_Z - w * .25, (w * 1.2, w * .8, w * .9), moss=.35, base="#5B5E60", n=13, bevel=.06)
    # ---- 树、树根
    spots = []
    k = 0
    while len(spots) < 40 and k < 4000:
        k += 1
        x, y = r.uniform(-HX + .8, HX - .8), r.uniform(HY0 + .8, HY1 - .8)
        if not ok(x, y, 1.0) or f["R"](x, y) < 1.5 or any(math.hypot(x - u, y - v) < 3.6 for u, v, _ in spots) or (abs(x + 1) < 2.2 and y < -14):
            continue
        spots.append((x, y, ["spruce", "spruce", "spruce", "oak", "spruce", "birch", "oak"][len(spots) % 7]))
    for i, (x, y, kind) in enumerate(spots):
        z = float(hyo_z(x, y))
        h = r.uniform(12, 18) if kind == "spruce" else r.uniform(8, 13)
        tree(a, coll, kind, x, y, z, h)
        m = int(r.integers(4, 7))
        for j in range(m if i < 30 else 3):                                                       # 根贴着起伏的熔岩爬
            t = j * TAU / m + r.uniform(-.4, .4)
            L = r.uniform(1.4, 3.4)
            u = np.linspace(0, 1, 7)
            t2 = t + np.cumsum(r.normal(0, .16, 7))
            px = x + np.r_[0, np.cumsum(np.cos(t2[1:]) * L / 6)]
            py = y + np.r_[0, np.cumsum(np.sin(t2[1:]) * L / 6)]
            if min(f["D"](q, v) for q, v in zip(px, py)) < .1 or min(f["R"](q, v) for q, v in zip(px, py)) < -.1:
                continue
            rr = (.15 + .005 * h) * (1 - .78 * u)
            pz = np.array([float(hyo_z(q, v)) for q, v in zip(px, py)]) + rr * .55 + .05 * np.sin(u * 9 + i) + .22 * (1 - u) ** 4
            pz[-1] -= .12
            tb = K.tube(np.column_stack([px, py, pz]), rr, 5, r, .06, caps=False)
            c = mix(np.tile(K.srgb(["#6E5B4C", "#7B6858", "#64544A"][i % 3]), (35, 1)), "#6F8A40", .65 * ss(.1, .9, unit(tb.V - np.repeat(np.column_stack([px, py, pz]), 5, 0))[:, 2] + .4 * nz(tb.V[:, 0], tb.V[:, 1], 1.1, 181)))
            a.paint(tb, c, "bark", smooth=True, occ=.7)
    # ---- 倒木
    for x, y, yaw, L, w in ((-13.5, -12.0, .6, 5.2, .24), (14.6, 3.6, 2.0, 6.0, .28), (-12.6, 14.6, -.4, 4.6, .22), (11.6, 17.4, .9, 5.0, .22), (13.8, -6.0, -.7, 4.0, .20)):
        d = np.array([cos(yaw), sin(yaw)])
        u = np.linspace(-.5, .5, 6)
        q = np.array([x, y]) + np.outer(u * L, d)
        z = np.array([float(hyo_z(*p)) for p in q])
        z = np.polyval(np.polyfit(u, z, 1), u) + w * .8 + max(0, float((z - np.polyval(np.polyfit(u, z, 1), u)).max())) * .6
        tb = K.tube(np.column_stack([q, z]), w * (1 - .35 * (u + .5)), 8, r, .05)
        c = mix(np.tile(K.srgb("#6B584A"), (48, 1)), "#7C9846", .8 * ss(.0, .8, unit(tb.V - np.repeat(np.column_stack([q, z]), 8, 0))[:, 2] + .4 * nz(tb.V[:, 0], tb.V[:, 1], .9, 182)))
        a.paint(tb, c, "bark", smooth=True)
        solid(a, coll, "log", (x, y, float(z.mean())), (L, w * 2, w * 2), yaw)
    # ---- 蕨、小草、苔团
    pts = []
    while len(pts) < 128:
        x, y = r.uniform(-HX + 1, HX - 1), r.uniform(HY0 + 1, HY1 - 1)
        if ok(x, y, .15) and (f["R"](x, y) < 3 or f["D"](x, y) < 2.4 or r.random() < .35):
            pts.append((x, y, float(hyo_z(x, y)) - .02, r.uniform(.8, 1.5)))
    fern(a, pts, .50)
    for i in range(60):
        x, y = r.uniform(-HX + 1, HX - 1), r.uniform(HY0 + 1, HY1 - 1)
        if not ok(x, y, .3):
            continue
        k = r.uniform(.35, .9)
        BA.puff(a, (x, y, float(hyo_z(x, y)) - .04), (k, k * r.uniform(.7, 1), k * .34), ["#7F9C46", "#8DAA50", "#6C8A3E"][i % 3], 9, 2, .12, "moss", under=False, k0=.74)
    for x, y, s in ((-4.6, -4.6, 1.0), (2.6, -4.8, .9), (6.6, -1.6, 1.0), (7.6, 3.6, 1.1), (-7.4, 3.8, 1.1), (-7.0, 7.4, 1.0), (4.6, 9.4, 1.1), (-3.2, 10.0, 1.2), (.4, 10.2, 1.1)):                # 坑沿上垂着枝条的灌木
        z = float(hyo_z(x, y))
        BA.puff(a, (x, y, z + .32 * s), (.50 * s, .50 * s, .36 * s), "#4C7034", 7, 2, .20, "moss", k0=.5)      # 只当暗芯，外面全靠一层层叶子
        m = 135
        d = unit(r.normal(0, 1, (m, 3)) * [1, 1, .6] + [0, 0, .25])
        t_ = r.uniform(.66, 1.02, (m, 1))
        BA.leaves(a, np.array([x, y, z + .35 * s]) + d * t_ * [.72 * s, .72 * s, .55 * s], d * .45 + r.normal(0, .75, (m, 3)) + [0, 0, .15], r.uniform(.22, .36, m), .15, BA.shades_of(r, ("#6B9340", "#83AC4C", "#567A38", "#95BB5A"), m) * (.52 + .55 * np.clip((t_ - .6) * 1.5 + .35 * d[:, 2:3], 0, 1)), nrm=d + [0, 0, .6], sway=.03, fold=.12)
    return a.close(coll, occ=1.0)


HYO_GRIT = 90


def hyo_ground(coll, others):
    a = Asm("GROUND_hyoketsu", 1345)
    r, f = a.rng, hyo_fields()
    loop = hyo_pit(a, coll)
    hyo_tunnel(a, coll, loop)
    hole = HF["rimpts"][:, :2]
    G = BA.jitter_grid(r, -HX, HX, HY0, HY1, .92)
    lines = []
    for P, c in f["D"].contour(.0, .7) + f["D"].contour(.3, 1.0):
        lines += BA.runs(P, f["R"](*P.T) > .35, c)
    P2, tris = plate_mesh(rect(-HX, HX, HY0, HY1, 1.6), [hole], lines, G, .10)
    V = np.column_stack([P2, hyo_z(*P2.T)])
    d_ = ((P2[:, None] - hole[None]) ** 2).sum(2)
    near = np.sqrt(d_.min(1)) < 1e-3
    V[near] = HF["rimpts"][d_[near].argmin(1)]

    def bare(x, y):
        """露出来的熔岩（<0）：鼓包的陡面上成片，离路边一尺就收住。"""
        h = .30
        gx, gy = (hyo_z(x + h, y) - hyo_z(x - h, y)) / (2 * h), (hyo_z(x, y + h) - hyo_z(x, y - h)) / (2 * h)
        return .30 + .7 * (1 - ss(.15, 1.0, f["D"](x, y))) - nz(x, y, .55, 183) - 1.7 * (1 - 1 / np.sqrt(1 + gx * gx + gy * gy))
    # 路边、熔岩和苔的分界吸附到线上；洞沿的点不动，可站面仍按吸附前的网格算
    S1, path_, on1, edge = snap(P2, tris, f["D"], lock=near, relax=0)
    S2, lava_, on2, _ = snap(S1, tris, bare, lock=near | (f["D"](*S1.T) < -.02), rail=on1)
    lava_ = islands(S2, tris, lava_, .7)
    VS = np.column_stack([S2, hyo_z(*S2.T)])
    VS[near] = V[near]
    soft = lambda V, k: 1 - ss(0, k, np.abs(bare(V[:, 0], V[:, 1])))                              # 分界两侧颜色互相让一让
    who = lambda c, n: np.where(path_, "gravel", np.where(lava_, "lava", "moss"))
    lay(a, VS, tris, who, {"gravel": lambda V, N: mix("#6E6860", "#8A8377", np.clip(.5 + nz(V[:, 0], V[:, 1], .5, 184), 0, 1)), "lava": lambda V, N: mix(mix(basalt(V, N), "#6F8A42", .35), "#66803E", .55 * soft(V, .16)), "moss": lambda V, N: mix(mossy(V, N), "#5F6E3E", .45 * soft(V, .12))}, occ=.9, steep=("rock", "lava"))
    strew(a, VS, tris, edge, 13451, HYO_GRIT, 0, side=.15, pal=("#6B6966", "#7D7871", "#5E5D5C", "#8A847A"))
    ob = a.close(coll, occ=1.3, others=others)
    walk_lite(coll, "ground", V, tris, rect(-HX, HX, HY0, HY1), [thin_loop(hole, .06)], tol=.10, limit=900, weight=lambda x, y: np.where(f["D"](x, y) < .4, 2.4, 1.0))
    walkmesh(coll, "pit", [np.round(q, 2) for q in HF["slope"] + HF["floor"]])
    return ob


def hyoketsu(coll):
    hyo_ground(coll, ())
    hyo_wood(coll)
    hyo_ice(coll)
    hyo_works(coll)
    hyo_hut(coll)
    t = Asm("TMP", 79)
    n = len(HF["rimpts"])
    for i in range(0, n, 4):                                                                     # 坑壁：石阶那侧的坡能走，其余挡住
        p, q = HF["rimpts"][i], HF["rimpts"][(i + 4) % n]
        m, d = (p + q) / 2, q - p
        if m[1] < 1.5:
            continue
        o = unit(np.append(m[:2] - [0, 5.0], 0))
        if abs(m[0] - MOUTH_X) < 2.3 and m[1] > 7:
            continue
        solid(t, coll, "pit", (m[0] + o[0] * .75, m[1] + o[1] * .75, -2.5), (float(np.hypot(d[0], d[1])) + .3, .9, 4.6), math.atan2(d[1], d[0]))
    for x, w in ((-2.55, 3.3), (3.25, 2.1)):                                                       # 洞口两边
        solid(t, coll, "pit", (x, 9.95, -2.5), (w, .8, 4.6))
    solid(t, coll, "pit", (MOUTH_X, 9.95, -1.15), (3.2, .8, 1.9))
    for x, y, z, yaw in ((-.8, -17.0, .05, .2), (.4, -10.6, .05, 2.8), (-1.9, 7.6, PIT_Z, pi - .4), (-5.0, 18.2, -4.9, pi)):
        mark(t, coll, "folk", (x, y, z), yaw)


# ============================================================================ 远景：几百到两千多面，全用顶点色，颜色取近景同一套目标色
def far_plate(a, outer, zf, colf, lines, step, hole=()):
    r = a.rng
    lo, hi = outer.min(0), outer.max(0)
    P2, tris = plate_mesh(outer, hole, lines, BA.jitter_grid(r, lo[0], hi[0], lo[1], hi[1], step), .4)
    z = zf(*P2.T)
    c = np.repeat(P2[np.array(tris)].mean(1), 3, 0)                                       # 地类按三角形重心定，深浅按各角的位置定
    col = colf(*c.T, *P2[np.array(tris)].reshape(-1, 2).T)
    V = np.column_stack([P2, z])[np.array(tris)].reshape(-1, 3)                          # 每个三角一种颜色，边界才干净
    N = np.repeat(BA.area_normals(np.column_stack([P2, z]), tris)[np.array(tris)].reshape(-1, 3)[None], 1, 0)[0]
    a.paint(K.Piece(V, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]).box_uv(), col, "tone", smooth=True, nrm=N, occ=.4)


def far_house(a, at, hx, hy, z1, rx, ry, ze, zr, hr, wall="#A39A88", roof="#A08F6C", foot="#5F4F42", gable=False, yaw=0.0):
    """盒子加四坡（或两坡）顶。"""
    with a.at((*at, 0), yaw=yaw):
        q = rect(-hx, hx, -hy, hy)
        for z0, z2, c in ((-1.2, z1 * .45, foot), (z1 * .45, z1, wall)):
            V = [(*p, z) for z in (z0, z2) for p in q]
            a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "tone", c, 0)
        E = [(*p, ze) for p in rect(-rx, rx, -ry, ry)]
        L = [(*p, ze - .35) for p in rect(-rx + .1, rx - .1, -ry + .1, ry - .1)]
        T_ = [(-hr, 0, zr), (hr, 0, zr)]
        V = E + T_ + L
        F = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2), (9, 6, 0, 3), (9, 8, 7, 6)]
        k = np.array([.92] * 4 + [1.04] * 2 + [.6] * 4)
        a.put(K.Piece(V, F).box_uv(), "tone", roof, 0, k=k)
        if gable:
            for s in SIDES:
                a.put(K.Piece([(s * (hx + .02), -hy, z1), (s * (hx + .02), hy, z1), (s * (hx + .02), 0, zr - .3)], [(0, 1, 2) if s > 0 else (2, 1, 0)]).box_uv(), "tone", wall, 0)


def oshino_far(coll):
    a = Asm("OSHINO_far", 1391)
    f = oshino_fields()

    def col(x, y, u, v):
        p, d = f["P"](x, y), f["D"](x, y)
        n = nz(u, v, .22, 95)
        c = np.where((d < 0)[:, None], mix("#A99A80", "#BDAE93", np.clip(.5 + n, 0, 1)), mix("#549B2C", "#68B138", np.clip(.5 + n, 0, 1)))
        w = mix(mix("#4E8F97", "#3E86A8", ss(-.4, -1.6, f["P"](u, v))), "#1C5FA3", ss(-1.8, -3.2, f["P"](u, v)))
        w = np.where((np.hypot(x - ISLE[0], y - ISLE[1]) < RIN)[:, None], K.srgb("#2464A8"), w)
        return np.where((p < .05)[:, None], w, c)
    zf = lambda x, y: np.where(f["P"](x, y) < .12, -.44, np.maximum(oshino_z(x, y, True), -.34))
    lines = f["P"].contour(.25, 2.6, 6) + f["P"].contour(-.05, 2.6, 6)
    far_plate(a, rect(-OX, OX, -OY, OY, 8), zf, col, lines + [q for P, c in f["D"].contour(.0, 4.5, 8) for q in BA.runs(P, f["P"](*P.T) > 1.0, c)], 6.5)
    far_house(a, SHOP_P, 7.2, 3.4, 3.4, 7.9, 4.15, 3.95, 7.1, 5.0, "#CFC4AC", "#A8946E")
    with a.at((*SHOP_P, 0)):
        a.put(K.Piece([(-8.7, -5.75, 2.62), (8.7, -5.75, 2.62), (8.7, -3.4, 3.22), (-8.7, -3.4, 3.22)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "tone", "#636A6D", 0)
    far_house(a, MUSE, 7.8, 4.0, 3.0, 9.3, 5.5, 3.25, 9.0, 6.0, "#CFC4AC", "#96876A")
    far_house(a, HALL, 2.4, 1.9, 1.0, 3.65, 3.1, 2.95, 5.75, 1.9, "#6E5846", "#94866A")
    far_house(a, MILL, 2.3, 1.85, 2.9, 3.35, 3.25, 2.95, 5.45, 1.15, "#7A6552", "#A3906A", "#6C5847")
    for (cx, cy), c in ((SHOP_A, "#6B7174"), (SHOP_B, "#77624F")):
        far_house(a, (cx, cy), 3.35, 3.75, 2.9, 4.3, 4.6, 2.95, 5.05, 4.3, "#D9CFB8", c, "#8A715B", True)
    far_house(a, IKEM, 3.0, 2.35, 2.9, 4.2, 3.4, 2.95, 6.5, 2.0, "#7A6552", "#8E7E62", "#5C4A3C", yaw=pi / 2)
    far_house(a, HUT2, 2.7, 2.0, 2.4, 3.7, 3.2, 2.5, 5.75, 1.9, "#D0C1A0", "#96876A", "#6C5847", yaw=.12)
    far_house(a, TEI2, 1.35, 1.35, .5, 2.1, 2.1, 2.5, 4.5, .1, "#7E634C", "#94866A")
    with a.at((*TENBO, 0)):
        a.b(-6.2, 6.2, -3.7, 3.7, 0, 2.95, "#DAD5C6", "tone")
        a.b(-6.75, 6.75, -4.45, 4.45, 2.9, 3.63, "#EFEBDF", "tone")
    for x, y0, y1 in ((-2.35, -28.7, -16.2), (6.45, -34.5, -30.5), (6.45, -25.4, -17.1)):                       # 摊子连成的两排顶
        V = [(x - 1.55, y0, 2.36), (x + 1.55, y0, 2.36), (x, y0, 3.02), (x - 1.55, y1, 2.36), (x + 1.55, y1, 2.36), (x, y1, 3.02)]
        a.put(K.Piece(V, [(0, 1, 2), (4, 3, 5), (1, 4, 5, 2), (3, 0, 2, 5), (0, 3, 4, 1)]).box_uv(), "tone", "#8B7660", 0)
        a.b(x - .9, x + .9, y0 + .4, y1 - .4, 0, 2.3, "#8A6F57", "tone")
    a.b(11.9, 21.1, -13.55, -9.7, -.2, .40, "#A08362", "tone")
    t = np.linspace(0, TAU, 13)
    V = [(WHEEL2[0] + x, WHEEL2[1] + q * cos(b), WHEEL2[2] + q * sin(b)) for x in (-.4, .4) for q in (2.2, 1.8) for b in t[:-1]]
    F = [(k * 24 + i, k * 24 + (i + 1) % 12, k * 24 + 12 + (i + 1) % 12, k * 24 + 12 + i) for k in range(2) for i in range(12)] + [(i, (i + 1) % 12, 24 + (i + 1) % 12, 24 + i) for i in range(12)]
    a.put(K.Piece(V, F + [f_[::-1] for f_ in F]).box_uv(), "tone", "#5A4738", 0)
    wx, wy, wz = WHEEL_AT
    V = [(wx + q * cos(b), wy + y, wz + q * sin(b)) for y in (-.33, .33) for q in (1.82, 1.45) for b in t[:-1]]
    F = [(k * 24 + i, k * 24 + (i + 1) % 12, k * 24 + 12 + (i + 1) % 12, k * 24 + 12 + i) for k in range(2) for i in range(12)] + [(i, (i + 1) % 12, 24 + (i + 1) % 12, 24 + i) for i in range(12)]
    a.put(K.Piece(V, F + [f_[::-1] for f_ in F]).box_uv(), "tone", "#7C6A52", 0)
    for p0, p1, w, h in (((3.0, -1.0), (10.2, -1.0), 1.7, .5), ((17, 5.7), (17, 10), 1.6, .15), ((-15, 6.4), (-15, 11.6), 1.6, .4)):
        d = unit(np.subtract(p1, p0))
        o = np.array([-d[1], d[0]]) * w / 2
        m = np.add(p0, p1) / 2
        V = [(*(np.array(p) + s * o), z) for p, z in ((p0, .05), (m, h), (p1, .05)) for s in SIDES]
        a.put(K.Piece(V, [(0, 1, 3, 2), (2, 3, 5, 4), (2, 3, 1, 0), (4, 5, 3, 2)]).box_uv(), "tone", "#A08567", 0)
    a.close(coll, occ=1.6)


def shiraito_far(coll):
    a = Asm("SHIRAITO_far", 1392)
    r, f = a.rng, shira_fields()
    ns, nk = 46, 8
    s = np.linspace(0, C_L, ns + 1)
    c = on_c(s)
    H = top_z(c[:, 0], c[:, 1])
    k = np.array([0, .12, .30, .50, .62, .70, .85, 1.0])
    G = np.array([c_at(s, -1.0 + (H + 1.0) * q) for q in k])
    V = G.reshape(-1, 3)
    m = ns + 1
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(nk - 1) for i in range(ns)]
    if (np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])[:2] @ nm_c(0.0)) < 0:
        F = [q[::-1] for q in F]
    S_, H_ = np.tile(s, nk), np.tile(H, nk)
    wet = bare(S_, V[:, 2])
    n1 = nz(S_ * .5, V[:, 2] * .5, 1, 128)
    cc = mix(mix("#40602E", "#6A873D", np.clip(.42 + 1.4 * n1, 0, 1)), "#3D4340", .9 * wet)
    a.paint(K.Piece(V, F).box_uv(), cc, "tone", smooth=True, occ=.5)
    g = np.random.default_rng(7)

    def fall(q, w, z1, col="#DDE8EA"):
        z = np.array([z1, z1 * .6, z1 * .3, .05])
        o = np.maximum.accumulate(cliff_off(np.full(4, q), z, float(np.interp(q, s, H))) + 1.0)
        n_, c0 = nm_c(q), on_c(q)
        t = np.array([-n_[1], n_[0]])
        P = [(*(c0 + n_ * o[i] + e * t * w / 2), z[i]) for i in range(4) for e in SIDES]
        a.put(K.Piece(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)] if np.cross([*t, 0], [0, 0, -1])[:2] @ n_ > 0 else [(2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i) for i in range(3)]).box_uv(), "tone", col, 0, occ=0)
    hh = lambda q: float(np.interp(q, s, H))
    fall(S_MAIN, 3.0, hh(S_MAIN) - 1, "#E6F0F2")
    fall(S_MAIN - 2.7, 1.1, hh(S_MAIN) * .86, "#E6F0F2")
    for d in shira_plan():                                                                   # 细流远看并成一道道灰白
        if d["kind"] == THREAD and d["z0"] is None and d["cut"] == 0 and d["w"] > .5:
            fall(d["q"], d["w"] * 1.1, d["z1"], "#CBDBDD")
        elif d["kind"] == THREAD and d["cut"] > 0 and d["w"] > 1.9:
            fall(d["q"], .42 * d["w"], d["z1"], "#7F9593")
    foot = c_at(np.linspace(0, C_L, 40), 0.0, -.6)[:, :2]
    ins = foot[foot[:, 1] > -40]
    outer = np.vstack([ins, np.column_stack([np.linspace(ins[-1, 0], ins[0, 0], 9)[1:-1], np.full(7, -40.0)])])

    def low(x, y, u, v):
        w, d = f["W"](x, y), f["D"](x, y)
        n = nz(u, v, .2, 132)
        c_ = np.where((d < -.6)[:, None], K.srgb("#A9A193"), mix("#549B2C", "#68B138", np.clip(.5 + n, 0, 1)))
        return np.where((w < .05)[:, None], mix("#3F8590", "#2A6676", ss(-.6, -4, f["W"](u, v))), c_)
    far_plate(a, outer, lambda x, y: np.maximum(valley_z(x, y), 0.0), low, f["W"].contour(.05, 3.0, 8), 6.0)
    top = G[-1][G[-1][:, 1] > -39.9][:, :2]
    outer = np.vstack([top, arr2(55, -40, 55, -15, 55, 8, 55, 30, 25, 30, 0, 30, -25, 30, -55, 30, -55, 8, -55, -15, -55, -40)])
    far_plate(a, outer, plateau_z, lambda x, y, u, v: np.where((f["U"](x, y) < .1)[:, None], K.srgb("#5D8F9A"), mix("#4F9029", "#63A636", np.clip(.5 + nz(u, v, .15, 138), 0, 1))), [], 10.0)
    q = 3.0
    while q < C_L - 2:
        c0, n_ = on_c(q), nm_c(q)
        side = max(float(ss(S_MAIN + 32, S_MAIN + 48, q)), float(ss(S_MAIN - 5, S_MAIN - 14, q)))
        if abs(q - S_MAIN) > 2.6 and hh(q) > 4:
            w = g.uniform(1.0, 1.7) * (1 + .4 * side)
            BA.puff(a, c_at(q, hh(q) * .985, -.3 * w), (w * 1.1, w * 1.1, w * .8), ["#5A8640", "#456F33", "#6C9A44"][int(g.integers(3))], 6, 2, .15, "tone", k0=.55, lo=-1.0)
            if side > .5:
                BA.puff(a, c_at(q + .8, hh(q) * .985 - 2.0, -.3), (w * .8, w * .8, w * .8), "#587F39", 6, 2, .15, "tone", k0=.5, lo=-1.0)
        q += g.uniform(3.0, 4.8)
    a.b(-13.8, 4.4, -35.5, -33.3, 1.9, 2.3, "#8F785E", "tone")
    a.b(11.4, 17.8, -18.0, -13.2, .6, 1.42, "#93795C", "tone")
    a.close(coll, occ=2.0)


def hyoketsu_far(coll):
    a = Asm("HYOKETSU_far", 1393)
    f = hyo_fields()

    def col(x, y, u, v):
        d, p = f["D"](x, y), f["R"](x, y)
        c = np.where((d < 0)[:, None], K.srgb("#7C756B"), mix("#58733A", "#86A04C", np.clip(.5 + .8 * nz(u, v, .3, 157), 0, 1)))
        return np.where((p < 0)[:, None], K.srgb("#3C3F3D"), c)
    zf = lambda x, y: np.where(f["R"](x, y) < -.2, -1.6, hyo_z(x, y))
    far_plate(a, rect(-HX, HX, HY0, HY1, 5.5), zf, col, f["R"].contour(.1, 2.4, 6) + f["R"].contour(-.6, 2.4, 6) + [q for P, c in f["D"].contour(.0, 2.4, 8) for q in BA.runs(P, f["R"](*P.T) > .8, c)], 4.2)
    far_house(a, HUT, 3.0, 2.2, 2.6, 3.75, 2.95, 2.85, 3.5, 3.75, "#5E4A3C", "#6F7D72", "#54443A", True)
    x0, x1 = HUT[0] - 7.9, HUT[0] - 3.1
    a.b(x0 - .15, x1 + .1, HUT[1] - 2.65, HUT[1] + 2.65, 2.72, 2.92, "#66746A", "tone")
    for x in (x0 + .2, x1 - .05):
        for y in (-2.0, 2.0):
            a.b(x - .09, x + .09, HUT[1] + y - .09, HUT[1] + y + .09, -.2, 2.72, "#5A4538", "tone", skip="bt")
    a.b(HUT[0] - 2.95, HUT[0] + 1.75, HUT[1] - 3.03, HUT[1] - 2.95, 3.08, 3.86, "#F1EEE4", "tone")
    a.close(coll, occ=1.2)


# ============================================================================ 入口
def backdrop(n):
    """检查图的四周：场地外面一圈草地，几棵替身树（只在图里，不导出）。"""
    c = bpy.context.scene.collection
    hx, y0, y1, zf = SITES[n]
    g = np.arange(-160, 161, 4.0)
    X_, Y_ = np.meshgrid(g, g)
    z = np.vectorize(zf)(X_, Y_)
    V = np.column_stack([X_.ravel(), Y_.ravel(), z.ravel() - .02])
    k = len(g)
    F = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(k - 1) for i in range(k - 1) if not (-hx + 1 < (g[i] + g[i + 1]) / 2 < hx - 1 and y0 + 1 < (g[j] + g[j + 1]) / 2 < y1 - 1)]
    me = bpy.data.meshes.new("STAGE_Ring")
    me.from_pydata(V.tolist(), [], F)
    me.materials.append(K.mat_flat("MAT_STAGE_Ring", "#5DA630"))
    c.objects.link(bpy.data.objects.new("STAGE_Ring", me))


def stand_trees(coll):
    """MARK_tree 的替身：树干加几团叶子，看位置和疏密用。"""
    a = Asm("STAGE_trees", 9)
    for m in [o for o in coll.objects if o.name.startswith("MARK_tree")]:
        x, y, z = m.location
        h = m["h"]
        a.put(K.tube([(x, y, z - .3), (x, y, z + h * .45)], [.012 * h + .09, .008 * h + .04], 7), "bark", "#6E5A4A", 0, smooth=True)
        if m["kind"] == "spruce":
            for t in np.linspace(.22, .92, 6):
                a.put(K.lathe([(h * .20 * (1.05 - t), h * (t - .09)), (.02, h * (t + .12))], 9).move(x, y, z), "plant", "#3F6B45", .05, smooth=True)
        else:
            col = dict(oak="#6C9A42", birch="#94B457", sakura="#EFC3CF").get(m["kind"], "#6C9A42")
            for i in range(6):
                q = i * 2.4
                BA.puff(a, (x + .17 * h * cos(q) * (i > 0), y + .17 * h * sin(q) * (i > 0), z + h * (.62 + .05 * (i % 3))), (h * .20, h * .20, h * .16), col, 9, 3, .1)
    if a.V:
        a.done(bpy.context.scene.collection, occ=0)


VIEWS = {
    "oshino": {"top": ((0, -1, 100), (0, -.9, 0), 36, (1500, 1280)), "front": ((2.0, -45, 5.5), (2, 0, 1.5), 26, (1600, 900)), "air": ((40, -46, 34), (0, -2, 0), 32, (1600, 1000)), "street": ((24.6, -34.5, 1.65), (31.6, -24, 1.7), 22, (1600, 950)), "waku": ((-3.4, -15.0, 1.65), (-9.6, -3.0, .1), 24, (1600, 950)),
               "naka": ((13.6, -6.0, 1.7), (20.4, 8.0, 1.0), 24, (1600, 950)), "axis": ((-4, -31, 1.7), (3, 20, 3.6), 24, (1600, 950)), "stones": ((3.0, -14.0, 1.6), (9.0, -9.6, -.5), 30, (1600, 950)), "eave": ((-9.8, -5.4, 1.0), (-13.2, -.8, 2.9), 26, (1600, 950)), "well": ((12.6, -4.6, 1.9), (17.6, .2, -1.2), 22, (1600, 950)), "shop": ((16.0, 9.0, 1.7), (22.4, 18, 2.4), 24, (1600, 950)), "muse": ((-15.5, 10.4, 1.7), (-26, 22.0, 3.2), 24, (1600, 950)), "mill": ((-17.0, 5.6, 1.7), (-12.0, 12.4, 1.3), 26, (1600, 950)),
               "nigori": ((-19.0, -9.0, 1.7), (-28.0, 0, -.3), 24, (1600, 950)), "choshi": ((-18.6, -16.2, 1.7), (-27, -25, -.6), 24, (1600, 950)), "kagami": ((32.6, 20.6, 1.7), (35, 28.6, -.4), 22, (1600, 950)), "back": ((-6, 46, 12), (0, 6, 0), 28, (1600, 900)), "side": ((60, 8, 10), (0, 0, 0), 30, (1600, 900)),
               "shopb": ((11.4, 27.5, 3.4), (21, 20, 2), 24, (1500, 950)), "street2": ((-.6, -22.4, 1.65), (7.2, -20.4, 1.5), 24, (1500, 950)), "fish": ((-5.0, -13.6, 1.6), (-9.0, -8.0, -1.0), 38, (1500, 950))},
    "shiraito": {"top": ((0, -5, 120), (0, -4.9, 0), 36, (1500, 1050)), "front": ((-6, -58, 13), (2, 4, 7), 27, (1600, 900)), "air": ((34, -62, 40), (0, -4, 6), 30, (1600, 1000)), "eye": ((-16.2, -13.2, 2.6), (4, 8, 7.0), 17, (1600, 950)), "main": ((-15.0, -12.6, 2.6), (-9.6, 4, 9.0), 24, (1200, 1200)),
                 "right": ((14.4, -15.4, 3.0), (34, 2, 6.0), 18, (1600, 950)), "bridge": ((-19.4, -39.4, 3.6), (0, -20, 3.0), 20, (1600, 950)), "deck": ((8.0, -24.0, 2.8), (6, 6, 6.5), 18, (1600, 950)), "side": ((80, -30, 22), (0, -4, 8), 32, (1600, 900)), "back": ((-10, 52, 34), (-6, 0, 14), 30, (1600, 900)),
                 "lip": ((-20, 9, 22.6), (-8, -2, 14), 24, (1500, 950)), "close": ((-1.5, .2, 2.0), (4.5, 9.5, 6.0), 20, (1400, 1000)), "left": ((-12, -14, 2.6), (-32, -8, 8), 20, (1500, 950))},
    "otodome": {"top": ((0, -2, 120), (0, -1.9, 0), 40, (1300, 1300)), "deck": ((-1.0, -25.4, 26.9), (-4, 14, 14), 26, (1100, 1400)), "air": ((40, -56, 60), (0, 0, 10), 30, (1500, 1000))},
    "hyoketsu": {"top": ((0, 2, 62), (0, 2.1, 0), 36, (1300, 1300)), "front": ((-2, -27, 3.4), (1.0, -8, 1.8), 26, (1600, 900)), "air": ((20, -26, 18), (0, 0, -1), 30, (1600, 1000)), "gate": ((-1.2, -17.2, 1.65), (1.6, -8, 1.8), 22, (1600, 950)), "stairs": ((-1.6, -7.6, 1.8), (-.6, 5, -2.8), 22, (1600, 950)),
                 "pit": ((-3.2, 4.2, -2.6), (1.2, 10, -3.2), 20, (1600, 950)), "up": ((1.0, 8.6, -2.9), (-1.6, -3, -.4), 18, (1600, 950)), "tunnel": ((.75, 10.4, -2.95), (1.8, 15, -3.6), 18, (1500, 1000)), "tunnel2": ((2.0, 14.6, -3.25), (-.4, 18.0, -3.8), 17, (1500, 1000)), "room": ((-1.2, 18.1, -3.4), (-7, 18.4, -3.9), 16, (1600, 1000)),
                 "ice": ((-4.0, 17.9, -3.5), (-6.4, 20.4, -4.0), 18, (1500, 1000)), "ice2": ((-4.6, 18.9, -3.5), (-6.4, 16.2, -4.0), 18, (1500, 1000)), "wood": ((-13, -4, 1.9), (-6, 6, .4), 22, (1600, 950)), "side": ((38, 0, 10), (0, 0, 0), 30, (1600, 900)), "back": ((2, 40, 12), (0, 6, 0), 28, (1600, 900))},
}
LIMIT = 160000
SITES = {"oshino2": (OX, -OY, OY, lambda x, y: 0.0), "otodome": (OX2, OY0, OY1, lambda x, y: OTOP), "hyoketsu": (HX, HY0, HY1, lambda x, y: 0.0), "oshino": (OX, -OY, OY, lambda x, y: 0.0), "shiraito": (55, -40, 30, lambda x, y: float(top_z(x, y)) - .5 if (sdf(arr2(x, y), np.vstack([CLIFF, arr2(50, -200, -45, -200)]))[0] > 0) else 1.95)}


def pierce(new, old):
    """两个包之间有没有互相穿插：新包的每件和旧包的每件求三角面相交，按两米一格报位置。地面、水、花草、鱼不算。"""
    from mathutils.bvhtree import BVHTree
    skip = ("COL_", "WALK_", "WATER_", "FALL_", "FISH_", "GROUND", "PAVE", "CLUMP_", "BED_")
    def tree_of(o):
        M = np.array(o.matrix_world)
        V = np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]
        o.data.calc_loop_triangles()
        T_ = np.array([q.vertices[:] for q in o.data.loop_triangles])
        return BVHTree.FromPolygons(V.tolist(), T_.tolist()), V[T_].mean(1)
    A, B = ([(o.name, *tree_of(o)) for o in c.objects if o.type == "MESH" and not o.name.startswith(skip)] for c in (new, old))
    for na, ta, ca in A:
        for nb, tb, _ in B:
            hit = ta.overlap(tb)
            if hit:
                P = ca[[i for i, _ in hit]]
                q, k = np.unique(np.round(P[:, :2] / 2).astype(int) * 2, axis=0, return_counts=True)
                print("   穿插 %s × %s：%s" % (na, nb, "；".join("(%d, %d, z %.1f) %d" % (*c, P[(np.round(P[:, :2] / 2).astype(int) * 2 == c).all(1), 2].mean(), m) for c, m in list(zip(q, k))[:8])), flush=True)


def crowd(every):
    """站人的点：两人挨得太近、站进柱子墙里的报出来。"""
    P = [(o.name, np.array(o.matrix_world.translation)) for o in every if o.name.startswith("MARK_folk")]
    B = [(o.name, np.array(o.matrix_world.translation), np.array([v.co[:] for v in o.data.vertices]), o.rotation_euler.z) for o in every if o.name.startswith("COL_")]
    out = ["%s 和 %s 只隔 %.2f 米" % (a[0], b[0], np.linalg.norm(a[1] - b[1])) for i, a in enumerate(P) for b in P[:i] if np.linalg.norm(a[1] - b[1]) < .85]
    for nm, p in P:
        for cn, c, V, t in B:
            lo, hi = V.min(0), V.max(0)
            d = p - c
            u = np.array([d[0] * cos(t) + d[1] * sin(t), -d[0] * sin(t) + d[1] * cos(t)])
            if d[2] + 1.5 > lo[2] and d[2] + .5 < hi[2] and np.hypot(*np.maximum(np.maximum(lo[:2] - u, u - hi[:2]), 0)) < .22:
                out.append("%s (%.1f, %.1f) 贴着 %s" % (nm, p[0], p[1], cn))
    print("   站人 %d 处，%s" % (len(P), "；".join(out) or "互不重叠"), flush=True)


def verify(n, coll, under=None):
    """M13_CHECK=1：沿主要路线走一遍，照页面 colliders.js 的规矩（半径 0.27、一步能跨 0.46、净空 1.7）查可站面、碰撞盒和头顶；氷穴另从洞里往四面八方打射线，看漏不漏天。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tri, vis = [], []
    every = [*coll.objects, *(under.objects if under else ())]
    if under:
        pierce(coll, under)
    crowd(every)
    for o in every:
        if o.type != "MESH":
            continue
        M = np.array(o.matrix_world)
        V = np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]
        o.data.calc_loop_triangles()
        t = np.array([q.vertices[:] for q in o.data.loop_triangles])
        if o.name.startswith("WALK_"):
            tri.append(V[t])
            continue
        if "walk" in o:
            tri.append(V[t][(V[t][:, :, 2].max(1) < o["walk"]) & (np.cross(V[t][:, 1] - V[t][:, 0], V[t][:, 2] - V[t][:, 0])[:, 2] > 0)])
        if not o.name.startswith(("COL_", "WATER_", "FALL_", "PLANTS", "FISH", "BANKS", "CLUMP_", "BED_")):
            vis.append(V[t])
    bv = lambda L: BVHTree.FromPolygons(np.concatenate(L).reshape(-1, 3).tolist(), [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(sum(map(len, L)))])
    walk, seen = bv(tri), bv(vis)
    cols = []
    for o in every:
        if o.name.startswith("COL_"):
            V = np.array([v.co[:] for v in o.data.vertices])
            cols.append((np.array(o.matrix_world.translation) + (V.min(0) + V.max(0)) / 2 * [0, 0, 1], (V.max(0) - V.min(0)) / 2, o.rotation_euler.z, o.name))
    for name, z, P in ROUTES[n]:
        Q = BA.resample(np.asarray(P, float), .25, False)
        bad = []
        for x, y in Q:
            h = walk.ray_cast(Vector((x, y, z + .46)), Vector((0, 0, -1)), 3)[0]
            if h is None:
                bad.append("(%.1f, %.1f, %.1f) 没有可站面" % (x, y, z))
                break
            if z - h.z > .5:
                bad.append("(%.1f, %.1f) 落差 %.2f" % (x, y, z - h.z))
            z = h.z
            g = seen.ray_cast(Vector((x, y, z + .6)), Vector((0, 0, -1)), 2)[0]
            if g is None or abs(g.z - z) > .14:
                bad.append("(%.1f, %.1f) 看得见的面差 %s" % (x, y, "无" if g is None else "%.2f" % (g.z - z)))
            u = seen.ray_cast(Vector((x, y, z + .3)), Vector((0, 0, 1)), 1.4)[0]
            if u is not None:
                bad.append("(%.1f, %.1f) 头顶只有 %.2f" % (x, y, u.z - z))
            for c, hh, a_, nm in cols:
                if c[2] - hh[2] > z + 1.35 or c[2] + hh[2] < z + .46:
                    continue
                dx, dy = x - c[0], y - c[1]
                lx, ly = abs(dx * cos(a_) + dy * sin(a_)), abs(-dx * sin(a_) + dy * cos(a_))
                if math.hypot(max(lx - hh[0], 0), max(ly - hh[1], 0)) < .25:
                    bad.append("(%.1f, %.1f) 撞上 %s" % (x, y, nm))
        print("   路线 %-10s %3d 步，末端 z %.2f，%s" % (name, len(Q), z, "通" if not bad else "；".join(bad[:8])), flush=True)
    if n == "hyoketsu":
        k = np.arange(1500) + .5
        zz = 1 - 2 * k / 1500
        D = np.stack([np.sqrt(1 - zz * zz) * np.cos(k * 2.39996), np.sqrt(1 - zz * zz) * np.sin(k * 2.39996), zz], 1)
        P, q = HF["path"], HF["q"]
        miss, where = 0, []
        for i in range(int(np.argmin(np.abs(q - 4.6))), len(P), 2):
            for d in D:
                h, nn, _, dist = seen.ray_cast(Vector(P[i] + [0, 0, 1.2]), Vector(d), 60)
                if h is None or dist > 14:
                    miss += 1
                    where.append("q=%.1f 朝 (%.2f, %.2f, %.2f)" % (q[i], *d))
        w = HF["w"].min()
        print("   洞内射线漏出去 %d 条；最窄 %.2f m，最低净高 %.2f m，隧道连冰室长 %.1f m" % (miss, w, HF["h"].min(), q[-1]), "；".join(where[:6]), flush=True)


ROUTES = {
    "oshino": [("进村—中池", 0, [(2, -34), (2, -18), (1.6, -13), (.4, -1), (2.4, -1.1), (9.9, -1.1), (10.9, -1.5), (12.6, -4.9), (17, -6.95), (21.6, -5), (22.9, -1), (21.8, 3), (17.3, 4.9), (17.1, 10.6), (14, 12.4), (2, 11.0), (.6, 8), (.3, 2)]), ("湧池—資料館", 0, [(1.4, -15.2), (-6, -16.3), (-13.5, -15.8), (-17.8, -12.2), (-18.8, -7.6), (-18.6, -2), (-18.3, 1.5), (-18.1, 4), (-18.1, 9.6), (-17.8, 12), (-18.8, 14.6), (-26, 16.0), (-33, 15.4), (-39, 14.6)]),
               ("湧池亭", 0, [(0, 1.8), (-6.0, 2.2), (-11.5, 2.3), (-13.0, 2.2), (-13.0, .3)]), ("銚子池", 0, [(-14.9, -15.5), (-17.4, -16.8), (-20.0, -16.5), (-23.6, -18.4), (-29, -18.6), (-34, -20.6), (-39.8, -21), (-39.8, -5), (-39.8, 8)]), ("鏡池", 0, [(17, 12.6), (27, 11.8), (31.6, 12.4), (33.8, 14.6), (33.0, 20.6)]), ("土产店", 0, [(2.4, -27), (12, -26.4), (25.6, -25.8), (28, -22), (27.6, -17.4), (27.2, -13.4)])],
    "shiraito": [("左岸—看台", 1.6, [(-27, -38), (-26, -34), (-22.6, -26), (-20.2, -19.6), (-17.6, -14.4), (-15, -12.6)]), ("桥—右岸看台", 1.7, [(-25.4, -34.2), (-19, -34.6), (-13.6, -34.4), (4.2, -34.4), (9.6, -31.4), (13.2, -25), (14.3, -20), (14.3, -14.4)])],
    "oshino2": [("进村—木台", 0, [(2, -34), (2, -18), (2.4, -15.0), (10.4, -14.9), (16, -14.9), (16, -10.6), (13, -10.4)]), ("东路—绕过水车屋", 0, [(22, -15), (25.5, -14), (32.6, -10.4), (37.6, -6.2), (38.4, 1), (35.6, 8.4), (28.4, 11.6)]), ("水上茅亭", 0, [(28.4, 10.2), (27.6, 7.7), (25.3, 4.7)]),
                ("上展望台", 0, [(1, 10.8), (1, 14), (-1.8, 15.0), (-4.6, 18.5), (-4.6, 21.0), (-4.55, 28.6), (-2.9, 28.7), (0, 27.6), (8.4, 27.6), (8.4, 22.0)]), ("茶屋门前—名水", 0, [(3.2, 14.4), (9.6, 16.4), (9.8, 18.6)]), ("小茅屋", 0, [(-25, 15.8), (-26.4, 9.0), (-26.6, 5.0), (-31, 4.8)])],
    "otodome": [("入口—观瀑台", OTOP, [(-4, -35.4), (-4, -28), (-1.5, -22.7), (5.6, -23.3), (9.6, -25.8), (14.0, -27.4), (18.6, -28.2)]), ("西侧小路—茶屋", OTOP, [(-31.4, -31.6), (-24.2, -31.4), (-27.6, -24), (-28.4, -12), (-27.4, 2), (-25.2, 5.6)])],
    "hyoketsu": [("进洞", 0, [(0, -18.5), (.0, -15), (-.3, -10), (-1.0, -6.6), (-1.5, -4.2), (-1.6, 6.2), (-.4, 7.4), (.6, 8.6), (.7, 10.6), (1.2, 12.2), (1.85, 13.8), (1.85, 15.4), (1.1, 16.85), (-.3, 17.8), (-1.9, 18.25), (-4.8, 18.4), (-6.4, 18.3)]), ("林间小路", 0, [(-1.2, -6.4), (-6, -6), (-9.4, -2.6), (-10.4, 2.6)])],
}


def shots(n, coll):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    base = n.replace("_far", "")
    backdrop(base)
    if base == n:
        stand_trees(coll)
    only = [q for q in os.environ.get("M13_VIEWS", "").split(",") if q]
    for v, (eye, look, lens, res) in VIEWS[base].items():
        if (not only and v in ("top", "front", "air", "side")) or v in only:
            k = float(os.environ.get("M13_SCALE", "0.6"))
            K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, v)), eye, look, lens, tuple(int(q * k) for q in res), samples=int(os.environ.get("M13_SAMPLES", "12")))


def main():
    names = K.argv() or ["oshino"]
    under = None                                                                            # oshino2 叠在 oshino 上：两个一起建时留着 oshino，好查它俩有没有互相穿插
    K.stage(floor=None)
    use_mats()
    for n in names:
        coll = K.ensure_coll("AST_M13_" + n)
        globals()[n](coll)
        bpy.context.view_layer.update()
        for o in coll.objects:                                                              # 坏点（NaN）在网页里会拉出一道道黑条
            if o.type == "MESH":
                q = np.empty(len(o.data.vertices) * 3, np.float32)
                o.data.vertices.foreach_get("co", q)
                if not np.isfinite(q).all():
                    raise SystemExit("%s 有坏点" % o.name)
        if DRAFT:
            print("【%s】草稿 三角 %d" % (n, sum(K.tris_of(o) for o in coll.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_")))), flush=True)
        else:
            st = X.export(n, coll, os.environ.get("M13_OUT") or None)
            print("【%s】三角 %d / %d，bin %.2f MB" % (n, st["tris"], LIMIT, st["bytes"] / 1e6), flush=True)
            if st["tris"] > LIMIT or st["bytes"] > 5e6:
                raise SystemExit("超了")
        if os.environ.get("M13_CHECK") and n in ROUTES:
            verify(n, coll, under if n == "oshino2" else None)
        if SHOT:
            shots(n, coll)
        if n == "oshino" and "oshino2" in names:
            under = coll
            continue
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
