"""《风过青湾》M13 富士山两座浅间神社：sengen_n 北口本宮冨士浅間神社（富士吉田）、sengen_s 富士山本宮浅間大社（富士宫），各带一份 _far 远景。

    Blender -b --factory-startup --python-exit-code 1 --python m13_shrines.py -- sengen_n sengen_n_far sengen_s sengen_s_far
    M5_SHOT=<目录> 顺带出检查图；M13_PART=gate,haiden 只建几块（不导出，调试用）；M5_VIEWS=eye,top 只出几张。

整块场地按场地坐标摆好：原点在场地正中地面，−Y 是游客来的方向，z=0 是压平的地面。工具全部借 m5_pagoda（Face / comb / soffit / eaves / slabs / masonry / rope / komainu …），
屋顶按形制另写了歇山、悬山、庑殿共用的 Roof。FAR=True 时同一套代码只出剪影（合成一个物体），所以远近两版的尺寸、曲线、颜色是同一份。
贴图十张自己画，前缀 TEX_M13_Shrine_：Hiwada 桧皮、Urushi 朱漆、Kuro 黑漆、Kin 鍍金、OldWood 旧木、Slab 石板切石、Toro 石灯笼、Jari 砂利、Tin 瓦棒铜板、Carve 彩绘雕刻；dress() 按颜色把借来的小件自动换成这一套。
转 180° 能重合的房子（A.on … A.off）只存半边，成排的灯笼、左右授与所、東西宮用 proto 摆多份；dedupe() 把相同的缓冲在 bin 里并成一份，所以物体数多、文件小。

【查到的】
北口本宮（sengenjinja.jp 由緒与境内案内図；文化遺産データベース online.bunka.go.jp 392165 / 358637 / 381328；Wikipedia）
  拝殿 1739 年頃 桁行七間・梁間三間 入母屋造 正面千鳥破風付 向拝一間唐破風造 瓦棒銅板葺；幣殿 桁行四間・梁間一間 切妻造 瓦棒銅板葺；神楽殿 1737 年頃 一間×一間 入母屋造 瓦棒銅板葺；
  手水舎 1745 年 一間×一間 入母屋造 銅板葺；本殿 1615 年 一間社入母屋造 向拝唐破風 檜皮葺；東宮・西宮本殿 一間社流造 檜皮葺；大鳥居高约 17.7 m（任务给的数，国交省多语解说写“近 18 米”），额“三國第一山”。
  平面次序（境内案内図）：参道 → 石橋 → 大鳥居 → 隨神門 → 神楽殿（正中）、手水舎（左）→ 太郎杉 / 夫婦檜 → 拝殿 → 幣殿 → 本殿，東宮在左后、西宮在右后，登山道鳥居在西宮的右后方。
  ※ 两座社殿里只有北口的本殿、東宮、西宮是檜皮葺，拝殿、隨神門、神楽殿、手水舎的实物是铜板葺，照实物做。
浅間大社（静岡県文化財ナビ 1021539 / 1021542；Wikipedia）
  本殿 1604–06 年 下层桁行五間・梁間四間 寄棟，上层三間社流造，檜皮葺，“浅間造”唯一遗构；拝殿 正面入母屋造 背面切妻造 妻入 檜皮葺 内外丹塗；楼門 三間一戸 入母屋造 檜皮葺；大鳥居 2006 年重建 高 16 m；
  湧玉池在社殿东侧，水源岩上有朱塗の水屋神社；楼門前有鉾立石、东西向的桜の馬場。
【按照片比例量的】Wikimedia Commons：Category:Kitaguchi Hongu Fuji Sengen Shrine 与 Category:Fujisan Hongū Sengen Taisha 各子分类。柱距、檐高、脊高、出檐、鸟居笠木长、门的宽深都以照片里的人（1.65 m）为尺量出，误差约一成。
【推测 / 压缩】参道和各殿的前后间距按场地压短（北口实际参道约 200 m）；社殿背面、本殿侧背面、池底形状、社務所体量；场地自带两级台地（北口 0.55 / 1.55 m，大社 1.30 m），用来做出水面、石阶和石垣。角行の立行石没查到可靠出处，没做。
"""
import glob
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m5_pagoda", S + "/m5_pagoda.py")
PG = importlib.util.module_from_spec(spec)
sys.modules["m5_pagoda"] = PG
spec.loader.exec_module(PG)
K, T, X, SH = PG.K, PG.T, PG.X, PG.SH

import bpy
import numpy as np
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector

pi, cos, sin, TAU = math.pi, math.cos, math.sin, K.TAU
arr, pick, rrect, loft, spread = PG.arr, PG.pick, PG.rrect, PG.loft, PG.spread
SHOT = os.environ.get("M5_SHOT", "")
PART = [p for p in os.environ.get("M13_PART", "").split(",") if p]
FAR = False
HOST = None                                          # 远景那一整件
M = None
COLL = None

GOLD, WHITE, INK = "#DDB04A", "#F4ECDC", "#262224"
GRANITE, MOSSY = ["#C6C1B2", "#BAB5A6", "#D0CBBC", "#AFAB9E"], ["#A7A68F", "#9A9C82", "#B4B09A", "#8F917C"]
CARVE = ["#E9E2D0", "#D9D3C2", "#5E8F8C", "#7FA6A0", "#C98A52", "#B9503C", "#4E6F86", "#D8B25A"]


def mix(a, b, k):
    k = np.asarray(k, float)[..., None]
    return rgb(a) * (1 - k) + rgb(b) * k


def rgb(c):
    return K.srgb(c) if isinstance(c, str) else np.asarray(c, float)


def nz(x, y, f, s):
    return K.perlin(np.asarray(x, float) * f + s * 1.7, np.asarray(y, float) * f + s * 0.9, 90 + s)


# ============================================================================ 贴图与材质
TEX = "TEX_M13_Shrine_"


def tex_hiwada():
    """桧皮葺：一格 1.6 m，v 顺坡。一层层露一指宽的树皮：每层下缘压一道暗、上面一道亮，中间是顺坡的碎纤维；软晕分出新旧，零星翘皮和苔粒。"""
    r = np.random.default_rng(1302)

    def paint():
        p = K.Painter(TEX + "Hiwada", 1024, 1.6, "#A78B70", seed=1301)
        t, up = ["#B3967A", "#A78B70", "#9A7F66", "#BC9F82", "#A08468"], pi / 2
        p.strokes(110, (0.35, 0.9), (0.14, 0.34), t, ang=(0, 0.3), brush="wash", alpha=0.95, brk=(0.25, 0.75))
        p.strokes(1500, (0.05, 0.15), (0.010, 0.026), t + ["#8A6F57", "#CDB294"], ang=(up, 0.13), brush="dry", grain=0.16, jit=0.035, brk=(0.1, 0.9))
        for i in range(40):                                                       # 一层 4 cm
            y, n = (i + 0.5) * 1.6 / 40, 9
            x = np.linspace(0, 1.6, n, endpoint=False) + r.uniform(0, .17)
            for d, w, L, c, b in ((0, (.007, .013), (.16, .30), ["#6A5341", "#745B47", "#5F4A3A"], (0, .25)), (.009, (.004, .009), (.10, .26), ["#D9C0A1", "#CFB495", "#C6AA8A"], (.7, 1))):
                q = r.random(n) < (.95 if d == 0 else .6)
                p.strokes(int(q.sum()), L, w, c, xy=np.stack([x + d, y + d + r.normal(0, .004, n)], 1)[q], ang=(0, .018), brush="leaf", grain=.08, brk=b)
        p.strokes(300, (0.012, 0.036), (0.003, 0.008), ["#5E4938", "#D2BA9C", "#806650"], ang=(up, 0.35), brush="dab", brk=(0.05, 0.95))
        return p.render()
    return K.tex(TEX + "Hiwada", paint)


def tex_urushi():
    """朱漆木：一格 2 m（顺木纹）× 1 m。刷子一道道的长笔、木筋透出来的细亮线、发丝裂；磨掉漆的地方露出木头，边上一圈暗。"""
    def paint():
        p, r = K.Painter(TEX + "Urushi", (2048, 1024), (2.0, 1.0), "#B9462F", seed=1311), np.random.default_rng(1312)
        t = ["#C04C34", "#B9462F", "#AD3D29", "#C75840", "#A53826"]
        p.strokes(70, (0.6, 1.5), (0.10, 0.26), t, ang=(0, 0.03), brush="wash", alpha=0.95, brk=(0.2, 0.8))
        p.strokes(360, (0.40, 1.20), (0.022, 0.065), t, ang=(0, 0.014), brush="flat", grain=0.13, jit=0.03, brk=(.1, .9))
        p.strokes(420, (0.20, 0.75), (0.008, 0.024), t + ["#CD6448", "#9C3526"], ang=(0, 0.02), brush="dry", grain=0.15, jit=0.025, brk=(.05, .95))
        p.strokes(80, (0.18, 0.70), (0.003, 0.006), ["#8A3022", "#942F20", "#7E291C"], ang=(0, 0.02), brush="line", brk=(0, 0.2))
        p.strokes(110, (0.14, 0.55), (0.003, 0.007), ["#D97F5E", "#D27252"], ang=(0, 0.02), brush="line", brk=(0.8, 1))
        for x, y in zip(r.uniform(0, 2, 13), r.uniform(0, 1, 13)):                 # 磨薄的地方：一撮顺纹的细丝，从暗到露木
            q = arr(x, y) + r.normal(0, 1, (11, 2)) * (.055, .011)
            p.strokes(4, (.10, .22), (.010, .022), ["#8A3322", "#7E2B1D"], xy=q[:4], ang=(0, .03), brush="leaf", brk=(.05, .25))
            p.strokes(7, (.05, .15), (.004, .010), ["#B5694A", "#BF7D59", "#A85B3E"], xy=q[4:], ang=(0, .03), brush="dry", grain=.14, brk=(.6, .95))
        p.strokes(110, (0.008, 0.022), (0.004, 0.009), ["#7C2A1C", "#D27657", "#8F3524"], ang=(0, .3), brush="dab", brk=(.1, .9))
        return p.render()
    return K.tex(TEX + "Urushi", paint)


def tex_kuro():
    """黑漆和锻铁：一格 2 m × 1 m。中性灰底，深浅由顶点色定。长刷痕、暗反光，边上磨出褐色的底。"""
    def paint():
        p, r = K.Painter(TEX + "Kuro", (1024, 512), (2.0, 1.0), "#7A7472", seed=1321), np.random.default_rng(1322)
        t = ["#837D7B", "#7A7472", "#706A69", "#8B8583", "#676160"]
        p.strokes(60, (0.5, 1.3), (0.10, 0.26), t, ang=(0, 0.04), brush="wash", alpha=0.95, brk=(0.2, 0.8))
        p.strokes(260, (0.30, 1.00), (0.022, 0.065), t, ang=(0, 0.02), brush="flat", grain=0.15, jit=0.03)
        p.strokes(150, (0.20, 0.60), (0.006, 0.018), ["#A09A97", "#979190", "#565150"], ang=(0, 0.02), brush="dry", grain=0.15, brk=(.1, .95))
        k = np.stack([r.uniform(0, 2, 22), r.uniform(0, 1, 22)], 1)
        p.strokes(22, (.05, .16), (.010, .026), ["#8F7460", "#9C8069"], xy=k, ang=(0, .06), brush="dry", grain=.12, brk=(.6, .9))
        p.strokes(90, (.010, .03), (.006, .012), ["#A8A29E", "#585352"], ang=(0, .6), brush="dab", brk=(.1, .9))
        return p.render()
    return K.tex(TEX + "Kuro", paint)


def tex_kin():
    """鍍金金具：一格 0.6 m。锤打的面、毛雕的唐草卷，凹处发黑，凸处发亮。"""
    def paint():
        p, r = K.Painter(TEX + "Kin", 512, 0.6, "#C69B42", seed=1331), np.random.default_rng(1332)
        t = ["#CFA54B", "#C69B42", "#B98E39", "#D8B25A"]
        p.strokes(60, (.12, .32), (.06, .14), t, ang=(.4, .8), brush="wash", alpha=.95, brk=(.2, .8))
        p.strokes(260, (.03, .09), (.012, .030), t + ["#E3C06B", "#A87E30"], ang=(.4, .9), brush="dry", grain=.12, brk=(.1, .95))
        for x in np.arange(6) * .1 + .05:
            for y in np.arange(6) * .1 + .05:
                a0, s = r.uniform(0, TAU), 1 if r.random() < .5 else -1
                q = np.linspace(0, 1, 9)
                a, R = a0 + s * q * 1.2 * TAU, .040 * (1 - .8 * q)
                P = np.stack([x + R * np.cos(a), y + R * np.sin(a)], 1)
                for c, w, o in (("#7F5B1F", .0075, 0), ("#F2DA8E", .0040, .0035)):
                    for i in range(9):
                        p.strokes(1, (.038 * (1 - .5 * q[i]),) * 2, (w,) * 2, [c], xy=[P[i] + o], ang=(a[i] + pi / 2, 0), brush="leaf", brk=(.05, .2) if o == 0 else (.8, 1))
        return p.render()
    return K.tex(TEX + "Kin", paint)


def tex_oldwood():
    """旧木：一格 2 m（顺纹）× 1 m。没上漆、晒了几十年的桧木和杉木：银灰与黄褐相间的木筋，深裂缝、节疤，背阴处一点青。"""
    def paint():
        p, r = K.Painter(TEX + "OldWood", (2048, 1024), (2.0, 1.0), "#A89B88", seed=1341), np.random.default_rng(1342)
        t = ["#B5A894", "#A89B88", "#998C79", "#B8A587", "#A59F93", "#8E816F"]
        p.strokes(60, (0.7, 1.6), (0.08, 0.22), t, ang=(0, 0.02), brush="wash", alpha=0.95, brk=(0.2, 0.8))
        p.strokes(460, (0.40, 1.20), (0.020, 0.060), t, ang=(0, 0.012), brush="flat", grain=0.18, jit=0.03)
        p.strokes(620, (0.25, 0.85), (0.007, 0.022), t + ["#CFC2AC", "#7E7160"], ang=(0, 0.016), brush="dry", grain=0.22, jit=.03)
        p.strokes(330, (0.20, 0.80), (0.003, 0.008), ["#655948", "#5A4F40", "#746753"], ang=(0, 0.016), brush="line", brk=(0, 0.2))
        p.strokes(190, (0.15, 0.55), (0.003, 0.008), ["#DBD0BC", "#D3C5AC"], ang=(0, 0.016), brush="line", brk=(0.8, 1))
        k = np.stack([r.uniform(0, 2, 9), r.uniform(0, 1, 9)], 1)
        for a, s, c in ((1.0, 1.0, "#8D7F6A"), (0.7, 0.8, "#776954"), (0.36, 0.6, "#574B3B")):
            p.strokes(9, (0.11 * a, 0.15 * a), (0.038 * s, 0.052 * s), [c], ang=(0, 0.05), brush="dab", xy=k, brk=(0.1, 0.4))
        p.strokes(16, (.16, .40), (.05, .11), ["#93977F", "#9A9C86"], ang=(0, .1), brush="wash", alpha=.55, brk=(.3, .6))
        p.strokes(9, (.35, .9), (.007, .012), ["#3F362B"], ang=(0, .01), brush="leaf", brk=(0, .1))
        return p.render()
    return K.tex(TEX + "OldWood", paint)


def _lichen(p, r, n, S, cols, R=(.03, .08)):
    """地衣：许多碎点聚成的不规则斑，边上稀、心里密，颜色和石头只差一点。"""
    for x, y, q in zip(r.uniform(0, S, n), r.uniform(0, S, n), r.uniform(*R, n)):
        m = int(26 * q / R[1]) + 8
        P = arr(x, y) + r.normal(0, .42, (m, 2)) * q * (1.25, .8)
        c = cols[int(r.integers(len(cols)))]
        p.strokes(m, (q * .16, q * .46), (q * .12, q * .32), [c], xy=P, ang=(0, 2), brush="dab", brk=(.5, .95), jit=.045)


def _moss(p, r, n, S, cols, R=(.04, .12), up=0.0):
    """苔：细碎的点一簇簇挤着，底下先垫一层软的暗绿。"""
    for x, y, q in zip(r.uniform(0, S, n), r.uniform(0, S, n), r.uniform(*R, n)):
        p.strokes(1, (q * 2.0,) * 2, (q * 1.3,) * 2, ["#7D8560"], xy=[(x, y)], ang=(up, .3), brush="wash", alpha=.7, brk=(.2, .4))
        m = int(60 * q / R[1]) + 10
        P = arr(x, y) + r.normal(0, .42, (m, 2)) * q * ((.75, 1.3) if up else (1.2, .85))
        p.strokes(m, (.007, .020), (.005, .013), cols, xy=P, ang=(up, .9), brush="dab", brk=(.15, .95), jit=.05)


def tex_slab():
    """石板与切石：一格 1.6 m。斜着的凿痕成片，雨水把棱角洗白，凹处存着暗色；几条发丝裂，角落里长苔和灰白地衣。"""
    def paint():
        p, r = K.Painter(TEX + "Slab", 1024, 1.6, "#B3AEA1", seed=1351), np.random.default_rng(1352)
        t = ["#BDB8AB", "#B3AEA1", "#A7A296", "#C2BCAC", "#ACAAA1", "#9E998C"]
        p.strokes(100, (0.35, 0.9), (0.20, 0.50), t, ang=(0.2, 0.6), brush="wash", alpha=0.95, brk=(0.15, 0.85))
        p.strokes(16, (0.25, 0.60), (0.14, 0.34), ["#959A78", "#8E9470", "#A0A282"], ang=(0.1, 0.9), brush="wash", alpha=0.65, brk=(0.25, 0.6))
        p.strokes(420, (0.07, 0.24), (0.022, 0.060), t, ang=(0.75, 0.22), brush="dry", grain=0.12, jit=0.025, brk=(0.05, 0.95))
        p.strokes(330, (0.04, 0.13), (0.008, 0.020), ["#D3CEC1", "#CAC5B7", "#8C877A", "#948F83"], ang=(0.75, 0.18), brush="leaf", brk=(0.05, 0.95))
        p.strokes(520, (0.007, 0.018), (0.005, 0.011), ["#79756A", "#D9D5C8", "#8A8578"], ang=(0, 2), brush="dab", brk=(0.05, 0.95))
        _lichen(p, r, 14, 1.6, ["#C8C6B4", "#BFC0AC", "#CFCBBB"])
        _moss(p, r, 11, 1.6, ["#7F8A58", "#8E9866", "#717B4E", "#9AA272"])
        for x, y in zip(r.uniform(0, 1.6, 4), r.uniform(0, 1.6, 4)):                 # 发丝裂：折着走的短线
            a = r.uniform(0, TAU)
            for _ in range(6):
                L = r.uniform(.035, .075)
                p.strokes(1, (L * 1.25,) * 2, (.005,) * 2, ["#716D62"], xy=[(x, y)], ang=(a, 0), brush="leaf", brk=(0, .1))
                x, y, a = x + L * cos(a), y + L * sin(a), a + r.normal(0, .45)
        return p.render()
    return K.tex(TEX + "Slab", paint)


def tex_toro():
    """石灯笼：一格 1.2 m。安山岩的粗砂面，坑坑点点；竖着的雨水痕，苔一撮撮顺着往下挂，地衣斑比地上的石板多。"""
    def paint():
        p, r = K.Painter(TEX + "Toro", 1024, 1.2, "#A19F93", seed=1361), np.random.default_rng(1362)
        t = ["#ACAA9E", "#A19F93", "#949286", "#B2AFA1", "#8B897E"]
        up = pi / 2
        p.strokes(90, (0.25, 0.65), (0.12, 0.32), t, ang=(up, 0.6), brush="wash", alpha=0.95, brk=(0.15, 0.85))
        p.strokes(420, (0.04, 0.12), (0.020, 0.048), t, ang=(0.4, 1.2), brush="dry", grain=0.12, jit=.03, brk=(0.05, 0.95))
        p.strokes(1100, (0.007, 0.020), (0.006, 0.014), ["#76746A", "#C8C6B9", "#848277", "#D3D0C2", "#6A685F"], ang=(0, 2), brush="dab", brk=(0.05, 0.95))
        p.strokes(46, (0.16, 0.48), (0.016, 0.044), ["#7C7A6F", "#86847A", "#BDBAAC"], ang=(up, 0.05), brush="wash", alpha=.7, brk=(0.1, 0.5))
        _lichen(p, r, 22, 1.2, ["#BFBFAC", "#C9C6B3", "#B2B59A", "#BDB08C"], (.025, .065))
        _moss(p, r, 15, 1.2, ["#7A8650", "#8B9660", "#6B7746", "#9AA26C"], (.035, .10), up)
        return p.render()
    return K.tex(TEX + "Toro", paint)


def tex_jari():
    """玉砂利：一格 1.2 m。三种大小的卵石，每颗一笔影、一笔石、一笔亮；灰白为主，夹几颗青的和褐的，缝里有落下来的杉针。"""
    def paint():
        p, r = K.Painter(TEX + "Jari", 1024, 1.2, "#8A877E", seed=1371), np.random.default_rng(1372)
        p.strokes(70, (.2, .6), (.12, .3), ["#96938A", "#807D75", "#8A877E"], ang=(0, 2), brush="wash", alpha=.9)
        t = np.array([K.srgb(c) for c in ("#BDB9AE", "#ABA89F", "#9C9D9A", "#CFCBBF", "#B3AA99", "#8F9697", "#DAD6CB", "#A39A8C")])
        for n, a, b in ((2300, .014, .026), (1100, .024, .040), (210, .038, .058)):
            q, L = r.uniform(0, 1.2, (n, 2)), r.uniform(a, b, n)
            th, c, w = r.uniform(0, TAU, n), t[r.integers(0, 8, n)] * r.normal(1, .05, (n, 1)), r.uniform(.60, .86, n)
            for i in range(n):
                p.strokes(1, (L[i] * 1.26,) * 2, (L[i] * w[i] * 1.28,) * 2, ["#5F5D56"], xy=[q[i] + (.003, -.0042)], ang=(th[i], 0), brush="dab", brk=(0, .1))
                p.strokes(1, (L[i],) * 2, (L[i] * w[i],) * 2, None, rgb=np.clip(c[i:i + 1], 0, 1), xy=q[i:i + 1], ang=(th[i], 0), brush="dab", brk=(.3, .7))
                if L[i] > .02:
                    p.strokes(1, (L[i] * .55,) * 2, (L[i] * w[i] * .36,) * 2, None, rgb=np.clip(c[i:i + 1] * 1.17, 0, 1), xy=[q[i] + (-.002, L[i] * w[i] * .16)], ang=(th[i] * .2, 0), brush="leaf", brk=(.8, 1))
        p.strokes(70, (.03, .07), (.0025, .0045), ["#7D5A3A", "#8C6A44", "#6A4C32"], ang=(0, 2), brush="line", brk=(.2, .5))
        return p.render()
    return K.tex(TEX + "Jari", paint)


def tex_tin():
    """瓦棒铜板：一格 1.2 m，v 顺坡。一段段 40 cm 长的铜皮横着搭接，接缝一道暗一道亮；雨水痕一条条往下淌，氧化的软晕深浅不匀。底色近中性，灰或绿由顶点色定。"""
    r = np.random.default_rng(1382)

    def paint():
        p = K.Painter(TEX + "Tin", 1024, 1.2, "#A3ABA5", seed=1381)
        t, up = ["#ADB5AF", "#A3ABA5", "#979F9A", "#B2B8AF", "#9BA5A2"], pi / 2
        p.strokes(90, (0.25, 0.7), (0.14, 0.38), t, ang=(up, 0.6), brush="wash", alpha=0.95, brk=(0.25, 0.75))
        p.strokes(230, (0.14, 0.42), (0.022, 0.065), t, ang=(up, 0.10), brush="dry", grain=0.09, jit=0.02, brk=(.1, .9))
        p.strokes(80, (0.16, 0.50), (0.010, 0.028), ["#7F8883", "#88918C", "#C6CEC6", "#BFC8BF"], ang=(up, 0.05), brush="leaf", brk=(0.1, 0.9))
        p.strokes(40, (0.05, 0.13), (0.03, 0.07), ["#A79C82", "#9F967F", "#8FA597"], ang=(up, 0.5), brush="wash", alpha=0.6, brk=(.3, .7))
        for i in range(3):
            y, x = .2 + .4 * i, np.linspace(0, 1.2, 8, endpoint=False) + r.uniform(0, .1)
            for d, w, c, b in ((0, .013, ["#5F6764", "#69716E"], (0, .15)), (.012, .008, ["#D6DDD4", "#CBD3CA"], (.85, 1))):
                p.strokes(8, (.17, .22), (w * .8, w * 1.2), c, xy=np.stack([x, np.full(8, y + d)], 1), ang=(0, .006), brush="leaf", brk=b)
        p.strokes(120, (0.008, 0.022), (0.005, 0.011), ["#747C78", "#C9D1C9"], ang=(0, 1.5), brush="dab", brk=(.1, .9))
        return p.render()
    return K.tex(TEX + "Tin", paint)


def tex_carve():
    """彩绘雕刻：一条 4 m × 1 m 的横披。底下一层挤满的卷云和浪，中间两条青龙穿行，牡丹和叶子填空；每一团都是暗边、固有色、提亮三笔。上下铺满，左右可接。"""
    def paint():
        p, r = K.Painter(TEX + "Carve", (2048, 512), (4.0, 1.0), "#4A2A22", seed=1391), np.random.default_rng(1392)
        p.strokes(200, (.2, .6), (.07, .18), ["#553026", "#43241D", "#5F3A2C"], ang=(0, .6), brush="wash", alpha=.95)

        def line(P, w, out, mid, lit, off=.24, k=2.0):
            P = np.asarray(P, float)
            d = np.gradient(P, axis=0)
            th, L = np.arctan2(d[:, 1], d[:, 0]), np.hypot(*d.T)
            n = np.stack([-np.sin(th), np.cos(th)], 1)
            w = np.broadcast_to(np.asarray(w, float), (len(P),))
            for q, col, o, br in ((1.36, out, 0, (.0, .2)), (1.0, mid, 0, (.35, .65)), (.42, lit, off, (.8, 1))):
                for i in range(len(P)):
                    p.strokes(1, (L[i] * k,) * 2, (w[i] * q,) * 2, [col], ang=(th[i], 0), xy=[P[i] + n[i] * w[i] * o], brush="flat" if q > .5 else "leaf", brk=br, jit=.035, grain=.08, flip=False)

        def swirl(x, y, R, a0, s, cols, w=.62, turn=.92):
            t = np.linspace(0, 1, 12)
            a, q = a0 + s * t * turn * TAU, R * (1 - .72 * t ** .8)
            p.strokes(1, (R * 2.1,) * 2, (R * 1.9,) * 2, ["#3B221B"], xy=[(x, y)], brush="dab", brk=(.1, .3), jit=.03)
            line(np.stack([x + q * np.cos(a), y + q * np.sin(a)], 1), R * w * (1 - .35 * t), "#33201A", cols[0], cols[1], .20 * -s)
        cloud = [("#B9AF9A", "#DCD2BD"), ("#A8A08D", "#CEC5B1"), ("#8FA79C", "#B9C9BC"), ("#93A3AA", "#BCC8CB"), ("#C2B79F", "#E3D9C3")]
        for j, (y, m) in enumerate(((.08, 11), (.92, 11), (.36, 9), (.66, 9))):
            for i in range(m):
                x = (i + .5 * (j % 2) + r.uniform(-.15, .15)) * 4 / m
                swirl(x % 4, y + r.uniform(-.04, .04), r.uniform(.15, .21), r.uniform(0, TAU), 1 if r.random() < .5 else -1, cloud[int(r.integers(5))])
        for x, y in ((.55, .14), (1.75, .86), (2.6, .13), (3.75, .84)):              # 牡丹
            for a in np.arange(9) * TAU / 9:
                q = arr(x + .085 * cos(a), y + .070 * sin(a))
                for L, W, c, b in ((.120, .092, "#4A1F1A", (0, .2)), (.100, .074, ["#C46A58", "#CF7C68", "#B85A4A"], (.4, .6)), (.05, .032, "#EDB7A2", (.8, 1))):
                    p.strokes(1, (L,) * 2, (W,) * 2, [c] if isinstance(c, str) else c, ang=(a, .1), xy=[q], brush="dab", brk=b)
            p.strokes(5, (.03, .05), (.02, .035), ["#E3BD62", "#D2A548"], xy=arr(x, y) + r.normal(0, .016, (5, 2)), ang=(0, 2), brush="dab", brk=(.7, 1))
            for a in (.5, 2.4, 3.9, 5.6):
                q = arr(x + .19 * cos(a), y + .14 * sin(a))
                for L, W, c, b in ((.17, .070, "#22301F", (0, .2)), (.15, .050, "#5E8A58", (.4, .6)), (.11, .012, "#A9C38E", (.8, 1))):
                    p.strokes(1, (L,) * 2, (W,) * 2, [c], ang=(a, .15), xy=[q], brush="leaf", brk=b)
        for c, (mid, lit), ph in ((.0, ("#4A8279", "#86B5A5"), 0), (2.0, ("#557F97", "#93B5C5"), .5)):      # 两条龙
            t = np.linspace(0, 1, 36)
            X_, Y_ = c + .10 + 1.72 * t, .50 + .24 * np.sin(t * TAU * 1.5 + ph) * (1 - .35 * t)
            w = .225 * np.sin(np.clip(.10 + .95 * t, 0, 1) * pi) ** .55 + .03
            line(np.stack([X_, Y_], 1), w, "#231613", mid, lit, -.22, 2.6)
            d = np.stack([np.gradient(X_), np.gradient(Y_)], 1)
            th = np.arctan2(d[:, 1], d[:, 0])
            for i in range(1, 35):
                n = arr(-sin(th[i]), cos(th[i]))
                o = arr(X_[i], Y_[i])
                for q in (-.30, -.10, .10, .30):                                     # 鳞：半圆的暗弧
                    p.strokes(1, (w[i] * .24,) * 2, (.013,) * 2, ["#2C4A47"], ang=(th[i] + 1.15, 0), xy=[o + n * w[i] * q], brush="leaf", brk=(.1, .3))
                p.strokes(1, (.060,) * 2, (w[i] * .20,) * 2, ["#D9CBA2"], ang=(th[i], 0), xy=[o - n * w[i] * .40], brush="flat", brk=(.6, .8))
                if i % 2:
                    p.strokes(1, (.090,) * 2, (.040,) * 2, ["#D3A64C"], ang=(th[i] + 1.9, 0), xy=[o + n * w[i] * .60], brush="leaf", brk=(.7, .9), flip=False)
            x, y = X_[-1] + .05, Y_[-1]
            for dx, dy, L, W, a, col in ((0, 0, .32, .22, .1, "#231613"), (0, 0, .28, .175, .1, mid), (.11, .04, .20, .09, .25, lit), (.11, -.06, .19, .06, -.35, "#B4513D"), (-.09, .14, .27, .045, 2.6, "#D3A64C"), (-.06, .10, .24, .035, 2.9, "#EDE4CC"), (.04, .045, .055, .055, 0, "#EDE4CC"), (.045, .045, .026, .026, 0, "#231613")):
                p.strokes(1, (L,) * 2, (W,) * 2, [col], ang=(a, 0), xy=[(x + dx, y + dy)], brush="dab" if L < .06 else "leaf", brk=(.4, .8), jit=.0, flip=False)
        for _ in range(16):
            swirl(r.uniform(0, 4), r.choice([.05, .95]) + r.uniform(-.03, .03), r.uniform(.085, .12), r.uniform(0, TAU), r.choice([-1, 1]), cloud[int(r.integers(2))], .62, .8)
        p.strokes(260, (.010, .032), (.004, .009), ["#D9CFB9", "#5A3328", "#B9AE97"], ang=(0, 2), brush="dab", brk=(.1, .95))      # 剥落、积灰
        return p.render()
    return K.tex(TEX + "Carve", paint)


class Mats(PG.Mats):
    def __init__(self):
        super().__init__()
        for k, tx, span in (("hiwada", tex_hiwada(), 1.6), ("urushi", tex_urushi(), (2.0, 1.0)), ("kuro", tex_kuro(), (2.0, 1.0)), ("kin", tex_kin(), .6), ("old", tex_oldwood(), (2.0, 1.0)), ("slab", tex_slab(), 1.6), ("toro", tex_toro(), 1.2),
                            ("jari", tex_jari(), 1.2), ("tin", tex_tin(), 1.2), ("moss", K.tex("TEX_M8_Bath_Moss"), 2.4), ("leaf", K.tex("TEX_M8_Yard_Leaf"), .8), ("rock", K.tex("TEX_M8_Bath_Rock"), 2.4)):
            self.put(k, K.mat_paint("MAT_M13_" + k.capitalize(), *tx, span), K.mean_hex(tx[0]))
        self.put("carve", K.mat_paint("MAT_M13_Carve", *tex_carve(), (4.0, 1.0)), np.ones(3))


SWAP = dict(step="slab", copper="tin", wood="old", gravel="jari", bronze="bronze")


def dress(mat, col):
    """借来的小件按旧材质名上色，这里统一换成本场地的手绘贴图：朱的走朱漆，黑的走黑漆，金的走鍍金，白的走白漆。"""
    if mat in SWAP:
        return SWAP[mat]
    if mat not in ("lacquer", "iron"):
        return mat
    r, g, b = rgb(col)
    hi, lo = max(r, g, b), min(r, g, b)
    if hi < .36 or hi - lo < .10 and hi < .62:
        return "kuro"
    if lo > .62 or hi - lo < .12:
        return "white"
    if r > .6 and g > .5 * r and b < .62 * r:
        return "kin" if mat == "iron" else "urushi" if g < .6 * r else "white"
    return "urushi" if r > 1.45 * g else "white"


def mat_water():
    """水面：检查图用的半透明水，网页按 WATER_ 的名字换成自己的水。"""
    m = bpy.data.materials.get("MAT_M13_Water")
    if m:
        return m
    m = bpy.data.materials.new("MAT_M13_Water")
    m.use_nodes = True
    nt = K.B.NT(m.node_tree)
    for n in list(m.node_tree.nodes):
        m.node_tree.nodes.remove(n)
    e, t, mx, o, f = (nt.node("ShaderNode" + n) for n in ("Emission", "BsdfTransparent", "MixShader", "OutputMaterial", "Fresnel"))
    f.inputs["IOR"].default_value = 1.33
    nt.link(nt.mix(f.outputs[0], K.attr(nt, "col", "Color"), (.72, .86, .95, 1)), e.inputs[0])
    nt.link(nt.math("ADD", nt.math("MULTIPLY", f.outputs[0], .8), .34, clamp=True), mx.inputs[0])
    nt.link(t.outputs[0], mx.inputs[1])
    nt.link(e.outputs[0], mx.inputs[2])
    nt.link(mx.outputs[0], o.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    m["wb_web"] = json.dumps(dict(flat="#5FA9A6"))
    return m


# ============================================================================ 装配与小件（FAR 时一律顶点色、粗件只留剪影）
class Asm(PG.Asm):
    """多两样本事：1) 按颜色把借来的小件换成本场地的手绘贴图（dress）；2) A.on(中心) … A.off()：转 180° 能和自己重合的房子只留半边，另一半用同一份网格转过去，bin 里只存一次。"""

    def __init__(self):
        super().__init__()
        self.half, self.cur = {}, None
        if FAR:                                                                     # 远景只出一个物体：大家往同一份里加
            self.g = HOST.g

    def on(self, c=(0, 0, 0)):
        """从这里开始放的件按“转 180° 对称”处理，c 是对称中心（当前局部坐标）；off() 结束。"""
        if not FAR:
            self.cur = tuple(map(float, self.world(c)))
            self.half.setdefault(self.cur, K.Geo())

    def off(self):
        self.cur = None

    def add(self, p, col, mat, smooth=False, k=None):
        mat = "iron" if FAR else dress(mat, col)
        if self.cur is None:
            return super().add(p, col, mat, smooth, k)
        x, y = (self.world(p.V.mean(0)) - self.cur)[:2]                              # 看这件落在哪半边：中心附近的归主体，留 −Y 半边（贴着 y=0 的留 +X 那件）
        if max(abs(x), abs(y)) < .25:
            return super().add(p, col, mat, smooth, k)
        if y < -.25 or abs(y) <= .25 and x > 0:
            keep, self.g = self.g, self.half[self.cur]
            super().add(p, col, mat, smooth, k)
            self.g = keep
        return self

    def paint(self, p, rgb_, mat, smooth=False, k=None):
        return super().paint(p, rgb_, mat if FAR else dress(mat, np.asarray(rgb_).mean(0)), smooth, k)

    def put(self, name, others=(), occ=1.0, strength=0.85, floor=False, **_):
        """落成物体：主体 <名>，对称的半边 <名>_h、转过去的那半 <名>_hb。各自烘遮蔽时都看得见别的部分。"""
        if FAR:
            return None
        out = []
        for i, (c, g) in enumerate(self.half.items()):
            if g.n:
                out.append((g.to_object("%s_h%s" % (name, i or ""), COLL, M.list, sharp=34), c))
        core = self.g.to_object(name, COLL, M.list, sharp=34) if self.g.n else None
        obs, twins = [], []
        for ob, c in out:
            ob.data.transform(K.Matrix.Translation(-K.Vector(c)))
            ob.location = c
            tw = clone(ob, ob.name + "b", c, pi)
            obs.append(ob), twins.append(tw)
        bpy.context.view_layer.update()
        every = [o for o in [core, *obs, *twins, *others] if o]
        for ob in [core, *obs]:
            if ob:
                shade(ob, occ, strength, floor, [o for o in every if o is not ob])
                print("   %-14s %6d 面%s" % (ob.name, K.tris_of(ob), "" if ob is core else " ×2"), flush=True)
        return core or obs[0]


def clone(ob, name, at, yaw=0.0, s=1.0):
    """同一份网格再摆一件。"""
    o = bpy.data.objects.new(name, ob.data)
    o.location, o.rotation_euler, o.scale = at, (0, 0, yaw), (s, s, s)
    COLL.objects.link(o)
    return o


def shade(ob, occ, strength, floor, others):
    """烘缝隙和檐下的遮蔽；灯纸、薄布、水面、金箔打折，免得发灰。"""
    K.bake_occ(ob, dist=occ, rays=40, floor=floor, others=others, strength=strength)
    me = ob.data
    v = np.empty(len(me.vertices), np.float32)
    me.attributes["occ"].data.foreach_get("value", v)
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    for key, f in (("lamp", .3), ("cloth", .35), ("water", .4), ("kin", .6), ("carve", .7)):
        i = [q for t in np.nonzero(mi == M.idx[key])[0] for q in me.polygons[int(t)].vertices]
        v[i] *= f
    me.attributes["occ"].data.foreach_set("value", v)


def proto(name, build, spots, occ=.7, strength=.8):
    """重复件：在原点建一份、烘一次，按 spots=[(位置, 朝向, 缩放)] 摆开，共用网格。"""
    if FAR:
        for at, yaw, k in spots:
            A = Asm()
            with A.at(at, R=K.rot(0, 0, yaw) * k):
                build(A)
        return
    A = Asm()
    build(A)
    ob = A.g.to_object(name + "_0", COLL, M.list, sharp=34)
    bpy.context.view_layer.update()
    shade(ob, occ, strength, True, [])
    print("   %-14s %6d 面 ×%d" % (ob.name, K.tris_of(ob), len(spots)), flush=True)
    for i, (at, yaw, k) in enumerate(spots):
        if i:
            clone(ob, "%s_%d" % (name, i), at, yaw, k)
        else:
            ob.location, ob.rotation_euler, ob.scale = at, (0, 0, yaw), (k, k, k)
    bpy.context.view_layer.update()
    return ob


def dedupe(name):
    """同一份网格在 bin 里只留一份：导出器逐物体各写一遍，这里按内容合并，加载时大家读同一段。"""
    pj, pb = os.path.join(X.OUT, name + ".json"), os.path.join(X.OUT, name + ".bin")
    with open(pj, encoding="utf-8") as f:
        doc = json.load(f)
    with open(pb, "rb") as f:
        raw = f.read()
    new, seen = bytearray(), {}
    for o in doc["objects"]:
        for q in o["parts"]:
            for k, n in (("position", 6 * q["v"]), ("normal", 4 * q["v"]), ("uv", 4 * q["v"]), ("col", 4 * q["v"]), ("aux", 4 * q["v"]), ("index", (2 if q["it"] == "u16" else 4) * q["n"])):
                b = raw[q[k]:q[k] + n]
                if b not in seen:
                    new.extend(b"\0" * (-len(new) % 4))
                    seen[b] = len(new)
                    new.extend(b)
                q[k] = seen[b]
    doc["stats"]["bytes"] = len(new)
    with open(pb, "wb") as f:
        f.write(bytes(new))
    with open(pj, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    return doc["stats"]


def solid(A, name, c, size, yaw=0.0):
    if not FAR:
        PG.solid(A, name, COLL, c, size, yaw)


def deck(A, name, rows):
    if not FAR:
        PG.deck(A, name, COLL, rows)


def ramp(A, name, x0, x1, y0, y1, z0, z1):
    deck(A, name, [[(x0, y0, z0), (x1, y0, z0)], [(x0, y1, z1), (x1, y1, z1)]])


def mark(A, cat, name, p, yaw=0.0, **props):
    if not FAR:
        SH.helper("MARK", "%s_%s" % (cat, name), COLL, p=A.world(p), yaw=yaw + SH._yaw(A), props=props)


class graft:
    """把 m5_pagoda 里“一个函数 = 一个物体”的小件接到自己的装配里：它要的 Asm 换成当前这个，碰撞盒和标记丢掉（自己另给）。"""

    def __init__(self, A, at=(0, 0, 0), yaw=0.0, s=1.0, faces=1.0, gap=None):
        self.A, self.at, self.yaw, self.s, self.k, self.gap = A, at, yaw, s, faces, gap

    def __call__(self, fn):
        if FAR:
            return
        host, old, blob, gap, k = self.A, PG.Asm, PG.blob, self.gap, self.s

        class Guest(Asm):
            def at(g, t=(0, 0, 0), yaw=0.0, R=None):                              # 狛犬原来相距 4.4 m，gap 改成自己要的半距；台座自己做，原来那三块不要
                return super().at((math.copysign(gap / k, t[0]), *t[1:]) if gap and abs(t[0]) == 2.2 else t, yaw, R)

            def add(g, p, col, mat, *a, **kw):
                return g if gap and len(p.V) == 24 and p.V[:, 2].min() < .75 and np.ptp(p.V[:, 0]) > .5 else super().add(p, col, mat, *a, **kw)

            def __init__(g):
                g.g, g.stack, g.gain, g.half, g.cur = host.g, [host.stack[-1]], 1.0, host.half, host.cur

            def put(g, *a, **k):
                return None
        tmp = bpy.data.collections.new("TMP_graft")
        PG.Asm, PG.blob = Guest, lambda parts, voxel=0.022, faces=2400, smooth=3: blob(parts, voxel, int(faces * self.k), smooth)
        try:
            with host.at(self.at, R=K.rot(0, 0, self.yaw) * self.s):
                fn(tmp, (0, 0, 0))
        finally:
            PG.Asm, PG.blob = old, blob
            for o in list(tmp.objects):
                bpy.data.objects.remove(o)
            bpy.data.collections.remove(tmp)


def cube(A, rng, c, s, col, mat="lacquer", yaw=0.0, R=None, jit=0.03, top=1.0, big=0.9):
    """方块。top：顶面缩放（做四棱台）。FAR 时小于 big 的不出。"""
    if FAR and (sorted(s)[1] < big or sorted(s)[2] < 1.6):
        return
    x, y, z = np.asarray(s, float) / 2
    V = [(a * x * k, b * y * k, e * z) for e, k in ((-1, 1.0), (1, top)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p = K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)][:5 if FAR else 6]).box_uv(rng)
    if s[2] > 1.3 * max(s[0], s[1]):                                                # 竖着的料：木纹顺着长边走
        p.uv[:16] = p.uv[:16, ::-1].copy()
    A.add(p.turn(K.rot(0, 0, yaw) if R is None else R).move(*c), pick(rng, col, jit), mat)


def mossed(A, W, base, w, low=None):
    """石头逐点的颜色：成片的苔（按世界坐标的噪声）、贴地那圈更绿更暗。w 苔有多重；low 逐点 0..1，1 是贴地的点。"""
    n = np.clip(.18 + 1.5 * nz(W[:, 0] + W[:, 2], W[:, 1] - W[:, 2] * .6, .55, 21) + .5 * nz(W[:, 0], W[:, 1] + W[:, 2], 2.2, 22), 0, 1)
    k = np.clip(w * n + (0 if low is None else low * (.25 + .5 * w)), 0, .85)
    c = mix(np.broadcast_to(base, (len(W), 3)), "#7C8650", k)
    return c * (1 - (0 if low is None else .16 * low))[:, None] if low is not None else c


def stone(A, rng, c, s, col=GRANITE, mat="step", bevel=0.022, yaw=0.0):
    """石块：四壁、顶面和顶上一圈倒棱（底看不见，不做）。棱角磨圆不一，脚下长苔。"""
    if FAR:
        return cube(A, rng, c, s, col, mat, yaw)
    x, y, z = np.asarray(s, float) / 2
    b = min(bevel, .3 * min(s)) * rng.uniform(.7, 1.6, 4)
    j = rng.uniform(-.006, .006, (4, 2)) * min(1, 2 * min(x, y) / .3)
    sg = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ring = lambda i, zz: [(a * (x - i * b[k]) + j[k, 0], e * (y - i * b[k]) + j[k, 1], zz - (i == 0 and zz > 0) * b[k]) for k, (a, e) in enumerate(sg)]
    V = ring(0, -z) + ring(0, z) + ring(1, z)
    F = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(2) for k in range(4)] + [(8, 9, 10, 11)]
    p = K.Piece(V, F, [.1] * 4 + [.8] * 4 + [0]).box_uv(rng).turn(0, 0, yaw).move(*c)
    if not isinstance(col, (list, tuple)) or rgb(col[0])[0] > 1.25 * rgb(col[0])[1]:
        return A.add(p, pick(rng, col, 0.04), mat)
    A.paint(p, mossed(A, A.world(p.V), pick(rng, col, 0.045), .55 if col is MOSSY else .22, np.repeat(arr(.8, .1, 0), 4)), mat)


def plinth(A, rng, x0, x1, y0, y1, z, h, size=(1.3, .8), col=GRANITE, down=.4, h1=.4):
    """石台：四面切石、台面石板。"""
    if FAR:
        return cube(A, rng, ((x0 + x1) / 2, (y0 + y1) / 2, z - (h + down) / 2), (x1 - x0, y1 - y0, h + down), [col[0]], "step", big=.1)
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    for k in range(4):
        w, d = (a, b) if k % 2 == 0 else (b, a)
        with A.at((cx, cy, 0), yaw=k * pi / 2):
            with A.at((0, -d, 0)):
                dressed(A, rng, -w, w, z - h - down, z - .004, h1, 1.5, col)
    A.add(K.Piece([(x0, y0, z - .012), (x1, y0, z - .012), (x1, y1, z - .012), (x0, y1, z - .012)], [(0, 1, 2, 3)]).box_uv(), "#77746A", "step")
    PG.slabs(A, rng, x0, x1, y0, y1, z, size, col)


def beam(A, rng, p0, p1, w, h, col, mat="lacquer", tip=None, tips=(0, 1), up=(0, 0, 1), lite=True, big=0.45):
    """方料。FAR 时细的不出。"""
    if FAR:
        if max(w, h) < big:
            return
        tip = None
    PG.bar(A, rng, p0, p1, w, h, col, mat, up=up, lite=lite or FAR, tip=tip, tips=tips)


def post(A, rng, x, y, z0, z1, r, col, n=12, base=True, bands=(), mat="lacquer", big=0.24):
    """圆柱：石础、金箍；柱脚一截漆磨薄、沾灰，往上才是整漆。"""
    if FAR:
        if r < big:
            return
        n, base, bands = 4, False, ()
    c, h = pick(rng, col, .035), z1 - z0
    if FAR:
        return A.add(K.tube([(x, y, z0), (x, y, z1)], r * 1.1, 4, up=(1, 1, 0), caps=False), c, mat)
    zs = [z0, z0 + min(.55, h * .2), z0 + h * .6, z1]
    p = K.tube([(x, y, z) for z in zs], [r * 1.005, r, r * 0.99, r * 0.94], n, rng, caps=False)
    A.paint(p, np.repeat(np.stack([mix(c, "#8A6A58" if c[0] > .4 else "#6A5A50", k) for k in (.55, .10, 0, 0)]) * arr(.90, 1, 1, .96)[:, None], n, 0), mat, True)
    if base:
        q = K.lathe([(r * 1.75, -0.12), (r * 1.72, 0.05), (r * 1.18, 0.11)], 10)
        A.paint(q.move(x, y, z0), np.repeat(np.stack([mix(pick(rng, GRANITE), "#7F8558", k) for k in (.6, .2, .05)]), 10, 0), "step", True)
    for z, h in bands:
        A.add(K.lathe([(r * 1.06, -h / 2), (r * 1.05, h / 2)], n).move(x, y, z), GOLD, "iron", True)


def nails(A, xs, y, z, r=.075):
    """釘隠：长押和柱子相交处的六角金饰，中间一点。"""
    for x in xs if not FAR else ():
        disc(A, (x, y, z), r, GOLD, 6, .022)
        disc(A, (x, y - .024, z), r * .42, "#A87B28", 6)


def boards(A, rng, x0, x1, y0, y1, z, along="y", w=.30, col=("#A5876A", "#987B5F", "#B09376", "#8E7258")):
    """一片廊板：一块块板之间露缝，端头参差，露在外面的端面也有。along：板子顺哪个方向。"""
    if FAR:
        return quad_up(A, x0, x1, y0, y1, z, col[0], "wood")
    a, b, c, d = (x0, x1, y0, y1) if along == "y" else (y0, y1, x0, x1)
    n = max(1, int(round((b - a) / w)))
    e = np.linspace(a, b, n + 1)
    for p, q in zip(e[:-1], e[1:]):
        t0, t1, dz = c + rng.uniform(-.012, .012), d + rng.uniform(-.012, .012), rng.uniform(-.004, .004)
        V = [(p + .006, t0, z + dz), (q - .006, t0, z + dz), (q - .006, t1, z + dz), (p + .006, t1, z + dz), (p + .006, t0, z - .055), (q - .006, t0, z - .055), (q - .006, t1, z - .055), (p + .006, t1, z - .055)]
        F, o = [(0, 1, 2, 3), (4, 5, 1, 0), (6, 7, 3, 2)], rng.uniform(0, 7, 2)
        if along != "y":
            V, F = [(v, u, k) for u, v, k in V], [f[::-1] for f in F]
        L = t1 - t0
        uv = [(0, 0), (0, q - p), (L, q - p), (L, 0)] + [(0, 0), (0, (q - p) * .16), (.06, (q - p) * .16), (.06, 0)] * 2   # 端头是横断面，不能把一整条木纹压上去拉成条码
        c_ = pick(rng, list(col), .05)
        A.paint(K.Piece(V, F, [0, .8, .8], np.array(uv) + o), np.stack([mix(c_, "#6B5A49", k) for k in arr(.35, .35, .0, .0, 1.0, 1.0, .9, .9) * rng.uniform(.6, 1.2)]), "wood")


def ccw(P):
    P = np.asarray(P, float)
    x, y = P.T
    return P if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else P[::-1]


def mirror(H):
    """半边外形（从下中到上中，x≥0）→ 左右对称的整圈。"""
    H = np.asarray(H, float)
    L = H[::-1] * (-1, 1)                                                        # 正中的点不重复
    return ccw([p for p in np.concatenate([H, L[np.abs(L[:, 0]) > 1e-9]])])


def cut(P, t, y=0.0, back=False):
    """平面外形（x, z）挤出厚 t：正面在 y−t，朝 −Y。"""
    P = ccw(P)
    n = len(P)
    V = np.concatenate([np.column_stack([P[:, 0], np.full(n, y - t), P[:, 1]]), np.column_stack([P[:, 0], np.full(n, y), P[:, 1]])])
    F = [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)] + ([tuple(range(2 * n - 1, n - 1, -1))] if back else [])
    return K.Piece(V, F, [0.0] + [0.5] * n + [0.0] * back).box_uv()


def face2(P, y):
    P = ccw(P)
    return K.Piece(np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]]), [tuple(range(len(P)))]).box_uv()


def shrink(P, d):
    """外形往里收 d。"""
    P = ccw(P)
    e = K.unit(np.roll(P, -1, 0) - P)
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    m = K.unit(n + np.roll(n, 1, 0))
    return P + m * (d / np.maximum((m * n).sum(1), 0.45))[:, None]


def disc(A, p, r, col=GOLD, n=8, t=0.0, mat="iron"):
    """朝 −Y 的圆片。"""
    if FAR:
        return
    a = np.arange(n) * TAU / n + pi / n
    P = np.stack([r * np.cos(a), r * np.sin(a)], 1)
    A.add((cut(P, t) if t else face2(P, 0.0)).move(*p), col, mat)


def crest(A, p, r):
    """菊纹：十二瓣金片，中间一点。"""
    if FAR:
        return
    a = np.arange(24) * TAU / 24
    q = r * np.where(np.arange(24) % 2, 1.0, 0.86)
    A.add(cut(np.stack([q * np.cos(a), q * np.sin(a)], 1), 0.025).move(*p), GOLD, "iron")
    disc(A, (p[0], p[1] - 0.028, p[2]), r * 0.26, "#B98A2E", 6)


def rods(A, rng, segs, y, w, t, col, mat="lacquer"):
    """贴墙细条一批：segs [(x0, z0, x1, z1)]，正面在 y−t，只做正面和两侧。"""
    if FAR or not len(segs):
        return
    V, F = [], []
    for x0, z0, x1, z1 in segs:
        d = K.unit(arr(x1 - x0, z1 - z0))
        n = arr(-d[1], d[0]) * w / 2
        k = len(V)
        for x, z in ((x0, z0), (x1, z1)):
            V += [(x + n[0], y, z + n[1]), (x + n[0], y - t, z + n[1]), (x - n[0], y - t, z - n[1]), (x - n[0], y, z - n[1])]
        F += [(k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6)]
    A.add(K.Piece(V, F).box_uv(rng), pick(rng, col, 0.02), mat)


def quad(A, u0, u1, v0, v1, y, col, mat="lacquer", rng=None):
    A.add(K.Piece([(u0, y, v0), (u1, y, v0), (u1, y, v1), (u0, y, v1)], [(0, 1, 2, 3)]).box_uv(rng), col, mat)


def rim4(u0, u1, v0, v1, w):
    h = w / 2
    return [(u0, v0 + h, u1, v0 + h), (u0, v1 - h, u1, v1 - h), (u0 + h, v0 + w, u0 + h, v1 - w), (u1 - h, v0 + w, u1 - h, v1 - w)]


def grille(A, rng, u0, u1, v0, v1, y, nx, nz_, col, back="#1E1A1A", frame=INK, fw=0.07, w=0.026, t=0.035, mat="lacquer", lamp=False, stud=False):
    """格子：黑（或朱）框、纵横细棂，后面一块底。棂有厚度，离底 3 cm。"""
    if FAR and (back == st_red(back) or (u1 - u0) * (v1 - v0) < 2.2):
        return
    quad(A, u0 + .012, u1 - .012, v0 + .012, v1 - .012, y, "#FFF0CC" if lamp and not FAR else back, "lamp" if lamp else mat, rng)
    segs = [(u0 + (u1 - u0) * i / nx, v0, u0 + (u1 - u0) * i / nx, v1) for i in range(1, nx)]
    rods(A, rng, segs, y - 0.012, w, t, col, mat)
    rods(A, rng, [(u0, v0 + (v1 - v0) * i / nz_, u1, v0 + (v1 - v0) * i / nz_) for i in range(1, nz_)], y - 0.008, w, t, col, mat)
    rods(A, rng, rim4(u0, u1, v0, v1, fw), y, fw, t + 0.035, frame, mat)
    if stud:
        for a in (u0 + fw / 2, u1 - fw / 2):
            for b in (v0 + fw / 2, (v0 + v1) / 2, v1 - fw / 2):
                disc(A, (a, y - t - 0.037, b), fw * 0.42, GOLD, 6)


def st_red(c):
    """朱底的格子远看和墙一个色，不必画。"""
    q = rgb(c)
    return c if q[0] > 1.8 * q[1] else None


def renji(A, rng, u0, u1, v0, v1, y, step=0.105, col=("#2F8A72", "#2A7E69", "#358F78"), frame=INK):
    """青绿连子窗：一排菱形竖棂，黑框。"""
    if not FAR or (u1 - u0) * (v1 - v0) > 1.9:
        quad(A, u0 + .01, u1 - .01, v0 + .01, v1 - .01, y - .012, "#123B34" if not FAR else "#2C7A67", "lacquer", rng)
    if FAR:
        return
    n = max(3, int(round((u1 - u0 - 0.1) / step)))
    for k in range(3):
        rods(A, rng, [(x, v0 + 0.05, x, v1 - 0.05) for x in np.linspace(u0 + 0.10, u1 - 0.10, n)[k::3]], y, step * 0.52, 0.05, col[k])
    rods(A, rng, rim4(u0, u1, v0, v1, 0.08), y, 0.08, 0.085, frame)


def panel(A, rng, u0, u1, v0, v1, col, mat="lacquer", step=0.9, top=None, d=0.0, flip=False):
    """墙面底：朝 −Y，根部略暗。top(u)：斜的上沿。"""
    if FAR and (v1 - v0) * (u1 - u0) < 2.5:
        return
    if FAR:
        if top is None:
            quad(A, u0, u1, v0, v1, -d, col if isinstance(col, str) else col[0], mat)
        else:
            u = np.linspace(u0, u1, 5)
            A.add(K.Piece([(u0, -d, v0), (u1, -d, v0)] + [(q, -d, min(v1, float(np.ravel(top(np.array([q])))[0]))) for q in u[::-1]], [tuple(range(7))]), col if isinstance(col, str) else col[0], mat)
        return
    sh = lambda u, v: (1 - 0.10 * np.exp(-np.maximum(v - v0, 0) / 0.35) + 0.05 * K.perlin(u * 0.9 + 3, v * 0.7, 71))[:, None] * np.ones((1, 3))
    SH.panel(A, rng, u0, u1, v0, v1, pick(rng, col, 0.01), mat, step=step, top=top, shade=sh, wob=0.0015, d=d, flip=flip)
    if mat == "lacquer" and top is None and v1 - v0 > .8 and not flip:                  # 横拼的板缝：一道暗、下沿一道磨亮
        n, V, V2 = max(2, int(round((v1 - v0) / .40))), [], []
        for i in range(1, n):
            v = v0 + (v1 - v0) * i / n + rng.uniform(-.03, .03)
            V += [(u0, -d - .010, v - .009), (u1, -d - .010, v - .009), (u1, -d - .010, v + .009), (u0, -d - .010, v + .009)]
            V2 += [(u0, -d - .011, v - .022), (u1, -d - .011, v - .022), (u1, -d - .011, v - .0092), (u0, -d - .011, v - .0092)]
        F = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n - 1)]
        c = rgb(pick(rng, col, 0))
        A.paint(K.Piece(V, F).box_uv(rng), np.tile(c * .42, (len(V), 1)), mat)
        A.paint(K.Piece(V2, F).box_uv(rng), np.tile(np.clip(c * 1.16, 0, 1), (len(V), 1)), mat)


def curls(A, rng, u0, u1, v0, v1, y, both=False, tone="#FFFFFF", dep=0.07, top=None, **_):
    """彩绘雕刻一条：横披贴图按高度铺满，面本身有一指深的起伏，侧看不是平板。both：背面也要看得见时用。"""
    if FAR:
        return quad(A, u0, u1, v0, v1, y, "#8A7466") if (u1 - u0) * (v1 - v0) > 1.2 else None
    h = v1 - v0
    nu, o = max(2, int(round((u1 - u0) / max(.36, h * .60)))), rng.uniform(0, 4)
    bump = lambda u, v: np.clip(.55 + 1.3 * nz(u + o, v, 2.2, 11), 0, 1) * (np.abs(v - (v0 + v1) / 2) < h * .45)
    for yaw in (0, pi) if both else (0,):
        sg = 1 if yaw == 0 else -1
        fn = lambda a, b: np.stack([sg * (u0 + (u1 - u0) * a if sg > 0 else u1 + (u0 - u1) * a), sg * (y if sg > 0 else y + .02) - dep * bump(u0 + (u1 - u0) * a, v0 + h * b), v0 + h * b], 1)
        q = K.sheet(fn, nu, 2 if h < .45 else 3, (u1 - u0) / h, 1.0)
        q.uv = q.uv + (o, 0)
        if sg < 0:
            q = q.turn(0, 0, pi)
        if top is not None:                                                       # 上沿跟着弓形走，花纹一起压
            q.V[:, 2] = v0 + (q.V[:, 2] - v0) * (np.maximum(top(q.V[:, 0]) - v0, .02) / h)
        A.add(q, tone, "carve", True)


# ---------------------------------------------------------------------------- 组物、蟇股、懸魚
MASU = mirror([(.14, 0), (.19, .27), (.42, .36), (.50, .70), (.51, .98), (.31, .98), (.31, .64), (.10, .64), (.10, .98)])
ARM = np.array([(-.15, .30), (.36, .32), (.47, .47), (.47, .62), (.51, .72), (.51, .98), (.30, .98), (.30, .60), (-.15, .60)])
FROG = mirror([(0, .60), (.16, .50), (.29, .16), (.36, .0), (.52, .0), (.42, .18), (.22, .70), (.11, .80), (.11, 1.0)])
GEGYO = mirror([(0, -1.0), (.05, -.93), (.16, -.86), (.20, -.74), (.13, -.66), (.26, -.62), (.36, -.48), (.30, -.36), (.18, -.36), (.30, -.24), (.34, -.08), (.24, .0), (0, .0)])


def masu(A, rng, p, w, h, t, col, line=None, yaw=0.0, both=False):
    """三斗组一具的外形：大斗、舟形肘木、三只小斗连成一块。line：描白边（外形是边色，前面再贴一片收小的底色）。"""
    if FAR:
        return
    P = MASU * (w, h)
    with A.at(p, yaw=yaw):
        A.add(cut(P, t, t / 2, back=both), line or pick(rng, col), "iron" if line else "lacquer")
        if line:
            q = shrink(P, 0.020 * min(1, w / 0.9) * 1.1)
            A.add(face2(q, -t / 2 - 0.003), pick(rng, col), "iron")
            if both:
                A.add(face2(q, -t / 2 - 0.003).turn(0, 0, pi), pick(rng, col), "iron")
            A.add(face2([(-.40 * w, .47 * h), (.40 * w, .47 * h), (.40 * w, .52 * h), (-.40 * w, .52 * h)], -t / 2 - 0.006), line, "iron")


def arm(A, rng, p, w, h, t, col, line=None, yaw=0.0):
    """朝 −Y 伸出去的一只肘木带小斗，两面都看得见。"""
    if FAR:
        return
    P = ARM * (w, h)
    with A.at(p, yaw=yaw - pi / 2):
        A.add(cut(P, t, t / 2, back=True), line or pick(rng, col), "iron" if line else "lacquer")
        if line:
            q = face2(shrink(P, .018), -t / 2 - .003)
            A.add(q, pick(rng, col), "iron")
            A.add(K.Piece(q.V * (1, -1, 1), [f[::-1] for f in q.F]).box_uv(), pick(rng, col), "iron")


def frog(A, rng, p, w, h, t=0.10, line=WHITE, fill=("#2F6B5E", "#D9B049", "#C9543C")):
    """蟇股：白边的蛙腿形，里面一团彩雕。"""
    if FAR:
        return
    with A.at(p):
        P = FROG * (w, h)
        A.add(cut(P, t), line, "iron")
        q = shrink(P, 0.022 * min(1, w))
        A.add(face2(q, -t - 0.003), INK, "iron")
        curls(A, rng, -0.24 * w, 0.24 * w, 0.02 * h, 0.52 * h, -0.02, dep=.04)


def gegyo(A, rng, p, s, col, line=GOLD):
    """懸魚：垂在博风尖上的如意形木片，中间六葉钉。p 是顶边中点。"""
    if FAR:
        return
    with A.at(p):
        A.add(cut(GEGYO * s, 0.07 * s, back=True), pick(rng, col), "lacquer")
        disc(A, (0, -0.075 * s, -.30 * s), 0.13 * s, line, 6, 0.03 * s)
        disc(A, (0, -0.11 * s, -.30 * s), 0.05 * s, INK, 6)


_FONT = {}


def text(A, s, h, p, col, t=0.012, gap=1.06, wide=1.0):
    """竖写的字（明朝体轮廓直接成面），朝 −Y。p 是整行正中，h 字高。"""
    if FAR:
        return
    if "f" not in _FONT:
        _FONT["f"] = bpy.data.fonts.load(glob.glob("/System/Library/Fonts/*ProN.ttc")[0])
    if s != "國" and "k" not in _FONT:                                             # 先量一个满格的字，好把字高换成米
        text(Asm(), "國", 1, (0, 0, 0), col)
        _FONT["k"] = 0.96 / np.ptp(_FONT["國"][0][:, 1])
    for i, ch in enumerate(s):
        if ch not in _FONT:
            cu = bpy.data.curves.new("TMP_txt", "FONT")
            cu.body, cu.font, cu.size, cu.resolution_u, cu.offset = ch, _FONT["f"], 1.0, 2, 0.012
            ob = bpy.data.objects.new("TMP_txt", cu)
            bpy.context.scene.collection.objects.link(ob)
            bpy.context.view_layer.update()
            me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            V, F = np.array([v.co[:] for v in me.vertices]), [tuple(f.vertices) for f in me.polygons]
            _FONT[ch] = (V - (V.min(0) + V.max(0)) / 2, F)
            bpy.data.objects.remove(ob)
            bpy.data.curves.remove(cu)
        V, F = _FONT[ch]
        V = V * _FONT.get("k", 1.0)
        z = p[2] + ((len(s) - 1) / 2 - i) * h * gap
        W = np.stack([V[:, 0] * h * wide + p[0], np.full(len(V), p[1] - t), V[:, 1] * h + z], 1)
        F = [f if np.cross(W[f[1]] - W[f[0]], W[f[2]] - W[f[0]])[1] < 0 else f[::-1] for f in F]
        A.add(K.Piece(W, F).box_uv(), col, "iron")


def plaque(A, rng, p, w, h, s, tilt=0.16, board="#1E1D22", ink=GOLD, frame=GOLD, size=None):
    """扁额：黑板金框，框边一串小卷，下面两只卷脚。p 是正中。"""
    with A.at(p, R=K.rot(tilt, 0, 0)):
        cube(A, rng, (0, 0, 0), (w, 0.07, h), board, "lacquer")
        if FAR:
            return
        f = 0.10 * w
        rods(A, rng, rim4(-w / 2 - f / 2, w / 2 + f / 2, -h / 2 - f / 2, h / 2 + f / 2, f), 0.02, f, 0.09, frame, "iron")
        n = int(h / (0.16 * w))
        for i in range(n + 1):
            for q in (-1, 1):
                disc(A, (q * (w / 2 + f * 0.42), -0.072, -h / 2 + h * i / n), 0.062 * w, "#C99A38", 6, 0.02)
        for q in (-1, 1):
            A.add(cut(np.array([(0, 0), (.12, -.02), (.15, -.14), (.08, -.22), (-.02, -.18), (.02, -.10)]) * w * (q, 1), 0.08).move(q * w * 0.44, 0, -h / 2 - f * 0.4), frame, "iron")
        text(A, s, size or h / len(s) * 0.86, (0, -0.036, 0), ink)


# ============================================================================ 屋顶
class Roof(PG.Face):
    """歇山、悬山、庑殿共用的一面坡。qg：歇山从檐口往里多远开始是山花（往上两侧平行，往外挑 ov）；悬山 hip=False。
    under 为 None 时檐底跟着屋面走（悬山），否则按 (檐口厚, 外段坡, 内段坡, 分界) 走平缓的檐底。"""

    def __init__(self, W, D, T_, ze, zt, lift, a=0.6, qg=None, ov=0.22, hip=True, under=None, p=3.0, k=1.5, flare=0.10, th=0.46):
        self.qg, self.ov, self.th = qg, ov, th
        super().__init__(W, D, T_, ze, zt, lift, a=a, p=p, k=k, flare=flare, hip=hip, under=under or (th, 0.2, 0.3, 1.0))
        if under is None:
            self.under = lambda x, d, dz=0.0: self.top(x, d, dz - th)

    def half(self, q):
        if self.qg is None:
            return self.W - q if self.hip else self.W
        return np.where(np.asarray(q) < self.qg - 1e-6, self.W - q, self.W - self.qg + self.ov) if np.ndim(q) else (self.W - q if q < self.qg - 1e-6 else self.W - self.qg + self.ov)

    def bend(self, x, q, reach=None):
        h = self.W - np.minimum(q, self.qg if self.qg is not None else 1e9) if self.hip else self.W
        r = np.clip(np.abs(x) / np.maximum(h, 1e-6), 0, 1)
        return r ** self.p * np.clip(1 - q / (reach or self.Q), 0, 1) ** self.k

    def z(self, x, q):
        return float(self.top(float(x), float(q))[2])

    def zu(self, d):
        """离檐口 d 处檐底有多高（正中）。"""
        return float(self.under(0.0, float(d))[2])


def sheet(A, f, q0, q1, half, nu, nq, col, mat, dz=0.0):
    """屋面的一片：col(x, 弧长, t) → sRGB。"""
    if FAR:
        nu, nq = 4, 1 if q1 - q0 < 2.9 else 2
    q = np.linspace(q0, q1, nq + 1)
    r = spread(nu) if f.hip else np.linspace(-1, 1, nu + 1)
    P = np.array([f.top(r * (half(v) if callable(half) else half), v, dz) for v in q])
    s = np.interp(q, f.slope.q, f.slope.arc)
    m, n = P.shape[:2]
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
    uv = np.stack([P[..., 0], np.broadcast_to(s[:, None], (m, n))], -1).reshape(-1, 2)
    c = col(P[..., 0].ravel(), uv[:, 1], np.repeat(q / f.Q, n))
    A.paint(K.Piece(P.reshape(-1, 3), F, None, uv[[k for g in F for k in g]]), c * (0.94 if FAR else 1), mat, True)


def rim(A, f, prof, nu=16, thick=0.16):
    """檐口厚边：两坡的也按 45° 收角，好和山面的厚边对上。"""
    if FAR:
        prof, nu = f.far_rim, 4
    h, f.hip = f.hip, True
    PG.eaves(A, f, prof, nu, thick if h else 0.0)
    f.hip = h


def verge(A, f, s, q0, q1, hx, prof, n=7, mitre=True):
    """山面厚边 + 博风板：断面 prof 沿 x=s·hx 的坡线从檐口走到脊。prof 每段 (往里, dz, 往里, dz, 颜色, 材质)。"""
    if FAR:
        prof, n = f.far_verge, 2
    E = f.top(np.full(n + 1, s * hx), q0 + (q1 - q0) * np.linspace(0, 1, n + 1))
    if not FAR and len(prof) > 5:                                                    # 博风板的下端头
        (a0, z0, a1, z1, col, mat), (_, _, a2, _, _, _) = prof[-3], prof[-2]
        V = [E[0] + (-s * a, (a if mitre else 0) - .002, z) for a, z in ((a0, z0), (a1, z1), (a2, z1), (a2, z0))]
        A.add(K.Piece(V, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]).box_uv(), col, mat)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]
    for a0, z0, a1, z1, col, mat in prof:
        a, b = E + (-s * a0, 0, z0), E + (-s * a1, 0, z1)
        if mitre:
            a[0, 1], b[0, 1] = E[0, 1] + a0, E[0, 1] + a1
        V = np.concatenate([a, b])
        F = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
        want = arr(s * -(z1 - z0), 0, -(a1 - a0))                                # 断面行进方向的左手边是外面
        g = F[n // 2]
        if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ want < 0:
            F = [g[::-1] for g in F]
        w = math.hypot(a1 - a0, z1 - z0)
        uv = np.concatenate([np.stack([arc, 0 * arc], 1), np.stack([arc, 0 * arc + w], 1)])
        A.add(K.Piece(V, F, None, uv[[k for g in F for k in g]]), col, mat, True)


def raft(A, rng, f, d0, d1, w, t, step, dz, col, tip=GOLD, trim=0.10, ns=1, half=None):
    """一排椽子，写法同 m5_pagoda.comb，多了：d1(x) 可变、分 ns 段跟着坡弯、椽头颜色可换或不做。"""
    if FAR:
        return
    hx = half or (f.half(d0) - trim if f.hip and f.qg is None else f.W - d0 - trim if f.hip else f.W - 0.30)
    n = int(hx / step - 0.5) + 1
    xs = (np.arange(-n, n) + 0.5) * step
    V, F, uv, Vt, Ft = [], [], [], [], []
    for x in xs[np.abs(xs) < hx]:
        e = d1(x) if callable(d1) else d1
        if f.hip:
            e = min(e, f.W - abs(x) - trim)
        if e - d0 < 0.16:
            continue
        P = [f.under(x, d, dz) for d in np.linspace(d0, e, ns + 1)]
        o, k = rng.uniform(0, 7, 2), len(V)
        for i, p in enumerate(P):
            V += [p + (-w / 2, 0, 0.01), p + (-w / 2, 0, -t), p + (w / 2, 0, -t), p + (w / 2, 0, 0.01)]
            if i:
                b = k + 4 * i
                for q in range(3):
                    F.append((b - 4 + q + 1, b - 4 + q, b + q, b + q + 1))
                    L = (e - d0) / ns
                    uv += [(o[0] + L * (i - 1), o[1] + (q + 1) * .09), (o[0] + L * (i - 1), o[1] + q * .09), (o[0] + L * i, o[1] + q * .09), (o[0] + L * i, o[1] + (q + 1) * .09)]
        if tip:
            s, n0, g = K.unit(P[1] - P[0]), len(Vt), 0.004
            for p in (P[0] - s * 0.008, P[0] + s * 0.034):
                Vt += [p + (-w / 2 - g, 0, 0), p + (-w / 2 - g, 0, -t - g), p + (w / 2 + g, 0, -t - g), p + (w / 2 + g, 0, 0)]
            Ft += [(n0, n0 + 1, n0 + 2, n0 + 3), (n0 + 2, n0 + 1, n0 + 5, n0 + 6)]
    if not V:
        return
    A.add(K.Piece(V, F, None, np.array(uv)), pick(rng, col, 0.02), "lacquer")
    if tip:
        A.add(K.Piece(Vt, Ft).box_uv(rng), tip, "iron")


def battens(A, rng, f, step, qmax, hx, col, w=0.08, h=0.055, seg=1.5):
    """瓦棒铜板的一道道立棱：顺坡从檐口到 qmax(x)，檐口露一枚圆头。"""
    if FAR:
        return
    n = int(hx / step) + 1
    for x in np.arange(-n, n + 1) * step:
        if abs(x) > hx - 0.05:
            continue
        qe = qmax(abs(x))
        if qe < 0.3:
            continue
        m = max(2, int(round(qe / seg)))
        P = f.top(np.full(m + 1, x), np.linspace(-0.02, qe, m + 1))
        V = np.concatenate([P + d for d in ((-w / 2, 0, -.005), (-w * .32, 0, h), (w * .32, 0, h), (w / 2, 0, -.005))])
        F = [(j * (m + 1) + i, (j + 1) * (m + 1) + i, (j + 1) * (m + 1) + i + 1, j * (m + 1) + i + 1) for j in range(3) for i in range(m)]
        F.append((0, 3 * (m + 1), 2 * (m + 1), m + 1))
        A.add(K.Piece(V, F).box_uv(rng), pick(rng, col, 0.04), "copper")


def hipbar(A, rng, f, q1, col, w=0.20, h=0.15, mat="copper"):
    """戗脊：骑在两坡接缝上的一道厚条，画在本面右角。"""
    if FAR:
        return
    n = 8
    P = np.array([f.top(f.half(q) if f.qg is None else f.W - q, q) for q in np.linspace(-0.02, q1, n + 1)])
    sd = arr(1, 1, 0) / math.sqrt(2)
    s = [(-w / 2, -.05), (-w * .42, h), (w * .42, h), (w / 2, -.05)]
    V = np.concatenate([P + a * sd + (0, 0, b) for a, b in s])
    m = n + 1
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(3) for i in range(n)] + [(0, m, 2 * m, 3 * m)]
    c = V.mean(0) - (0, 0, 0.3)
    F = [g if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ (V[list(g)].mean(0) - np.r_[P[min(g[0] % m, n)][:2], P[min(g[0] % m, n)][2] - .3]) > 0 else g[::-1] for g in F]
    A.add(K.Piece(V, F).box_uv(rng), pick(rng, col), mat, True)


class Style:
    """一座神社的用色和收边。"""

    def __init__(s, name):
        s.n = name == "n"
        s.red, s.deep = (["#A63A2C", "#9C3327", "#AF4232"], ["#7C2C24", "#722620", "#862F26"]) if s.n else (["#D4502F", "#CB4829", "#DC5937"], ["#A93D25", "#9F3721", "#B2442A"])
        s.tip = "#E7C468" if s.n else "#EBC052"
        s.masu = ["#5F4B40", "#54433A"] if s.n else ["#4A332C", "#412D27"]
        r, d = s.red[0], s.deep[0]
        s.bark_rim = [(0, .03, .012, -.09, "#7A614E", "hiwada"), (.012, -.09, .040, -.095, "#3A2C26", "hiwada"), (.040, -.095, .052, -.20, "#66503F", "hiwada"), (.052, -.20, .085, -.205, "#33261F", "hiwada"), (.085, -.205, .097, -.32, "#524034", "hiwada"), (.097, -.32, .24, -.34, "#221A18", "iron"), (.21, -.30, .225, -.46, r, "lacquer"), (.225, -.46, .36, -.46, d, "lacquer"), (.36, -.46, .36, -.22, d, "lacquer")]
        s.bark_verge = [(0, .03, .008, -.09, "#7A614E", "hiwada"), (.008, -.09, .026, -.095, "#3A2C26", "hiwada"), (.026, -.095, .034, -.20, "#66503F", "hiwada"), (.034, -.20, .055, -.205, "#33261F", "hiwada"), (.055, -.205, .062, -.32, "#524034", "hiwada"), (.062, -.32, .15, -.33, "#221A18", "iron"), (.12, -.30, .125, -.38, r, "lacquer"), (.125, -.38, .15, -.38, d, "lacquer"),
                        (.145, -.36, .15, -.52, "#2E2424" if s.n else "#2B3A48", "iron"), (.14, -.51, .145, -.84, r, "lacquer"), (.145, -.84, .23, -.84, d, "lacquer"), (.23, -.84, .23, -.40, d, "lacquer")]
        s.tin_rim = [(0, .02, .012, -.07, "#8D9594", "copper"), (.012, -.07, .05, -.09, "#4A5150", "copper"), (.05, -.08, .07, -.24, "#2A2829", "lacquer"), (.07, -.24, .16, -.25, "#1E1C1D", "iron"), (.15, -.22, .165, -.475, d, "lacquer"), (.165, -.475, .31, -.475, d, "lacquer"), (.31, -.475, .31, -.18, d, "lacquer")]
        s.tin_verge = [(0, .10, .012, -.06, "#8D9594", "copper"), (.012, -.06, .08, -.08, "#4A5150", "copper"), (.07, -.06, .08, -.46, "#2A2829", "lacquer"), (.08, -.46, .11, -.46, "#1E1C1D", "iron"), (.11, -.44, .115, -.62, r, "lacquer"), (.115, -.62, .20, -.62, d, "lacquer"), (.20, -.62, .20, -.20, d, "lacquer")]

    def cover(s, kind, seed, moss=0.0):
        if kind == "bark":
            def fn(x, a, t):
                n1, n2 = nz(x, a * 1.3, .38, 1 + seed), nz(x * 1.6, a * .22, 1.0, 2 + seed)
                k = .9 if s.n else .5
                c = mix("#8E7056", "#B48F68", np.clip(.45 + k * n1 + .45 * (t - .3), 0, 1))
                c = mix(c, "#6B5746", np.clip(1.5 * (-n2 - .14), 0, .45 * k))
                return mix(c, "#97A05C", np.clip(moss * (.55 + 1.5 * n1 + .5 * (.5 - t)), 0, .85))
        else:
            def fn(x, a, t):
                n1, n2 = nz(x, a, .30, 3 + seed), nz(x * 1.8, a * .25, 1.0, 4 + seed)
                if not s.n:                                                       # 大社的附属建筑是铜绿顶
                    return mix(mix("#5F8C84", "#84AEA2", np.clip(.5 + .9 * n1, 0, 1)), "#54746C", np.clip(1.4 * (-n2 - .12), 0, .5))
                c = mix("#878F8E", "#A9B1AD", np.clip(.5 + .9 * n1 + .2 * (t - .5), 0, 1))
                c = mix(c, "#6E7674", np.clip(1.4 * (-n2 - .12), 0, .5))
                return mix(c, "#93A691", np.clip(1.5 * (n2 - .15), 0, .35))
        return fn

    def prep(s, f, kind):
        r = s.red[0]
        dark = "#4A3A31" if kind == "bark" else "#4B5150"
        f.far_rim = [(0, .02, .16, -.48, dark, "iron")]
        f.far_verge = [(0, .02, .10, -.62, mix(dark, r, .35), "iron")]
        return f


def covering(A, rng, st, f, kind, seed, q1=None, nu=18, nq=10, moss=0.0, tin=0.42, hx=None):
    """一面坡：屋面 + 檐口厚边。q1 收到哪儿。"""
    st.prep(f, kind)
    col, mat = st.cover(kind, seed, moss), "hiwada" if kind == "bark" else "copper"
    if f.qg is not None:
        sheet(A, f, 0, f.qg, lambda q: f.W - q, nu, max(3, nq // 2), col, mat)
        sheet(A, f, f.qg, f.Q, f.W - f.qg + f.ov, max(6, nu // 2), max(3, nq // 2 + 1), col, mat)
    else:
        sheet(A, f, 0, q1 or f.Q, f.half, nu, nq, col, mat)
    rim(A, f, st.bark_rim if kind == "bark" else st.tin_rim, min(nu, 14))
    if kind == "tin" and tin:
        lim = q1 or f.Q
        reach = (lambda x: f.Q if x < f.W - f.qg + f.ov else f.W - x) if f.qg is not None else (lambda x: min(lim, f.W - x)) if f.hip else (lambda x: lim)
        battens(A, rng, f, tin, reach, f.W, ["#99A19E", "#8E9694", "#A5ADA9"] if st.n else ["#74A096", "#6B968C"])


def eave_work(A, rng, st, f, wall, step=0.30, two=True, sz=(0.075, 0.10), tip=None, nu=14, d_in=None, tips2=False):
    """檐下：望板、飞檐椽、地椽、木负。wall 墙离檐口多远。"""
    d0 = 0.30
    if FAR:
        return PG.soffit(A, f, 0.24, wall + .05, 0.0, st.deep[0], "iron", nu=2, nd=1)
    PG.soffit(A, f, d0 - .02, d_in or wall + 0.1, 0.0, st.deep[1], "lacquer", nu=nu, nd=2)
    if not two:
        return raft(A, rng, f, d0, wall + .02, *sz, step, 0.0, st.red, tip or st.tip)
    m = d0 + 0.46 * (wall - d0)
    raft(A, rng, f, d0, m, *sz, step, 0.0, st.red, tip or st.tip)
    PG.ring_beam(A, rng, f, m - .02, 0.10, 0.15, -sz[1] - .055, st.red[0], nu=8)
    raft(A, rng, f, m - .10, wall + .02, sz[0], sz[1], step, -sz[1] - .12, st.red, (tip or st.tip) if tips2 else None)


def finial(A, rng, p, s, col=INK, seal=True):
    """鬼板：脊端立着的卷云形牌子，正中一枚金菊。朝 −Y。"""
    P = mirror([(0, -.05), (.30, -.05), (.52, -.12), (.66, .02), (.58, .18), (.42, .16), (.44, .36), (.34, .54), (.20, .58), (.22, .74), (.12, .92), (0, .98)])
    if FAR:
        return
    A.add(cut(P * s, .16 * s, .08 * s, back=True).move(*p), pick(rng, col, .02), "copper")
    if seal:
        crest(A, (p[0], p[1] - .085 * s, p[2] + .30 * s), .20 * s)


def ridge(A, rng, st, hx, yr, zr, kind="bark", w=0.44, h=0.40, logs=0, horn=0.0, seals=5, ends=True, up=0.0):
    """箱棟：黑漆箱、压顶、两侧金纹；logs 根鰹木（金头），horn 千木长。脊沿 X。"""
    dark = ["#2C2A2D", "#262427"] if kind == "bark" else ["#5E6665", "#565E5D"] if st.n else ["#4B736B", "#456B63"]
    lid = "#3A4146" if kind == "bark" else "#828A88" if st.n else "#6F9C91"
    with A.at((0, yr, zr)):
        cube(A, rng, (0, 0, h / 2 - .10), (2 * hx, w, h + .16), dark, "copper", big=.1)
        if not FAR:
            cube(A, rng, (0, 0, h + .03), (2 * hx + .10, w * 1.35, .10), lid, "copper")
            cube(A, rng, (0, 0, .02), (2 * hx + .02, w * 1.30, .09), lid, "copper")
            for x in np.linspace(-hx * .84, hx * .84, seals) if seals else ():
                for s in (-1, 1):
                    with A.at((x, 0, h * .55), yaw=0 if s < 0 else pi):
                        disc(A, (0, -w / 2 - .012, 0), .105, GOLD, 10, .015)
        for i in range(logs):                                                     # 鰹木
            x, L = (i - (logs - 1) / 2) * 1.62 * hx / max(logs - 1, 1), w * 1.75
            z = h + .22
            if FAR:
                cube(A, rng, (x, 0, z), (.26, 2 * L, .26), INK, big=.1)
                continue
            n = 10
            A.add(K.lathe([(.10, -L), (.13, -L), (.155, 0), (.13, L), (.10, L)], n).turn(pi / 2, 0, 0).move(x, 0, z), INK, "lacquer", True)
            for s in (-1, 1):
                A.add(K.lathe([(.135, 0), (.135, .05), (.01, .055)], n).turn(-s * pi / 2, 0, 0).move(x, s * (L - .02), z), GOLD, "iron")
        if horn:
            for s in (-1, 1):
                for t in (-1, 1):
                    p0, p1 = arr(s * (hx - .10) + t * .04, -t * .30, .06), arr(s * (hx - .10) + t * .04, t * horn * .62, .12 + horn * .82)
                    PG.bar(A, rng, p0, p1, .075, .20, INK, "lacquer", up=(0, -t * .8, .6), lite=True, tip=None if FAR else GOLD, tips=(1,))
                    if not FAR:
                        d = K.unit(p1 - p0)
                        for q in (.52, .72):
                            c = p0 + (p1 - p0) * q
                            for e in (-1, 1):
                                PG.bar(A, rng, c - d * .11 + (e * .040, 0, 0), c + d * .11 + (e * .040, 0, 0), .006, .085, WHITE if q > .6 else GOLD, "iron", up=(0, -t * .8, .6), lite=True)
        if ends:
            for s in (-1, 1):
                with A.at((s * (hx + .06), 0, -.05), yaw=s * pi / 2):
                    finial(A, rng, (0, 0, 0), w * 2.0, dark[0], kind == "bark" or not FAR)


def irimoya(A, rng, st, kind, W, D, ze, zr, qg, wall, lift=0.45, a=0.6, ov=0.24, seed=0, step=0.30, two=True, sz=(0.075, 0.10), nu=18, moss=0.0, tin=0.42, gable="plain", lean=(), th=0.46, ug=(.20, .30), g_s=0.95, seals=5):
    """歇山顶一整座：脊沿 X。W 山面檐口半宽（沿脊）、D 正面檐口半深；wall=(半长, 半深) 墙的位置。lean 哪几面檐下从简、只做一层椽（0 前 1 右 2 后 3 左）。返回 (前面坡, 侧面坡)。"""
    un = (th, ug[0], ug[1], 1.0)
    f, g = Roof(W, D, 0.0, ze, zr, lift, a, qg, ov, under=un), Roof(D, W, W - D, ze, zr, lift, a, under=un)
    hx = W - qg + ov
    prof = st.bark_verge if kind == "bark" else st.tin_verge
    for k in range(4):
        face, wl = (f, D - wall[1]) if k % 2 == 0 else (g, W - wall[0])
        with A.at(yaw=k * pi / 2):
            covering(A, rng, st, face, kind, seed + k, q1=None if k % 2 == 0 else qg + .40, nu=nu, nq=8 if k % 2 == 0 else 4, moss=moss, tin=tin)
            eave_work(A, rng, st, face, wl, step * (1.35 if k in lean else 1), two and k not in lean, sz)
            if kind == "tin":
                hipbar(A, rng, face, qg + .1, ["#7E8684", "#8A9290"] if st.n else ["#5A857C", "#639086"])
            if k % 2 == 0:
                for s in (-1, 1):
                    verge(A, face, s, qg - .02, D, hx, prof, mitre=False)
                continue
            y = -(W - qg - .30)                                                   # 山花
            zb, hw = f.z(0, qg) - .10, D - qg + .1
            line = lambda u: np.interp(np.abs(u), [0, .3, hw * .5, hw], [zr - .45] + [f.z(0, D - q) - .30 for q in (.3, hw * .5, hw)])
            with A.at((0, y, 0)):
                panel(A, rng, -hw, hw, zb, zr, st.red, top=line, step=.6)
                beam(A, rng, (-hw + .5, -.05, zb + .22), (hw - .5, -.05, zb + .22), .14, .20, st.red)
                if not FAR:
                    m = zb + .42 * (zr - zb)
                    beam(A, rng, (-hw * .52, -.05, m), (hw * .52, -.05, m), .12, .17, st.red)
                    beam(A, rng, (0, -.04, zb + .3), (0, -.04, zr - .7), .16, .10, st.red, up=(0, -1, 0))
                    for s in (-1, 1):
                        frog(A, rng, (s * hw * .30, -.02, zb + .34), .8 * g_s, .34 * g_s, .07)
                    if gable == "carve":
                        curls(A, rng, -hw * .42, hw * .42, m + .10, m + .10 + .30 * (zr - zb), -.06, n=22, r=(.07, .13))
            y0 = -hx + .14
            gegyo(A, rng, (0, y0, zr - .62), g_s, st.red)
            if kind == "bark" and not FAR:                                       # 博风板上的金具：尖上一块，两边各一块
                for s in (-1, 1):
                    for q in (D - .55, D - .52 * (D - qg)):
                        p = f.top(hx, q)
                        d = f.top(hx, q + .1) - f.top(hx, q - .1)
                        an = math.atan2(d[2], d[1])
                        w = .55 if q > D - .6 else .75
                        with A.at((s * abs(p[1]), y0 - .012, p[2] - .66), R=K.rot(0, s * an, 0)):
                            A.add(face2(np.array([(-w / 2, 0), (-w / 2 + .10, -.14), (w / 2 - .10, -.14), (w / 2, 0), (w / 2 - .10, .14), (-w / 2 + .10, .14)]), 0.0), GOLD, "iron")
    ridge(A, rng, st, hx + .04, 0, zr, kind, seals=seals)
    return f, g


def kirizuma(A, rng, st, kind, hx, sides, yr, zr, lift=0.10, a=0.7, seed=0, step=0.30, sz=(0.075, 0.10), nu=12, moss=0.0, tin=0.42, wallx=None, th=0.46, g_s=0.8, rdg=True, rkw=None, ns=2, drops=True):
    """悬山 / 流造：脊沿 X 在 y=yr。sides=[(yaw, 水平进深, 檐口高, 墙离檐口)]。山面出厚边和博风，尖上、两腰挂懸魚。返回各坡。"""
    out = []
    prof = st.bark_verge if kind == "bark" else st.tin_verge
    for i, (yaw, D, ze, wall) in enumerate(sides):
        f = Roof(hx, D, 0.0, ze, zr, lift, a, hip=False, flare=0.0, th=th, k=1.2)
        out.append(f)
        with A.at((0, yr, 0), yaw=yaw):
            covering(A, rng, st, f, kind, seed + 3 * i, nu=nu, nq=12, moss=moss, tin=tin)
            PG.soffit(A, f, .28, D, 0.0, st.deep[1], "iron" if FAR else "lacquer", nu=1 if FAR else 6, nd=1 if FAR else 7)
            raft(A, rng, f, .30, lambda x: D if wallx and abs(x) > wallx else wall + .05, *sz, step, 0.0, st.red, st.tip, ns=ns)
            for s in (-1, 1):
                verge(A, f, s, 0.0, D, hx, prof)
    for s in (-1, 1) if drops else ():
        with A.at((0, yr, 0), yaw=s * pi / 2):
            gegyo(A, rng, (0, -hx + .14, zr - .60), g_s, st.red)
            for i, f in enumerate(out):
                q = f.Q - (f.Q - sides[i][3]) * .97
                y = (f.Q - q) * (-1 if (i == 0) == (s > 0) else 1)
                gegyo(A, rng, (y, -hx + .14, f.z(0, q) - .60), g_s * .72, st.red)
    if rdg:
        ridge(A, rng, st, hx + .05, yr, zr, kind, **(rkw or {}))
    return out


# ============================================================================ 栏杆、石阶、灯笼、绳、地面
def rail(A, rng, p0, p1, h, col, tip=GOLD, ends=(True, True), step=1.05, o=0.22):
    """高欄一段：地覆、平桁、架木三道，望柱；出头的端刷金。"""
    p0, p1 = arr(*p0), arr(*p1)
    L = float(np.linalg.norm(p1 - p0))
    with A.at(tuple(p0), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        if FAR:
            return quad(A, 0, L, .3 * h, h, 0, pick(rng, col, 0) * .9) if L > 6 else None
        tips = [i for i in (0, 1) if ends[i]]
        a, b = -o * ends[0], L + o * ends[1]
        for z, w, t in ((.07, .11, .10), (h * .56, .08, .06)):
            beam(A, rng, (a, 0, z), (b, 0, z), w, t, col, tip=tip, tips=tips)
        xs = np.r_[a - .10 * ends[0], a, a + .3, b - .3, b, b + .10 * ends[1]]
        A.add(K.tube(np.stack([xs, 0 * xs, h + arr(.09 * ends[0], .02 * ends[0], 0, 0, .02 * ends[1], .09 * ends[1])], 1), .042, 6), pick(rng, col), "lacquer", True)
        n = max(1, int(round(L / step)))
        for j in range(n + 1):
            beam(A, rng, (L * j / n, 0, .1), (L * j / n, 0, h - .02), .075, .075, col, up=(0, -1, 0))


def stairs(A, rng, tag, x0, x1, y0, y1, z0, z1, n, cheek=0.30, col=GRANITE, mat="step", size=2.3, walk=True):
    """石阶：沿 +Y 上，n 级；两边垂带石。"""
    ramp(A, tag, x0 - .1, x1 + .1, y0 - .05, y1, z0, z1)
    if FAR:
        return A.add(K.Piece([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], [(0, 1, 2, 3)]), col[0], mat)
    r, d = (z1 - z0) / n, (y1 - y0) / n
    for x, e in ((x0 + .015, -1), (x1 - .015, 1)):                                   # 两侧把踏步底下的空当封住
        V = [(x, y0 + .02, z0 - .4), (x, y1 + .12, z0 - .4), (x, y1 + .12, z1 - .03), (x, y1, z1 - .03), (x, y0 + .02, z0 + .02)]
        A.add(K.Piece(V, [tuple(range(5)) if e > 0 else tuple(range(4, -1, -1))]).box_uv(rng), "#7F7C70", mat)
    for i in range(n):
        m = max(1, int(round((x1 - x0) / size)))
        e = np.linspace(x0, x1, m + 1)
        e[1:-1] += rng.normal(0, .14, m - 1) + (.5 * size * .5 if i % 2 else 0)
        for a, b in zip(e[:-1], e[1:]):
            stone(A, rng, ((a + b) / 2, y0 + d * i + (d + .10) / 2, z0 + r * (i + 1) - (r + .12) / 2), (b - a - .010, d + .10, r + .12), col, mat)
    for s, x in ((-1, x0), (1, x1)) if cheek else ():
        x = x + s * cheek / 2
        V = [(x + q * cheek / 2, y, z) for q in (-1, 1) for y, z in ((y0 - .18, z0 - .5), (y1 + .05, z0 - .5), (y1 + .05, z1 + .10), (y1 - .25, z1 + .10), (y0 - .18, z0 + .14))]
        F = SH.orient(V, [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9), (0, 4, 9, 5), (4, 3, 8, 9), (3, 2, 7, 8), (1, 2, 7, 6)])
        A.add(K.Piece(V, F, [0, 0, .5, .5, .4, .2]).box_uv(rng), pick(rng, col), mat)
        solid(A, "%s_%d" % (tag, s > 0), (x, (y0 + y1) / 2, (z0 + z1) / 2 - .2), (cheek, y1 - y0 + .2, z1 - z0 + .7))


def toro(A, rng, kind="a", col=("#A3A194", "#959488", "#B0AC9E"), moss=.8, lit=True):
    """石灯笼，高约 3 m，原点在地面。a 北口的六角宽笠、圆竿；b 大社的方笠、方座。基座、竿、中台、火袋、笠、蕨手、宝珠逐段做，笠面和座上长苔。"""
    if FAR:
        return
    n = 6 if kind == "a" else 4
    ap = lambda r: r / cos(pi / n)                                                 # 按边心距给尺寸
    ph = pi / n

    def seg(prof, m=n, smooth=False, mo=.3, rough=.010):
        q = K.lathe([(ap(r) if m == n else r, z) for r, z in prof], m, rng, rough).turn(0, 0, ph if m == n else 0)
        z = q.V[:, 2]
        up = np.r_[np.diff([r for r, _ in prof]) < -.02, True]                        # 往里收的台面更容易积苔
        k = np.clip((mo + .45 * np.repeat(up, m)) * np.clip(.35 + 1.4 * nz(q.V[:, 0] * 3 + z, q.V[:, 1] * 3 - z, 1.0, 23), 0, 1), 0, .85)
        c = mix(np.broadcast_to(pick(rng, list(col), .04), (len(q.V), 3)), "#7B8649", k) * (.86 + .14 * np.clip(z / .5, 0, 1))[:, None]
        A.paint(q.box_uv(rng) if not smooth else q, c, "toro", smooth)
    if kind == "a":
        seg([(.62, -.45), (.62, .18), (.58, .22), (.01, .22)], mo=.5)
        seg([(.48, .20), (.48, .36), (.44, .41), (.01, .41)], mo=.4)
        seg([(.40, .40), (.38, .50), (.27, .60), (.20, .64)], 9, True)
        seg([(.175, .62), (.165, 1.00), (.205, 1.05), (.215, 1.11), (.205, 1.17), (.165, 1.22), (.172, 1.54), (.21, 1.60)], 9, True, .15)
        seg([(.20, 1.56), (.37, 1.70), (.41, 1.74), (.41, 1.84), (.37, 1.88), (.01, 1.88)])
        r0, z0, z1, kr, kz = .235, 1.87, 2.23, .72, 2.23
    else:
        seg([(.80, -.45), (.80, .22), (.75, .27), (.01, .27)], mo=.4)
        seg([(.62, .25), (.62, .46), (.56, .52), (.01, .52)])
        seg([(.44, .50), (.40, .60), (.24, .74), (.215, .80), (.20, 1.32), (.23, 1.40)], mo=.15)
        seg([(.22, 1.38), (.44, 1.52), (.50, 1.57), (.50, 1.69), (.45, 1.73), (.01, 1.73)])
        r0, z0, z1, kr, kz = .31, 1.72, 2.13, .86, 2.13
    seg([(r0, z0), (r0, z1), (.01, z1)], mo=.1)
    h, w = (z1 - z0) / 2 - .06, r0 * (.36 if n == 6 else .52)
    for k in range(n):                                                             # 火袋：开窗的几面做出窗框的厚度和棂
        with A.at((0, 0, (z0 + z1) / 2), yaw=k * TAU / n):
            y = -r0 - .004
            if n == 4 or k % 3 != 2:
                quad(A, -w, w, -h, h, y, "#FFEFC8", "lamp")
                rods(A, rng, rim4(-w - .02, w + .02, -h - .02, h + .02, .028), y + .004, .028, .032, col[0], "toro")
                rods(A, rng, [(0, -h, 0, h), (-w, h * .25, w, h * .25)], y, .014, .016, col[1], "toro")
            else:                                                                   # 实心的一面刻一轮月
                a = np.arange(10) * TAU / 10
                A.add(face2(np.stack([.065 * np.cos(a), .065 * np.sin(a)], 1), y), "#6F6D62", "toro")
    m = 2 * n                                                                     # 笠：角上翘起，檐口有厚度
    a = np.arange(m) * TAU / m + ph
    co = (np.arange(m) % 2 == 0) * 1.0
    R = [(.20, kz - .02, 0), (kr, kz - .05, .05), (kr + .025, kz + .035, .085), (kr * .74, kz + .10, .035), (kr * .45, kz + .20, .0), (.17, kz + .36, 0), (.13, kz + .40, 0)]
    f = cos(pi / n)
    V = np.array([(ap(r) * (f + (1 - f) * c) * cos(t), ap(r) * (f + (1 - f) * c) * sin(t), z + up * c) for r, z, up in R for t, c in zip(a, co)])
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(R) - 1) for j in range(m)]
    k = np.clip(np.repeat([0, .2, .7, .95, .9, .6, .4], m) * moss * np.clip(.55 + 1.3 * nz(V[:, 0] * 3, V[:, 1] * 3, 1.0, 24), 0, 1.1), 0, .9)
    A.paint(K.Piece(V, F, [.8 * (i == 1) for i in range(len(R) - 1) for _ in range(m)]).box_uv(rng), mix(np.broadcast_to(pick(rng, list(col), .03), (len(V), 3)), "#7B8649", k) * np.repeat([.72, .80, 1, 1, .98, .94, .9], m)[:, None], "toro")
    for t in a[::2]:                                                               # 蕨手
        e, r = arr(cos(t), sin(t), 0), ap(kr) * .93
        p = e * r + (0, 0, kz + .115)
        A.add(K.tube([p - e * .16 + (0, 0, .012), p + e * .02 + (0, 0, .025), p + e * .03 + (0, 0, .10), p - e * .05 + (0, 0, .10)], [.040, .048, .038, .016], 4, rng, caps=False), pick(rng, list(col), .03), "toro", True)
    seg([(.12, kz + .38), (.19, kz + .41), (.19, kz + .46), (.115, kz + .49)], 8, True)
    seg([(.10, kz + .48), (.155, kz + .56), (.165, kz + .64), (.12, kz + .74), (.05, kz + .82), (.005, kz + .87)], 8, True, .2)


def toros(rng, tag, spots, kind="a", lit=lambda i: True, **k):
    """一排石灯笼：两种新旧，各自共用网格；碰撞盒和灯位逐个给。spots=[(x, y, z, 缩放)]"""
    if FAR:
        return
    H = Asm()
    for j in range(2):
        r = np.random.default_rng(31 + j)
        proto("%s_Toro%d" % (tag, j), lambda A: toro(A, r, kind, **k), [((x, y, z), rng.integers(6 if kind == "a" else 4) * TAU / (6 if kind == "a" else 4) + rng.normal(0, .03), s) for x, y, z, s in spots[j::2]])
    for i, (x, y, z, s) in enumerate(spots):
        solid(H, "%s_toro%d" % (tag, i), (x, y, z + 1.2 * s), (.95 * s, .95 * s, 3.1 * s))
        if lit(i):
            mark(H, "lantern", "%s_toro%d" % (tag, i), (x, y, z + 2.05 * s), r=5.0)


def straw_rope(A, rng, p0, p1, sag, r, tags=(), tassel=(), turns=9, n=40, s=1.0, sides=6):
    if FAR:
        return
    P = PG.rope(A, rng, p0, p1, sag, r, n=n, turns=turns, sides=sides)
    d = arr(*p1) - arr(*p0)
    yaw = math.atan2(d[1], d[0])
    for t in tags:
        with A.at(tuple(P(t)), yaw=yaw):
            PG.shide(A, rng, arr(.02, -r * .5, -r * .6), s)
    for t in tassel:
        q = P(t)
        A.add(K.lathe([(.075 * s, -.44 * s), (.060 * s, -.22 * s), (.034 * s, -.05), (.03, .04)], 7, rng, .05).move(q[0], q[1], q[2] - r * .7), pick(rng, PG.STRAW), "thatch", True)


def tree_rope(A, rng, p, r, z):
    """御神木的注連縄：绕树一圈的粗绳，朝路的一面打一个大结，垂纸垂。"""
    if FAR:
        return
    n = 44
    t = np.linspace(0, TAU, n + 1)[:-1]
    c = np.stack([p[0] + r * np.cos(t), p[1] + r * np.sin(t), z + .05 * np.sin(t * 2 + 1)], 1)
    c = np.concatenate([c, c[:1]])
    for k in range(3):
        a = np.linspace(0, TAU, n + 1) * 14 + k * TAU / 3
        e = np.stack([np.cos(np.linspace(0, TAU, n + 1)), np.sin(np.linspace(0, TAU, n + 1)), 0 * a], 1)
        A.add(K.tube(c + .042 * np.cos(a)[:, None] * e + np.outer(.042 * np.sin(a), (0, 0, 1)), .048, 4, rng, caps=False), pick(rng, PG.STRAW), "thatch", True)
    with A.at((p[0], p[1] - r - .10, z)):
        for q in (-1, 1):
            a = np.linspace(-.6, pi + .6, 9)
            A.add(K.tube(np.stack([q * (.20 - .20 * np.cos(a) * .9), -.03 + 0 * a, .13 * np.sin(a) + .02], 1), .040, 5, rng), pick(rng, PG.STRAW), "thatch", True)
            A.add(K.tube([(q * .04, -.04, 0), (q * .10, -.06, -.30), (q * .16, -.04, -.62)], [.045, .040, .055], 5, rng), pick(rng, PG.STRAW), "thatch", True)
    for a in (-2.4, -1.95, -1.19, -.7):
        with A.at((p[0] + (r + .06) * cos(a), p[1] + (r + .06) * sin(a), z - .05), yaw=a + pi / 2):
            PG.shide(A, rng, arr(.03, -.02, 0), 1.5)


def lines(a, b, step, *must):
    """a..b 按 step 分格，must 里的位置一定有格线。"""
    step *= 12 if FAR else 1
    c = np.unique(np.round(np.r_[a, b, [m for m in must if a < m < b]], 4))
    return np.concatenate([np.linspace(p, q, max(1, int(round((q - p) / step))) + 1)[:-1] for p, q in zip(c[:-1], c[1:])] + [[c[-1]]])


def ground(A, xs, ys, z, mat, col, dz=0.0):
    """铺地的一片：z(x, y) 高、col(x, y) → sRGB。"""
    X_, Y_ = np.meshgrid(xs, ys)
    x, y = X_.ravel(), Y_.ravel()
    h = np.broadcast_to(z(x, y), x.shape) + dz
    n = len(xs)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    uv = np.stack([x, y], 1)
    A.paint(K.Piece(np.stack([x, y, h], 1), F, None, uv[[k for f in F for k in f]]), col(x, y), mat, True)


def gravel(x, y, a="#A9A599", b="#C3BEB0"):
    return mix(a, b, np.clip(.5 + .8 * nz(x, y, .16, 1) + .4 * nz(x, y, .5, 2), 0, 1))


def mossy(x, y, a="#6F8A45", b="#8F7F5C"):
    """林下：苔和落满针叶的褐土成片混着。"""
    return mix(a, b, np.clip(.45 + 1.1 * nz(x, y, .13, 3) + .5 * nz(x, y, .45, 4), 0, 1)) * (1 + .10 * nz(x, y, .8, 6))[:, None]


def dressed(A, rng, x0, x1, z0, z1, h=0.55, size=1.5, col=GRANITE, back=True):
    """切石砌的石垣一面（墙面局部系，−Y 朝外）：整层的方石 + 压顶。"""
    if FAR:
        return quad(A, x0, x1, z0, z1, 0, col[0])
    n = max(1, int(round((z1 - z0) / h)))
    for j in range(n):
        a, b = z0 + (z1 - z0) * j / n, z0 + (z1 - z0) * (j + 1) / n
        m = max(1, int(round((x1 - x0) / size)))
        e = np.linspace(x0, x1, m + 1)
        e[1:-1] += rng.normal(0, .12 * size, m - 1) + (.25 * size if j % 2 else 0)
        for p, q in zip(e[:-1], e[1:]):                                           # 只做看得见的正面和四条倒棱
            g, y, k = .006, rng.uniform(-.014, .010), .024
            V = [(p + g, y + .05, a + g), (q - g, y + .05, a + g), (q - g, y + .05, b - g), (p + g, y + .05, b - g), (p + g + k, y, a + g + k), (q - g - k, y, a + g + k), (q - g - k, y, b - g - k), (p + g + k, y, b - g - k)]
            q_ = K.Piece(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [0, .6, .6, .8, .6]).box_uv(rng)
            A.paint(q_, mossed(A, A.world(q_.V), pick(rng, col, .055), .6 if col is MOSSY else .28, arr(1, 1, 0, 0, 1, 1, 0, 0) * (.9 if j == 0 else .25)), "step")
    quad(A, x0, x1, z0 - .2, z1, .052, "#6F6D62", "step", rng)


def bushes(rng, A, spots):
    """刈り込み：剪成馒头形的灌木。表面一团团鼓起，叶子画在贴图上，低处和凹处暗。spots=[(x, y, z, 半径, 高)]"""
    if FAR:
        return
    for x, y, z, r, h in spots:
        n = 10
        q = K.lathe([(r * .90, -.12), (r * 1.0, h * .16), (r * 1.02, h * .38), (r * .93, h * .62), (r * .72, h * .84), (r * .40, h * .97), (.002, h)], n, rng, .035)
        a = np.arctan2(q.V[:, 1], q.V[:, 0])
        b = nz(a * 1.3 + x, q.V[:, 2] / max(h, .1) * 2.2 + y, 1.0, 41)
        q.V *= (1 + .20 * b)[:, None] * (1, 1, 1) + (0, 0, 0)
        t = np.clip(q.V[:, 2] / h, 0, 1)
        c = mix(np.broadcast_to(pick(rng, ["#5C8E3C", "#669645", "#548536"], .03), (len(q.V), 3)), "#8DB858", np.clip(.55 * t + .8 * b, 0, .8)) * (.62 + .38 * np.clip(t * 2.2, 0, 1))[:, None]
        A.paint(K.Piece(q.V, q.F).box_uv(rng).move(x, y, z), c, "leaf", True)
        m = int(min(68, 28 * r * (r + h)))                                       # 外面密密插一层小叶，轮廓不再是光面的馒头
        i = rng.integers(0, len(q.V) - 1, m)
        k = rng.uniform(0, 1, (m, 1))
        P = q.V[i] * k + q.V[np.minimum(i + 1, len(q.V) - 1)] * (1 - k)
        P = P[P[:, 2] > .02 * h] * (.98, .98, 1)
        m = len(P)
        N_ = P / (r * r, r * r, h * h) + (0, 0, .2 / h)
        N_ /= np.linalg.norm(N_, axis=1, keepdims=True)
        D = N_ + rng.normal(0, .55, (m, 3)) + (0, 0, .25)
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        S_ = np.cross(D, rng.normal(0, 1, (m, 3)))
        S_ /= np.linalg.norm(S_, axis=1, keepdims=True)
        L_ = rng.uniform(.14, .22, (m, 1))
        W_ = np.stack([P - D * L_ * .3, P + D * L_ * .25 + S_ * L_ * .26, P + D * L_ * .8, P + D * L_ * .25 - S_ * L_ * .26], 1).reshape(-1, 3)
        F_ = [(4 * j, 4 * j + 1, 4 * j + 2, 4 * j + 3) for j in range(m)]
        g = np.stack([pick(rng, ["#5C8E3C", "#78A94A", "#8DB858", "#4C7A34"], .05) for _ in range(m)]) * (.60 + .46 * np.clip(P[:, 2:3] / h * 1.3, 0, 1))
        A.paint(K.Piece(W_ + (x, y, z), F_, None, np.tile([.5, .5], (4 * m, 1)) + np.tile([[0, 0], [.03, 0], [.03, .03], [0, .03]], (m, 1))), np.repeat(g, 4, 0) * np.tile([.86, 1.0, 1.12, 1.0], m)[:, None], "leaf", False)


def lintel(A, rng, hx, z, w, h, col, mat="lacquer", rise=0.3, cant=0.08, y=0.0, n=12, e=2.6, shear=0.0):
    """鸟居横木：两头上扬、端面斜切（同 m5_pagoda.torii 里的写法，尺寸放开）。"""
    R = []
    for u in spread(3 if FAR else n, 1.3):
        s = rrect(w, h, .02)[::2] if FAR else rrect(w, h, .02)
        R.append(np.stack([u * hx + np.sign(u) * abs(u) ** 6 * cant * (s[:, 1] / h + .5), y + s[:, 0], z + s[:, 1] + rise * abs(u) ** e], 1))
    A.add(loft(R, wear=.6, rng=rng), pick(rng, col, .02), mat, not FAR)


# ============================================================================ 两边都用的整件
def myojin(A, rng, tag, at, H, span, r, col, cap=INK, lean=0.030, base="stone", over=1.42, name=None, rise=0.045, mat="lacquer", n=12):
    """明神鸟居：两柱内倾、贯出头、岛木笠木两层、额束。H 笠木正中顶高，span 柱脚中距。"""
    if FAR and H < 6:
        return
    with A.at(at):
        x0, zt = span / 2, H * .865
        for s in (-1, 1):
            P = np.array([(s * (x0 - lean * z), 0, z) for z in (-.6, 0, zt * .5, zt)])
            A.add(K.tube(P, [r, r, r * .96, r * .88], 6 if FAR else n, rng), pick(rng, col, .02), mat, True)
            if not FAR:
                if base == "stone":
                    A.add(K.lathe([(r * 1.9, -.4), (r * 1.9, .10), (r * 1.7, .20), (r * 1.15, .26)], n, rng, .006).move(s * x0, 0, 0), pick(rng, GRANITE), "step", True)
                else:
                    A.add(K.lathe([(r * 1.10, -.4), (r * 1.10, H * .075), (r * 1.15, H * .08), (r * 1.02, H * .086)], n).move(s * x0, 0, 0), "#2C2A2B", "lacquer", True)
                A.add(K.lathe([(r * .90, -.05 * r), (r * 1.22, .02 * r), (r * 1.22, .42 * r), (r * .9, .5 * r)], n).move(s * (x0 - lean * zt), 0, zt - .5 * r), pick(rng, col if cap == col else cap, .02), mat, True)
            solid(A, "%s_%d" % (tag, s > 0), (s * (x0 - lean), 0, 1.6), (2.1 * r, 2.1 * r, 4.4))
        xt, u = x0 - lean * zt, H / 16
        zn, hn = H * .715, x0 + span * (over - 1) * .33
        beam(A, rng, (-hn, 0, zn), (hn, 0, zn), r * .72, .95 * u, col, mat, lite=False)
        hx = span * .5 * over
        lintel(A, rng, hx * .955, zt + .40 * u, r * 1.35, .80 * u, col, mat, rise * H, .10 * u)
        lintel(A, rng, hx, zt + 1.15 * u, r * 1.80, .72 * u, col, mat, rise * H, .16 * u)
        lintel(A, rng, hx * 1.02, zt + 1.62 * u, r * 2.15, .24 * u, cap, mat, rise * H, .10 * u)
        beam(A, rng, (0, 0, zn + .4 * u), (0, 0, zt), r * .8, r * .6, col, mat, up=(0, -1, 0))
        if name:
            plaque(A, rng, (0, -r * .95, (zn + zt) / 2 + .22 * u), 1.05 * u, 1.75 * u, name)
        for s in (-1, 1) if not FAR else ():                                      # 楔
            for t in (-1, 1):
                cube(A, rng, (s * (x0 - lean * zn) + t * r * 1.22, 0, zn + .58 * u), (r * .5, r * .85, .20 * u), col, mat)


def carved_stone(A, rng, tag, at, h, w, s, ink="#4B4942", yaw=0.0, th=None):
    """刻字石碑：两层台座、收分方柱、尖顶。"""
    th = th or w * .9
    with A.at(at, yaw=yaw):
        stone(A, rng, (0, 0, -.05), (w * 2.5, th * 2.7, .70))
        stone(A, rng, (0, 0, .45), (w * 1.75, th * 1.85, .32))
        cube(A, rng, (0, 0, .60 + h / 2), (w, th, h), ["#C2BEB2"], "step", top=.90)
        cube(A, rng, (0, 0, .60 + h + w * .13), (w * .90, th * .90, w * .26), ["#C8C4B8"], "step", top=.12)
        k = h * .74 / len(s)
        with A.at((0, -th / 2 + .012, .60 + h * .53), R=K.rot(-math.atan(.05 * th / h), 0, 0)):
            text(A, s, min(k, w * .78), (0, 0, 0), ink, .004, gap=k / min(k, w * .78) * 1.02)
        solid(A, tag, (0, 0, h / 2), (w * 1.8, th * 1.9, h + 1.4))


def tamagaki(A, rng, tag, p0, p1, z=0.0, h=1.15, step=0.44, col=MOSSY):
    """石玉垣：方石条一根根立着，上下两道横石，每隔一段一根粗柱。"""
    L = math.dist(p0, p1)
    with A.at((*p0, z), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        if FAR:
            return
        m = max(1, int(round(L / 3.2)))
        for i in range(m + 1):
            cube(A, rng, (L * i / m, 0, h / 2 + .02), (.26, .26, h + .16), col, "step", top=.92)
        for zz, t in ((.10, .20), (h - .10, .17)):
            cube(A, rng, (L / 2, 0, zz), (L, .19, t), col, "step")
        n = int(L / step)
        for i in range(n):
            x = L * (i + .5) / n
            if min(abs(x - L * j / m) for j in range(m + 1)) > .16:
                cube(A, rng, (x, 0, h * .5), (.17, .14, h - .30), col, "step", jit=.05)
        solid(A, tag, (L / 2, 0, h / 2), (L, .28, h + .2))


def sukibei(A, rng, st, tag, p0, p1, z=0.0, h=2.15, kind="bark", step=2.0, both=True):
    """透塀：有顶的围墙。腰上青绿连子窗，下面朱板，两坡小顶。"""
    L = math.dist(p0, p1)
    with A.at((*p0, z), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        if FAR:                                                                    # 墙两面、顶两坡
            t = h + .55
            A.add(K.Piece([(0, -.1, 0), (L, -.1, 0), (L, -.1, h), (0, -.1, h), (0, .1, 0), (L, .1, 0), (L, .1, h), (0, .1, h)], [(0, 1, 2, 3), (5, 4, 7, 6)]), st.red[0], "iron")
            return A.add(K.Piece([(-.2, -.8, h), (L + .2, -.8, h), (L + .2, 0, t), (-.2, 0, t), (-.2, .8, h), (L + .2, .8, h)], [(0, 1, 2, 3), (5, 4, 3, 2)]), "#8E7056" if kind == "bark" else "#8C9491", "iron")
        stone(A, rng, (L / 2, 0, .02), (L + .3, .62, .5))
        n = max(1, int(round(L / step)))
        for yaw, x0 in ((0, 0), (pi, L)) if both else ((0, 0),):
            with A.at((x0, 0, 0), yaw=yaw):
                panel(A, rng, 0, L, .25, h, st.red, d=.05, step=1.6)
                for i in range(n):
                    a, b = L * i / n + .12, L * (i + 1) / n - .12
                    renji(A, rng, a, b, h * .52, h * .84, -.055, .16)
                rods(A, rng, [(0, h * .47, L, h * .47), (0, h * .89, L, h * .89), (0, .33, L, .33)], -.05, .12, .06, st.red)
        for i in range(n + 1):
            cube(A, rng, (L * i / n, 0, h / 2 + .12), (.18, .20, h - .2), st.red)
        D, zr, ze = .82, h + .62, h + .12
        f = Roof(L / 2 + .25, D, 0, ze, zr, 0, .85, hip=False, flare=0, th=.13)
        for yaw in (0, pi):
            with A.at((L / 2, 0, 0), yaw=yaw):
                sheet(A, f, 0, D, f.W, max(4, int(L / 1.5)), 3, st.cover(kind, 7), "hiwada" if kind == "bark" else "copper")
                PG.eaves(A, f, [(0, .02, .03, -.10, "#3A2C26" if kind == "bark" else "#3B403F", "iron"), (.03, -.10, .10, -.16, st.red[0], "lacquer")], 4, 0)
                PG.soffit(A, f, .10, D, 0, st.deep[0], "iron" if FAR else "lacquer", nu=2, nd=1)
                raft(A, rng, f, .10, D - .1, .06, .06, .66, 0, st.red, st.tip)
        for s in (-1, 1):                                                         # 两头封山
            with A.at((L / 2 + s * (L / 2 + .25), 0, 0), yaw=s * pi / 2):
                A.add(face2([(-D, ze - .12), (D, ze - .12), (D, ze), (0, zr), (-D, ze)], 0.0), st.red[0], "lacquer")
        cube(A, rng, (L / 2, 0, zr + .05), (L + .56, .24, .20), INK, "copper")
        solid(A, tag, (L / 2, 0, h / 2), (L + .1, .5, h + .6))


def offertory(A, rng, p, w=2.0, d=.9, h=.95, col=None, st=None):
    """赛钱箱：板箱、上口一排斜条，正中一枚圆纹。"""
    with A.at(p):
        cube(A, rng, (0, 0, h / 2), (w, d, h), col or st.red, big=.6)
        if FAR:
            return
        rods(A, rng, rim4(-w / 2, w / 2, .02, h, .09), -d / 2, .09, .03, st.deep)
        for y in np.linspace(-d * .38, d * .38, 7):
            beam(A, rng, (-w / 2 + .05, y, h + .03), (w / 2 - .05, y, h + .03), .05, .06, st.deep)
        crest(A, (0, -d / 2 - .01, h * .52), .17)


def bench(A, rng, p, yaw=0.0, L=1.8, col=("#C93F3A", "#BD3833")):
    """床几：铺红毛毡的长凳。碰撞盒和座位标记由摆的地方给。"""
    if FAR:
        return
    with A.at(p, yaw=yaw):
        stone(A, rng, (0, 0, .40), (L, .58, .10), col, "cloth", .03)
        for s in (-1, 1):
            cube(A, rng, (s * (L / 2 - .02), 0, .30), (.02, .58, .20), col, "cloth")
            cube(A, rng, (0, s * .29, .30), (L, .02, .20), col, "cloth")
            for t in (-1, 1):
                cube(A, rng, (s * (L / 2 - .12), t * .2, .18), (.07, .07, .36), PG.TIMBER_OLD, "wood")


def trees(spots, kind, rng, h, tag="", avoid=()):
    """MARK_tree：避开 avoid 里的方框 (x0, x1, y0, y1)。"""
    A, n = Asm(), 0
    for x, y, z in spots:
        if any(a < x < b and c < y < d for a, b, c, d in avoid):
            continue
        mark(A, "tree", "%s%d" % (tag, n), (x, y, z), rng.uniform(0, TAU), kind=kind, h=round(float(rng.uniform(*h)), 1))
        n += 1
    return n


def folk(rows, tag=""):
    A = Asm()
    for i, (x, y, z, yaw, role) in enumerate(rows):
        mark(A, "folk", "%s%d" % (tag, i), (x, y, z), yaw, role=role)


# ============================================================================ 北口本宮冨士浅間神社
T1, T2 = 0.55, 1.55                                  # 一级台地（大鳥居）、二级台地（隨神門以内）
STREAM = (-30.7, -28.0)                              # 御手洗的小溪 y0 y1
STEP1, STEP2 = (-33.4, -32.1), (-12.6, -10.1)        # 两道石阶
OTORII, GATE, STAGE, FONT, HAIDEN, HONDEN = -20.0, -6.0, 8.2, (-15.2, 3.0), 27.6, 42.0
GU, TRAIL = (16.6, 43.2), (24.6, 44.6)
SUGI = [(-10.4, 15.6), (10.4, 15.6)]
NX, NY = 34.0, (-75.0, 55.0)


def hill_n(top):
    def z(x, y):
        k = np.clip((NX - np.abs(x)) / 3.5, 0, 1)
        if top == T2:
            k = np.minimum(k, np.clip((NY[1] - y) / 3.6, 0, 1))
        return top * k
    return z


def n_ground():
    rng = np.random.default_rng(1601)
    A = Asm()
    Z0 = lambda x, y: .03 + 0 * x
    side = lambda x, y: .03 + np.clip((np.abs(x) - 4.4) * .035, 0, .16) * (1 + nz(x, y, .5, 8)) * (np.abs(x) < 12) - .5 * (np.abs(x) > 13.4)
    st1, st2 = lines(NY[0], STEP1[0], 2.0), lines(STREAM[1], STEP2[1], 1.9)
    ground(A, np.linspace(-4.6, 4.6, 6), st1, Z0, "gravel", gravel)
    for s in (-1, 1):                                                              # 参道两边：苔地，根盘微微鼓起
        ground(A, s * np.array([4.6, 6.2, 8, 10.5, 13.2, 13.6])[::s], np.r_[st1, STEP1[1] + .1], side, "moss", mossy)
        if not FAR:
            for y in np.arange(NY[0] + .8, STEP1[0] - .5, 1.55):                   # 路缘石
                stone(A, rng, (s * 4.62, y + rng.normal(0, .05), .02), (.26, 1.50, .20), MOSSY, "step", .03, rng.normal(0, .015))
    for y in (-67.0, -59.5, -52.0, -45.0, -38.6) if not FAR else ():                 # 横在参道上的土留石：一道道低石坎
        e = np.linspace(-4.5, 4.5, 6) + np.r_[0, rng.normal(0, .25, 4), 0]
        for a, b in zip(e[:-1], e[1:]):
            stone(A, rng, ((a + b) / 2, y + rng.normal(0, .02), -.01), (b - a - .03, .34, .16), MOSSY, "step", .03)
    z1, z2 = hill_n(T1), hill_n(T2)
    # 溪南的一条台地（石阶两侧）、溪北到隨神門石阶的一级台地、二级台地
    xs = lines(-NX, NX, 3.4, -30.5, -13, -5.2, 5.2, 13, 30.5)
    ground(A, xs, [STEP1[1], STREAM[0]], z1, "moss", mossy)
    for mat, a, b, col in (("moss", -NX, -13.0, mossy), ("gravel", -13.0, 13.0, gravel), ("moss", 13.0, NX, mossy)):
        ground(A, lines(a, b, 2.2, -30.5, 30.5), st2, z1, mat, col)
    ys2 = lines(STEP2[1], NY[1], 2.4, 51.4)
    gy = 38.0
    for mat, a, b, c, d, col in (("gravel", -22, 22, STEP2[1], gy, gravel), ("moss", -NX, -22, STEP2[1], gy, mossy), ("moss", 22, NX, STEP2[1], gy, mossy), ("moss", -NX, NX, gy, NY[1], mossy)):
        ground(A, lines(a, b, 2.4, -30.5, 30.5), lines(c, d, 2.4, 51.4), z2, mat, col)
    # 正中石板道：上了石阶到大鳥居、隨神門；门里绕神楽殿两边走
    for a, b, c, d, z in ((-1.9, 1.9, STREAM[1] + .1, STEP2[0] - .1, T1), (-1.6, 1.6, GATE + 3.7, STAGE - 4.6, T2), (-1.6, 1.6, STAGE + 4.6, HAIDEN - 9.4, T2), (-6.4, -4.9, STAGE - 4.6, STAGE + 4.6, T2), (4.9, 6.4, STAGE - 4.6, STAGE + 4.6, T2),
                          (-4.9, -1.6, STAGE - 4.6, STAGE - 3.4, T2), (1.6, 4.9, STAGE - 4.6, STAGE - 3.4, T2), (-4.9, -1.6, STAGE + 3.4, STAGE + 4.6, T2), (1.6, 4.9, STAGE + 3.4, STAGE + 4.6, T2), (-1.6, 1.6, STAGE - 4.6, STAGE - 3.6, T2), (-1.6, 1.6, STAGE + 3.6, STAGE + 4.6, T2)):
        if FAR:
            A.add(K.Piece([(a, c, z + .04), (b, c, z + .04), (b, d, z + .04), (a, d, z + .04)], [(0, 1, 2, 3)]), "#BDB8AB", "step")
        else:
            PG.slabs(A, rng, a, b, c, d, z + .035, (1.15, .8), GRANITE)
    # 台地正面：切石矮墙；侧坡接缝处的竖面
    for s in (-1, 1):
        a, b = sorted((s * 4.66, s * 30.5))
        with A.at((0, STEP1[1], 0)):
            dressed(A, rng, *sorted((s * 5.0, s * 30.5)), -.35, T1 + .02, .5, 2.6, MOSSY)
        with A.at((0, STEP2[1], 0)):
            dressed(A, rng, a, b, T1 - .3, T2 + .04, .5, 2.6, MOSSY)
        solid(A, "n_wall1_%d" % (s > 0), ((a + b) / 2, STEP1[1] + .14, T1 / 2 - .5), (b - a, .28, T1 + 1))
        solid(A, "n_wall2_%d" % (s > 0), ((a + b) / 2, STEP2[1] + .16, T2 / 2 - .5), (b - a, .32, T2 + 1))
        for y, lo, hi in ((STEP1[1], 0, T1), (STEP2[1], T1, T2)):
            A.add(K.Piece([(s * 30.5, y, lo - .3), (s * NX, y, -.3), (s * NX, y, 0), (s * 30.5, y, hi)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]).box_uv(), "#8B8A74", "rock")
            solid(A, "n_edge%d_%d" % (hi > T1, s > 0), (s * 31.4, y + .1, (lo + hi) / 2 - .4), (1.8, .2, hi - lo + .3))
        for y0, y1 in ((STEP1[1], NY[1]),):                                         # 外缘往地下再做 1.5 m
            A.add(K.Piece([(s * NX, y0, -1.5), (s * NX, y1, -1.5), (s * NX, y1, 0), (s * NX, y0, 0)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]).box_uv(), "#8B8A74", "rock")
    A.add(K.Piece([(NX, NY[1], -1.5), (-NX, NY[1], -1.5), (-NX, NY[1], 0), (NX, NY[1], 0)], [(0, 1, 2, 3)]).box_uv(), "#8B8A74", "rock")
    # 溪：两岸石壁、溪底
    for y, yaw in ((STREAM[0], pi), (STREAM[1], 0.0)):
        with A.at((0, y, 0), yaw=yaw):
            for a, b in ((-30.5, -12.0), (-12.0, 12.0), (12.0, 30.5)):
                if a > -13 and not FAR:
                    dressed(A, rng, a, b, -.25, T1 + .03, .42, 1.5, MOSSY)
                else:
                    u = np.linspace(a, b, 5 if FAR else 14)
                    V = [(q, .02 + .06 * float(nz(q, 0, .8, 9)) * (i == 1), z) for i, z in enumerate((-.3, .18, T1 + .01)) for q in u]
                    n = len(u)
                    A.add(K.Piece(V, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(2) for i in range(n - 1)]).box_uv(rng), "#8A8877", "rock", True)
    ground(A, lines(-31, 31, 2.6), [STREAM[0], sum(STREAM) / 2, STREAM[1]], lambda x, y: .035 + 0 * x, "rock", lambda x, y: mix("#5E6650", "#7E7C68", np.clip(.5 + nz(x, y, .4, 5), 0, 1)))
    for s in (-1, 1):                                                               # 溪流两头钻进石涵洞
        with A.at((s * 30.4, sum(STREAM) / 2, 0), yaw=-s * pi / 2):
            quad(A, -1.36, 1.36, -.3, T1 + .30, 0, "#7E7C6E", "rock")
            quad(A, -.9, .9, .05, .46, -.02, "#23261F", "iron")
        solid(A, "n_culvert_%d" % (s > 0), (s * 30.6, sum(STREAM) / 2, .3), (.4, 2.8, 1.4))
    # 石阶、石橋
    stairs(A, rng, "n_step1", -5.2, 5.2, *STEP1, .02, T1, 3, cheek=0, col=MOSSY)
    stairs(A, rng, "n_step2", -4.4, 4.4, *STEP2, T1, T2, 6, col=MOSSY)
    if not FAR:
        for i in range(8):                                                         # 桥面：顺溪向搭的八条大石板
            a, b = -4.4 + 1.1 * i, -4.4 + 1.1 * (i + 1)
            stone(A, rng, ((a + b) / 2, sum(STREAM) / 2, T1 - .09), (b - a - .012, STREAM[1] - STREAM[0] + .5, .26), GRANITE, "step", .025)
        for s in (-1, 1):                                                          # 矮石栏：两头翘柱
            y0, y1 = STREAM[0] - .5, STREAM[1] + .5
            stone(A, rng, (s * 4.62, (y0 + y1) / 2, T1 + .30), (.30, y1 - y0, .52), MOSSY, "step", .04)
            for y in (y0, y1):
                stone(A, rng, (s * 4.62, y, T1 + .36), (.40, .40, .82), MOSSY, "step", .05)
    for s in (-1, 1):
        solid(A, "n_bridge_%d" % (s > 0), (s * 4.62, sum(STREAM) / 2, T1 + .2), (.36, 3.9, .95))
    # ---- 可站面
    deck(A, "n_path", [[(-4.6, NY[0], .03), (4.6, NY[0], .03)], [(-4.6, STEP1[0], .03), (4.6, STEP1[0], .03)]])
    row = lambda y, t: [(-NX, y, 0), (-30.5, y, t), (30.5, y, t), (NX, y, 0)]
    deck(A, "n_strip", [row(STEP1[1], T1), row(STREAM[0], T1)])
    deck(A, "n_bridge", [[(-4.6, STREAM[0] - .1, T1 + .04), (4.6, STREAM[0] - .1, T1 + .04)], [(-4.6, STREAM[1] + .1, T1 + .04), (4.6, STREAM[1] + .1, T1 + .04)]])
    deck(A, "n_t1", [row(STREAM[1], T1), row(STEP2[1], T1)])
    deck(A, "n_t2", [row(STEP2[1], T2), row(51.4, T2), [(q, NY[1], 0) for q in (-NX, -30.5, 30.5, NX)]])
    ob = A.put("N_Ground", occ=.8, strength=.6)
    if not FAR:
        g = K.Geo()
        x = lines(-30.4, 30.4, 3.8)
        V = [(q, y, 0) for y in STREAM for q in x]
        n = len(x)
        g.add(K.Piece(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], None, np.array([V[k][:2] for i in range(n - 1) for k in (i, i + 1, n + i + 1, n + i)])), K.to_lin("#6FA59C"), 0, True)
        w = g.to_object("WATER_mitarashi", COLL, [mat_water()])
        w.location, w["depth"], w["tint"], w["flow"] = (0, 0, .30), .26, "#6FA59C", 1
        bpy.context.view_layer.update()
    return ob


def n_approach(gd):
    """入口：钢皮一之鳥居、社号石、石玉垣；参道两排石灯笼。"""
    rng = np.random.default_rng(1602)
    A = Asm()
    myojin(A, rng, "n_first", (0, -70.6, 0), 10.6, 10.2, .50, ["#6C7278", "#666C72"], ["#5A6066", "#545A60"], over=1.40, rise=.03, mat="copper")
    carved_stone(A, rng, "n_marker", (8.6, -71.6, 0), 4.6, .66, "富士淺間神社")
    for s in (-1, 1):
        A.on((0, -74.0, 0))
        tamagaki(A, rng, "n_fence_%d" % (s > 0), *((s * 6.4, -74.0), (s * 15.6, -74.0))[::s], -.05, 1.25)
        A.off()
        tamagaki(A, rng, "n_fenceb_%d" % (s > 0), (s * 6.4, -73.8), (s * 6.4, -71.6), -.05, 1.25)
    toros(rng, "N", [(s * (6.0 + rng.normal(0, .08)), y + (.4 if s > 0 else 0), .04, rng.uniform(.80, 1.0)) for s in (-1, 1) for y in np.arange(-67.6, -34.5, 3.95)] + [(s * 7.6, y, z, 1.08) for s in (-1, 1) for y, z in ((-13.4, T1),)], lit=lambda i: i % 3 == 0)
    with A.at((-7.6, -71.2, 0)):                                                   # 木牌：境内案内（只画图不写小字）
        for x in (-.8, .8):
            beam(A, rng, (x, 0, -.4), (x, 0, 2.1), .11, .11, PG.TIMBER_OLD, "wood", up=(0, -1, 0))
        if not FAR:
            cube(A, rng, (0, 0, 1.45), (1.75, .06, 1.0), ["#D8C9A8"], "wood")
            for x0, x1, z0, z1, c in ((-.78, .78, 1.02, 1.88, "#7FA45C"), (-.10, .10, 1.02, 1.80, "#E4DCC6"), (-.42, .42, 1.55, 1.70, "#A63A2C"), (-.28, .28, 1.22, 1.30, "#A63A2C")):
                quad(A, x0, x1, z0, z1, -.036 - .004 * (c != "#7FA45C") - .002 * (c == "#A63A2C"), c, "iron")
            for s in (-1, 1):
                V = [(-1.05, 0, 2.32), (1.05, 0, 2.32), (1.05, s * .34, 2.10), (-1.05, s * .34, 2.10)]
                V += [(x, y, z - .05) for x, y, z in V]
                A.add(K.Piece(V, SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)])).box_uv(rng), "#4B5150", "copper")
            solid(A, "n_board", (0, 0, 1.1), (1.8, .2, 2.4))
    return A.put("N_Approach", [gd], occ=.7)


def n_otorii(gd):
    """富士山大鳥居：两部鸟居。主柱两根内倾，前后四根袖柱，两层贯木带小顶；柱脚黑色根卷，罩一圈翻起的小檐；笠木上铺铜瓦。"""
    rng = np.random.default_rng(1603)
    A = Asm()
    st = Style("n")
    RED, DK = ["#A2382B", "#9A3328", "#AB3F30"], ["#2E2A2B", "#282526"]
    X0, lean, zt, dy = 6.25, .056, 14.55, 3.35
    px = lambda z: X0 - lean * z
    with A.at((0, OTORII, T1)):
        A.on()
        for s in (-1, 1):
            P = np.array([(s * px(z), 0, z) for z in (-.8, 0, 5, 10, zt)])
            if FAR:
                A.add(K.tube(P[1::3], [.78, .66], 6, caps=False), RED[0], "lacquer", True)
            else:
                q = K.tube(P, [.74, .74, .72, .68, .63], 18, rng, .002, caps=False)
                A.paint(q, np.repeat(np.stack([mix(pick(rng, RED[:1], .02), "#7A5142", k) for k in (.4, .3, .04, 0, 0)]) * arr(.9, .92, 1, 1, .94)[:, None], 18, 0), "lacquer", True)
            A.add(K.lathe([(.66, 0), (.90, .06), (.90, .52), (.66, .58)], 6 if FAR else 18).move(s * px(zt), 0, zt - .58), DK[0], "lacquer", True)              # 台輪
            solid(A, "n_otorii_%d" % (s > 0), (s * px(1), 0, 2.4), (1.9, 1.9, 6))
            for t in (-1, 0, 1):                                                    # 根卷：黑漆筒、铜檐
                r, hh = (.92, 1.75) if t == 0 else (.56, 1.45)
                y = t * dy
                x = s * px(0)
                if FAR:
                    A.add(K.lathe([(r * 1.1, -.2), (r * 1.1, hh)], 5).move(x, y, 0), DK[0], "iron")
                    continue
                n = 18 if t == 0 else 12
                A.add(K.lathe([(r * 1.35, -.5), (r * 1.35, .10), (r * 1.06, .18)], n, rng, .01).move(x, y, 0), pick(rng, MOSSY), "step", True)
                A.add(K.lathe([(r, .0), (r * 1.03, .14), (r, .16), (r * .98, hh * .52), (r * 1.02, hh * .54), (r * .98, hh * .58), (r * .97, hh)], n).move(x, y, 0), DK[1], "lacquer", True)
                m = 8
                a = np.arange(2 * m) * TAU / (2 * m) + pi / m / 2                    # 八边小檐：角上翘
                up = np.where(np.arange(2 * m) % 2, .0, .11)
                rr = np.where(np.arange(2 * m) % 2, 1.42, 1.56) * r
                V = [(rr[i] * cos(a[i]), rr[i] * sin(a[i]), hh - .10 + up[i]) for i in range(2 * m)] + [(r * .80 * cos(q), r * .80 * sin(q), hh + .30) for q in a] + [(rr[i] * .97 * cos(a[i]), rr[i] * .97 * sin(a[i]), hh - .19 + up[i]) for i in range(2 * m)]
                k = 2 * m
                A.add(K.Piece(np.array(V) + (x, y, 0), [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [(2 * k + i, 2 * k + (i + 1) % k, (i + 1) % k, i) for i in range(k)]).box_uv(rng), "#5B6361", "copper")
                solid(A, "n_otorii_b%d%d" % (s > 0, t + 1), (x, y, .7), (2.5 * r, 2.5 * r, 2.2))
            for t in (-1, 1):                                                       # 袖柱
                y = t * dy
                q = lambda z: (s * px(z), y, z)
                A.add(K.tube([q(0), q(8.75)] if FAR else [q(0), q(4), q(8.75)], [.44, .40] if FAR else [.44, .43, .40], 4 if FAR else 14, rng, caps=False), pick(rng, RED, .02), "lacquer", True)
                cube(A, rng, q(8.84), (1.15, 1.15, .18), DK, "lacquer", big=2)
                cube(A, rng, q(9.06), (1.72, 1.72, .30), ["#59615F"], "copper", top=.28, big=.1)
                cube(A, rng, q(8.68), (1.62, 1.62, .06), DK, "lacquer")
            for z, h in ((3.35, 1.0), (7.15, .92)):                                  # 通贯：前后一根大木穿过主柱，上面盖小顶
                L = dy + 1.15
                x = s * px(z)
                beam(A, rng, (x, -L, z), (x, L, z), .36, h, RED, lite=False)
                if not FAR:
                    for e in (-1, 1):
                        for a, b in ((.74, dy - .44), (dy + .43, L + .12)):
                            for g in (-1, 1):
                                V = [(x, e * a, z + h / 2 + .22), (x, e * b, z + h / 2 + .22), (x + g * .50, e * b, z + h / 2 + .02), (x + g * .50, e * a, z + h / 2 + .02)]
                                V += [(i, j, k - .06) for i, j, k in V]
                                A.add(K.Piece(V, SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)])).box_uv(rng), "#6C7472", "copper")
        zn = 12.35
        beam(A, rng, (-9.35, 0, zn), (9.35, 0, zn), .52, .98, RED, lite=False)       # 贯，顶上一条黑
        cube(A, rng, (0, 0, zn + .53), (18.8, .62, .09), DK, "lacquer")
        lintel(A, rng, 8.75, zt + .42, .84, .84, RED, rise=.62, cant=.28)            # 岛木
        lintel(A, rng, 9.95, zt + 1.36, 1.10, 1.06, DK, rise=.80, cant=.55)          # 笠木（黑）
        lintel(A, rng, 10.55, zt + 2.06, 1.72, .34, ["#4A4F4E", "#444948"], "copper", rise=.92, cant=.22)
        u = spread(3 if FAR else 24, 1.15)
        zz = lambda q: zt + 2.24 + .92 * np.abs(q) ** 2.6
        for g in (-1, 1):                                                           # 笠木顶：两坡铜瓦，一道道瓦垄，檐口圆头
            V = np.concatenate([np.stack([u * 10.7, 0 * u, zz(u) + .50], 1), np.stack([u * 10.7, 0 * u + g * 1.02, zz(u)], 1), np.stack([u * 10.7, 0 * u + g * 1.02, zz(u) - .10], 1)])
            m = len(u)
            F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(2) for i in range(m - 1)]
            A.add(K.Piece(V, F if g > 0 else [f[::-1] for f in F]).box_uv(rng), "#6E7675", "copper", True)
            for x in np.arange(-10.5, 10.6, .60) if not FAR else ():
                z = zz(x / 10.7)
                P = arr(x, g * 1.06, z + .02), arr(x, 0, z + .54)
                A.add(K.tube([P[0], P[1]], .075, 6, rng, caps=False), "#7F8786", "copper", True)
                with A.at((x, g * 1.07, z + .02), yaw=0 if g < 0 else pi):
                    disc(A, (0, 0, 0), .088, "#59605F", 8)
        cube(A, rng, (0, 0, zz(0) + .56), (12.5, .34, .22), ["#5A6260"], "copper", big=.1)
        for s in (-1, 1):
            beam(A, rng, (s * 6.2, 0, zz(.58) + .56), (s * 10.75, 0, zz(1.0) + .56), .34, .22, ["#5A6260"], "copper")
        A.off()
        plaque(A, rng, (0, -1.02, 14.05), 1.42, 2.35, "三國第一山", .13, "#1D1F24", "#7DB39E", size=.42)
        beam(A, rng, (0, -.25, 13.0), (0, -.25, 14.4), .5, .4, RED, up=(0, -1, 0))
        solid(A, "n_otorii_top", (0, 0, 15.8), (19, 1.2, 2.6))
    # 狛犬：高石台，放大的一对
    for s in (-1, 1):
        x, y = s * 8.0, OTORII - 6.0
        for z0, z1, w, d, c in ((-.3, .55, 2.5, 2.9, MOSSY), (.55, 1.55, 1.75, 2.15, GRANITE), (1.55, 1.82, 2.05, 2.45, MOSSY)):
            stone(A, rng, (x, y, T1 + (z0 + z1) / 2), (w, d, z1 - z0 - .01), c, "step", .05)
        solid(A, "n_koma_%d" % (s > 0), (x, y, T1 + 1.5), (2.3, 2.7, 3.6))
    graft(A, (0, OTORII - 6.0, T1 + 1.82 - .80 * 1.75), s=1.75, faces=.5, gap=8.0)(PG.komainu)
    return A.put("N_Otorii", [gd], occ=1.0)


def beams(A, rng, X_, Y_, z, w, h, col, tip=None, out=0.0):
    """一圈横木（长押、头贯、台轮）：四面各一根，角上错 3 mm。"""
    x, y = X_ + out, Y_ + out
    for s in (-1, 1):
        beam(A, rng, (-x - .16, s * y, z), (x + .16, s * y, z), w, h, col, tip=tip)
        beam(A, rng, (s * x, -y - .16, z + .003), (s * x, y + .16, z + .003), w, h, col, tip=tip)


def brackets(A, rng, st, X_, Y_, xs, ys, z, w, h, t, line=None, frogs=True, sides=(0, 1, 2, 3), out=0.0, fh=None):
    """一圈柱头组物：xs / ys 是正面、侧面的柱位；两柱之间放蟇股。"""
    for k in sides:
        P, d = (xs, Y_) if k % 2 == 0 else (ys, X_)
        with A.at(yaw=k * pi / 2):
            for x in P:
                masu(A, rng, (x, -d - out, z), w, h, t, st.masu if line else st.red, line)
                arm(A, rng, (x, -d - out - t * .4, z + .006), w * .92, h, t * .8, st.masu if line else st.red, line)
            for a, b in zip(P[:-1], P[1:]) if frogs else ():
                if b - a > 1.5 * w:
                    frog(A, rng, ((a + b) / 2, -d - out + .02, z + .02), min(1.05, (b - a) * .42), (fh or h) * .96, .09)


def zuijin(A, rng, x, y, z, robe):
    """随神像：端坐持弓的武官，只做个大形。"""
    with A.at((x, y, z)):
        cube(A, rng, (0, .1, .25), (1.5, 1.1, .5), ["#5A2A24"], "lacquer")
        A.add(K.lathe([(.62, .5), (.60, .62), (.42, .95), (.33, 1.25), (.27, 1.42), (.10, 1.50)], 10, rng, .02).size(1.0, .72, 1.0).box_uv(rng), robe, "cloth", True)
        for s in (-1, 1):
            A.add(K.tube([(s * .28, 0, 1.36), (s * .48, -.10, 1.08), (s * .26, -.36, .96)], [.10, .15, .17], 7, rng), robe, "cloth", True)
        A.add(K.lathe([(.05, 1.46), (.12, 1.52), (.14, 1.62), (.12, 1.72), (.02, 1.78)], 9).move(0, -.02, 0), "#E6D3B8", "white", True)
        A.add(K.lathe([(.135, 1.69), (.12, 1.80), (.07, 1.84), (.06, 2.0), (.01, 2.02)], 8), INK, "lacquer", True)
        a = np.linspace(-1.1, 1.1, 9)
        A.add(K.tube(np.stack([.55 + .12 * np.cos(a * 1.4), 0 * a - .42, 1.1 + .75 * a], 1), .016, 5), "#3B2A22", "wood", True)


def n_gate(gd):
    """隨神門：三間一戸八脚門，悬山铜瓦棒顶。中间过人，左右格栅后各坐一尊随神。"""
    rng = np.random.default_rng(1604)
    A = Asm()
    st = Style("n")
    X_, Y_, fl, zt = (-4.7, -1.8, 1.8, 4.7), (-2.55, 0.0, 2.55), .14, 4.55
    with A.at((0, GATE, T2)):
        plinth(A, rng, -5.8, 5.8, -3.75, 3.75, fl, .30, col=MOSSY)
        deck(A, "n_gate", [[(-5.8, -3.75, fl), (5.8, -3.75, fl)], [(-5.8, 3.75, fl), (5.8, 3.75, fl)]])
        A.on()
        for x in X_:
            for y in Y_:
                post(A, rng, x, y, fl, zt, .25, st.red, 14)
                solid(A, "n_gate_p%d%d" % (X_.index(x), Y_.index(y)), (x, y, 2.2), (.5, .5, 4.6))
        for y in Y_:                                                              # 头贯、飞贯、台轮
            beam(A, rng, (-4.95, y, 4.10), (4.95, y, 4.10), .20, .34, st.red)
            beam(A, rng, (-5.05, y, zt + .09), (5.05, y, zt + .09), .52, .18, st.deep)
            if y:
                beam(A, rng, (-1.8, y, 3.52), (1.8, y, 3.52), .16, .26, st.red)
                for s in (-1, 1):
                    beam(A, rng, (s * 1.8, y, 3.35), (s * 4.7, y, 3.35), .14, .22, st.red)
        for x in X_:
            beam(A, rng, (x, -2.8, 4.10), (x, 2.8, 4.10), .20, .34, st.red)
        for yaw in (0, pi):                                                       # 前后两面：彩雕横披、白幕、格栅
            with A.at(yaw=yaw):
                for a, b in zip(X_[:-1], X_[1:]):
                    curls(A, rng, a + .24, b - .24, 3.64, 3.94, -2.58, both=True)
                    panel(A, rng, a, b, 4.2, 4.5, st.deep, d=2.50, step=2)
                    frog(A, rng, ((a + b) / 2, -2.56, 4.72), 1.15, .56, .10)
                nails(A, X_, -2.66, 4.10)
                for s in (-1, 1):
                    a, b = sorted((s * 2.06, s * 4.44))
                    for i in range(10) if not FAR else ():                        # 白幕布：一幅幅垂下，紫色垂带
                        u0, u1 = a + (b - a) * i / 10, a + (b - a) * (i + 1) / 10
                        A.add(K.Piece([(u0, -2.50, 2.72), (u1, -2.50, 2.72), (u1, -2.47, 3.24), (u0, -2.47, 3.24)], [(0, 1, 2, 3)]).box_uv(rng), "#EFE8DA" if i % 3 else "#574463", "cloth")
        for s in (-1, 1):                                                         # 两山与过道侧的板壁
            for x, yaw in ((s * 4.7, s * pi / 2), (s * 4.7, -s * pi / 2), (s * 1.8, -s * pi / 2)):
                with A.at((x, 0, 0), yaw=yaw):
                    panel(A, rng, -2.45, 2.45, fl, 4.52, st.red, d=.05)
                    rods(A, rng, [(-2.4, 1.3, 2.4, 1.3), (-2.4, 3.2, 2.4, 3.2), (-2.4, .28, 2.4, .28)], -.05, .16, .07, st.deep)
        brackets(A, rng, st, 4.7, 2.55, X_, Y_[::2], zt + .18, .95, .58, .16, "#CDBFA6", frogs=False)
        f, _ = kirizuma(A, rng, st, "tin", 6.6, [(0, 5.05, 5.25, 2.5), (pi, 5.05, 5.25, 2.5)], 0, 8.65, .16, .72, seed=3, step=.34, wallx=4.7, ns=2, tin=.46, g_s=1.0, rkw=dict(w=.42, h=.42, seals=0))
        zu = lambda u: np.array([f.z(0, f.Q - min(abs(float(q)), f.Q)) - .52 for q in np.ravel(u)]).reshape(np.shape(u))
        for y in (-2.55, 2.55, 0):                                                 # 桁、棟木
            beam(A, rng, (-6.4, y, float(zu(np.array([y]))[0]) - .13), (6.4, y, float(zu(np.array([y]))[0]) - .13), .24, .26, st.red, tip="#D9C9A4")
        for s in (-1, 1):
            with A.at((s * 4.7, 0, 0), yaw=s * pi / 2):
                panel(A, rng, -2.55, 2.55, zt + .1, 8.2, st.red, top=zu, step=.8)
                beam(A, rng, (-2.6, -.06, 5.75), (2.6, -.06, 5.75), .2, .3, st.red)
                beam(A, rng, (0, -.06, 5.8), (0, -.06, 7.7), .24, .2, st.red, up=(0, -1, 0))
                for e in (-1, 1):
                    frog(A, rng, (e * 1.25, -.05, 4.75), 1.0, .5, .08)
        A.off()
        for s in (-1, 1):                                                         # 前面格栅后坐随神，后面是板壁
            a, b = sorted((s * 2.06, s * 4.44))
            grille(A, rng, a, b, fl + .12, 1.25, -2.42, 14, 2, st.red, "#1C1716", st.red[0], .11, .055, .05)
            solid(A, "n_gate_c%d" % (s > 0), ((a + b) / 2, 0, 1.6), (2.6, 5.1, 3.0))
            for yaw in (0, pi):                                                    # 后壁两面都看得见
                with A.at((0, 2.48, 0), yaw=yaw):
                    u, v = (a, b) if yaw == 0 else (-b, -a)
                    panel(A, rng, u, v, fl, 4.5, st.red, d=.04)
                    rods(A, rng, rim4(u, v, fl, 3.3, .12) + [(u, 1.3, v, 1.3)], -.04, .12, .07, st.deep)
            if not FAR:
                zuijin(A, rng, s * 3.25, .75, fl, "#3E5F86" if s < 0 else "#A83A32")
        with A.at((0, -2.86, 4.72), R=K.rot(.16, 0, 0)):                             # 旧木额：只留木板，不杜撰字
            cube(A, rng, (0, 0, 0), (.82, .08, 1.25), ["#8E8272"], "wood")
            rods(A, rng, rim4(-.47, .47, -.68, .68, .12), .02, .12, .10, ["#6E6354"], "wood")
    return A.put("N_Gate", [gd], occ=1.1)


def n_stage(gd):
    """神楽殿：一间见方的歇山戏台，山花朝参道。台座黑框朱板，四面敞开。手水舍：四根方柱撑一座大歇山顶，溶岩水槽，青铜龙吐水。"""
    rng = np.random.default_rng(1605)
    A = Asm()
    st = Style("n")
    H, zp, c = 1.42, 5.75, 3.05
    with A.at((0, STAGE, T2)):
        stone(A, rng, (0, 0, .02), (6.9, 6.9, .24), MOSSY)
        A.on()
        for k in range(4):
            with A.at(yaw=k * pi / 2):
                panel(A, rng, -c - .1, c + .1, .1, H - .1, ["#A8332A", "#A03028"], d=c + .06)
                rods(A, rng, [(x, .1, x, H - .1) for x in (-c - .02, -c / 3, c / 3, c + .02)] + [(-c - .1, .2, c + .1, .2)], -c - .06, .15, .05, INK)
                beam(A, rng, (-c - .45, -c - .26, H - .07), (c + .45, -c - .26, H - .07), .40, .16, INK)
                rail(A, rng, (-c - .30, -c - .30, H + .01), (c + .30, -c - .30, H + .01), .44, ["#B4382D"], "#D9C9A4", step=1.27)
                beam(A, rng, (-c - .3, -c, zp - .20), (c + .3, -c, zp - .20), .22, .40, st.red)
                beam(A, rng, (-c, -c, zp - 1.20), (c, -c, zp - 1.20), .16, .26, st.red)
                beam(A, rng, (-c - .35, -c, zp + .08), (c + .35, -c, zp + .08), .42, .16, st.deep)
                curls(A, rng, -c + .2, c - .2, zp - 1.05, zp - .42, -c - .02, both=True)
                panel(A, rng, -c, c, zp + .10, zp + 1.55, st.deep, d=c - .02, step=2)
                nails(A, (-c * .97, 0, c * .97), -c - .12, zp - .20)
                straw = [(-c + .3 + (2 * c - .6) * i / 5) for i in range(6)]
                for x in straw if k in (0, 2) and not FAR else ():                  # 檐下一排纸垂
                    PG.shide(A, rng, arr(x, -c - .14, zp - 1.32), 1.3)
        A.off()
        boards(A, rng, -c - .28, c + .28, -c - .28, c + .28, H, "y", .34)
        A.on()
        for x in (-c, c):
            for y in (-c, c):
                if FAR:
                    post(A, rng, x, y, 0, zp, .22, [INK])
                else:
                    beam(A, rng, (x, y, 0), (x, y, zp), .30, .30, [INK], up=(0, -1, 0), lite=False)
        quad_down(A, -c, c, -c, c, zp - .02, "#5E2620")
        brackets(A, rng, st, c, c, (-c, -1.0, 1.0, c), (-c, -1.0, 1.0, c), zp + .16, 1.0, .58, .15, "#CDBFA6")
        with A.at(yaw=pi / 2):                                                      # 脊沿 Y：山花朝前
            irimoya(A, rng, st, "tin", 5.55, 5.55, 6.62, 9.75, 2.05, (c, c), .50, .52, .30, seed=11, tin=.50, step=.36, gable="carve", g_s=1.0, th=.40, seals=0, ug=(.16, .30))
        A.off()
        solid(A, "n_stage", (0, 0, H / 2 - .3), (6.7, 6.7, H + .55))
        deck(A, "n_stage", [[(-3.3, -3.3, H), (3.3, -3.3, H)], [(-3.3, 3.3, H), (3.3, 3.3, H)]])
        for i, (x, y) in enumerate(((-c, -c), (c, -c), (-c, c), (c, c))):
            solid(A, "n_stage_%d" % i, (x, y, 3.6), (.34, .34, 4.4))
    n_font(A, rng, st)
    return A.put("N_Stage", [gd], occ=1.1)


def quad_down(A, x0, x1, y0, y1, z, col, mat="lacquer"):
    """朝下的一张板（天花）。"""
    A.add(K.sheet(lambda u, v: np.stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, 0 * u + z], 1), 1 if FAR else 4, 1 if FAR else 4, x1 - x0, y1 - y0, flip=True), col, mat)


def dragon(A, rng, at, s=1.0, col="#66755F"):
    """青铜龙：身子从槽沿拱起，低头吐水。朝 +X。"""
    if FAR:
        return
    with A.at(at, R=np.eye(3) * s):
        t = np.linspace(0, 1, 26)
        kx, kz, ky = [-.62, -.52, -.24, -.06, -.10, .00, .22, .44, .56], [-.10, .16, .20, .46, .86, 1.16, 1.20, .98, .80], [.10, .0, -.12, -.06, .06, .04, 0, 0, 0]
        kt = np.linspace(0, 1, 9)
        P = np.stack([PG.spline(t, kt, kx), PG.spline(t, kt, ky), PG.spline(t, kt, kz)], 1)
        R = PG.spline(t, kt, [.05, .13, .155, .15, .135, .125, .115, .100, .085])
        p = K.tube(P, R, 10, rng, .02)
        k = np.repeat(np.where(np.arange(26) % 2, 1.0, .78), 10)
        A.add(p, col, "bronze", True, k=k)
        tan = K.unit(np.gradient(P, axis=0))
        for i in range(2, 25):                                                     # 背鳍
            n = K.unit(np.cross(tan[i], (0, 1, 0)))
            n = n if (n[2] > 0 or n[0] < 0) else -n
            n = -n if i > 9 and n[0] > .3 and n[2] < .1 else n
            o = P[i] + n * R[i] * .9
            V = [o - tan[i] * .05 + (0, .012, 0), o + tan[i] * .05 + (0, .012, 0), o + n * .10 - tan[i] * .04, o - tan[i] * .05 - (0, .012, 0), o + tan[i] * .05 - (0, .012, 0)]
            A.add(K.Piece(V, SH.orient(V, [(0, 1, 2), (3, 4, 2), (0, 3, 2), (1, 4, 2)])).box_uv(rng), "#8A936F", "bronze")
        with A.at((.60, 0, .74), R=K.rot(0, .55, 0)):                                # 头：鼻长、口张、两角、须、鬃
            e0 = (0, 0, 0)
            A.add(PG.blob([((0, 0, .04), (.17, .125, .115), e0), ((.17, 0, .03), (.15, .085, .060), (0, -.10, 0)), ((.29, 0, .055), (.055, .070, .050), e0), ((.13, 0, -.085), (.15, .070, .030), (0, .38, 0))]
                          + [((.05, q * .085, .115), (.055, .040, .045), e0) for q in (-1, 1)] + [((-.12, q * .11, .02), (.10, .035, .07), (0, 0, q * -.5)) for q in (-1, 1)], .018, 760).box_uv(rng), col, "bronze", True)
            for q in (-1, 1):
                A.add(K.tube([(-.04, q * .06, .12), (-.18, q * .10, .24), (-.34, q * .12, .28), (-.42, q * .10, .36)], [.026, .022, .014, .004], 6), "#A7A57F", "bronze", True)
                A.add(K.tube([(.28, q * .05, .04), (.38, q * .16, .10), (.34, q * .24, .22)], [.010, .008, .003], 5), "#A7A57F", "bronze", True)
                A.add(K.lathe([(.004, -.02), (.022, 0), (.004, .02)], 7).move(.105, q * .098, .12), GOLD, "iron", True)
                for j in range(4):
                    A.add(K.tube([(-.10, q * .09, .06 - .05 * j), (-.24, q * (.14 + .02 * j), .05 - .07 * j), (-.36, q * .13, .09 - .09 * j)], [.028, .020, .003], 5), "#7F8A66", "bronze", True)
            for j in range(4):
                for q in (-1, 1):
                    A.add(K.lathe([(.012, 0), (.002, -.045)][::-1], 4).move(.14 + .045 * j, q * .055, -.005), "#E9E2C8", "iron")
        for q in (-1, 1):                                                           # 前爪搭在槽沿
            A.add(K.tube([(-.10, q * .10, .42), (.08, q * .22, .34), (.10, q * .24, .06)], [.07, .055, .045], 7, rng), col, "bronze", True)
            for j in (-1, 0, 1):
                A.add(K.tube([(.10, q * .24, .06), (.19, q * .24 + j * .06, .055), (.23, q * .24 + j * .07, .01)], [.03, .022, .006], 5), "#A7A57F", "bronze", True)
        A.add(K.tube([(.80, 0, .60), (.86, 0, .40), (.88, 0, .0), (.885, 0, -.28)], [.016, .014, .020, .028], 6, caps=False), "#DCF0F4", "water", True)


def n_font(A, rng, st):
    X_, Y_, zp = 2.05, 1.55, 3.75
    ink = ["#A39884", "#988D7A"]
    with A.at((*FONT[:2], T2)):
        plinth(A, rng, -3.0, 3.0, -2.5, 2.5, .16, .3, col=MOSSY)
        deck(A, "n_font", [[(-3.0, -2.5, .16), (3.0, -2.5, .16)], [(-3.0, 2.5, .16), (3.0, 2.5, .16)]])
        i = 0
        A.on()
        for x in (-X_, X_):
            for y in (-Y_, Y_):
                stone(A, rng, (x, y, .26), (.78, .78, .30), GRANITE, "step", .05)
                beam(A, rng, (x, y, .38), (x, y, zp), .42, .42, ink, "wood", up=(0, -1, 0), lite=False)
                for dx, dy in ((-math.copysign(.62, x), 0), (0, -math.copysign(.55, y))):        # 内侧朱红的斜辅柱
                    beam(A, rng, (x + dx * 1.15, y + dy * 1.15, .16), (x + dx * .75, y + dy * .75, 2.95), .15, .15, st.red, up=(0, -1, 0))
                solid(A, "n_font_%d" % i, (x, y, 1.8), (.55, .55, 3.8))
                i += 1
        for k in range(4):
            a, d = (X_, Y_) if k % 2 == 0 else (Y_, X_)
            with A.at(yaw=k * pi / 2):
                beam(A, rng, (-a, -d, 2.95), (a, -d, 2.95), .18, .30, st.red)
                beam(A, rng, (-a - .35, -d, zp - .18), (a + .35, -d, zp - .18), .24, .40, st.red)
                beam(A, rng, (-a - .42, -d, zp + .09), (a + .42, -d, zp + .09), .50, .18, st.deep)
                curls(A, rng, -a + .2, a - .2, 3.10, 3.57, -d - .02, both=True)
                panel(A, rng, -a, a, zp + .15, zp + 1.90, st.deep, d=d - .02, step=2)
                n = 4 if k % 2 == 0 else 3
                xs = np.linspace(-a, a, n)
                for j, (z, o, w) in enumerate(((zp + .18, .0, .95), (zp + .60, .42, 1.05))) if not FAR else ():      # 两跳斗拱往外挑
                    for x in xs:
                        if j:                                                       # 下面一跳的横栱被上面挡住，不做
                            masu(A, rng, (x, -d - o, z), w, .50, .17, st.masu, "#CDBFA6")
                        arm(A, rng, (x, -d - o - .05, z), w * .95, .50, .15, st.masu, "#CDBFA6")
                    if j:
                        beam(A, rng, (-a - o - .4, -d - o, z + .52), (a + o + .4, -d - o, z + .52), .16, .14, st.red)
                for x in (xs[:-1] + xs[1:]) / 2:
                    frog(A, rng, (x, -d - .06, zp + .20), .80, .46, .08, "#E3D9C2")
                for x in np.linspace(-a * .75, a * .75, 5) if not FAR else ():
                    PG.shide(A, rng, arr(x, -d - .10, 2.80), .95)
        quad_down(A, -X_, X_, -Y_, Y_, zp + .30, "#5E2620")
        irimoya(A, rng, st, "tin", 5.0, 4.45, 5.02, 8.45, 1.75, (X_ + .42, Y_ + .42), .80, .42, .26, seed=21, tin=None, step=.34, lean=(2, 3), th=.42, ug=(.10, .22), g_s=.9, seals=0)
        A.off()
        # 水槽：一整块溶岩，壁厚 16 cm
        L, W_, H, t = 1.55, .66, 1.00, .16
        o = lambda a, b, z: [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]
        if FAR:
            return cube(A, rng, (0, 0, .6), (3.1, 1.3, .9), "#47443F", "rock")
        V = np.array(o(L * .90, W_ * .86, .14) + o(L * .97, W_ * .97, .42) + o(L, W_, H - .05) + o(L - .04, W_ - .04, H) + o(L - t, W_ - t, H - .01) + o(L - t - .03, W_ - t - .03, H - .34))
        V[:20] += rng.normal(0, .012, (20, 3))
        F = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(5) for j in range(4)] + [(20, 21, 22, 23)]
        A.add(K.Piece(V, F, [.2] * 8 + [.8] * 4 + [.4] * 4 + [0] * 5).box_uv(rng), "#4E4A45", "rock")
        A.add(K.sheet(lambda u, v: np.stack([(u - .5) * 2 * (L - t), (v - .5) * 2 * (W_ - t), 0 * u + H - .09], 1), 6, 3, 2.6, 1.0), "#4C8790", "water", True)
        dragon(A, rng, (-1.15, .05, H - .02), 1.05)
        for y in (-.34, .34):                                                       # 勺架、木勺
            A.add(K.tube([(-.35, y, H + .035), (1.45, y, H + .035)], .018, 6, rng), "#A9B45C", "wood", True)
        for x in (.0, .32, .64, .96, 1.24):
            A.add(K.tube([(x, -.72, H + .08), (x + .01, .02, H + .065)], .011, 5, rng), "#CBA878", "wood", True)
            A.add(K.lathe([(.040, -.045), (.047, .038), (.040, .038), (.034, -.03), (.004, -.03)], 9).move(x + .012, .06, H + .08), "#D2B082", "wood", True)
        solid(A, "n_font_b", (0, 0, .5), (3.2, 1.4, 1.1))


def karahafu(A, rng, st, f, Wk, yf, z0, hk, th=.40, seed=0, nu=17):
    """唐破風向拝顶：正中鼓起、两翼反翘的弓形屋面，从 y=yf 往后一直插进主屋面 f。z0 两翼端的高。返回弓形 z(x)。"""
    nu = 10 if FAR else nu
    zc = lambda x: z0 + hk * (.5 + .5 * np.cos(pi * np.clip(np.abs(x) / (Wk * .80), 0, 1))) ** .92 + .16 * np.clip(np.abs(x) / Wk - .72, 0, 1) ** 1.5 * Wk * .5
    x = np.linspace(-Wk, Wk, 2 * nu + 1)
    z = zc(x)
    q = np.linspace(0, f.Q, 160)
    H = np.array([f.top(xx, q)[:, 2] for xx in x])
    ye = np.array([-(f.D - np.interp(zz + .02, h, q)) if zz > h[0] else -f.D + .25 for zz, h in zip(z, H)]) + .10
    dx = np.gradient(z, x)
    N = np.stack([-dx, np.ones_like(dx)], 1) / np.sqrt(1 + dx ** 2)[:, None]
    n = len(x)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
    row = lambda y, d: np.stack([x + N[:, 0] * d, np.broadcast_to(y, x.shape), z + N[:, 1] * d], 1)

    def band(a, b, col, mat, flip=False, smooth=True, paint=None):
        V = np.concatenate([a, b])
        F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
        uv = np.concatenate([np.stack([s, a[:, 1]], 1), np.stack([s, b[:, 1] + (b[:, 2] - a[:, 2])], 1)])
        p = K.Piece(V, [g[::-1] for g in F] if flip else F, None, uv[[k for g in ([g[::-1] for g in F] if flip else F) for k in g]])
        A.paint(p, paint(V), mat, smooth) if paint else A.add(p, col, mat, smooth)
    c = st.cover("tin", seed)
    m = 1 if FAR else 4
    for i in range(m):
        band(row(yf + (ye - yf) * i / m, 0), row(yf + (ye - yf) * (i + 1) / m, 0), None, "copper", paint=lambda V: c(V[:, 1], np.abs(V[:, 0]), .5 + 0 * V[:, 0]))
    r, d = st.red[0], st.deep[0]
    prof = [(0, .03, .02, -.10, "#8D9594", "copper"), (.02, -.10, .10, -.12, "#4A5150", "copper"), (.09, -.10, .10, -.30, "#2A2829", "lacquer"), (.10, -.30, .16, -.31, "#1E1C1D", "iron"), (.15, -.28, .155, -.62, r, "lacquer"), (.155, -.62, .27, -.62, d, "lacquer"), (.27, -.62, .27, -.30, d, "lacquer")]
    for a0, d0, a1, d1, col, mat in (prof if not FAR else [(0, .02, .05, -.30, "#4B5150", "iron"), (.05, -.30, .15, -.62, r, "iron")]):
        band(row(yf + a0, d0), row(yf + a1, d1), col, mat, flip=True)
    band(row(yf + .27, -th), row(np.maximum(ye + .3, yf + .5), -th), d, "lacquer", flip=True)
    for e in (0, n - 1):                                                            # 两翼端
        t = -1 if e == 0 else 1
        P = [arr(x[e], yf, z[e] + .02), arr(x[e], ye[e], z[e] + .02), arr(x[e] - t * .10, ye[e], z[e] - .34), arr(x[e] - t * .10, yf + .10, z[e] - .34)]
        A.add(K.Piece(P, [(0, 1, 2, 3) if t > 0 else (3, 2, 1, 0)]).box_uv(rng), "#3B403F", "iron")
    if FAR:
        return zc
    for y in np.arange(yf + .45, ye.max() - .1, .42):                                # 顺着弓形走的瓦棒
        for t in (-1, 1):
            i = [j for j in range(n) if x[j] * t >= -1e-9 and ye[j] > y][:: 1 if t > 0 else -1]
            if len(i) > 2:
                P = np.stack([x[i], np.full(len(i), y), z[i]], 1)
                Q = np.concatenate([P + (0, a, b) for a, b in ((-.04, -.005), (-.026, .055), (.026, .055), (.04, -.005))])
                k = len(i)
                F = [(j * k + a, j * k + a + 1, (j + 1) * k + a + 1, (j + 1) * k + a) for j in range(3) for a in range(k - 1)]
                A.add(K.Piece(Q, F if t > 0 else [g[::-1] for g in F]).box_uv(rng), pick(rng, ["#99A19E", "#8E9694"], .04), "copper")
    for y in np.arange(yf + .75, -f.D - .2, .34):                                    # 弓形椽（輪垂木）
        i = np.arange(2, n - 2, 2)
        up = np.stack([x[i] + N[i, 0] * -th, np.full(len(i), y), z[i] + N[i, 1] * -th], 1)
        lo = np.stack([x[i] + N[i, 0] * -(th + .11), np.full(len(i), y), z[i] + N[i, 1] * -(th + .11)], 1)
        Q = np.concatenate([up - (0, .045, 0), lo - (0, .045, 0), lo + (0, .045, 0), up + (0, .045, 0)])
        k = len(i)
        A.add(K.Piece(Q, [(j * k + a + 1, j * k + a, (j + 1) * k + a, (j + 1) * k + a + 1)[::-1] for j in range(3) for a in range(k - 1)]).box_uv(rng), st.red[1], "lacquer")
    return zc


def n_haiden(gd):
    """拝殿：七間×三間，歇山铜瓦棒顶；正中大唐破風向拝，后面叠一座千鳥破風。向拝满刻龙与云。"""
    rng = np.random.default_rng(1606)
    A = Asm()
    st = Style("n")
    bay = 2.3
    xs, ys = (np.arange(8) - 3.5) * bay, np.array([-3.45, -1.15, 1.15, 3.45])
    pz, fl, zt = .48, 1.36, 4.42                                                      # 石台、廊面、柱顶
    bx, by = 8.05, 3.45
    W, D, ze, zr, qg = 10.75, 6.15, 5.30, 9.75, 2.55
    kx, ky = 2.55, -7.35                                                              # 向拝柱
    with A.at((0, HAIDEN, T2)):
        plinth(A, rng, -11.2, 11.2, -8.6, 5.4, pz, .5, (1.7, 1.0), MOSSY, .1, .3)
        deck(A, "n_haiden_p", [[(-11.2, -8.6, pz), (11.2, -8.6, pz)], [(-11.2, 5.4, pz), (11.2, 5.4, pz)]])
        solid(A, "n_haiden_pl", (0, -1.6, pz / 2 - .3), (22.4, 14.0, pz + .55))
        stairs(A, rng, "n_haiden_s", -4.6, 4.6, -9.5, -8.6, 0, pz, 3, cheek=0, col=MOSSY)
        for s in (-1, 1):
            tamagaki(A, rng, "n_haiden_f%d" % (s > 0), (s * 5.0, -8.4), (s * 11.0, -8.4), pz, .95)
        # ---- 向拝顶、主顶
        A.on()
        f, g = irimoya(A, rng, st, "tin", W, D, ze, zr, qg, (bx, by), .42, .60, .30, seed=31, step=.32, tin=.44, seals=0, g_s=1.1)
        A.off()
        zc = karahafu(A, rng, st, f, 4.95, ky - 1.35, ze - .05, 2.05, seed=33)
        if not FAR:                                                                 # 弓形顶上的短脊 + 鬼板
            cube(A, rng, (0, (ky - 1.3 - 3.3) / 2, zc(0) + .10), (.36, 5.2, .30), ["#5E6665"], "copper")
            finial(A, rng, (0, ky - 1.40, zc(0) + .02), 1.0, "#4A5150")
        zq, hw = 9.25, 3.0                                                           # 千鳥破風：脊沿 Y，两坡插进主屋面
        fr = -4.55
        for k in (-1, 1):
            h = Roof(1.9, hw, 0, f.z(0, D - 4.05) + .15, zq, .10, .55, hip=False, flare=0, th=.40)
            with A.at((0, fr + 1.9, 0), yaw=k * pi / 2):
                covering(A, rng, st, h, "tin", 35 + k, nu=6, nq=8, tin=.42)
                verge(A, h, -k, 0, hw, 1.9, st.tin_verge)
                if not FAR:
                    PG.soffit(A, h, .2, hw, 0, st.deep[0], "lacquer", nu=2, nd=5)
        with A.at((0, fr + .55, 0)):
            panel(A, rng, -hw + .4, hw - .4, 6.2, zq, st.red, top=lambda u: np.interp(np.abs(u), [0, 1.2, hw], [zq - .5, zq - 1.5, zq - 2.75]), step=.6)
            curls(A, rng, -1.1, 1.1, 7.3, 8.1, -.05, n=26, r=(.10, .16))
            gegyo(A, rng, (0, -.42, zq - .62), .95, st.red)
        with A.at((0, fr / 2 + .1, zq), yaw=pi / 2):
            cube(A, rng, (0, 0, .12), (-fr + .1, .36, .40), ["#5E6665"], "copper", big=.1)
            if not FAR:
                with A.at((-(-fr) / 2 - .06, 0, -.05), yaw=-pi / 2):
                    finial(A, rng, (0, 0, 0), .80, "#4A5150")
        # ---- 向拝：两根大方柱、虹梁、雕龙
        for s in (-1, 1):
            stone(A, rng, (s * kx, ky, pz + .14), (.86, .86, .34), GRANITE, "step", .05)
            beam(A, rng, (s * kx, ky, pz + .3), (s * kx, ky, 4.05), .42, .42, ["#A39884"], "wood", up=(0, -1, 0), lite=False)
            solid(A, "n_haiden_k%d" % (s > 0), (s * kx, ky, 2.4), (.5, .5, 4.2))
            if not FAR:
                masu(A, rng, (s * kx, ky, 4.02), 1.35, .66, .26, st.masu, "#E3D9C2")
                arm(A, rng, (s * kx, ky - .1, 4.02), 1.3, .66, .24, st.masu, "#E3D9C2")
                baku(A, rng, (s * (kx + .62), ky, 3.86), (s, 0), "#8FA79C", 1.35)
                baku(A, rng, (s * kx, ky - .52, 3.92), (0, -1), "#D9CFBA", 1.35)
            beam(A, rng, (s * kx, ky, 3.75), (s * kx, -by, 4.05), .22, .34, st.red)      # 海老虹梁
        beam(A, rng, (-kx, ky, 3.72), (kx, ky, 3.72), .30, .46, st.red)
        curls(A, rng, -kx + .25, kx - .25, 3.54, 3.92, ky - .16, ["#E9E2D0", "#DDD5C2", "#5E8F8C", "#8FB0A8"], n=44, r=(.08, .15))
        quad(A, -kx - .3, kx + .3, 4.66, 5.1, ky + .10, st.red[0], "lacquer", rng)
        curls(A, rng, -2.2, 2.2, 4.02, 4.66, ky - .02, n=70, r=(.13, .24), base="#6E2A22")                                # 龙虎一大幅
        beam(A, rng, (-kx - .7, ky, 4.80), (kx + .7, ky, 4.80), .30, .28, st.red)
        if not FAR:
            x = np.linspace(-3.0, 3.0, 17)
            P = np.concatenate([np.stack([x, np.minimum(zc(x), 9) - .62], 1), [(3.0, 4.92), (-3.0, 4.92)]])
            A.add(face2(P, ky + .02), "#7C2B22", "lacquer")
            beam(A, rng, (-2.0, ky - .06, 5.62), (2.0, ky - .06, 5.62), .24, .24, st.red)
            curls(A, rng, -2.75, 2.75, 4.96, 6.4, ky - .02, top=lambda x: zc(x) - .84, dep=.12)
            gegyo(A, rng, (0, ky - 1.10, zc(0) - .60), 1.05, ["#D9CFBA"])                        # 兎毛通
            straw_rope(A, rng, (-kx + .15, ky - .30, 3.42), (kx - .15, ky - .30, 3.42), .10, .07, tags=(.08, .2, .32, .44, .56, .68, .8, .92), tassel=(.14, .26, .38, .5, .62, .74, .86), turns=13, n=44, s=.95, sides=5)
        # ---- 台阶、廊、栏杆
        yv = -by - 1.35
        n = 5
        for i in range(n) if not FAR else ():
            beam(A, rng, (-2.2, -7.0 + .44 * i + .22, pz + (fl - pz) * (i + 1) / n - .06), (2.2, -7.0 + .44 * i + .22, pz + (fl - pz) * (i + 1) / n - .06), .50, .12, PG.TIMBER_OLD, "wood")
        ramp(A, "n_haiden_st", -2.3, 2.3, -7.05, yv, pz, fl)
        for s in (-1, 1):
            solid(A, "n_haiden_r%d" % (s > 0), (s * 2.42, -5.9, 1.3), (.12, 2.2, 1.6))
            beam(A, rng, (s * 2.36, -7.0, pz + .55), (s * 2.36, yv, fl + .52), .10, .12, INK)
            beam(A, rng, (s * 2.36, -6.95, pz), (s * 2.36, -6.95, pz + .75), .13, .13, INK, up=(0, -1, 0), tip=GOLD, tips=(1,))
        for a, b, c, d in ((-bx - 1.35, bx + 1.35, yv, -by), (-bx - 1.35, -bx, -by, by), (bx, bx + 1.35, -by, by)):
            boards(A, rng, a, b, c, d, fl, "y" if c < -by else "x")
            quad_down(A, a, b, c, d, fl - .06, "#4A3A30")
        deck(A, "n_haiden_v", [[(-bx - 1.35, yv, fl), (bx + 1.35, yv, fl)], [(-bx - 1.35, -by, fl), (bx + 1.35, -by, fl)]])
        for s in (-1, 1):
            deck(A, "n_haiden_v%d" % (s > 0), [[(min(s * bx, s * (bx + 1.35)), -by, fl), (max(s * bx, s * (bx + 1.35)), -by, fl)], [(min(s * bx, s * (bx + 1.35)), by, fl), (max(s * bx, s * (bx + 1.35)), by, fl)]])
            rail(A, rng, (s * 2.45, yv + .1, fl), (s * (bx + 1.25), yv + .1, fl), .62, [INK], GOLD, (False, True) if s > 0 else (False, True))
            rail(A, rng, (s * (bx + 1.25), yv + .1, fl), (s * (bx + 1.25), by, fl), .62, [INK], GOLD, (True, False))
            solid(A, "n_haiden_rl%d" % (s > 0), (s * (bx + 3.7) / 2, yv + .1, fl + .3), (bx - 1.1, .12, .9))
            for x in np.arange(3.2, bx + 1.3, 1.5):
                beam(A, rng, (s * x, yv + .15, pz), (s * x, yv + .15, fl - .1), .18, .18, st.deep, up=(0, -1, 0))
            panel(A, rng, *sorted((s * 2.4, s * (bx + 1.2))), pz, fl - .1, "#3A2A25", d=by + .9)
        # ---- 殿身
        for k in range(4):
            P, d = (xs, by) if k % 2 == 0 else (ys, bx)
            with A.at(yaw=k * pi / 2):
                panel(A, rng, P[0], P[-1], pz if k else fl - .1, 5.95, st.deep, d=d - .02, step=1.15)
                for i, x in enumerate(P[:-1]):
                    post(A, rng, x, -d, fl - .1 if k in (0, 1, 3) else pz, zt, .20, st.deep, 10, base=False, bands=((zt - .35, .10),) if k == 0 else ())
                for z, w, h, c in ((zt - .12, .16, .26, st.red), (zt + .09, .44, .16, st.deep), (3.10, .30, .16, st.red), (fl + .06, .30, .18, st.deep)):
                    beam(A, rng, (P[0] - .15, -d - .05, z), (P[-1] + .15, -d - .05, z), w, h, c)
                beam(A, rng, (P[0] - .8, -d, 5.12), (P[-1] + .8, -d, 5.12), .22, .24, st.red)
                if k != 2:
                    nails(A, P, -d - .22, 3.10)
                    nails(A, P, -d - .15, zt - .12, .085)
                for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
                    a, b = a + .22, b - .22
                    y = -d - .02
                    if k == 0 and i == 3:                                           # 正中：两扇金具桟唐戸
                        for q0, q1 in ((a, (a + b) / 2 - .01), ((a + b) / 2 + .01, b)):
                            grille(A, rng, q0, q1, 2.1, 3.0, y, 5, 5, INK, "#8C2D24", INK, .09, .03, .05, stud=True)
                            grille(A, rng, q0, q1, fl + .16, 2.06, y, 1, 1, INK, "#8C2D24", INK, .09, .03, .05, stud=True)
                    elif k == 0 or (k in (1, 3) and i < 2):
                        grille(A, rng, a, b, fl + .95, 3.0, y, 11, 6, "#5B463A", "#2A211E", "#3B2E29", .08, .035, .04)
                        rods(A, rng, rim4(a, b, fl + .16, fl + .92, .08), y, .08, .06, INK)
                    if k in (0, 1, 3):                                             # 上段：旧木色的格板和彩雕
                        if k == 0 and abs(i - 3) < 2:
                            curls(A, rng, a, b, 3.24, 4.02, y, n=30, r=(.11, .19), base="#5B231D")
                        else:
                            grille(A, rng, a, b, 3.24, 4.10, y, 6, 2, "#A08E76", "#7E6E5B", "#6E5E4D", .08, .03, .03)
        brackets(A, rng, st, bx, by, xs, ys, zt + .17, 1.0, .52, .15, "#CDBFA6", fh=.52, sides=(0, 1, 3))
        offertory(A, rng, (0, -8.0, pz), 2.2, .8, .85, ["#5B463A", "#523F34"], st)
        solid(A, "n_haiden_o", (0, -8.0, pz + .4), (2.2, .8, .9))
        solid(A, "n_haiden_b", (0, 0, 3), (2 * bx + .4, 2 * by + .3, 5.2))
        for s in (-1, 1):                                                          # 廊上两盏悬灯
            for x in (3.45, 5.75):
                hang_lamp(A, rng, "nh%d%d" % (s > 0, x > 4), (s * x, -by - 1.5, 3.9))
    return A.put("N_Haiden", [gd], occ=1.1)


def hang_lamp(A, rng, tag, p, s=1.0, lit=True):
    """釣灯籠：六角铜灯，悬在檐下。"""
    if FAR:
        return
    with A.at(p):
        A.add(K.tube([(0, 0, .9 * s), (0, 0, .2 * s)], .012, 4, caps=False), "#3A3632", "iron")
        A.add(K.lathe([(.05 * s, .24 * s), (.30 * s, .10 * s), (.31 * s, .06 * s), (.17 * s, .08 * s)][::-1], 6), "#5C5A48", "bronze")
        A.add(K.lathe([(.16 * s, -.20 * s), (.17 * s, .08 * s)], 6), "#FFE9B8", "lamp")
        A.add(K.lathe([(.05 * s, -.30 * s), (.22 * s, -.24 * s), (.22 * s, -.19 * s), (.12 * s, -.19 * s)], 6), "#5C5A48", "bronze")
        for i in range(6):
            a = i * pi / 3
            beam(A, rng, (.172 * s * cos(a), .172 * s * sin(a), -.2 * s), (.172 * s * cos(a), .172 * s * sin(a), .08 * s), .02, .02, GOLD, "iron", up=(cos(a), sin(a), 0))
        if lit:
            mark(A, "lantern", tag, (0, 0, -.06), r=5.0)


def miya(A, rng, st, tag, at, moss=.9, s=1.0, bark="bark"):
    """一間社流造：朱身黑柱、金具、七级朱红木阶，桧皮顶前坡长长伸出来盖住台阶。東宮、西宮本殿共用。"""
    with A.at(at, R=np.eye(3) * s):
        fl, zt = 1.62, 3.55
        stone(A, rng, (0, -.35, .12), (4.6, 5.2, .60), MOSSY, "step", .04)
        cube(A, rng, (0, .1, .55), (3.1, 2.7, .30), ["#8E8A7C"], "step")
        panel(A, rng, -1.45, 1.45, .7, fl - .08, st.red, d=1.05)
        for k in (1, 2, 3):
            with A.at(yaw=k * pi / 2):
                panel(A, rng, -1.4, 1.4, .7, fl - .08, st.red, d=1.35 if k == 2 else 1.42)
        cube(A, rng, (0, .05, fl - .05), (3.5, 3.0, .12), st.deep, big=.4)
        # 殿身：四柱、金色扉
        for k, (d, h) in enumerate(((.95, 1.05), (1.05, 1.15), (1.15, 1.05), (1.05, 1.15))):
            with A.at((0, .1, 0), yaw=k * pi / 2):
                panel(A, rng, -h, h, fl, 4.4 if k % 2 == 0 else 4.9, st.red, d=d)
                for z, hh in ((fl + .10, .16), (zt - .1, .20), (2.95, .14)):
                    beam(A, rng, (-h - .12, -d - .03, z), (h + .12, -d - .03, z), .12, hh, st.red)
                if not FAR:
                    for x in (-h, h) if k != 2 else ():
                        masu(A, rng, (x, -d - .02, zt), .8, .42, .13, st.masu, "#E3D9C2")
                    frog(A, rng, (0, -d - .02, zt + .02), .85, .40, .08)
        for x in (-1.05, 1.05):
            for y in (-.85, 1.25):
                post(A, rng, x, y, fl, zt, .13, [INK], 10, base=False, bands=((fl + .5, .06), (zt - .2, .08)))
        if not FAR:
            for q0, q1 in ((-.62, -.01), (.01, .62)):
                quad(A, q0, q1, fl + .22, 2.86, -.90, "#3C4A44", "lacquer")
                rods(A, rng, rim4(q0, q1, fl + .22, 2.86, .07), -.90, .07, .05, GOLD, "iron")
                for v in (.32, .72):
                    A.add(face2(np.array([(-.22, 0), (0, -.10), (.22, 0), (0, .10)]) + ((q0 + q1) / 2, fl + .22 + v * 1.0), -.905), GOLD, "iron")
        # 向拝柱与台阶
        for sx in (-1, 1):
            beam(A, rng, (sx * 1.18, -2.45, .42), (sx * 1.18, -2.45, 3.25), .22, .22, [INK], up=(0, -1, 0), tip=GOLD, tips=(0,))
            if not FAR:
                for z in (1.35, 2.35):
                    disc(A, (sx * 1.18, -2.575, z), .085, GOLD, 8)
                masu(A, rng, (sx * 1.18, -2.45, 3.22), .95, .46, .18, st.masu, "#E3D9C2")
                baku(A, rng, (sx * 1.44, -2.45, 3.06), (sx, 0), ["#7FA6A0", "#D9CFBA"][sx > 0], .85)
            beam(A, rng, (sx * 1.18, -2.45, 3.05), (sx * 1.05, -.85, 3.45), .13, .22, st.red)
        beam(A, rng, (-1.3, -2.45, 3.08), (1.3, -2.45, 3.08), .18, .28, st.red)
        frog(A, rng, (0, -2.52, 3.24), .9, .40, .08)
        n = 7
        for i in range(n) if not FAR else ():
            y0 = -2.75 + .26 * i
            cube(A, rng, (0, y0 + .13, .42 + (fl - .42) * (i + 1) / n - .09), (2.1, .28, .18), st.red)
            for sx in (-1, 1):
                A.add(face2(np.array([(-.16, -.05), (.16, -.05), (.16, .05), (-.16, .05)]) + (sx * .38, .42 + (fl - .42) * (i + .5) / n), y0 - .016), GOLD, "iron")
        for sx in (-1, 1):
            rail(A, rng, (sx * 1.68, -1.35, fl), (sx * 1.68, 1.45, fl), .45, [INK], GOLD, (True, False), 1.4)
            rail(A, rng, (sx * 1.15, -1.38, fl), (sx * 1.68, -1.38, fl), .45, [INK], GOLD, (False, True), 1.4)
        kirizuma(A, rng, st, bark, 2.45, [(0, 4.05, 3.72, 1.35), (pi, 2.75, 4.20, 1.35)], .35, 6.05, .16, .62, seed=43, step=.27, sz=(.06, .08), moss=moss, wallx=1.1, th=.40, g_s=.62, rkw=dict(w=.32, h=.26, seals=3))


def n_honden(gd):
    """幣殿、本殿（一間社入母屋造，桧皮）、透塀；左后東宮、右后西宮；再往后是登山道的小鳥居和祖霊社。"""
    rng = np.random.default_rng(1607)
    A = Asm()
    st = Style("n")
    with A.at((0, 34.4, T2)):                                                        # 幣殿：脊沿 Y，接在拝殿后面
        cube(A, rng, (0, 0, .5), (5.0, 7.6, 1.0), ["#8E8A7C"], "step")
        A.on()
        for s in (-1, 1):
            with A.at(yaw=s * pi / 2):
                panel(A, rng, -3.6, 3.6, 1.0, 5.0, st.red, d=2.2, step=1.2)
                for i in range(4):
                    a = -3.6 + 1.8 * i
                    grille(A, rng, a + .2, a + 1.6, 2.2, 3.7, -2.22, 7, 5, "#5B463A", "#2A211E", "#3B2E29", .08, .035, .04)
                    beam(A, rng, (a, -2.2, 1.0), (a, -2.2, 4.6), .24, .24, st.deep, up=(0, -1, 0))
                for z in (1.95, 3.9, 4.6):
                    beam(A, rng, (-3.6, -2.24, z), (3.6, -2.24, z), .14, .20, st.red)
        with A.at(yaw=pi / 2):
            kirizuma(A, rng, st, "tin", 4.3, [(0, 3.95, 5.05, 1.7), (pi, 3.95, 5.05, 1.7)], 0, 7.55, .0, .75, seed=51, step=.44, tin=.52, drops=False, rdg=True, rkw=dict(w=.36, h=.30, seals=0, ends=False))
        A.off()
        solid(A, "n_heiden", (0, .4, 2.5), (4.7, 8.2, 5))
    with A.at((0, HONDEN, T2)):
        bx, by, fl, zt = 2.35, 2.45, 1.95, 4.85
        stone(A, rng, (0, 0, .30), (8.2, 8.0, .90), MOSSY, "step", .05)
        A.on()
        cube(A, rng, (0, 0, 1.2), (5.0, 5.2, 1.0), st.deep)
        cube(A, rng, (0, 0, fl - .06), (7.2, 7.4, .14), ["#3A302C"], "lacquer")
        for k in range(4):
            h, d = (bx, by) if k % 2 == 0 else (by, bx)
            with A.at(yaw=k * pi / 2):
                panel(A, rng, -h, h, fl, 6.4, st.red, d=d)
                for x in ((-h, 0) if k % 2 else (-h, -h / 3, h / 3)):
                    post(A, rng, x, -d, fl, zt, .19, [INK], 10, base=False, bands=((fl + .6, .10), (zt - .3, .12)))
                for z, hh, c in ((fl + .12, .2, st.red), (3.9, .18, st.red), (zt - .12, .26, st.red), (zt + .08, .16, [INK])):
                    beam(A, rng, (-h - .2, -d - .05, z), (h + .2, -d - .05, z), .16, hh, c, tip=GOLD)
                curls(A, rng, -h + .3, h - .3, 4.06, 4.55, -d - .02)
                nails(A, (-h, -h / 3, h / 3, h) if k % 2 == 0 else (-h, 0, h), -d - .14, 3.9)
                e = d + 1.05
                rail(A, rng, (-h - 1.05, -e, fl), (h + 1.05, -e, fl), .62, [INK], GOLD, step=1.2)
        brackets(A, rng, st, bx, by, (-bx, -bx / 3, bx / 3, bx), (-by, 0, by), zt + .16, .95, .50, .15, "#E3D9C2", fh=.5)
        irimoya(A, rng, st, "bark", 5.05, 5.15, 5.75, 9.35, 2.0, (bx, by), .48, .55, .26, seed=61, step=.28, moss=.45, g_s=.95)
        A.off()
        solid(A, "n_honden", (0, 0, 3.0), (5.2, 5.4, 6))
    x, y0, y1 = 7.0, 33.8, 47.6
    for i, (p, q) in enumerate((((-x, y1), (-x, y0)), ((x, y0), (x, y1)), ((x, y1), (-x, y1)), ((-x, y0), (-2.6, y0)), ((2.6, y0), (x, y0)))):
        if i < 2:
            A.on((0, (y0 + y1) / 2, 0))
        sukibei(A, rng, st, "n_suki%d" % i, p, q, T2, 2.05, "tin", 2.3, both=i < 2)
        A.off()

    def gu(B):                                                                        # 東宮、西宮本殿：同一形制，共用网格
        miya(B, rng, st, "", (0, 0, 0), .9)
        for a, b in ((1.5, 3.3), (-3.3, -1.5)):
            picket(B, rng, "", (a, -4.3), (b, -4.3), 0)
    proto("N_Gu", gu, [((s * GU[0], GU[1], T2), 0, 1) for s in (-1, 1)], 1.0)
    for s in (-1, 1):
        with A.at((s * GU[0], GU[1], T2)):
            for i, (c, z) in enumerate((((0, .1, 2.2), (3.6, 3.0, 4.4)), ((0, -1.9, .8), (2.2, 1.9, 1.4)), ((-1.18, -2.45, 1.8), (.3, .3, 3.2)), ((1.18, -2.45, 1.8), (.3, .3, 3.2)), ((2.4, -4.3, .6), (1.8, .14, 1.25)), ((-2.4, -4.3, .6), (1.8, .14, 1.25)))):
                solid(A, "n_gu%d_%d" % (s > 0, i), c, z)
    # ---- 登山道起点
    tx, ty = TRAIL
    stairs(A, rng, "n_trail", tx - 2.2, tx + 2.2, ty - 2.6, ty - 1.6, T2, T2 + .48, 3, col=MOSSY)
    plinth(A, rng, tx - 2.5, tx + 2.5, ty - 1.6, ty + 4.6, T2 + .48, .5, col=MOSSY, down=.1, h1=.3)
    deck(A, "n_trail_p", [[(tx - 2.5, ty - 1.6, T2 + .48), (tx + 2.5, ty - 1.6, T2 + .48)], [(tx - 2.5, ty + 4.6, T2 + .48), (tx + 2.5, ty + 4.6, T2 + .48)]])
    solid(A, "n_trail_c", (tx, ty + 1.5, T2 - .1), (5.0, 6.2, 1.1))
    myojin(A, rng, "n_trail_t", (tx, ty - .6, T2 + .48), 4.7, 3.3, .17, ["#A39C8C", "#99927F"], ["#5E5B54", "#55534D"], over=1.40, rise=.055, mat="wood", n=12)
    if not FAR:
        with A.at((tx, ty - .82, T2 + .48 + 3.72), R=K.rot(.12, 0, 0)):
            cube(A, rng, (0, 0, 0), (.40, .06, .52), ["#7E7362"], "wood")
        for s in (-1, 1):
            stone(A, rng, (tx + s * 2.95, ty - 1.5, T2 + .55), (.42, .42, 1.3), GRANITE, "step", .04)
            PG.red_lantern(A, rng, bpy.data.collections.get("TMP_x") or bpy.data.collections.new("TMP_x"), "x", (tx + s * 2.95, ty - 1.5, T2 + .72), 0)
            mark(A, "lantern", "n_trail%d" % (s > 0), (tx + s * 2.95, ty - 1.5, T2 + 2.5), r=5.0)
            solid(A, "n_trail_l%d" % (s > 0), (tx + s * 2.95, ty - 1.5, T2 + 1), (.5, .5, 2.4))
        for o in list(bpy.data.collections["TMP_x"].objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(bpy.data.collections["TMP_x"])
        carved_stone(A, rng, "n_trail_m", (tx + 3.9, ty - 2.2, T2), 2.0, .34, "富士登山道")
    with A.at((tx - .1, ty + 3.2, T2 + .48)):                                          # 祖霊社：小木祠
        stone(A, rng, (0, 0, .15), (2.0, 1.8, .34), MOSSY)
        cube(A, rng, (0, .1, 1.05), (1.3, 1.1, 1.5), PG.TIMBER_OLD, "wood")
        grille(A, rng, -.55, .55, .45, 1.65, -.46, 8, 4, PG.TIMBER_OLD, "#3A2E26", PG.TIMBER_OLD[1], .08, .03, .03, "wood")
        kirizuma(A, rng, st, "tin", 1.15, [(0, 1.45, 1.95, .8), (pi, 1.15, 2.05, .6)], .1, 2.85, .05, .7, seed=71, step=.26, sz=(.05, .06), tin=.30, drops=False, th=.22, rkw=dict(w=.2, h=.14, seals=0, ends=False))
        solid(A, "n_sorei", (0, 0, 1.2), (1.9, 1.7, 2.4))
    with A.at((tx, 52.9, 0)):                                                          # 出了祠后，石阶下到登山道
        with A.at(yaw=pi):
            stairs(A, rng, "n_trail_d", -2.0, 2.0, -2.0, 1.5, .02, T2, 8, cheek=0, col=MOSSY)
    return A.put("N_Honden", [gd], occ=1.0)


def picket(A, rng, tag, p0, p1, z, h=1.25):
    """白木栅栏。"""
    L = math.dist(p0, p1)
    with A.at((*p0, z), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        if FAR:
            return
        n = int(L / .22)
        for i in range(n + 1):
            big_ = i in (0, n)
            cube(A, rng, (L * i / n, 0, h * (.56 if big_ else .5)), (.13 if big_ else .09, .13 if big_ else .035, h * (1.12 if big_ else .96)), ["#B5A890", "#A99C85", "#BFB29B"], "wood")
        for zz in (.32, h * .74):
            cube(A, rng, (L / 2, .04, zz), (L, .05, .09), ["#A99C85"], "wood")


def n_plants(gd):
    """御神木的注連縄、溪边与大鳥居两侧的刈り込み。"""
    rng = np.random.default_rng(1608)
    if FAR:
        return
    A = Asm()
    for i, (x, y) in enumerate(SUGI):
        tree_rope(A, rng, (x, y), 1.14, T2 + 1.55)
        m = 10
        for j in range(m):                                                           # 围着树的矮木栏
            a0, a1 = (TAU * (j + q) / m for q in (0, 1))
            P, Q = (arr(x + 2.5 * cos(a), y + 2.5 * sin(a), T2) for a in (a0, a1))
            cube(A, rng, P + (0, 0, .38), (.14, .14, .86), ["#A99C85"], "wood", a0)
            beam(A, rng, P + (0, 0, .62), Q + (0, 0, .62), .06, .09, ["#B5A890"], "wood")
            beam(A, rng, P + (0, 0, .34), Q + (0, 0, .34), .06, .08, ["#B5A890"], "wood")
            solid(A, "n_sugi%d_%d" % (i, j), (P + Q) / 2 + (0, 0, .4), (math.dist(P, Q), .10, .95), a0 + pi / m + pi / 2)
        solid(A, "n_sugi%d" % i, (x, y, T2 + 2), (1.7, 1.7, 5))
    S = [(s * x, y, T1, r, h) for s in (-1, 1) for x, y, r, h in ((6.6, -31.4, .72, .95), (8.3, -31.3, .85, 1.1), (10.2, -31.4, .75, .9), (6.4, -26.2 + .9, .8, 1.0), (11.2, -25.6, 1.15, 1.45), (12.3, -21.6, 1.0, 1.3), (11.6, -16.6, 1.2, 1.5), (8.6, -14.2, .9, 1.15))]
    S += [(s * x, y, T2, r, h) for s in (-1, 1) for x, y, r, h in ((14.2, -7.6, .95, 1.15), (12.0, -7.8, .8, .95), (20.8, 12.0, 1.1, 1.3))]
    bushes(rng, A, S)
    for i, (x, y, z, r, h) in enumerate(S):
        solid(A, "n_bush%d" % i, (x, y, z + h * .4), (r * 1.35, r * 1.35, h * .8))
    A.put("N_Plants", [gd], occ=.6, strength=.7)


def sengen_n():
    gd = None
    todo = dict(ground=n_ground, approach=n_approach, torii=n_otorii, gate=n_gate, stage=n_stage, haiden=n_haiden, honden=n_honden, plants=n_plants)
    for k, fn in todo.items():
        if not PART or k in PART:
            ob = fn(gd)if k != "ground" else fn()
            gd = ob if k == "ground" else gd
    if FAR or PART and "marks" not in PART:
        return
    rng = np.random.default_rng(1609)
    zt = lambda x, y: float((hill_n(T2) if y > STEP2[1] else hill_n(T1) if y > STEP1[1] else (lambda a, b: np.float64(.02)))(np.float64(x), np.float64(y)))
    S = []                                                                             # 杉并木：参道两边三四排，越往外越疏
    for i, x in enumerate((9.3, 14.2, 19.6, 25.2, 31.0)):
        for y in np.arange(-72.5 + 2.4 * (i % 2), 50, (4.7, 5.3, 6.0, 6.6, 7.0)[i]):
            for s in (-1, 1):
                S.append((s * (x + rng.uniform(-.5, .5)), y + rng.uniform(-.6, .6), 0))
    avoid = [(-13.2, 13.2, -36, 34), (-9.5, 9.5, 20, 50), (-21.5, 21.5, -10.5, 38), (-21.0, -12.0, 34, 48), (12.0, 29.5, 34, 56), (-36, 36, STREAM[0] - 2.2, STREAM[1] + .8), (-36, 36, STEP1[0] - .6, STEP1[1] + .6), (-36, 36, STEP2[1] - .8, STEP2[1] + .8), (-16.5, -5.5, -75.5, -73), (5.5, 16.5, -75.5, -73), (6.5, 10.6, -74, -69), (-9, -6.2, -73, -69.5), (-36, 36, 50.0, 60)]
    S = [(x, y, zt(x, y)) for x, y, _ in S]
    n = trees(S, "spruce", rng, (26, 34), "n", avoid)
    trees([(*SUGI[0], T2)], "spruce", rng, (34, 34.1), "goshinboku_l")
    trees([(*SUGI[1], T2)], "spruce", rng, (31, 31.1), "goshinboku_r")
    A = Asm()
    folk([(-1.6, -58, .03, pi + .1, "visitor"), (-.7, -58.4, .03, pi, "visitor"), (2.3, -41, .03, .1, "visitor"), (-2.6, -24.5, T1, pi + .5, "photo"), (2.4, -15.2, T1, pi, "visitor"), (-12.6, .4, T2 + .16, 2.4, "wash"), (-1.0, HAIDEN - 10.4, T2 + .04, pi, "pray"), (.5, HAIDEN - 10.5, T2 + .04, pi, "pray"),
          (7.8, 19.6, T2, 2.2, "visitor"), (4.2, HAIDEN - 4.3, T2 + 1.36, .3, "priest"), (21.8, 39.0, T2, pi - .5, "hiker"), (22.8, 38.4, T2, pi - .3, "hiker"), (-15.8, 37.2, T2, pi, "visitor")], "n")
    print("   杉 %d 株" % n)


# ============================================================================ 富士山本宮浅間大社
TS, TM = 1.30, 0.75                                  # 境内台地、楼門前的中段
SA, SB = (-20.6, -18.6), (-16.4, -15.0)              # 两段石阶
S_OT, S_GATE, S_HAI, S_WING, S_HON = -49.0, -10.8, 8.4, 16.6, 27.0
SX, SY = 36.0, (-55.0, 45.0)
WZ = 0.82                                            # 湧玉池水面高（池岸 1.30）
POND = [(15.6, 3.2), (19.6, 1.0), (25.4, .8), (29.8, 3.4), (31.4, 9.6), (30.6, 16.4), (31.2, 23.0), (29.4, 29.6), (25.6, 32.4), (21.2, 32.0), (18.0, 29.0), (17.2, 23.4), (15.8, 17.0), (15.0, 10.0)]
ISLE = (25.4, 10.9, 3.1, 3.0)
BRIDGE = (15.0, 23.2, 10.6, 1.15)                    # x0 x1 y 拱高
SAND, SLATE, WALLS = ["#D2CDC0", "#C6C1B4", "#DBD6CA"], ["#9C9B95", "#929089", "#A7A59D"], ["#9F9A8C", "#959083", "#AAA597"]


def loop(P, n=5):
    """闭合的 Catmull-Rom：几个控制点变成顺滑的岸线。"""
    P = np.asarray(P, float)
    out = []
    for i in range(len(P)):
        a, b, c, d = (P[(i + k) % len(P)] for k in (-1, 0, 1, 2))
        for t in np.arange(n) / n:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def inside(P, x, y):
    """点在不在多边形里（逐点数组）。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    r = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
        r ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (1e-9 if y1 == y0 else y1 - y0) + x0)
    return r


def shore():
    return loop(POND, 2 if FAR else 5)


def isle():
    n = 8 if FAR else 18
    a = np.arange(n) * TAU / n
    k = 1 + .07 * np.sin(3 * a + 1) + .05 * np.sin(5 * a)
    return np.stack([ISLE[0] + ISLE[2] * k * np.cos(a), ISLE[1] + ISLE[3] * k * np.sin(a)], 1)


def region(A, outer, holes, step, z, mat, col, gap=.7):
    """带洞的地面：边线加内部散点，约束三角剖分。"""
    V, E = [], []
    for P in (outer, *holes):
        n0 = len(V)
        V += [tuple(p) for p in P]
        E += [(n0 + i, n0 + (i + 1) % len(P)) for i in range(len(P))]
    B = np.array(V)
    x, y = (q.ravel() for q in np.meshgrid(np.arange(outer[:, 0].min() + step / 2, outer[:, 0].max(), step), np.arange(outer[:, 1].min() + step / 2, outer[:, 1].max(), step)))
    ok = inside(outer, x, y)
    for h in holes:
        ok &= ~inside(h, x, y)
    ok &= np.array([np.min(np.hypot(*(B - (a, b)).T)) > gap for a, b in zip(x, y)])
    V += list(zip(x[ok], y[ok]))
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in V], E, [], 0, 1e-5)
    v = np.array([q[:] for q in v])
    f = [t if np.cross(np.r_[v[t[1]] - v[t[0]], 0], np.r_[v[t[2]] - v[t[0]], 0])[2] > 0 else t[::-1] for t in f]
    c = np.array([v[list(t)].mean(0) for t in f])
    keep = inside(outer, *c.T)
    for h in holes:
        keep &= ~inside(h, *c.T)
    f = [t for t, k in zip(f, keep) if k]
    q = np.column_stack([v, np.broadcast_to(z(*v.T), (len(v),))])
    A.paint(K.Piece(q, f, None, v[[k for t in f for k in t]]), col(*v.T), mat, True)
    return v, f


def z_s(x, y):
    return TS * np.minimum(np.clip((SX - np.abs(x)) / 3.0, 0, 1), np.clip((SY[1] - y) / 3.0, 0, 1))


def lawn(x, y):
    return mossy(x, y, "#7FA04C", "#97975C")


def quad_up(A, x0, x1, y0, y1, z, col, mat="step"):
    A.add(K.Piece([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)]).box_uv(), col, mat)


def s_ground():
    rng = np.random.default_rng(1701)
    A = Asm()
    cool = lambda x, y: gravel(x, y, "#A9A9A6", "#CFCDC6")
    flat = lambda z: (lambda x, y: z + 0 * x)
    # 参道、桜の馬場
    ground(A, lines(-4.9, 4.9, 2.5), lines(SY[0], -27.0, 3), flat(.025), "gravel", cool)
    ground(A, lines(-30, 30, 3.3), lines(-27.0, SA[1] + .1, 2.2), lambda x, y: .025 - .15 * np.clip((np.abs(x) - 27) / 3, 0, 1), "gravel", cool)
    for y0, y1, z in ((SY[0] + .4, SA[0] - .1, .04), (S_GATE + 3.7, S_HAI - 9.3, TS + .035)):         # 中间灰石板，两边白石带
        if FAR:
            quad_up(A, -2.2, 2.2, y0, y1, z + .02, "#AAA89F")
            continue
        PG.slabs(A, rng, -1.65, 1.65, y0, y1, z, (.95, .7), SLATE)
        for s in (-1, 1):
            PG.slabs(A, rng, *sorted((s * 1.65, s * 2.25)), y0, y1, z + .004, (.6, 1.3), SAND)
    if not FAR:
        PG.slabs(A, rng, -1.6, 1.6, SA[1] + .1, SB[0] - .1, TM + .035, (.95, .7), SLATE)
    for s in (-1, 1):                                                              # 参道两侧的花台：矮石墙围着土，种樱和刈り込み
        (a, b), (c, d) = sorted((s * 4.9, s * 9.4)), (-46.0, -28.2)
        for p, yaw, u, v in (((0, c, 0), 0, a, b), ((0, d, 0), pi, -b, -a), ((b, 0, 0), pi / 2, c, d), ((a, 0, 0), -pi / 2, -d, -c)):
            with A.at(p, yaw=yaw):
                dressed(A, rng, u, v, -.3, .72, .5, 2.0 if v - u < 6 or p[0] * s < 5 else 3.4, WALLS)
        ground(A, lines(a, b, 1.6), lines(c, d, 3.0), lambda x, y: .70 + .10 * np.sin(pi * (np.abs(x) - 4.9) / 4.5), "moss", lawn)
        solid(A, "s_bed_%d" % (s > 0), ((a + b) / 2, (c + d) / 2, .0), (b - a, d - c, 1.44))
        deck(A, "s_bed_%d" % (s > 0), [[(a, c, .74), (b, c, .74)], [(a, d, .74), (b, d, .74)]])
    # 中段、境内
    for s in (-1, 1):
        a, b = sorted((s * 9.0, s * 33.0))
        ground(A, lines(a, b, 4), [SA[1], SB[1]], flat(TM), "moss", lawn)
        with A.at((0, SA[1], 0)):
            dressed(A, rng, a, b, -.3, TM + .02, .55, 2.6, WALLS)
        with A.at((0, SB[1], 0)):
            dressed(A, rng, *sorted((s * 4.80, s * 33.0)), TM - .3, TS + .03, .45, 2.4, ["#8E8B80", "#85827A", "#99958A"])
        solid(A, "s_wall1_%d" % (s > 0), ((a + b) / 2, SA[1] + .15, TM / 2 - .5), (b - a, .3, TM + 1))
        solid(A, "s_wall2_%d" % (s > 0), (s * 18.95, SB[1] + .15, TS / 2 - .3), (28.1, .3, TS + .6))
        for y, lo, hi in ((SA[1], 0, TM), (SB[1], TM, TS)):
            A.add(K.Piece([(s * 33.0, y, lo - .3), (s * SX, y, -.3), (s * SX, y, 0), (s * 33.0, y, hi)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]).box_uv(), "#8B8A74", "rock")
        ground(A, sorted((s * 33.0, s * SX)), [SA[1], SB[1]], lambda x, y: TM * np.clip((SX - np.abs(x)) / 3, 0, 1), "moss", lawn)
        A.add(K.Piece([(s * SX, SA[1], -1.5), (s * SX, SY[1], -1.5), (s * SX, SY[1], 0), (s * SX, SA[1], 0)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]).box_uv(), "#8B8A74", "rock")
    A.add(K.Piece([(SX, SY[1], -1.5), (-SX, SY[1], -1.5), (-SX, SY[1], 0), (SX, SY[1], 0)], [(0, 1, 2, 3)]).box_uv(), "#8B8A74", "rock")
    ground(A, lines(-9.0, 9.0, 3), [SA[1], SB[0], SB[1]], flat(TM), "gravel", cool)
    ground(A, lines(-33.0, 13.4, 3.2), lines(SB[1], 36.0, 3.2), z_s, "gravel", cool)
    ground(A, [-SX, -33.0], lines(SB[1], 36.0, 5), z_s, "moss", lawn)
    ground(A, lines(-SX, SX, 3.6, -33, 33), lines(36.0, SY[1], 2.6, 42.0), z_s, "moss", mossy)
    pond, isl = shore(), isle()
    oy = lines(SB[1], 36.0, 2.6)
    outer = np.array([(13.4, SB[1])] + [(x, SB[1]) for x in (17, 21, 25, 29, 33.0)] + [(SX, SB[1])] + [(SX, y) for y in oy[1:-1]] + [(SX, 36.0), (33.0, 36.0)] + [(x, 36.0) for x in (29, 25, 21, 17)] + [(13.4, 36.0)] + [(13.4, y) for y in oy[1:-1][::-1]])
    region(A, outer, [pond], 9.0 if FAR else 2.2, z_s, "moss", lawn)
    region(A, isl, [], 2.0, flat(TS + .02), "gravel", cool)
    if not FAR:
        PG.slabs(A, rng, 13.4, 15.3, 9.6, 11.6, TS + .03, (.95, .65), SAND)
        PG.slabs(A, rng, 2.3, 13.4, 9.6 - 13.0, 11.0 - 13.0, TS + .034, (1.0, .7), SLATE)
        PG.slabs(A, rng, 12.0, 13.4, -2.0, 11.6, TS + .03, (.7, .9), SLATE)
    # 石阶
    stairs(A, rng, "s_a", -9.0, 9.0, *SA, .02, TM, 5, cheek=0, col=["#9A9890", "#908E87", "#A3A199"], size=3.0)
    stairs(A, rng, "s_b", -4.5, 4.5, *SB, TM, TS, 4, col=GRANITE, size=2.4)
    # ---- 可站面
    deck(A, "s_path", [[(-4.9, SY[0], .03), (4.9, SY[0], .03)], [(-4.9, SA[0], .03), (4.9, SA[0], .03)]])
    deck(A, "s_mid", [[(-SX, SA[1], 0), (-33, SA[1], TM), (33, SA[1], TM), (SX, SA[1], 0)], [(-SX, SB[1], 0), (-33, SB[1], TM), (33, SB[1], TM), (SX, SB[1], 0)]])
    row = lambda y, t: [(-SX, y, 0), (-33, y, t), (13.4, y, t)]
    deck(A, "s_yard", [row(SB[1], TS), row(42.0, TS), [(-SX, SY[1], 0), (-33, SY[1], 0), (13.4, SY[1], 0)]])
    deck(A, "s_yard_n", [[(13.4, 36.0, TS), (33, 36.0, TS), (SX, 36.0, 0)], [(13.4, 42.0, TS), (33, 42, TS), (SX, 42, 0)], [(13.4, SY[1], 0), (33, SY[1], 0), (SX, SY[1], 0)]])
    if not FAR:                                                                     # 池边那块：同一套剖分，粗一点
        v, f = region(Asm(), outer, [pond], 4.5, z_s, "moss", lawn, 1.2)
        SH.helper("WALK", "s_park", COLL, V=np.column_stack([v, z_s(*v.T)]), F=f)
        c = np.array([(ISLE[0], ISLE[1])])
        SH.helper("WALK", "s_isle", COLL, V=np.column_stack([np.concatenate([isl, c]), np.full(len(isl) + 1, TS + .02)]), F=[(i, (i + 1) % len(isl), len(isl)) for i in range(len(isl))])
    return A.put("S_Ground", occ=.8, strength=.55)


def s_approach(gd):
    """朱塗の大鳥居、参道中段的石鳥居、石灯笼、社号石、朱柱角灯、鉾立石。"""
    rng = np.random.default_rng(1702)
    A = Asm()
    A.on((0, S_OT, 0))
    myojin(A, rng, "s_otorii", (0, S_OT, 0), 15.4, 11.4, .62, ["#D64E2C", "#CD4727", "#DD5834"], INK, lean=.034, base="boot", over=1.72, rise=.040, n=20)
    A.off()
    A.on((0, -30.2, 0))
    myojin(A, rng, "s_stone", (0, -30.2, 0), 7.0, 6.6, .36, ["#BDB9AD", "#B3AFA3"], ["#BDB9AD", "#B3AFA3"], lean=.028, over=1.42, rise=.018, mat="toro", n=14)
    A.off()
    carved_stone(A, rng, "s_marker", (-8.6, -50.6, 0), 4.4, .74, "富士山本宮浅間大社")
    toros(rng, "S", [(s * 6.7, y, .72, .94) for s in (-1, 1) for y in (-43.6, -37.2, -31.0)] + [(s * 7.6, S_GATE + 7.6, TS, 1.02) for s in (-1, 1)], "b", moss=.45, col=("#B9B6AA", "#ADA99E", "#C4C0B3"))

    def lamp(B):                                                                     # 朱柱铜笠的角灯
        stone(B, rng, (0, 0, .06), (.62, .62, .30))
        beam(B, rng, (0, 0, .1), (0, 0, 1.75), .30, .30, ["#C2553F"], "lacquer", up=(0, -1, 0), lite=False)
        if FAR:
            return
        cube(B, rng, (0, 0, 1.80), (.66, .66, .10), ["#7D9A86"], "copper")
        B.add(K.lathe([(.30, 1.85), (.34, 2.32)], 4).turn(0, 0, pi / 4), "#FFEFC8", "lamp")
        for k in range(4):
            with B.at(yaw=k * pi / 2):
                rods(B, rng, [(-.22, 1.85, -.235, 2.32), (.22, 1.85, .235, 2.32), (0, 1.85, 0, 2.32), (-.22, 2.08, .22, 2.08), (-.22, 1.87, .22, 1.87), (-.23, 2.30, .23, 2.30)], -.215, .035, .03, "#5E8475", "copper")
                disc(B, (0, -.152, 1.2), .055, GOLD, 8, .012)
        B.add(K.lathe([(.30, 2.31), (.74, 2.29), (.77, 2.36), (.52, 2.46), (.34, 2.58), (.10, 2.74), (.13, 2.82), (.02, 2.92)], 4).turn(0, 0, pi / 4), "#6C9483", "copper")
    proto("S_Post", lamp, [((s * 6.2, -17.4, TM), 0, 1) for s in (-1, 1)], .5)
    for s in (-1, 1):
        mark(A, "lantern", "s_post%d" % (s > 0), (s * 6.2, -17.4, TM + 2.08), r=5.0)
        solid(A, "s_post%d" % (s > 0), (s * 6.2, -17.4, TM + 1.2), (.5, .5, 2.6))
    with A.at((3.1, -17.5, TM)):                                                    # 鉾立石：木栏围着一块平顶的旧石
        if not FAR:
            q = K.stone(rng, 1.3, .8, .46, n=3, corner=.4, cuts=2)
            q.V[:, 2] -= q.V[:, 2].min() + .06
            A.paint(q, mossed(A, A.world(q.V), rgb("#8A877F"), .5, np.clip(1 - q.V[:, 2] / .25, 0, 1)), "slab", True)
            for x in (-.95, .95):
                for y in (-.62, .62):
                    cube(A, rng, (x, y, .42), (.11, .11, .90), ["#C9A56C", "#BD9860"], "wood")
            for z in (.30, .72):
                for y in (-.62, .62):
                    beam(A, rng, (-.95, y, z), (.95, y, z), .06, .10, ["#C9A56C", "#BD9860"], "wood")
                for x in (-.95, .95):
                    beam(A, rng, (x, -.62, z), (x, .62, z), .06, .10, ["#C9A56C", "#BD9860"], "wood")
            straw_rope(A, rng, (-.95, -.68, .84), (.95, -.68, .84), .07, .022, tags=(.15, .38, .62, .85), n=14, turns=8, s=.75, sides=4)
        solid(A, "s_hokotate", (0, 0, .4), (2.1, 1.4, 1.0))
    return A.put("S_Approach", [gd], occ=.8)


def roofed_wall(A, rng, st, L, h):
    """楼門两边接出去的脇塀，原点在中点：铜瓦小顶，中间开一个小门洞，两面一样。"""
    A.on()
    for s in (-1, 1):
        for yaw in (0, pi):
            with A.at(yaw=yaw):
                p, q = sorted((s * .75, s * L / 2))
                panel(A, rng, p, q, 0, h, st.red, d=.09, step=1.5)
                rods(A, rng, rim4(p, q, 0, h, .15) + [(p, 1.2, q, 1.2)], -.09, .14, .06, st.red)
        beam(A, rng, (s * .75, 0, 0), (s * .75, 0, 2.4), .24, .24, st.red, up=(0, -1, 0))
    for yaw in (0, pi):
        with A.at(yaw=yaw):
            panel(A, rng, -.75, .75, 2.35, h, st.red, d=.09, step=1.5)
            beam(A, rng, (-L / 2, -.12, 2.42), (L / 2, -.12, 2.42), .12, .18, st.red)
            nails(A, (-.75, .75), -.19, 2.42, .06)
    kirizuma(A, rng, st, "tin", L / 2 + .1, [(0, 1.15, h + .15, 1.0), (pi, 1.15, h + .15, 1.0)], 0, h + .95, 0, .85, seed=81, step=.42, sz=(.06, .07), tin=.45, drops=False, th=.22, rkw=dict(w=.24, h=.16, seals=0, ends=False))
    A.off()


def office(A, rng, st, hx, hy, zr, ze, front=True, long=False):
    """授与所 / 社務所的简化体量，原点在地面正中：朱柱、青绿连子窗、铜绿歇山顶。front：山花朝前（脊沿 Y）；long：长边朝前（脊沿 X）。"""
    plinth(A, rng, -hx - .5, hx + .5, -hy - .5, hy + .5, .16, .3, col=GRANITE)
    A.on()
    for k in range(4):
        h, d = (hx, hy) if k % 2 == 0 else (hy, hx)
        n = max(2, int(round(2 * h / 2.3)))
        P = np.linspace(-h, h, n + 1)
        with A.at(yaw=k * pi / 2):
            panel(A, rng, -h, h, .1, ze + .66, st.red, d=d, step=1.6)
            for x in P[:-1]:
                beam(A, rng, (x, -d, .16), (x, -d, ze), .24, .24, st.red, up=(0, -1, 0))
            for z, t in ((ze - .10, .24), (1.02, .16), (.28, .18), (2.42, .14)):
                beam(A, rng, (-h - .12, -d - .05, z), (h + .12, -d - .05, z), .16, t, st.red)
            if k % 2 == 0:
                nails(A, P, -d - .14, 2.42, .06)
            for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
                if long and k % 2 == 0 and i == n // 2:
                    grille(A, rng, a + .2, b - .2, .36, 2.32, -d - .02, 6, 8, "#6B4A36", "#F1E6CC", st.deep[0], .10, .03, .04)
                else:
                    renji(A, rng, a + .2, b - .2, 1.14, 2.32, -d - .02, .25)
                if k == 0:
                    frog(A, rng, ((a + b) / 2, -d - .03, ze + .04), .7, .28, .06)
            for x in P[:-1] if k == 0 else ():
                masu(A, rng, (x, -d - .03, ze + .02), .7, .30, .12, st.red)
    W, D = (hy + 1.35, hx + 1.35) if front else (hx + 1.45, hy + 1.45)
    with A.at(yaw=pi / 2 if front else 0):
        irimoya(A, rng, st, "tin", W, D, ze + .42, ze + 1.32 + zr - ze, min(W, D) * .42, (hy, hx) if front else (hx, hy), .30, .55, .22, seed=101, tin=.60, step=.50, nu=12, two=False, g_s=.62, th=.34, ug=(.15, .28), seals=0)
    A.off()


def s_gate(gd):
    """楼門：三間一戸二階門，歇山桧皮顶，总高约 12 m。下层两侧青绿连子窗、正中过人；腰组斗拱托一圈黄边的缘；上层三手先斗拱挑出深檐。"""
    rng = np.random.default_rng(1703)
    A = Asm()
    st = Style("s")
    X_, Y_, fl, zt = (-4.35, -1.8, 1.8, 4.35), (-2.45, 0.0, 2.45), .14, 4.70
    YEL = "#E3B23C"
    with A.at((0, S_GATE, TS)):
        plinth(A, rng, -5.3, 5.3, -3.5, 3.5, fl, .3, col=GRANITE)
        deck(A, "s_gate", [[(-5.3, -3.5, fl), (5.3, -3.5, fl)], [(-5.3, 3.5, fl), (5.3, 3.5, fl)]])
        A.on()
        for x in X_:
            for y in Y_:
                post(A, rng, x, y, fl, zt, .25, st.red, 14)
                solid(A, "s_gate_p%d%d" % (X_.index(x), Y_.index(y)), (x, y, 2.2), (.5, .5, 4.6))
        for y in Y_:
            beam(A, rng, (-4.55, y, zt - .22), (4.55, y, zt - .22), .20, .36, st.red)
            beam(A, rng, (-1.8, y, 3.72), (1.8, y, 3.72), .18, .34, st.red)
        for x in X_:
            beam(A, rng, (x, -2.7, zt - .22), (x, 2.7, zt - .22), .20, .36, st.red)
        for yaw in (0, pi):
            with A.at(yaw=yaw):
                panel(A, rng, -1.8, 1.8, 3.8, zt - .3, st.red, d=2.42, step=2)
                nails(A, X_, -2.56, zt - .22, .09)
                nails(A, (-1.62, 1.62), -2.55, 3.72, .08)
                for s in (-1, 1):
                    a, b = sorted((s * 2.04, s * 4.12))
                    panel(A, rng, a, b, fl, zt - .2, st.red, d=2.40, step=1.1)
                    renji(A, rng, a + .28, b - .28, 1.42, 3.42, -2.42, .125)
                    rods(A, rng, rim4(a + .22, b - .22, .36, 1.10, .13), -2.40, .13, .07, INK)
                    beam(A, rng, (a - .1, -2.50, 1.26), (b + .1, -2.50, 1.26), .14, .20, st.red)
        for s in (-1, 1):
            for x, yw in ((s * 4.35, s * pi / 2), (s * 1.8, -s * pi / 2)):
                with A.at((x, 0, 0), yaw=yw):
                    panel(A, rng, -2.4, 2.4, fl, zt - .2, st.red, d=.05, step=1.2)
                    rods(A, rng, [(-2.4, 1.26, 2.4, 1.26), (-2.4, 3.5, 2.4, 3.5), (-2.4, .28, 2.4, .28)], -.05, .18, .07, st.red)
            solid(A, "s_gate_c%d" % (s > 0), (s * 3.08, 0, 2.2), (2.5, 4.9, 4.6))
        quad_down(A, -1.8, 1.8, -2.45, 2.45, zt - .1, st.deep[0])
        # ---- 腰组与缘
        zf = 5.95
        for k in range(4):
            P, d = (X_, 2.45) if k % 2 == 0 else (Y_, 4.35)
            e, hw = d + 1.35, (4.35 if k % 2 == 0 else 2.45) + 1.35
            with A.at(yaw=k * pi / 2):
                panel(A, rng, -hw + 1.35, hw - 1.35, zt - .1, zf - .1, st.deep, d=d - .06, step=1.6)
                beam(A, rng, (P[0] - .3, -d, zt + .08), (P[-1] + .3, -d, zt + .08), .46, .16, st.red)
                for x in P if not FAR else ():
                    for j, o in enumerate((.45, .95)):
                        beam(A, rng, (x, -d + .1, zt + .34 + .30 * j), (x, -d - o - .12, zt + .34 + .30 * j), .15, .20, st.red, tip=YEL, tips=(1,))
                        masu(A, rng, (x, -d - o, zt + .42 + .30 * j), .80, .34, .14, st.red)
                    if k % 2 == 0 and abs(x) > 2:                                       # 角上再斜出一只
                        s = math.copysign(1, x)
                        beam(A, rng, (x, -d, zt + .62), (x + s * 1.12, -d - 1.12, zt + .64), .16, .22, st.red, tip=YEL, tips=(1,))
                for z in (zt + .44, zt + .78):
                    beam(A, rng, (P[0], -d - .02, z), (P[-1], -d - .02, z), .10, .10, st.red)
                beam(A, rng, (-hw, -e + .08, zf - .20), (hw, -e + .08, zf - .20), .20, .22, st.red, tip=YEL)
                cube(A, rng, (0, -e + .02, zf - .02), (2 * hw + .12, .12, .13), [YEL], "iron", big=.1)     # 黄色的缘口
                rail(A, rng, (-hw + .08, -e + .10, zf + .04), (hw - .08, -e + .10, zf + .04), .56, st.red, YEL, (True, True), 1.05, .16)
        cube(A, rng, (0, 0, zf - .06), (11.3, 7.5, .12), st.red, big=.3)
        # ---- 上层
        ux, uy, z1 = (-3.75, -1.55, 1.55, 3.75), (-1.95, 0, 1.95), 7.95
        for k in range(4):
            P, d = (ux, 1.95) if k % 2 == 0 else (uy, 3.75)
            with A.at(yaw=k * pi / 2):
                panel(A, rng, P[0], P[-1], zf, 9.90, st.red, d=d, step=1.3)
                for x in P[:-1]:
                    post(A, rng, x, -d, zf, z1, .18, st.red, 9, base=False)
                for z, h in ((zf + .16, .18), (6.95, .16), (z1 - .14, .24)):
                    beam(A, rng, (P[0] - .15, -d - .05, z), (P[-1] + .15, -d - .05, z), .16, h, st.red)
                beam(A, rng, (P[0] - .3, -d, z1 + .07), (P[-1] + .3, -d, z1 + .07), .42, .14, st.red)
                if k % 2 == 0:
                    for s in (-1, 1):
                        renji(A, rng, *sorted((s * 1.85, s * 3.45)), 6.30, 6.82, -d - .02, .16)
                    rods(A, rng, rim4(-1.2, 1.2, 6.10, 6.86, .10) + [(0, 6.1, 0, 6.86)], -d - .02, .10, .06, st.deep)
                for x in P if not FAR else ():                                        # 三手先：三跳横栱往外挑，尾垂木斜出，端头刷黄
                    for j in range(3):
                        o, z = .46 * j, z1 + .14 + .30 * j
                        if j:
                            masu(A, rng, (x, -d - o, z), .95, .36, .14, st.red)
                        beam(A, rng, (x, -d + .1, z + .13), (x, -d - o - .56, z + .13), .13, .18, st.red, tip=YEL, tips=(1,))
                    for j in (0, 1):
                        beam(A, rng, (x, -d + .2, z1 + 1.02 + .20 * j), (x, -d - 1.34 - .30 * j, z1 + .52 + .24 * j), .13, .17, st.red, tip=YEL, tips=(1,))
                    if k % 2 == 0 and abs(x) > 3:
                        s = math.copysign(1, x)
                        for j in range(3):
                            beam(A, rng, (x, -d, z1 + .36 + .30 * j), (x + s * (.62 + .42 * j), -d - .62 - .42 * j, z1 + .30 + .28 * j), .15, .20, st.red, tip=YEL, tips=(1,))
                for j in (1, 2):
                    beam(A, rng, (P[0] - .46 * j - .3, -d - .46 * j, z1 + .52 + .30 * j), (P[-1] + .46 * j + .3, -d - .46 * j, z1 + .52 + .30 * j), .13, .14, st.red, tip=YEL)
        irimoya(A, rng, st, "bark", 7.45, 5.45, 9.20, 11.75, 2.0, (3.75, 1.95), .78, .46, .28, seed=91, step=.32, g_s=.85, moss=.05, ug=(.12, .22), th=.44, nu=20, seals=3)
        A.off()
        for s in (-1, 1):
            with A.at((s * 1.62, .25, fl), yaw=-s * pi / 2):                          # 门扇向里敞着，靠在过道壁上
                grille(A, rng, *sorted((s * .1, s * 2.05)), .05, 3.3, 0, 4, 5, st.red, st.deep[0], INK, .12, .10, .05, stud=True)
        if not FAR:                                                                 # 白幕布（黑圆纹）、注連縄
            for i in range(8):
                u0, u1 = -1.55 + 3.1 * i / 8, -1.55 + 3.1 * (i + 1) / 8
                A.add(K.Piece([(u0 + .01, .1, 2.92), (u1 - .01, .1, 2.92), (u1 - .01, .1, 3.58), (u0 + .01, .1, 3.58)], [(0, 1, 2, 3)]).box_uv(rng), "#F4EFE4", "cloth")
                for v in (3.09, 3.41):
                    disc(A, ((u0 + u1) / 2, .085, v), .115, "#2E2A2A", 9, mat="cloth")
                    disc(A, ((u0 + u1) / 2, .080, v), .045, "#F4EFE4", 6, mat="cloth")
            straw_rope(A, rng, (-1.75, -2.78, 3.98), (1.75, -2.78, 3.98), .10, .075, tags=(.2, .4, .6, .8), n=34, turns=9, s=1.25, sides=5)
        plaque(A, rng, (0, -3.62, 8.02), .92, 1.62, "富士山本宮", .20, "#4A332C", "#E9C862")
        solid(A, "s_gate_up", (0, 0, 8.6), (9.0, 5.4, 5.6))
    # ---- 左右脇塀、授与所：左右各一份，共用网格
    L, h = 3.5, 2.75
    proto("S_Side", lambda B: roofed_wall_(B, rng, st, L, h), [((s * 6.35, S_GATE, TS), 0, 1) for s in (-1, 1)], 1.0)
    proto("S_Juyo", lambda B: office_(B, rng, st, 3.5, 3.0, 4.55, 3.25, True, False), [((s * 11.6, S_GATE + .2, TS), 0, 1) for s in (-1, 1)], 1.0)
    for s in (-1, 1):
        for e in (-1, 1):
            solid(A, "s_side%d%d" % (s > 0, e > 0), (s * 6.35 + e * 1.25, S_GATE, TS + h / 2), (1.0, .3, h))
        solid(A, "s_juyo%d" % (s > 0), (s * 11.6, S_GATE + .2, TS + 1.8), (7.2, 6.2, 3.9))
    return A.put("S_Gate", [gd], occ=1.1)


def roofed_wall_(B, *a):
    B.on, B.off = lambda *_: None, lambda: None                                      # 已经整件共用，不再拆半
    roofed_wall(B, *a)


def office_(B, *a):
    B.on, B.off = lambda *_: None, lambda: None
    office(B, *a)


def baku(A, rng, c, d, body="#4C6FA0", s=1.0):
    """木鼻的獏：长鼻、白牙、立耳，毛卷。c 头心，d 朝向 (dx, dy)。"""
    if FAR:
        return
    d = arr(*d, 0)
    e = arr(-d[1], d[0], 0)
    c = arr(*c)
    q = PG.blob([(tuple(c), (.20 * s,) * 2 + (.18 * s,), (0, 0, 0)), (tuple(c + d * .20 * s - (0, 0, .03 * s)), (.13 * s,) * 2 + (.11 * s,), (0, 0, 0)), (tuple(c + d * .34 * s - (0, 0, .07 * s)), (.075 * s,) * 2 + (.075 * s,), (0, 0, 0)), (tuple(c + d * .41 * s - (0, 0, .17 * s)), (.050 * s,) * 2 + (.10 * s,), (0, 0, 0)), (tuple(c + d * .38 * s - (0, 0, .28 * s)), (.040 * s,) * 2 + (.05 * s,), (0, 0, 0))]
                + [(tuple(c + e * k * .15 * s + d * .02 * s + (0, 0, .13 * s)), (.06 * s, .06 * s, .08 * s), (0, 0, 0)) for k in (-1, 1)], .034 * s, 300, 2)
    n = nz(q.V[:, 0] * 6, q.V[:, 1] * 6 + q.V[:, 2] * 5, 1.0, 31)
    A.paint(q.box_uv(rng), mix(np.broadcast_to(rgb(body), (len(q.V), 3)), "#EDE6D6", np.clip(2.4 * (n - .05), 0, .75)), "white", True)
    for k in (-1, 1):
        o = c + d * .27 * s + e * k * .10 * s - (0, 0, .09 * s)
        A.add(K.tube([o, o + d * .10 * s + e * k * .02 * s - (0, 0, .02 * s), o + d * .17 * s + e * k * .03 * s + (0, 0, .07 * s)], [.030 * s, .023 * s, .004], 5, rng), "#FBF6EA", "white", True)
        A.add(K.lathe([(.004, -.022 * s), (.026 * s, 0), (.004, .022 * s)], 6).move(*(c + d * .16 * s + e * k * .10 * s + (0, 0, .07 * s))), GOLD, "iron", True)
    for i in range(5):                                                                # 颈后一圈毛卷
        a = -.9 + .45 * i
        A.add(K.lathe([(.004, -.05 * s), (.06 * s, 0), (.004, .05 * s)], 6).move(*(c - d * .14 * s + e * .19 * s * sin(a * 1.6) + (0, 0, .17 * s * cos(a * 1.6)))), "#E9E2D0" if i % 2 else "#5E8F8C", "white", True)


def s_haiden(gd):
    """拝殿：妻入，正面歇山山花朝参道，桧皮顶；正面披檐往前伸出一间向拝，柱头彩雕獏鼻、梁上雕龙、一根大注連縄。左右接幣殿两翼。"""
    rng = np.random.default_rng(1704)
    A = Asm()
    st = Style("s")
    fl, zt = 1.0, 4.30
    xs, ys = np.array([-4.35, -1.55, 1.55, 4.35]), np.linspace(-4.5, 4.5, 5)
    YEL = "#E3B23C"
    with A.at((0, S_HAI, TS)):
        plinth(A, rng, -6.4, 6.4, -8.9, 5.0, .16, .3, (1.4, .9), GRANITE)
        deck(A, "s_haiden_p", [[(-6.4, -8.9, .16), (6.4, -8.9, .16)], [(-6.4, 5.0, .16), (6.4, 5.0, .16)]])
        A.on()
        with A.at(yaw=pi / 2):                                                       # 脊沿 Y
            f, g = irimoya(A, rng, st, "bark", 7.15, 6.75, 4.92, 8.75, 2.75, (4.5, 4.35), .46, .55, .30, seed=111, step=.31, g_s=1.15, seals=5)
        A.off()
        # 向拝：正面披檐接出去
        kx, ky, q0 = 2.55, -7.75, 1.5
        h = Roof(3.45, 9.15, 7.15 - q0, 4.55, g.z(0, q0) + .05, .14, .80, hip=False, flare=0, th=.42, k=1.0)
        covering(A, rng, st, h, "bark", 114, nu=12, nq=6)
        PG.soffit(A, h, .28, h.Q, 0, st.deep[1], "iron" if FAR else "lacquer", nu=4, nd=3)
        raft(A, rng, h, .30, h.Q, .075, .10, .28, 0, st.red, st.tip, ns=2)
        for s in (-1, 1):
            verge(A, h, s, 0, h.Q, 3.45, [(a, b * .8, c, d * .8, col, m) for a, b, c, d, col, m in st.bark_verge])
            stone(A, rng, (s * kx, ky, .24), (.70, .70, .26))
            beam(A, rng, (s * kx, ky, .34), (s * kx, ky, 3.62), .36, .36, st.red, up=(0, -1, 0), lite=False)
            cube(A, rng, (s * kx, ky, .48), (.39, .39, .22), [GOLD], "iron")
            solid(A, "s_haiden_k%d" % (s > 0), (s * kx, ky, 1.9), (.42, .42, 3.6))
            beam(A, rng, (s * kx, ky, 3.28), (s * kx, -4.5, 3.80), .20, .32, st.red)
            masu(A, rng, (s * kx, ky, 3.62), 1.05, .48, .22, st.masu, WHITE)
            arm(A, rng, (s * kx, ky - .1, 3.62), 1.05, .48, .20, st.masu, WHITE)
            baku(A, rng, (s * (kx + .36), ky, 3.32), (s, 0), s=1.1)
            baku(A, rng, (s * kx, ky - .36, 3.32), (0, -1), "#C9813F", 1.1)
        beam(A, rng, (-kx - .1, ky, 3.36), (kx + .1, ky, 3.36), .24, .36, st.red)
        rods(A, rng, [(-kx + .3, 3.21, kx - .3, 3.21)], ky - .12, .04, .012, WHITE, "iron")
        for s in (-1, 1):                                                          # 虹梁两端的卷草纹（描黑）
            for i, (r, a0) in enumerate(((.13, 0), (.085, 1.2))) if not FAR else ():
                t = np.linspace(0, 1, 10)
                a, q = a0 + t * 5.2, r * (1 - .7 * t)
                x = s * (kx - .55 - .24 * i)
                P = np.stack([x - s * q * np.cos(a), 0 * t + ky - .124, 3.38 + q * np.sin(a)], 1)
                rods(A, rng, [(P[j, 0], P[j, 2], P[j + 1, 0], P[j + 1, 2]) for j in range(9)], ky - .12, .030 * (1.2 - i * .3), .008, INK)
        curls(A, rng, -kx + .2, kx - .2, 3.56, 4.06, ky - .10, dep=.14, both=True)
        beam(A, rng, (-kx - .75, ky, 4.18), (kx + .75, ky, 4.18), .22, .20, st.red, tip=st.tip)
        straw_rope(A, rng, (-kx + .12, ky - .32, 3.08), (kx - .12, ky - .32, 3.08), .16, .20, tags=(.2, .4, .6, .8), tassel=(.3, .5, .7), turns=7, n=32, s=1.25, sides=8)
        offertory(A, rng, (0, -8.25, .16), 2.0, .85, .86, st.red, st)
        solid(A, "s_haiden_o", (0, -8.25, .5), (2.0, .85, .9))
        # 台阶、缘
        for i in range(4) if not FAR else ():
            z = .16 + (fl - .16) * (i + 1) / 4
            boards(A, rng, -2.1, 2.1, -7.15 + .36 * i, -7.15 + .36 * i + .42, z, "x", .21, ("#C9693F", "#BD5E38", "#D0744A"))
            quad(A, -2.1, 2.1, z - .22, z - .03, -7.12 + .36 * i, st.deep[0], "lacquer", rng)
        ramp(A, "s_haiden_st", -2.15, 2.15, -7.2, -5.75, .16, fl)
        for a, b, c, d in ((-5.85, 5.85, -5.9, -4.5), (-5.85, -4.35, -4.5, 4.5), (4.35, 5.85, -4.5, 4.5)):
            boards(A, rng, a, b, c, d, fl, "y" if c < -5 else "x", .30, ("#C98A55", "#BF804C", "#D19562", "#B67746"))
            quad_down(A, a, b, c, d, fl - .06, st.deep[0])
            deck(A, "s_haiden_v%d%d" % (a < 0, c < -5), [[(a, c, fl), (b, c, fl)], [(a, d, fl), (b, d, fl)]])
        for s in (-1, 1):
            for x in (5.7, 3.9, 2.35):
                beam(A, rng, (s * x, -5.75, .16), (s * x, -5.75, fl - .05), .18, .18, st.red, up=(0, -1, 0))
            for y in (-3.9, -2.0, 0, 2.0, 4.0):
                beam(A, rng, (s * 5.7, y, .16), (s * 5.7, y, fl - .05), .18, .18, st.red, up=(0, -1, 0))
            for z, t in ((.52, .16), (fl - .13, .16)):
                beam(A, rng, (s * 2.2, -5.75, z), (s * 5.85, -5.75, z), .12, t, st.red, tip=YEL)
                beam(A, rng, (s * 5.7, -5.9, z), (s * 5.7, 4.5, z), .12, t, st.red, tip=YEL)
            panel(A, rng, *sorted((s * 2.2, s * 5.3)), .1, fl - .1, st.deep, d=5.0, step=2)
            with A.at((s * 5.0, 0, 0), yaw=s * pi / 2):
                panel(A, rng, -5.0, 5.0, .1, fl - .1, st.deep, step=2)
        # 殿身
        for k in range(4):
            P, d = (xs, 4.5) if k % 2 == 0 else (ys, 4.35)
            with A.at(yaw=k * pi / 2):
                panel(A, rng, P[0], P[-1], fl - .1, 5.76, st.red, d=d - .03, step=1.2)
                for x in P[:-1]:
                    post(A, rng, x, -d, fl, zt, .20, st.red, 12, base=False)
                for z, w, t in ((zt - .14, .16, .26), (zt + .07, .42, .14), (3.16, .28, .16), (fl + .08, .30, .18)):
                    beam(A, rng, (P[0] - .15, -d - .04, z), (P[-1] + .15, -d - .04, z), w, t, st.red)
                if k == 2:
                    continue
                nails(A, P, -d - .19, 3.16)
                nails(A, P, -d - .13, zt - .14, .085)
                for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
                    a, b, y = a + .22, b - .22, -d - .02
                    if k == 0 and i == 1:                                            # 正中：黑框金具的两扇
                        for q0, q1 in ((a, -.01), (.01, b)):
                            grille(A, rng, q0, q1, fl + .18, 3.04, y, 3, 5, INK, st.deep[0], INK, .11, .07, .05, stud=True)
                    else:
                        grille(A, rng, a, b, fl + .18, 2.02, y, 13, 6, st.red, st.deep[0], st.red[0], .10, .04, .035)      # 下半朱格子
                        grille(A, rng, a, b, 2.12, 3.06, y, 7, 4, INK, "#6E5B48", INK, .08, .035, .045, stud=True)               # 上半黑蔀
                    frog(A, rng, ((a + b) / 2, y, 3.30), 1.05, .52, .09)
        brackets(A, rng, st, 4.35, 4.5, xs, ys, zt + .14, .95, .46, .15, WHITE, frogs=False, sides=(0, 1, 3))
        solid(A, "s_haiden_b", (0, 0, 2.8), (8.95, 9.2, 5.0))
        plaque(A, rng, (-kx - .1, ky - .40, 2.45), .40, .90, "浅間大社", .08, "#3A2A24", GOLD)
        for s in (-1, 1):
            hang_lamp(A, rng, "s_h%d" % (s > 0), (s * 3.6, -5.3, 3.55))
    # ---- 幣殿两翼：脊沿 X 的一长条，从拝殿后面左右伸出去
    with A.at((0, S_WING, TS)):
        L, d = 12.4, 2.3
        plinth(A, rng, -L - .5, L + .5, -d - .7, d + .5, .16, .3, (1.6, .9), GRANITE)
        P = np.r_[np.linspace(-L, -4.3, 5), np.linspace(4.3, L, 5)]
        A.on()
        for yaw in (0, pi):
            with A.at(yaw=yaw):
                panel(A, rng, -L, L, .1, 4.06, st.red, d=d - .02, step=1.6)
                for z, t in ((3.42, .24), (.32, .20), (2.62, .14)):
                    beam(A, rng, (-L - .15, -d - .04, z), (L + .15, -d - .04, z), .16, t, st.red)
                for x in P:
                    beam(A, rng, (x, -d, .16), (x, -d, 3.4), .24, .24, st.red, up=(0, -1, 0))
                nails(A, P, -d - .13, 2.62, .07)
        for s in (-1, 1):
            with A.at((s * L, 0, 0), yaw=s * pi / 2):
                panel(A, rng, -d, d, .1, 5.2, st.red, step=1.2, top=lambda u: 5.25 - .62 * np.abs(u))
                beam(A, rng, (-d, -.04, 3.42), (d, -.04, 3.42), .16, .24, st.red)
                renji(A, rng, -1.2, 1.2, 1.2, 2.4, -.02, .17)
                frog(A, rng, (0, -.05, 3.56), 1.1, .5, .08)
        kirizuma(A, rng, st, "bark", L + .95, [(0, 3.65, 3.72, 1.35), (pi, 3.65, 3.72, 1.35)], 0, 5.95, .12, .66, seed=121, step=.38, nu=14, g_s=.72, rkw=dict(w=.34, h=.26, seals=0), ns=1)
        A.off()
        for yaw in (0, pi):
            with A.at(yaw=yaw):
                for a, b in list(zip(P[:4], P[1:5])) + list(zip(P[5:9], P[6:10])):
                    if yaw == 0:
                        for q0, q1 in ((a + .2, (a + b) / 2 - .01), ((a + b) / 2 + .01, b - .2)):
                            grille(A, rng, q0, q1, .5, 2.5, -d - .02, 1, 3, INK, st.deep[0], INK, .10, .09, .05, stud=True)
                    else:
                        renji(A, rng, a + .25, b - .25, 1.3, 2.4, -d - .02, .19)
        solid(A, "s_wing", (0, 0, 2.1), (2 * L + .2, 2 * d + .2, 4.0))
        if not FAR:                                                                 # 右翼前的菰樽：不写牌子，只画一枚圆纹、扎两道草绳
            boards(A, rng, 5.4, 11.4, -d - 1.2, -d - .25, .67, "x", .24, ("#C9693F", "#BD5E38"))
            for x in (5.5, 7.5, 9.4, 11.3):
                cube(A, rng, (x, -d - .72, .40), (.12, .90, .50), st.red)
            solid(A, "s_taru", (8.4, -d - .72, .9), (6.0, .95, 1.8))
            r = np.random.default_rng(7)

            def taru(B):
                q = K.lathe([(.35, 0), (.40, .10), (.41, .32), (.40, .52), (.35, .62), (.02, .60)], 10, r, .012)
                B.add(q, "#E3D3AE", "thatch", True)
                for z in (.13, .50):
                    B.add(K.lathe([(.405, -.02), (.43, 0), (.405, .02)], 10).move(0, 0, z), "#C9A45E", "thatch", True)
                for a, c in ((0, "#C9432F"),):
                    P_ = np.arange(9) * TAU / 9
                    V = [(.425 * sin(.17 * cos(t) / .41), -.425 * cos(.17 * cos(t) / .41), .32 + .16 * sin(t)) for t in P_] + [(0, -.432, .32)]
                    B.add(K.Piece(V, [(i, (i + 1) % 9, 9) for i in range(9)]).box_uv(r), c, "cloth")
            proto("S_Taru", taru, [((6.0 + .88 * i + .44 * j, S_WING - d - .72, TS + .67 + .63 * j), r.normal(0, .12), 1) for j in range(2) for i in range(6 - j)], .4)
    return A.put("S_Haiden", [gd], occ=1.1)


def s_honden(gd):
    """本殿（浅間造）：桁行五間×梁間四間、庑殿腰檐的下层，上面骑一座带高栏的三間社流造，脊高约 13.6 m。四周透塀。"""
    rng = np.random.default_rng(1705)
    A = Asm()
    st = Style("s")
    YEL = "#E3B23C"
    with A.at((0, S_HON, TS)):
        # ---- 下层
        bx, by, zt = 5.15, 4.15, 4.10
        xs, ys = np.linspace(-bx, bx, 6), np.linspace(-by, by, 5)
        plinth(A, rng, -6.5, 6.5, -5.5, 5.5, .45, .3, (1.6, 1.0), GRANITE)
        A.on()
        for k in range(4):
            P, d = (xs, by) if k % 2 == 0 else (ys, bx)
            with A.at(yaw=k * pi / 2):
                panel(A, rng, P[0], P[-1], .4, 5.50, st.red, d=d - .02, step=1.2)
                for x in P[:-1]:
                    post(A, rng, x, -d, .45, zt, .19, st.red, 10, base=False)
                for z, t in ((zt - .14, .26), (.62, .20), (1.75, .16), (3.05, .16)):
                    beam(A, rng, (P[0] - .15, -d - .04, z), (P[-1] + .15, -d - .04, z), .16, t, st.red)
                nails(A, P, -d - .13, 3.05, .07)
                nails(A, P, -d - .13, zt - .14, .08)
                beam(A, rng, (P[0] - .3, -d, zt + .07), (P[-1] + .3, -d, zt + .07), .42, .14, st.red)
                beam(A, rng, (P[0] - .6, -d, 4.86), (P[-1] + .6, -d, 4.86), .2, .2, st.red, tip=YEL)
                if k % 2:
                    for a, b in ((P[0], P[1]), (P[3], P[4])):
                        renji(A, rng, a + .25, b - .25, 1.95, 2.95, -d - .02, .14)
        brackets(A, rng, st, bx, by, xs, ys, zt + .14, .92, .50, .15, WHITE, fh=.44)
        Q = 3.75
        for k in range(4):                                                         # 腰檐：庑殿，顶上收在上层的腰
            W, D = (7.55, 6.45) if k % 2 == 0 else (6.45, 7.55)
            f = Roof(W, D, D - Q, 4.95, 6.80, .50, .72, under=(.46, .2, .3, 1.0))
            with A.at(yaw=k * pi / 2):
                covering(A, rng, st, f, "bark", 131 + k % 2, nu=18, nq=6, moss=.08)
                eave_work(A, rng, st, f, 2.35, .33, True, (.075, .10))
        A.off()
        quad_up(A, -3.85, 3.85, -2.75, 2.75, 6.79, "#6B5445", "hiwada")
        # ---- 腰：斗拱托起的缘。上层殿身 x±2.75，y −0.9…2.4；前柱 y=−3.9
        cx, y0, y1, uf = 2.75, -.90, 2.40, 7.55
        yb = (-4.15 + y0) / 2
        for k, (h, d) in enumerate(((3.05, (y0 + 4.15) / 2), ((y0 + 4.15) / 2, 3.05), (0, 0), ((y0 + 4.15) / 2, 3.05))):      # 前柱脚下的朱箱
            if h:
                with A.at((0, yb, 0), yaw=k * pi / 2):
                    panel(A, rng, -h, h, 5.55, 7.34, ["#D9623F", "#D05A38"], d=d, step=1.4)
                    rods(A, rng, rim4(-h, h, 5.75, 7.32, .15) + [(q, 5.75, q, 7.32) for q in ((-1, 1) if k == 0 else (0,))], -d, .15, .05, st.red)
                    cube(A, rng, (0, -d - .03, 7.36), (2 * h + .16, .14, .13), [YEL], "iron", big=.1)
        boards(A, rng, -3.05, 3.05, -4.15, y0, 7.42, "y", .30, ("#C98A55", "#BF804C", "#D19562"))
        my, hy = (y0 + y1) / 2, (y1 - y0) / 2
        cube(A, rng, (0, my, 6.95), (2 * cx + .5, y1 - y0 + .4, 1.1), st.deep, big=.1)
        for k in range(1, 4):
            P, d = (np.array([-cx, -.92, .92, cx]), hy) if k == 2 else (np.array([-hy, 0, hy]), cx)
            hw = (cx if k == 2 else hy) + 1.15
            with A.at((0, my, 0), yaw=k * pi / 2):
                for x in P if not FAR else ():
                    masu(A, rng, (x, -d - .26, 6.62), .85, .40, .15, st.red)
                    for j, o in enumerate((.55, .98)):
                        beam(A, rng, (x, -d, 6.82 + .28 * j), (x, -d - o - .1, 6.82 + .28 * j), .15, .19, st.red, tip=YEL, tips=(1,))
                        masu(A, rng, (x, -d - o, 6.90 + .28 * j), .78, .32, .13, st.red)
                    if k == 2 and abs(x) > 2:
                        s = math.copysign(1, x)
                        beam(A, rng, (x, -d, 7.08), (x + s * 1.08, -d - 1.08, 7.10), .16, .20, st.red, tip=YEL, tips=(1,))
                for z in (6.55, 6.85, 7.12):
                    beam(A, rng, (-hw + 1.1, -d - .26, z), (hw - 1.1, -d - .26, z), .10, .12, st.red)
                beam(A, rng, (-hw, -d - 1.10, 7.36), (hw, -d - 1.10, 7.36), .18, .20, st.red, tip=YEL)
                cube(A, rng, (0, -d - 1.16, uf - .02), (2 * hw + .10, .12, .13), [YEL], "iron", big=.1)
                rail(A, rng, (-hw + .06, -d - 1.06, uf + .04), (hw - .06, -d - 1.06, uf + .04), .58, st.red, YEL, (True, True), .95, .16)
        cube(A, rng, (0, my, uf - .06), (2 * cx + 2.3, 2 * hy + 2.3, .12), st.red, big=.3)
        # ---- 上层殿身
        zt, yr, hx, zr = 9.70, .55, 4.55, 13.15
        fr, rr = kirizuma(A, rng, st, "bark", hx, [(0, yr + 3.90 + 1.35, 9.80, 1.35), (pi, y1 - yr + 2.05, 9.85, 2.05)], yr, zr, .22, .62, seed=141, step=.28, nu=16, moss=.05, wallx=cx, g_s=.95, rkw=dict(w=.42, h=.36, logs=5, horn=2.5, seals=0), ns=3)
        roof = lambda y: fr.z(0, y - yr + fr.D) if y <= yr else rr.z(0, rr.D - (y - yr))
        for k in range(4):
            P, d = (np.array([-cx, -.92, .92, cx]), hy) if k % 2 == 0 else (np.array([-hy, 0, hy]), cx)
            sg = 1 if k == 1 else -1
            with A.at((0, my, 0), yaw=k * pi / 2):
                if k % 2 == 0:
                    panel(A, rng, -cx, cx, uf, (roof(y0) if k == 0 else roof(y1)) - .5, st.red, d=d, step=1.0)
                else:
                    panel(A, rng, -hy, hy, uf, zr, st.red, d=d, step=.7, top=lambda u: np.array([roof(my + sg * float(q)) - .50 for q in np.ravel(u)]).reshape(np.shape(u)))
                    beam(A, rng, (-hy * .95, -d - .06, 10.42), (hy * .95, -d - .06, 10.42), .20, .24, st.red)
                    y_ = sg * (yr - my)
                    beam(A, rng, (y_, -d - .05, 10.5), (y_, -d - .05, 12.3), .18, .16, st.red, up=(0, -1, 0))
                    for e in (-1, 1):                                                  # 扠首
                        beam(A, rng, (y_ + e * .95, -d - .05, 10.55), (y_, -d - .05, 11.9), .14, .16, st.red)
                for x in P[:-1]:
                    post(A, rng, x, -d, uf, zt, .15, st.red, 9, base=False)
                for z, t in ((zt - .12, .22), (uf + .10, .18), (8.95, .14)):
                    beam(A, rng, (P[0] - .12, -d - .03, z), (P[-1] + .12, -d - .03, z), .14, t, st.red)
                nails(A, P, -d - .11, 8.95, .06)
                nails(A, P, -d - .11, zt - .12, .07)
                beam(A, rng, (P[0] - .25, -d, zt + .06), (P[-1] + .25, -d, zt + .06), .34, .12, st.red)
                if k == 0:                                                       # 正面三间黑漆金具的御扉
                    for a, b in zip(P[:-1], P[1:]):
                        grille(A, rng, a + .2, b - .2, uf + .25, 8.86, -d - .02, 2, 1, INK, "#241F20", INK, .10, .08, .05, stud=True)
                for i, x in enumerate(P) if not FAR else ():
                    masu(A, rng, (x, -d - .02, zt + .12), .82, .44, .14, st.masu, WHITE)
                    if k % 2:
                        arm(A, rng, (x, -d - .06, zt + .12), .8, .44, .12, st.masu, WHITE)
                    if i + 1 < len(P):
                        frog(A, rng, ((x + P[i + 1]) / 2, -d - .02, zt + .14), .92, .42, .08)
        X4 = (-cx, -.92, .92, cx)
        for i, x in enumerate(X4):                                                     # 前面一排四根方柱
            beam(A, rng, (x, -3.90, 7.40), (x, -3.90, 9.10), .26, .26, st.red, up=(0, -1, 0), lite=False)
            masu(A, rng, (x, -3.90, 9.10), .84, .44, .16, st.masu, WHITE)
            arm(A, rng, (x, -3.95, 9.10), .7, .44, .14, st.masu, WHITE)
            beam(A, rng, (x, -3.90, 8.90), (x, y0, 9.40), .13, .20, st.red)
            if i:
                frog(A, rng, ((x + X4[i - 1]) / 2, -3.95, 9.12), .85, .40, .08)
        beam(A, rng, (-cx - .5, -3.90, 9.02), (cx + .5, -3.90, 9.02), .18, .24, st.red, tip=YEL)
        nails(A, X4, -4.0, 9.02, .07)
        beam(A, rng, (-cx - 1.2, -3.90, 9.64), (cx + 1.2, -3.90, 9.64), .18, .18, st.red, tip=YEL)
        rail(A, rng, (-cx - .25, -4.05, 7.42), (cx + .25, -4.05, 7.42), .50, st.red, YEL, (True, True), 1.1, .14)
        for s in (-1, 1):
            rail(A, rng, (s * 2.98, -4.05, 7.42), (s * 2.98, y0 - .2, 7.42), .50, st.red, YEL, (True, False), 1.0, .14)
        for x in (-1.84, 1.84, 0):
            hang_lamp(A, rng, "x", (x, -3.6, 8.7), .8, lit=False)
        solid(A, "s_honden", (0, 0, 3.4), (10.8, 8.8, 7))
        solid(A, "s_honden_up", (0, 0, 10), (8, 8, 7))
    # ---- 与幣殿相连的渡り、透塀
    with A.at((0, 20.6, TS)):
        A.on()
        for s in (-1, 1):
            with A.at(yaw=s * pi / 2):
                panel(A, rng, -2.6, 2.6, .1, 3.25, st.red, d=2.0, step=1.3)
                renji(A, rng, -1.2, 1.2, 1.3, 2.5, -2.02, .17)
        with A.at(yaw=pi / 2):
            kirizuma(A, rng, st, "bark", 3.2, [(0, 2.7, 3.30, .7), (pi, 2.7, 3.30, .7)], 0, 4.28, 0, .85, seed=151, step=.42, nu=6, drops=False, rkw=dict(w=.24, h=.08, seals=0, ends=False), ns=1)
        A.off()
        solid(A, "s_watari", (0, 0, 2), (4.8, 5.4, 4))
    x, a, b = 9.7, 19.5, 35.4
    for i, (p, q) in enumerate((((-x, b), (-x, a)), ((x, a), (x, b)), ((x, b), (-x, b)))):
        if i < 2:
            A.on((0, (a + b) / 2, 0))
        sukibei(A, rng, st, "s_suki%d" % i, p, q, TS, 2.35, "bark", 2.1, both=False)
        A.off()
    return A.put("S_Honden", [gd], occ=1.0)


def s_office(gd):
    """社務所：简化体量，长边朝东对着拝殿前的广场。床几、手水舎。"""
    rng = np.random.default_rng(1706)
    A = Asm()
    st = Style("s")
    with A.at((-25.0, 6.0, TS), yaw=pi / 2):
        office(A, rng, st, 7.0, 4.2, 5.4, 3.55, front=False, long=True)
        solid(A, "s_shamusho", (0, 0, 2), (14.2, 8.6, 4.2))
    P = ((-4.6, -5.4), (4.6, -5.4), (-4.6, -2.6), (4.6, -2.6))
    proto("S_Bench", lambda B: bench(B, rng, (0, 0, 0), 0, 2.0), [((x, y, TS + .02), 0, 1) for x, y in P], .4)
    for i, (x, y) in enumerate(P):
        solid(A, "s_bench%d" % i, (x, y, TS + .2), (2.0, .58, .5))
        mark(A, "seat", "s_bench%d" % i, (x, y - .05, TS + .47), n=2, high=.45)
    with A.at((9.4, .8, TS)):                                                          # 手水舎：四柱悬山
        graft(A, (0, 0, .02), pi / 2, 1.25)(PG.temizuya)
        if FAR:
            cube(A, rng, (0, 0, 3.1), (3.1, 3.9, .9), "#6C8F86", "copper", top=.3)
        solid(A, "s_temizu", (0, 0, .5), (1.0, 1.9, 1.0))
        for i, (x, y) in enumerate(((-.92, -1.3), (.92, -1.3), (-.92, 1.3), (.92, 1.3))):
            solid(A, "s_temizu%d" % i, (x, y, 1.4), (.2, .2, 2.8))
    return A.put("S_Office", [gd], occ=.9)


def arched(A, rng, tag, x0, x1, y, w, rise, z, st):
    """朱塗の太鼓橋：沿 X，拱起 rise；桥板、边梁、望柱带拟宝珠。"""
    L = x1 - x0
    if FAR and L < 6:
        return
    zz = lambda u: z + rise * (1 - (2 * np.asarray(u, float) - 1) ** 2)
    n = 3 if FAR else 10
    u = np.linspace(0, 1, n + 1)
    P = np.stack([x0 + L * u, 0 * u + y, zz(u)], 1)
    top = np.concatenate([P + (0, -w / 2, 0), P + (0, w / 2, 0)])
    A.add(K.Piece(top - (0, 0, .03), [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]).box_uv(rng), "#8A5F42" if not FAR else st.red[0], "wood")
    A.add(K.Piece(top - (0, 0, .16), [(n + 1 + i, n + 2 + i, i + 1, i) for i in range(n)]).box_uv(rng), st.deep[0], "lacquer")
    if not FAR:
        m = int(L / .26)
        for i in range(m):                                                          # 一块块桥板，中间踩得发白
            c = (i + .5) / m
            p = arr(x0 + L * c, y, float(zz(c)) + rng.uniform(-.002, .004))
            d = float(zz(c + .01) - zz(c - .01)) / (.02 * L)
            q = K.sheet(lambda a, b: np.stack([(a - .5) * (L / m - .012), (b - .5) * (w - .06), 0 * a], 1), 1, 3, L / m, w)
            q.uv = q.uv[:, ::-1] + rng.uniform(0, 6, 2)
            col = pick(rng, ["#B98658", "#AC7A4F", "#C59263"], .04)
            A.paint(q.turn(K.rot(0, -math.atan(d), 0)).move(*p), np.stack([mix(col, "#D9C3A2", k) for k in np.repeat([.0, .45, .45, .0], 2)]), "wood")
    for s in (-1, 1):
        for dz, h, t in ((-.10, .34, .16), (.98, .10, .11), (.58, .08, .07))[:1 if FAR else 3]:
            sec = rrect(t, h, .012)[::2] if FAR or h < .2 else rrect(t, h, .02)
            A.add(loft([q + np.stack([0 * sec[:, 0], sec[:, 0], sec[:, 1]], 1) for q in P + (0, s * w / 2, dz)], wear=.6, rng=rng), pick(rng, st.red), "lacquer", True)
        k = max(2, int(round(L / 1.45)))
        for i in range(k + 1) if not FAR else ():
            c = i / k
            p = arr(x0 + L * c, y + s * w / 2, float(zz(c)))
            main_ = i in (0, k) or i == k // 2
            cube(A, rng, p + (0, 0, .50), (.17 if main_ else .11, .17 if main_ else .11, 1.22 if main_ else 1.0), st.red)
            if main_:
                A.add(K.lathe([(.095, -.02), (.10, .05), (.065, .09), (.115, .16), (.12, .23), (.07, .31), (.015, .39)], 9).move(*(p + (0, 0, 1.10))), INK if i == k // 2 else GOLD, "iron", True)
        for i in range(4):
            c = (i + .5) / 4
            solid(A, "%s_%d%d" % (tag, s > 0, i), (x0 + L * c, y + s * w / 2, float(zz(c)) + .5), (L / 4, .12, 1.1 + rise * .3))
    deck(A, tag, [[(x0 - .35, y - w / 2, z), (x0 - .35, y + w / 2, z)]] + [[(p[0], y - w / 2, p[2] + .02), (p[0], y + w / 2, p[2] + .02)] for p in P[::2]] + [[(x1 + .35, y - w / 2, z), (x1 + .35, y + w / 2, z)]])


def lava(A, rng, p, r, yaw, wl=None):
    """溶岩块：棱角分明的一块，上半长苔，水线一圈湿黑。"""
    if rng.random() < .42:
        q = K.stone(rng, r * rng.uniform(1.2, 1.7), r * rng.uniform(.9, 1.2), r * rng.uniform(1.0, 1.4), n=2, corner=.42, rough=.08, cuts=1)
    else:
        q = K.lathe([(.50, 0), (.62, .30), (.58, .72), (.36, 1.02), (.002, 1.08)], 7, rng, .13)
        q.V = q.V * arr(r * rng.uniform(1.15, 1.6), r * rng.uniform(.85, 1.1), r * rng.uniform(.9, 1.15)) + arr(0, 0, r * .10) * (q.V[:, :1] * rng.normal(0, 1.6) + q.V[:, 1:2] * rng.normal(0, 1.6))
    q.V[:, 2] -= q.V[:, 2].min()
    q = K.Piece(q.V, [f for f in q.F if np.mean([q.V[i][2] for i in f]) > .10 * np.ptp(q.V[:, 2])])
    h = q.V[:, 2] / np.ptp(q.V[:, 2])
    q = q.box_uv(rng).turn(0, 0, yaw).move(*p)
    c = mix(np.broadcast_to(pick(rng, ["#7F7A70", "#8C877D", "#706B62", "#96907F"], .05), (len(q.V), 3)), "#7F8D4A", np.clip((h - .55) * 2.2 + .5 * nz(q.V[:, 0], q.V[:, 1], 1.6, 25), 0, .75))
    if wl is not None:
        w = np.clip(1 - np.abs(q.V[:, 2] - wl) / .16, 0, 1) + (q.V[:, 2] < wl)
        c = c * (1 - .42 * np.clip(w, 0, 1))[:, None]
    A.paint(q, c, "rock")


def s_pond(gd):
    """湧玉池：溶岩石砌的岸、长满水草的池底、朱塗の橋通中岛（小鸟居、小社），北岸水源岩上的水屋神社，西岸有下到水边的石阶。"""
    rng = np.random.default_rng(1707)
    A = Asm()
    st = Style("s")
    pond, isl = shore(), isle()
    bed = lambda x, y: .10 + .20 * np.clip(.5 + 1.2 * nz(x, y, .22, 12), 0, 1)

    def weed(x, y):
        k = np.clip(.5 + 1.6 * nz(x, y * .6, .30, 13), 0, 1)
        return mix(mix("#77765F", "#4E7A34", k), "#7FA03E", np.clip(2.2 * (nz(x, y, .7, 14) - .05), 0, .7) * k)
    if FAR:
        region(A, pond, [isl], 9.0, lambda x, y: WZ + 0 * x, "rock", lambda x, y: np.tile(rgb("#5F9C90"), (len(x), 1)), .5)
    else:
        region(A, pond, [isl], 1.35, bed, "gravel", weed, .5)
    for P, sg in ((pond, 1), (isl, -1)):                                               # 岸壁：竖着的石面，前面压一圈溶岩块
        P = ccw(P)
        n = len(P)
        t = K.unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
        nrm = np.stack([-t[:, 1], t[:, 0]], 1) * sg                                    # 指向水里
        rows = [np.column_stack([P + nrm * o, np.full(n, z)]) for o, z in (((-.05, TS + .02), (.2, WZ - .1)) if FAR else ((-.05, TS + .02), (.10, TS - .10), (.16, WZ + .06), (.26, WZ - .16), (.34, .05)))]
        V = np.concatenate(rows)
        F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(len(rows) - 1) for j in range(n)]
        g = F[1]
        if np.dot(np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]])[:2], nrm[1]) < 0:
            F = [f[::-1] for f in F]
        if FAR:
            A.add(K.Piece(V, F), "#7B7A66", "rock", True)
            continue
        c = mix(np.broadcast_to(rgb("#7B776C"), (len(V), 3)), "#78864A", np.repeat([.6, .35, .15, .1, 0], n) * np.clip(.6 + nz(V[:, 0], V[:, 1], .8, 26), 0, 1.2)) * np.repeat([1.05, 1.0, .7, .55, .55], n)[:, None]
        A.paint(K.Piece(V, F).box_uv(rng), c, "rock", True)
        if FAR:
            continue
        arc = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T))]
        at_ = lambda s: np.array([np.interp(s % arc[-1], arc, np.r_[P[:, k], P[0, k]]) for k in (0, 1)])
        gate = lambda c, m: abs(c[1] - BRIDGE[2]) < m and (c[0] < 17 or 21.0 < c[0] < 23.8 or c[0] > 27.2) or c[0] < 18.8 and abs(c[1] - 23.4) < m + .3        # 桥头、水边石阶留空
        m = int(arc[-1] / (1.22 if sg > 0 else 1.05))
        for i in range(m):
            s = arc[-1] * (i + rng.uniform(-.2, .2)) / m
            c, j = at_(s), int(np.searchsorted(arc, s % arc[-1]) - 1) % n
            c = c + nrm[j] * rng.uniform(-.02, .20)
            if not gate(c, 1.25):
                r = rng.uniform(.46, .84) * (.85 if sg < 0 else 1)
                lava(A, rng, (*c, TS - .46 + rng.uniform(-.12, .06)), r, math.atan2(t[j][1], t[j][0]) + rng.normal(0, .25))
        k = 26 if sg > 0 else 8                                                     # 岸石连成一圈矮碰撞
        for i in range(k):
            p, q = at_(arc[-1] * i / k), at_(arc[-1] * (i + 1) / k - 1e-6)
            c = (p + q) / 2
            if not gate(c, 2.2):
                solid(A, "s_bank%d_%d" % (sg > 0, i), (*c, TS - .45), (math.dist(p, q), .62, 1.5), math.atan2(*(q - p)[::-1]))
    if not FAR:
        for x, y, r in ((20.4, 5.2, .80), (21.4, 4.6, .5), (28.4, 19.6, .9), (27.4, 20.4, .5), (22.2, 27.4, .7), (24.6, 30.4, .8), (25.8, 29.8, .55), (20.2, 18.0, .6)):         # 池中石
            lava(A, rng, (x, y, .06), r, rng.uniform(0, 6), WZ)
            solid(A, "s_rock%d" % int(x * 10), (x, y, .5), (r * 1.3, r, 1.3))
        PL = SH.Plant()
        cols = ["#4F8C35", "#69A33E", "#3F7430", "#86B44A"]
        for _ in range(105):                                                         # 梅花藻：顺水伏着的长草
            x, y = rng.uniform(15.5, 31), rng.uniform(1.5, 31.5)
            if not inside(pond, np.array([x]), np.array([y]))[0] or np.hypot((x - ISLE[0]) / 3.6, (y - ISLE[1]) / 3.2) < 1 or nz(x, y * .6, .30, 13) < -.05:
                continue
            for _ in range(6):
                a, L = -pi / 2 + rng.normal(0, .35), rng.uniform(.7, 1.3)
                e, s = arr(cos(a), sin(a), 0), arr(-sin(a), cos(a), 0) * rng.uniform(.018, .034)
                p = arr(x + rng.normal(0, .28), y + rng.normal(0, .28), .22)
                c = [p, p + e * L * .45 + (0, 0, .24), p + e * L + (0, 0, .30)]
                PL.put([c[0] - s * .6, c[0] + s * .6, c[1] + s, c[2], c[1] - s], [(0, 1, 2, 3, 4)], K.to_lin(cols[int(rng.integers(4))]) * np.array([[.6], [.6], [1], [1.15], [1]]), arr(0, 0, 1.0), .15, np.array([0, 0, .5, 1, .5]) * .06)
        PL.done("S_Weeds", COLL)
    # 桥、中岛
    x0, x1, y, rise = BRIDGE
    arched(A, rng, "s_bridge", x0, x1, y, 1.7, rise, TS + .05, st)
    arched(A, rng, "s_bridge2", 27.7, 31.6, y, 1.5, .22, TS + .05, st)
    myojin(A, rng, "s_isle_t", (ISLE[0] + .2, ISLE[1] + .35, TS), 2.9, 2.0, .10, st.red, INK, lean=.03, over=1.55, rise=.03, n=10)
    with A.at((ISLE[0] + .2, ISLE[1] + 1.65, TS)):                                    # 厳島神社：一间小社
        hokora(A, rng, st, "s_isle_s", .85, .62, .5)
    with A.at((23.6, 34.2, TS)):                                                      # 水屋神社：坐在水源的溶岩上
        for x, yy, r in ((-2.4, -1.3, .9), (-1.3, -1.9, .75), (-.2, -2.2, .8), (.9, -2.0, .7), (1.9, -1.6, .9), (2.7, -.9, .8), (-.8, -2.7, .55), (.5, -2.8, .6)) if not FAR else ():
            lava(A, rng, (x, yy, -.55), r, rng.uniform(0, 6))
        solid(A, "s_mizuya_r", (0, -1.6, .1), (5.4, 1.4, 1.4))
        hokora(A, rng, st, "s_mizuya", 1.9, 1.35, .9)
        if not FAR:                                                                 # 竹筒引水
            A.add(K.tube([(1.5, -1.5, .55), (1.62, -2.6, .42)], .045, 7, rng), "#A9B45C", "wood", True)
            A.add(K.tube([(1.62, -2.6, .40), (1.63, -2.72, .2), (1.63, -2.76, WZ - TS)], [.022, .018, .03], 6, caps=False), "#DCF0F4", "water", True)
    with A.at((17.0, 23.4, 0), yaw=pi / 2):                                            # 下到水边的石阶（禊所）：沿 +X 往下
        stairs(A, rng, "s_misogi", -1.1, 1.1, -2.1, .35, .14, TS + .02, 5, cheek=.26, col=MOSSY, size=2.4)
    carved_stone(A, rng, "s_pondstone", (14.2, 5.0, TS), 2.0, .42, "湧玉池", yaw=-.35)
    ob = A.put("S_Pond", [gd], occ=.9, strength=.7)
    if not FAR:
        g = K.Geo()
        v, f = region(Asm(), ccw(pond), [isl], 2.6, lambda x, y: 0 * x, "moss", lawn, .8)
        g.add(K.Piece(np.column_stack([v, 0 * v[:, 0]]), f, None, v[[k for t in f for k in t]]), K.to_lin("#5FA08C"), 0, True)
        w = g.to_object("WATER_wakutama", COLL, [mat_water()])
        w.location, w["depth"], w["tint"], w["flow"] = (0, 0, WZ), .62, "#5FA08C", 0
        bpy.context.view_layer.update()
    return ob


def hokora(A, rng, st, tag, w, d, front):
    """池边小社：朱身、青绿窗、铜绿两坡顶。朝 −Y。"""
    h, yr = 1.9, .1
    stone(A, rng, (0, 0, .10), (w * 2 + .5, d * 2 + .6, .5), GRANITE)
    fr, bk = kirizuma(A, rng, st, "tin", w + .55, [(0, d + front + yr, h + .30, front), (pi, d + .6, h + .42, .5)], yr, h + 1.55, .10, .66, seed=161, step=.22, sz=(.05, .06), tin=.28, drops=False, th=.24, nu=8, rkw=dict(w=.22, h=.18, seals=0, ends=w > 1.2), ns=1)
    roof = lambda y: (fr.z(0, y - yr + fr.D) if y <= yr else bk.z(0, bk.D - (y - yr))) - .27 - .35
    for k in range(4):
        a, b = (w, d) if k % 2 == 0 else (d, w)
        with A.at((0, 0, .35), yaw=k * pi / 2):
            if k % 2 == 0:
                panel(A, rng, -a, a, 0, roof(-d if k == 0 else d), st.red, d=b, step=1.2)
            else:
                sg = 1 if k == 1 else -1
                panel(A, rng, -a, a, 0, h - .1, st.red, d=b, step=1.2)
                panel(A, rng, -a, a, h - .12, h + 1.2, st.red, d=b, step=.35, top=lambda u: np.array([roof(sg * float(q)) for q in np.ravel(u)]).reshape(np.shape(u)))
            beam(A, rng, (-a, -b, 0), (-a, -b, h - .1), .14, .14, st.red, up=(0, -1, 0), big=.1)
            for z in (.1, h * .52, h - .16):
                beam(A, rng, (-a - .08, -b - .03, z), (a + .08, -b - .03, z), .10, .13, st.red)
            if k == 0:
                for q0, q1 in ((-w * .42, -.01), (.01, w * .42)):
                    grille(A, rng, q0, q1, .2, h * .90, -b - .02, 2, 5, INK, st.deep[0], INK, .07, .035, .04, stud=True)
            if w > 1.2 and k in (0, 1, 3):
                for s in (-1, 1) if k == 0 else (0,):
                    c = s * w * .72
                    renji(A, rng, c - .36, c + .36, h * .58, h * .86, -b - .02, .10)
    solid(A, tag, (0, 0, 1.3), (2 * w + .4, 2 * d + .4, 2.8))


def s_plants(gd):
    if FAR:
        return
    rng = np.random.default_rng(1708)
    A = Asm()
    S = [(s * x, y, .74, r, h) for s in (-1, 1) for x, y, r, h in ((6.6, -45.0, .75, .85), (6.6, -40.6, .95, 1.05), (6.8, -34.4, .9, 1.0), (8.2, -29.4, .8, .9))]
    S += [(12.6, 5.6, TS, .95, 1.1), (14.2, 28.8, TS, 1.0, 1.2), (28.8, 34.4, TS, 1.1, 1.2), (19.6, 34.6, TS, 1.0, 1.1), (-17.2, -8.4, TS, 1.0, 1.15), (17.6, -8.4, TS, 1.0, 1.15), (26.6, 8.6, TS, .5, .55)]
    bushes(rng, A, S)
    for i, (x, y, z, r, h) in enumerate(S):
        solid(A, "s_bush%d" % i, (x, y, z + h * .4), (r * 1.35, r * 1.35, h * .8))
    A.put("S_Plants", [gd], occ=.6, strength=.7)


def sengen_s():
    gd = None
    todo = dict(ground=s_ground, approach=s_approach, gate=s_gate, haiden=s_haiden, honden=s_honden, office=s_office, pond=s_pond, plants=s_plants)
    for k, fn in todo.items():
        if not PART or k in PART:
            ob = fn(gd) if k != "ground" else fn()
            gd = ob if k == "ground" else gd
    if FAR or PART and "marks" not in PART:
        return
    rng = np.random.default_rng(1709)
    z = lambda x, y: .72 if -46 < y < -28.2 and 4.9 < abs(x) < 9.4 else 0.0 if y < SA[1] else TM if y < SB[1] else float(z_s(np.float64(x), np.float64(y)))
    C = [(s * x, y) for s in (-1, 1) for x, y in ((7.8, -42.2), (8.0, -35.6), (12.6, -44.5), (13.4, -37.0), (12.4, -30.4), (18.6, -41.0), (19.4, -33.4), (17.4, -25.6), (25.0, -26.4), (24.0, -37.8), (30.6, -31.8))]
    C += [(-9.6, -1.6), (-12.8, 3.6), (13.6, 1.4), (13.2, -5.2), (20.6, -5.8), (27.6, -6.6), (14.2, 14.6), (13.6, 20.0), (32.6, 20.0), (-18.4, -3.6), (-28.4, -6.4), (12.6, 33.6)]
    trees([(x, y, z(x, y)) for x, y in C], "sakura", rng, (6.5, 9.0), "s", [(-10.6, 10.6, 5, 36)])
    S = [(x + rng.uniform(-.8, .8), y + rng.uniform(-.7, .7)) for y in (38.6, 42.4) for x in np.arange(-31, 32, 5.2)] + [(-31, 18), (-26, 21.5), (-18, 24), (-15.4, 30), (-22, 31), (-30, 28), (-29.4, 35), (33.6, 30), (33.6, 3)]
    trees([(x, y, z(x, y)) for x, y in S], "oak", rng, (13, 18), "s_oak", [(20.4, 26.8, 31, 37)])
    trees([(x, y, z(x, y)) for x, y in ((-17.5, 36.4), (16.6, 37.6), (30.8, 36.4))], "spruce", rng, (22, 27), "s_sp")
    folk([(-1.2, -41, .04, pi, "visitor"), (-.3, -41.5, .04, pi, "visitor"), (2.6, -23.6, .03, 2.4, "photo"), (0, S_HAI - 9.6, TS + .04, pi, "pray"), (.9, S_HAI - 9.7, TS + .04, pi, "pray"), (-3.4, -.2, TS, pi - .5, "visitor"), (8.0, .6, TS, pi / 2, "wash"), (13.0, 12.6, TS, pi / 2, "visitor"), (18.9, BRIDGE[2] + .35, TS + 1.22, 0, "photo"),
          (15.2, 23.0, TS, pi / 2, "visitor"), (5.0, S_HAI - 5.2, TS + 1.0, 0, "priest"), (-17.6, 6.0, TS, pi / 2, "miko")], "s")


# ============================================================================ 入口
PACKS = {"sengen_n": 160000, "sengen_n_far": 3000, "sengen_s": 160000, "sengen_s_far": 3000}


def main():
    global M, FAR, COLL, HOST
    names = K.argv() or list(PACKS)
    K.stage(floor="grass" if SHOT else None)
    M = PG.M = SH.M = Mats()
    if names == ["tex"]:
        return
    over = False
    for n in names:
        FAR = n.endswith("_far")
        COLL = K.ensure_coll("AST_M13_" + n)
        if FAR:
            HOST = PG.Asm()
        globals()[n.replace("_far", "")]()
        if FAR:
            ob = HOST.g.to_object("".join(q.capitalize() + "_" for q in n.split("_")[:2]) + "far", COLL, M.list, sharp=34)
            shade(ob, 1.2, .35, False, [])
        obs = [o for o in COLL.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_"))]
        print("【%s】建成 %d 三角，%d 个物体" % (n, sum(K.tris_of(o) for o in obs), len(obs)), flush=True)
        if not PART:
            X.export(n, COLL)
            st = dedupe(n)
            print("【%s】三角 %d / %d，bin %.2f MB" % (n, st["tris"], PACKS[n], st["bytes"] / 1e6), flush=True)
            over = over or st["tris"] > PACKS[n] or st["bytes"] > 5e6
        if SHOT:
            shots(n)
        for ob in list(COLL.objects):
            bpy.data.objects.remove(ob)
    if over:
        raise SystemExit("有包超限：看上面的三角数和 bin 大小")


def shots(n):
    """检查图：同一套光；按 MARK_tree 立几棵简树，MARK_folk 立 1.65 m 的人形，看比例用。"""
    tmp = K.ensure_coll("STAGE_Props")
    g = K.Geo()
    rng = np.random.default_rng(5)
    bare = os.environ.get("M13_BARE")
    for ob in COLL.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
        elif ob.name.startswith("MARK_tree") and not bare and not FAR:
            x, y, z = ob.location
            h = ob["h"]
            r = 1.05 if "goshin" in ob.name else .024 * h
            if ob["kind"] == "sakura":
                g.add(K.tube([(x, y, z - .3), (x + .2, y, z + h * .45)], [.28, .20], 7), K.to_lin("#5E4A42"))
                for _ in range(7):
                    a, q = rng.uniform(0, TAU), rng.uniform(0, h * .36)
                    b = K.lathe([(.01, -.6), (.8, -.35), (1, .1), (.6, .5), (.01, .62)], 7, rng, .12).size(h * .26)
                    g.add(b.move(x + q * cos(a), y + q * sin(a), z + h * rng.uniform(.55, .85)), K.to_lin("#F0C3CC") * rng.uniform(.85, 1.1), 0, True)
                continue
            g.add(K.tube([(x, y, z - .3), (x, y, z + h * .5), (x, y, z + h * .97)], [r, r * .62, .05], 8), K.to_lin("#7A5B48"), 0, True)
            for i in range(5):
                b = (.42 + .115 * i) if ob["kind"] == "spruce" else (.35 + .1 * i)
                w = (.115 - .018 * i) * h
                g.add(K.lathe([(.02, .16 * h), (w * .55, .06 * h), (w, -.02 * h), (w * .5, .0), (.02, .02 * h)][::-1], 9, rng, .10).move(x, y, z + h * b), K.to_lin("#3E6B34") * rng.uniform(.8, 1.15), 0, True)
        elif ob.name.startswith("MARK_folk") and not FAR:
            x, y, z = ob.location
            g.add(K.lathe([(.20, 0), (.24, .6), (.20, 1.2), (.24, 1.36), (.08, 1.42)], 8).move(x, y, z), K.to_lin(["#E9E2D2", "#5F87A8", "#C98A52"][int(rng.integers(3))]), 0, True)
            g.add(K.lathe([(.01, 1.40), (.11, 1.46), (.12, 1.56), (.01, 1.66)], 8).move(x, y, z), K.to_lin("#4A3A32"), 0, True)
    if g.n:
        m = PG.mat_vcol("MAT_STAGE_Prop")
        g.to_object("STAGE_Props", tmp, [m])
    only = os.environ.get("M5_VIEWS", "").split(",") if os.environ.get("M5_VIEWS") else None
    for name, eye, look, lens, res in VIEWS[n]:
        if only is None or name in only:
            K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, name)), eye, look, lens, res, samples=int(os.environ.get("M13_SAMPLES", 12)))
    for o in list(tmp.objects):
        bpy.data.objects.remove(o)


VIEWS = {
    "sengen_n": [("top", (-46, -62, 62), (0, 4, 0), 32, (1300, 1000)), ("approach", (-1.2, -71, 1.65), (0, -20, 6.0), 28, (1200, 900)), ("torii", (-1.0, -44, 1.65), (0, -18, 8.4), 26, (1000, 1000)), ("torii34", (-15, -34, 4.5), (1, -19, 8.0), 28, (1000, 1000)), ("boots", (2.0, -26.5, 2.2), (6.5, -20, 2.6), 28, (1000, 900)),
                 ("gate", (-3.0, -19.5, 2.2), (0.6, -6, 5.0), 24, (1200, 900)), ("gate_in", (0.4, -10.8, 3.1), (4, -2, 4.4), 22, (1100, 900)), ("stage", (-4.6, -1.6, 3.15), (0.4, 8, 6.4), 22, (1100, 1000)), ("font", (-7.2, -3.0, 3.15), (-15.4, 3.2, 4.8), 26, (1200, 1000)), ("dragon", (-12.6, 0.2, 3.3), (-15.8, 3.2, 3.1), 40, (1000, 800)),
                 ("haiden", (-5.4, 13.6, 3.2), (0.8, 27, 6.2), 22, (1300, 950)), ("kohai", (-1.9, 16.6, 3.15), (0.3, 21.5, 6.3), 26, (1000, 1100)), ("side", (27, 14, 9), (4, 32, 5.5), 28, (1300, 900)), ("honden", (16, 58, 13), (0, 40, 5.0), 28, (1300, 900)), ("west", (13.4, 35.4, 3.15), (18.4, 44, 3.8), 26, (1200, 900)), ("trail", (21.6, 37.4, 3.15), (24.8, 45, 3.6), 28, (1100, 900)),
                 ("bridge", (-9.5, -35.0, 1.9), (0, -28.5, .6), 26, (1200, 800)), ("front", (0, -40, 9), (0, 10, 7), 34, (1300, 900))],
    "sengen_s": [("top", (-48, -54, 58), (2, 0, 0), 32, (1300, 1000)), ("approach", (-1.4, -53.5, 1.65), (0, -10, 6.0), 26, (1200, 900)), ("romon", (-6.5, -24.5, 1.65), (0.4, -10.5, 5.6), 24, (1200, 950)), ("romon_n", (-2.6, -15.6, 2.4), (0.8, -10.4, 6.6), 22, (1000, 1000)), ("haiden", (-7.6, -5.6, 2.95), (1.2, 8, 5.0), 24, (1300, 900)), ("kohai", (-1.6, -2.8, 2.95), (0.6, 4, 4.8), 24, (1100, 1000)),
                 ("honden", (-19.5, 13.5, 6.5), (0, 24.6, 8.0), 34, (1300, 1000)), ("honden_e", (15.2, 17.5, 2.9), (0, 25, 8.6), 26, (1200, 1000)), ("honden_b", (-15, 44, 12), (0, 24, 7.6), 32, (1200, 950)), ("pond", (14.0, -1.6, 2.95), (24, 16, 0.8), 24, (1300, 850)), ("bridge", (15.2, 3.0, 2.95), (22, 11.5, 1.4), 28, (1200, 850)), ("mizuya", (17.5, 21.5, 2.9), (23.5, 32.0, 2.4), 32, (1200, 850)),
                 ("office", (-10.6, 1.0, 2.95), (-24, 10, 3.6), 26, (1200, 850)), ("front", (0, -46, 9), (0, 6, 6.5), 34, (1300, 900)), ("side", (-34, -8, 14), (0, 12, 5), 28, (1300, 900)), ("gate_b", (3.4, -1.0, 2.95), (-1.0, -11, 5.0), 24, (1200, 900))],
}
VIEWS["sengen_n_far"] = [("near", (-46, -62, 62), (0, 4, 0), 32, (1000, 800)), ("dist", (-70, -170, 34), (0, 0, 6), 50, (1100, 700)), ("front", (0, -40, 9), (0, 10, 7), 34, (1000, 700))]
VIEWS["sengen_s_far"] = [("near", (-48, -54, 58), (2, 0, 0), 32, (1000, 800)), ("dist", (-80, -150, 34), (0, 0, 6), 50, (1100, 700)), ("side", (-34, -8, 14), (0, 12, 5), 28, (1000, 700))]


def tally():
    """M13_COUNT=1：按小件统计三角数（不含它调用的别的小件），找谁费面。"""
    mod, stack, out = globals(), [], {}

    def wrap(name, fn):
        def go(*a, **k):
            A = next((v for v in a if isinstance(v, SH.Asm)), None)
            if A is None:
                return fn(*a, **k)
            t0 = A.g.tris
            stack.append(0)
            r = fn(*a, **k)
            d = A.g.tris - t0
            own = d - stack.pop()
            if stack:
                stack[-1] += d
            c = out.setdefault(name, [0, 0])
            c[0] += own
            c[1] += 1
            return r
        return go
    for n in "stone cube beam post cut disc crest rods quad grille renji panel plinth curls masu arm frog gegyo text plaque sheet rim verge raft battens hipbar covering eave_work finial ridge irimoya kirizuma rail stairs toro straw_rope tree_rope ground dressed bushes lintel myojin tamagaki sukibei carved_stone zuijin dragon karahafu miya picket lava arched hokora region nails boards baku toro hang_lamp".split():
        if n in mod and n not in ("cut",):
            mod[n] = wrap(n, mod[n])
    for n in "bar soffit ring_beam rope shide slabs pave".split():
        setattr(PG, n, wrap("PG." + n, getattr(PG, n)))
    return out


if __name__ == "__main__":
    if os.environ.get("M13_COUNT"):
        T_ = tally()
        put0 = Asm.put

        def put1(self, name, *a, **k):                                             # 每个物体各报一份，远景只在最后报总数
            if FAR:
                return None
            print("     %s：" % name, "  ".join("%s %d/%d" % (q, *v) for q, v in sorted(T_.items(), key=lambda q: -q[1][0])[:16]))
            T_.clear()
            return put0(self, name, *a, **k)
        Asm.put = put1
        try:
            main()
        finally:
            print("  ".join("%s %d/%d" % (k, *v) for k, v in sorted(T_.items(), key=lambda q: -q[1][0])))
    else:
        main()
