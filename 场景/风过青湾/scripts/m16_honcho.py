"""《风过青湾》M16 富士吉田本町通：昭和商店街的店面和街道件，加上街口的金鸟居。

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    $BL -b -t 3 --factory-startup --python-exit-code 1 --python m16_honcho.py -- jhon jhon_far jhon_hd1 jhon_hd2 jhon_hd3 honcho honcho_far
    $BL … -- layout      # 排街：写 geo/honcho.json（房子的落点）和 roam/honcho.json（街道件的落点）
    $BL … -- rooms       # 门窗、户型、墙外的东西写进 roam/rooms.json（只动 Hon 开头的几条）。重跑 m7_openings.py 以后要再跑这一步
    $BL … -- check       # 照真实落点把整条街拼出来，数一遍重叠、压路、穿房子
    M16_ONLY=HonA,Lamp 只建几件（不导出）；M16_SHOT=<目录> 出检查图；M16_VIEW=a,n 挑机位；M4_REPAINT=<贴图名> 重画贴图。

店面 HonA … HonL 十二间，和 m5_town 的 ShopA 一样用：正面朝 −Y，原点在占地正中的地面，墙身不出左右边线，两栋能挨着摆。
同一套代码出两档：HD=True 是近景（jhon_hd1–3，每包四间），False 是普通版（jhon）。jhon_far 是几十个面的剪影。屋檐、招牌、门窗的位置两档共用一份数字。
街道件（honcho）：同一套朝向，X 沿街、−Y 朝路心，原点在人行道面上。拱廊的原点在店面墙线上，柱子落在路缘里侧。
工具全部借 m8_shop（它又借 m5_town、m7_rooms）。贴图三张自己画：Sign 招牌、Print 灯箱和路牌、Tile 马赛克瓷砖；字用系统字体的轮廓铺成笔触，店名都是虚构的。

【查到的】金鳥居（fujiyoshida.net 官方观光页；国交省多言語解説 R1-00150）：高 9.88 m，柱内侧间距 7.9 m，笠木宽 13.4 m，柱径 0.88 m；1957 年再建，混凝土柱外包铜板，本町通南头、上吉田的入口。
  这里车道宽 11 m，柱子只能让到人行道上，所以间距放大到 15.2 m，高度和柱径照实物。
【按照片估的】路灯、拱廊、灯箱、门架路牌的尺寸，以照片里的人和车为尺。
"""
import glob
import importlib.util
import json
import math
import os
import sys
import tempfile
import unicodedata

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m8_shop", S + "/m8_shop.py")
Q = importlib.util.module_from_spec(spec)
sys.modules["m8_shop"] = Q
spec.loader.exec_module(Q)
K, T, R, X = Q.K, Q.T, Q.R, Q.X

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit, lerp, hexk, mixc = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit, Q.lerp, Q.hexk, Q.mixc
PRE, SIDES, HD, FAR = "TEX_M16_honcho_", (-1, 1), True, False
ONLY = [q for q in os.environ.get("M16_ONLY", "").split(",") if q]
SHOT = os.environ.get("M16_SHOT", "")
WEB = os.path.join(os.path.dirname(S), "网页预览", "public")
IRON, STEEL, CONC, BRASS = "#2E2C2C", "#A7ABA9", "#B8B3A6", "#C2A05C"

# ============================================================================ 字：系统字体的轮廓
_FONT, _GLY = {}, {}


def glyph(ch, face="got"):
    """一个字 → (顶点, 三角)，字心在原点，满格的字高约 1。"""
    if (ch, face) not in _GLY:
        if face not in _FONT:
            want = dict(got="角ゴシック W7", min="明朝 ProN", maru="丸ゴ ProN")[face]
            hit = [p for p in glob.glob("/System/Library/Fonts/*.ttc") if want in unicodedata.normalize("NFC", p)]
            _FONT[face] = bpy.data.fonts.load(hit[0])
        cu = bpy.data.curves.new("TMP_txt", "FONT")
        cu.body, cu.font, cu.size, cu.resolution_u, cu.offset = ch, _FONT[face], 1.0, 2, .012 if face == "min" else .004
        ob = bpy.data.objects.new("TMP_txt", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        me.calc_loop_triangles()
        V, F = np.array([v.co[:2] for v in me.vertices]).reshape(-1, 2), [tuple(t.vertices) for t in me.loop_triangles]
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        if ord(ch) > 0x2E80 and ch not in "ーっゃゅょッャュョ・":
            V = V - (V.min(0) + V.max(0)) / 2
        elif len(V):
            V = V - [(V[:, 0].min() + V[:, 0].max()) / 2, .34 if ord(ch) < 0x2E80 else .38]
        _GLY[ch, face] = (V * 1.06, F)
    return _GLY[ch, face]


def spread(text, cx, cy, h, gap=1.08, vert=False, wide=1.0):
    """一行字每个字心的位置。拉丁字母、数字按实际宽度排。"""
    if vert:
        return [(ch, cx, cy + ((len(text) - 1) / 2 - i) * h * gap) for i, ch in enumerate(text) if ch != " "]
    w = [(.58 if ord(c) < 0x2E80 else 1.0) * h * gap * wide for c in text]
    x, out = cx - sum(w) / 2, []
    for ch, q in zip(text, w):
        if ch != " ":
            out.append((ch, x + q / 2, cy))
        x += q
    return out


def fillmask(m, V, F, ss):
    """三角片填进超采样的遮罩。V 是像素坐标。"""
    P = V * ss
    for a, b, c in F:
        A, B, C = P[a], P[b], P[c]
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(A, B), C)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(A, B), C)).astype(int) + 1, m.shape[::-1])
        if x1 <= x0 or y1 <= y0:
            continue
        X_, Y_ = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        if abs(den) < 1e-9:
            continue
        u = ((B[1] - C[1]) * (X_ - C[0]) + (C[0] - B[0]) * (Y_ - C[1])) / den
        v = ((C[1] - A[1]) * (X_ - C[0]) + (A[0] - C[0]) * (Y_ - C[1])) / den
        m[y0:y1, x0:x1] |= (u >= -1e-3) & (v >= -1e-3) & (u + v <= 1.001)


# ============================================================================ 贴图：两张招牌图集，一格一块。画底用笔触，字铺在上面
def noise2(h, w, f, seed):
    y, x = np.mgrid[0:h, 0:w]
    return K.perlin(x * f / 100.0, y * f / 100.0, seed)


class Page:
    """一张图集：格子按像素排。cell(名, 宽, 高, 底色, 画底的函数, 字)。字 = [(文, 中心x, 中心y, 字高, 颜色, 字体, 竖排, 横向压扁)]，都按格子高 = 1 的坐标。"""

    def __init__(self, name, size):
        self.name, self.size, self.cells, self.at = name, size, {}, {}

    def cell(self, name, w, h, cols, deco=None, words=(), k=5, horiz=True):
        self.cells[name] = (w, h, cols, deco, words, k, horiz)

    def pack(self):
        x = y = row = 0
        for n, c in sorted(self.cells.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):
            if x + c[0] > self.size:
                x, y, row = 0, y + row, 0
            self.at[n] = (x, y, c[0], c[1])
            x, row = x + c[0], max(row, c[1])
        if y + row > self.size:
            raise ValueError("%s 放不下：%d" % (self.name, y + row))
        return y + row

    def uv(self, name, st):
        x, y, w, h = self.at[name]
        st = np.asarray(st, float)
        return np.stack([(x + 1.5 + st[..., 0] * (w - 3)) / self.size, (y + 1.5 + st[..., 1] * (h - 3)) / self.size], -1)

    def paint(self):
        N, gap, free, x, y, row = 1536, 40, {}, 20, 20, 0
        for n, c in sorted(self.cells.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):                   # 作画时格与格离得开，笔头出了格也不脏到邻居，画完再裁进图集
            if x + c[0] + 20 > N:
                x, y, row = 20, y + row + gap, 0
            free[n] = (x, y)
            x, row = x + c[0] + gap, max(row, c[1])
        assert y + row + 20 <= N, self.name
        p = K.Painter(PRE + self.name + "_raw", N, N / 100.0, "#CFC8B8", tile=False, seed=1601)               # 画布一米 = 100 像素
        r = np.random.default_rng(16)
        for n, (x, y) in free.items():
            w, h, cols, deco, _, k, horiz = self.cells[n]
            x0, y0, x1, y1 = (x - 14) / 100, (y - 4) / 100, (x + w + 14) / 100, (y + h + 4) / 100
            if not horiz:
                x0, y0, x1, y1 = x0 + .10, y0 - .10, x1 - .10, y1 + .10
            T.fill(p, x0, y0, x1, y1, cols, n=k, horiz=horiz, over=1.0, jit=.014, grain=.05)
            base = K.srgb(cols[0])
            for _i in range(int(w * h / 900)):                                                              # 晒褪、擦痕
                T.at(p, [(r.uniform(x0 + .05, x1 - .05), r.uniform(y0 + .04, y1 - .04))], min(.5, (x1 - x0) * .2) * r.uniform(.4, 1), r.uniform(.02, .06), "#%02X%02X%02X" % tuple(int(255 * v) for v in np.clip(base * r.uniform(.90, 1.10), 0, 1)), 0 if horiz else pi / 2, "dry")
            if deco:
                deco(p, r, x / 100, y / 100, w / 100, h / 100)
        raw = [R.pixels(im).copy() for im in p.render(samples=16, save=False)]
        pages = [np.ones((self.size, self.size, 4), np.float32) for _ in raw]
        for n, (x, y, w, h) in self.at.items():
            u, v = free[n]
            for pg, im in zip(pages, raw):
                pg[y:y + h, x:x + w] = im[v:v + h, u:u + w]
        ss = 3
        for n, (x, y, w, h) in self.at.items():
            for text, cx, cy, hh, col, face, vert, wide in self.cells[n][4]:
                m = np.zeros((h * ss, w * ss), bool)
                for ch, gx, gy in spread(text, cx, cy, hh, 1.10, vert, wide):
                    V, F = glyph(ch, face)
                    fillmask(m, (V * [hh * wide, hh] + [gx, gy]) * h, F, ss)
                a = m.reshape(h, ss, w, ss).mean((1, 3))
                n1, n2 = noise2(h, w, 9, 5), noise2(h, w, 2.2, 8)
                a = np.clip((a + .16 * n1 * (a > .02) * (a < .98) - .10) / .80, 0, 1) * np.clip(1.02 - .30 * np.clip(n2 - .22, 0, 1), 0, 1)       # 笔锋的毛边、掉漆
                ink = K.srgb(col) * (1 + .05 * n1[..., None])
                s = np.s_[y:y + h, x:x + w]
                pages[0][s][..., :3] = pages[0][s][..., :3] * (1 - a[..., None]) + np.clip(ink, 0, 1) * a[..., None]
                pages[1][s][..., :3] = pages[1][s][..., :3] * (1 - a[..., None] * .7) + (.5 + .12 * n1[..., None]) * a[..., None] * .7
        return R.store(PRE + self.name, pages)

    def tex(self):
        return K.tex(PRE + self.name, self.paint)


SIGN, PRINT = Page("Sign", 1024), Page("Print", 1024)


def edge(col, d=.035, w=.018):
    """格子四周一圈细边。"""
    def go(p, r, x, y, W, H):
        for q in (y + d, y + H - d):
            T.at(p, [(x + W / 2, q)], W - 2 * d, w, col, 0, da=0.0, flip=False)
        for q in (x + d, x + W - d):
            T.at(p, [(q, y + H / 2)], H - 2 * d, w, col, pi / 2, da=0.0, flip=False)
    return go


def both(*fs):
    return lambda *a: [f(*a) for f in fs if f] and None


def fuji(cx, cy, w, h, body, snow="#F6F2E6"):
    def go(p, r, x, y, W, H):
        for k in range(12):
            q = (k + .5) / 12
            T.at(p, [(x + cx * H, y + (cy + q * h) * H)], ((1 - q) ** 1.25 + .12) * w * H, h * H / 12 * 1.6, snow if q > .64 else body, 0, da=0.0, flip=False)
    return go


def cup(cx, cy, d, col):
    def go(p, r, x, y, W, H):
        for k in range(5):
            T.at(p, [(x + cx * H, y + (cy - k * d * .09) * H)], d * H * (1 - .05 * k * k * .5), d * H * .12, col, 0, da=0.0)
        T.at(p, [(x + (cx + d * .62) * H, y + (cy - .12 * d) * H)], d * .30 * H, d * .10 * H, col, pi / 2)
        for dx in (-.2, .1):
            T.at(p, [(x + (cx + dx * d) * H, y + (cy + d * .42) * H)], d * .5 * H, d * .08 * H, col, pi / 2 + .25, "leaf")
    return go


def stripes(cols, n, vert=True):
    def go(p, r, x, y, W, H):
        for i in range(n):
            w = (W if vert else H) / n
            c = (x + (i + .5) * w, y + H / 2) if vert else (x + W / 2, y + (i + .5) * w)
            T.at(p, [c], (H if vert else W) * 1.0, w * 1.12, cols[i % len(cols)], pi / 2 if vert else 0, da=0.0, flip=bool(i % 2))
    return go


def dots(pts, d, col, brush="dab"):
    return lambda p, r, x, y, W, H: T.at(p, [(x + a * H, y + b * H) for a, b in pts], d * H, d * H, col, 0, brush, da=.4) and None


W_ = "#F4EEDC"
# 横招牌 480×80（宽 : 高 = 6）
_b = lambda n, cols, text, col, face="got", h=.62, wide=1.0, deco=None, cx=3.0, sub=None: SIGN.cell("b_" + n, 480, 80, cols, deco, [(text, cx, .50 if not sub else .60, h, col, face, False, wide)] + ([(sub, cx, .17, .19, col, "got", False, 1.0)] if sub else []))
_b("A", ["#E9DFC4", "#E4D9BB", "#EEE5CD"], "月見堂時計店", "#3A3330", "min", .66, 1.12, edge("#8A6A3E"))
_b("B", ["#D9707E", "#D2667A", "#E07E8B"], "美容室すみれ", W_, "maru", .60, 1.1, edge(W_, .05, .02))
_b("C", ["#5A4434", "#513C2E", "#644C3A"], "織物 山辺屋", "#EBD9A8", "min", .68, 1.15, edge("#C2A05C"))
_b("D", ["#C9C6B8", "#C2BFB0", "#D2CEBF"], "荒物 金物 マルトミ", "#A83A2C", "got", .50, 1.0)
_b("E", ["#7A3B2E", "#713428", "#864436"], "喫茶 ロマン", "#F3D98E", "maru", .58, 1.08, both(edge("#D9A95A"), cup(.55, .55, .42, "#F3D98E"), cup(5.25, .55, .42, "#F3D98E")), 2.95)
_b("F", ["#EDE7D6", "#E7E0CC", "#F2EDDE"], "湖月写真館", "#2F4A66", "min", .68, 1.22, edge("#2F4A66", .05, .014))
_b("G", ["#F0E6C8", "#EADFBC", "#F4ECD4"], "地酒 食料品 大和屋酒店", "#9C2F26", "got", .50, .90, both(edge("#9C2F26", .04, .03)))
_b("H", ["#A9B4AE", "#A1ACA7", "#B3BDB6"], "洋品のハナブサ", "#5C6E74", "maru", .58, 1.05)
_b("I", ["#F3F2E8", "#ECEBDF", "#F7F6EE"], "本町薬局", "#2F7D55", "got", .68, 1.25, both(edge("#2F7D55", .05, .03)))
_b("J", ["#39617F", "#325877", "#426B89"], "靴とカバン フジヤ", W_, "got", .56, 1.02, edge("#F1D27E", .05, .02))
_b("K", ["#6B4C36", "#61442F", "#755540"], "御菓子司 松風堂", W_, "min", .57, 1.06, edge("#C9A256"))
_b("L", ["#E8ECE6", "#E2E7E0", "#EEF1EA"], "理容サトウ", "#2F5A8C", "got", .64, 1.15, stripes(["#C9402E", "#F4F0E4", "#2F5A8C", "#F4F0E4"], 1) and both(lambda p, r, x, y, W, H: [T.at(p, [(x + q, y + H / 2)], H * 1.0, .10, c, pi / 2 + .5, da=0.0) for q0 in (.25, W - .55) for q, c in ((q0, "#C9402E"), (q0 + .15, "#2F5A8C"), (q0 + .30, "#C9402E"))] and None))
# 竖招牌 72×240（高 : 宽 = 3.33）
_v = lambda n, cols, text, col, face="got", h=.20, deco=None, cy=.5: SIGN.cell("v_" + n, 72, 240, cols, deco, [(text, .15, cy, h, col, face, True, 1.0)], 6, False)
_v("A", ["#2F4F6B", "#294761", "#375977"], "時計店", W_, "min", .235, both(edge("#E5C878", .04, .02), dots([(.15, .88)], .13, "#F1E6C4")), .43)
_v("B", ["#F6EFE2", "#F1E8D6"], "パーマ", "#C9566A", "maru", .22, stripes(["#D9707E"], 1) and edge("#C9566A", .05, .03))
_v("C", ["#33485F", "#2D4056", "#3C536B"], "甲斐絹", "#EBD9A8", "min", .235, edge("#EBD9A8", .05, .014))
_v("D", ["#D8A93C", "#D09F32", "#E0B44C"], "金物工具", "#2E2A28", "got", .205)
_v("E", ["#8C3A30", "#823429", "#97443A"], "喫茶", "#F6E3A6", "maru", .25, both(edge("#F6E3A6", .05, .018), cup(.145, .80, .16, "#F6E3A6")), .36)
_v("F", ["#EDE7D6", "#E7E0CC"], "写真館", "#2F4A66", "min", .235, both(edge("#2F4A66", .05, .018)))
_v("G", ["#B5432F", "#AB3C29", "#C04E39"], "地酒", W_, "min", .27, both(edge(W_, .05, .018)))
_v("H", ["#8FA3A6", "#889C9F"], "洋品店", "#E6E3D6", "maru", .23)
_v("I", ["#2F7D55", "#2A744E", "#37885E"], "くすり", W_, "maru", .23, both(edge(W_, .05, .018), lambda p, r, x, y, W, H: [T.at(p, [(x + .36, y + 2.12)], .30, .10, W_, a, da=0.0) for a in (0, pi / 2)] and None), .40)
_v("J", ["#D9A441", "#D19B37", "#E0AE50"], "くつ", "#3A2E28", "maru", .27, edge("#3A2E28", .05, .018))
_v("K", ["#EADFC6", "#E4D8BB"], "和菓子", "#6A3A2C", "min", .235, both(edge("#6A3A2C", .05, .018)))
_v("L", ["#F2F1EA", "#ECEBE2"], "理容", "#2F5A8C", "got", .26, both(lambda p, r, x, y, W, H: stripes(["#C9402E", "#F4F0E4", "#2F5A8C", "#F4F0E4"], 8, False)(p, r, x, y + H * .78, W, H * .20)), .38)


def dial(p, r, x, y, W, H):
    """大钟的钟面：米白底、黑圈、十二道刻度、两根针（十点十分）。"""
    c = (x + W / 2, y + H / 2)
    for d, col in ((1.0, "#3A3633"), (.93, "#F6F0DE"), (.90, "#F2EBD6")):
        T.at(p, [c], W * d, W * d, col, 0, "dab", flip=False)
    for i in range(60):
        t = i * TAU / 60
        big = i % 5 == 0
        T.at(p, [(c[0] + cos(t) * W * .405, c[1] + sin(t) * W * .405)], W * (.075 if big else .025), W * (.022 if big else .008), "#3A3633", t, da=0.0)
    for t, L, w in ((pi / 2 + 1.05, .25, .036), (pi / 2 - 1.05, .36, .026)):
        T.at(p, [(c[0] + cos(t) * W * L * .42, c[1] + sin(t) * W * L * .42)], W * L * 1.1, W * w, "#2C2A29", t, da=0.0)
    T.at(p, [c], W * .06, W * .06, "#9C2F26", 0, "dab")


SIGN.cell("dial", 200, 200, ["#E9E2CC", "#E4DCC4"], dial, [("月見堂", .5, .30, .085, "#6A4A34", "min", False, 1.0)])
BLUE = ["#2F5F9A", "#2A5890", "#3667A3"]
SIGN.cell("route", 320, 200, BLUE, both(edge("#F1F0E6", .05, .022), lambda p, r, x, y, W, H: [T.at(p, [(x + .55, y + 1.02)], 1.15, .12, "#F4F3EA", pi / 2, da=0.0), T.at(p, [(x + .47, y + 1.55)], .34, .11, "#F4F3EA", pi / 4, da=0.0, flip=False), T.at(p, [(x + .63, y + 1.55)], .34, .11, "#F4F3EA", -pi / 4, da=0.0, flip=False),
          T.at(p, [(x + .86, y + .72)], .66, .11, "#F4F3EA", 0, da=0.0), T.at(p, [(x + 1.12, y + .79)], .30, .10, "#F4F3EA", -pi / 4, da=0.0, flip=False), T.at(p, [(x + 1.12, y + .65)], .30, .10, "#F4F3EA", pi / 4, da=0.0, flip=False)] and None),
          [("富士山", 1.02, .76, .20, "#F6F4EA", "got", False, 1.0), ("河口湖", 1.16, .40, .165, "#F6F4EA", "got", False, 1.0), ("Lake Kawaguchi", 1.13, .24, .072, "#F6F4EA", "got", False, 1.0), ("139", .27, .23, .13, "#F6F4EA", "got", False, 1.0)], 8)
SIGN.cell("honcho2", 240, 80, ["#2E4A44", "#2A443E", "#34524B"], edge("#EDE9DA", .06, .02), [("本町二丁目", 1.5, .60, .42, "#F4F1E4", "got", False, 1.0), ("Honcho 2", 1.5, .20, .20, "#F4F1E4", "got", False, 1.0)])
SIGN.cell("kanban", 240, 120, ["#E7DCC0", "#E1D5B5", "#ECE3CB"], edge("#A83A2C", .04, .03), [("塗料", .54, .52, .38, "#A83A2C", "got", False, 1.0), ("鍋", 1.24, .52, .34, "#2F4A66", "got", False, 1.0), ("釜", 1.68, .52, .34, "#2F4A66", "got", False, 1.0)])
print("招牌图集用到 %d / 1024 行" % SIGN.pack(), flush=True)


def hang(n, ink, text, sub, band, pic=None):
    """拱廊柱上的灯箱 96×256：奶白灯片，竖写店名，下面一段花边。"""
    def deco(p, r, x, y, W, H):
        edge("#6B4A3A", .045, .022)(p, r, x, y, W, H)
        T.fill(p, x + .06, y + .08, x + W - .06, y + H * .26, band[:1], n=3, over=1.0)
        for k in range(5):
            T.at(p, [(x + W * (.18 + .16 * k), y + H * (.20 if k % 2 else .13))], .16, .07, band[1], .5 * (-1) ** k, "leaf")
        T.at(p, [(x + W / 2, y + H * .27)], W * .8, .03, "#6B4A3A", 0, da=0.0)
        if pic:
            pic(p, r, x, y, W, H)
    PRINT.cell("h_" + n, 96, 256, ["#F6F0DC", "#F2EAD2", "#F8F4E4"], deco, [(sub, .1875, .905, .062, "#7A5A46", "got", False, 1.0), (text, .1875, .575, .105 if len(text) > 4 else .13, ink, "min", True, 1.0)], 6, False)


hang("0", "#2E2A28", "月見堂時計", "本町二", ("#B5432F", "#33566F"))
hang("1", "#2E2A28", "山辺屋織物", "本町二", ("#33566F", "#E3B24C"))
hang("2", "#7A2E24", "松風堂", "本町二", ("#5E7F54", "#E9A0AE"))
hang("3", "#2F4A66", "湖月写真", "本町二", ("#B5432F", "#F1E6C4"))
hang("4", "#2E2A28", "大和屋酒店", "本町三", ("#33566F", "#B5432F"))
hang("5", "#2F6A4A", "本町薬局", "本町三", ("#5E7F54", "#F1D27E"))


def flag(n, cols, text, ink, deco=None, h=.16):
    PRINT.cell("f_" + n, 80, 256, cols, both(lambda p, r, x, y, W, H: [T.at(p, [(x + W / 2, y + q)], W, .08, ink, 0, da=0.0) for q in (.05, H - .05)] and None, deco), [(text, .156, .52, h, ink, "maru", True, 1.0)], 6, False)


flag("retro", ["#D8573F", "#D04F38", "#DF644C"], "昭和の街", "#F8EFD8")
flag("udon", ["#33566F", "#2D4E66", "#3C607A"], "うどん", "#F6EFDC", None, .19)
flag("sake", ["#F4ECD8", "#EFE5CC"], "地酒", "#9C2F26", fuji(.156, .10, .24, .10, "#33566F"), .20)
PRINT.cell("gaku", 120, 200, ["#23312E", "#1F2C29", "#293A35"], edge("#C9A256", .05, .05), [("富士山", .30, .5, .245, "#E5C36A", "min", True, 1.0)])
PRINT.cell("banner", 640, 64, ["#F4ECD6", "#EFE5C9"], both(edge("#B5432F", .06, .05), fuji(.62, .18, .8, .62, "#33566F"), fuji(9.38, .18, .8, .62, "#33566F")), [("ようこそ 富士みち 本町通り商店街へ", 5.0, .50, .42, "#8E2F24", "got", False, .92)])
PRINT.cell("chome", 192, 64, ["#33566F", "#2D4E66", "#3C607A"], edge("#F4F1E4", .08, .03), [("本町二丁目", 1.5, .52, .46, "#F6F3E6", "got", False, 1.0)])
PRINT.cell("closed", 96, 64, ["#F2EAD4", "#ECE2C6"], edge("#6B4A3A", .08, .03), [("準備中", .75, .52, .40, "#8E2F24", "min", False, 1.0)])
PRINT.cell("sale", 128, 160, ["#F6E9C4", "#F2E2B4"], stripes(["#F6E9C4"], 1), [("大売出し", .22, .52, .20, "#C0392B", "got", True, 1.0), ("半額", .58, .60, .24, "#2F4A66", "got", True, 1.0)])
PRINT.cell("film", 96, 160, ["#D9A441", "#D29B37"], both(edge("#7A2E24", .04, .03), dots([(.30, .30)], .30, "#7A2E24"), dots([(.30, .30)], .16, "#F4ECD8")), [("カメラ", .30, .72, .17, "#7A2E24", "got", False, 1.0)])
PRINT.cell("tobacco", 96, 64, ["#C0392B", "#B8342A"], edge(W_, .08, .04), [("たばこ", .75, .52, .40, "#F6EFDC", "maru", False, 1.0)])
PRINT.cell("enamel1", 64, 160, ["#2F5A8C", "#2A5383"], edge(W_, .04, .03), [("学生服", .20, .52, .24, "#F6EFDC", "got", True, 1.0)])
PRINT.cell("enamel2", 64, 160, ["#E3B24C", "#DCAA42"], edge("#7A2E24", .04, .03), [("塩小売所", .20, .52, .19, "#7A2E24", "got", True, 1.0)])
PRINT.cell("enamel3", 64, 160, ["#F2EEE0", "#ECE7D6"], edge("#B5432F", .04, .03), [("味噌醤油", .20, .52, .19, "#B5432F", "min", True, 1.0)])
PRINT.cell("shutter", 256, 160, ["#A8B4B0", "#A0ACA8", "#B0BCB7"], stripes(["#A8B4B0", "#9EAAA6"], 14, False), [("ハナブサ", .80, .60, .28, "#6E7F86", "maru", False, 1.0), ("洋品 雑貨", .80, .28, .15, "#6E7F86", "got", False, 1.0)], 10)
PRINT.cell("pole", 64, 96, ["#F2F0E6"], lambda p, r, x, y, W, H: [T.at(p, [(x + W / 2, y + H * (k + .5) / 6)], W * 1.5, .10, ("#C9402E", "#F4F0E4", "#2F5A8C")[k % 3], .55, da=0.0) for k in range(-1, 8)] and None)
PRINT.cell("blank", 32, 32, ["#FBF7EA"])
PRINT.cell("sashi", 96, 160, ["#2F4A66", "#294259"], both(edge("#F4ECD8", .05, .02), fuji(.30, .16, .44, .26, "#7FA0B8")), [("機織りの町", .30, .68, .105, "#F6EFDC", "min", False, 1.0)])
def ring_(p, r, x, y, W, H_):
    """限高牌：白底红圈。"""
    for k in range(40):
        t = k * TAU / 40
        T.at(p, [(x + W / 2 + .43 * cos(t), y + H_ / 2 + .43 * sin(t))], .10, .115, "#C0392B", t + pi / 2, da=0.0)


PRINT.cell("limit", 160, 160, ["#F4F1E6", "#EFEBDE"], ring_, [("4.5", .5, .50, .34, "#2A3F6A", "got", False, .92), ("m", .5, .245, .15, "#2A3F6A", "got", False, 1.0)])
PRINT.cell("limitt", 256, 96, ["#F4F1E6", "#EFEBDE"], edge("#2A3F6A", .06, .03), [("高さ制限", 1.333, .66, .30, "#2A3F6A", "got", False, 1.0), ("この先 金鳥居", 1.333, .25, .20, "#C0392B", "got", False, 1.0)])
PRINT.cell("kintorii", 320, 96, ["#F6F4EA", "#F1EFE4"], edge("#2F5F9A", .05, .03), [("金鳥居", 1.667, .52, .52, "#2A3F6A", "got", False, 1.15)])
PRINT.cell("parking", 160, 224, ["#F4F1E6", "#EEEADC"], lambda p, r, x, y, W, H_: T.fill(p, x + .07, y + .42, x + W - .07, y + H_ - .06, ["#2F5F9A", "#2C5A93"], 8, True, over=1.0), [("P", .357, .765, .34, W_, "got", False, 1.0), ("月極駐車場", .357, .47, .115, W_, "got", False, 1.0), ("空きあり", .357, .295, .115, "#C0392B", "got", False, 1.0), ("管理 本町通り会", .357, .12, .070, "#4A4438", "maru", False, 1.0)])
PRINT.cell("park", 256, 96, ["#7A5A42", "#74543C"], edge("#5A4030", .05, .03), [("本町ひろば", 1.333, .54, .34, "#F4EEDC", "maru", False, 1.05)])
print("灯箱图集用到 %d / 1024 行" % PRINT.pack(), flush=True)


def tex_tile():
    """马赛克瓷砖：一格 0.80 m，横 8 竖 16 块（10 × 5 cm，错缝）。釉色每块深浅不一，砖缝灰白，几块换过。"""
    def paint():
        p = K.Painter(PRE + "Tile", 512, .8, "#A8A59B", seed=77)
        r = np.random.default_rng(4)
        j, i = [q.ravel() for q in np.mgrid[0:16, 0:8]]
        x, y = (i + .5 + .5 * (j % 2)) * .1 % .8, (j + .5) * .05
        t = np.array([K.srgb(c) for c in ("#D8D5CC", "#CFCCC3", "#E0DDD4", "#C7C5BD", "#D4D3CD")])[r.integers(0, 5, 128)] * r.uniform(.92, 1.06, (128, 1))
        o = np.stack([x, y], 1)
        p.strokes(128, (.092, .094), (.043, .045), rgb=np.clip(t, 0, 1), xy=o, ang=(0, .008), brush="flat", grain=.05, jit=.01, brk=(.25, .75), flip=False)
        p.strokes(128, (.080, .088), (.010, .014), rgb=np.clip(t * 1.14, 0, 1), xy=o + [0, .014], ang=(0, .01), brush="dry", grain=.05, brk=(.8, 1), flip=False)
        p.strokes(128, (.080, .088), (.007, .010), rgb=np.clip(t * .82, 0, 1), xy=o - [0, .018], ang=(0, .01), brush="dry", grain=.05, brk=(0, .2), flip=False)
        p.strokes(26, (.03, .09), (.010, .022), ["#BDB7A8", "#C9C2B0", "#B3AEA2"], ang=(pi / 2, .1), brush="dry", brk=(.2, .6))
        return p.render()
    return K.tex(PRE + "Tile", paint)


# ============================================================================ 材质：m8_shop 那一套，另加招牌、瓷砖、铜
class Mats(Q.Mats):
    def __init__(self):
        super().__init__()
        s, q, one, SELF = SIGN.tex(), PRINT.tex(), np.ones(3), dict(tail=T.Mats.SELF)
        tile, cop, stu = tex_tile(), K.tex("TEX_M5_Pagoda_Copper"), K.tex("TEX_M5_Pagoda_White")
        for k, tx, span, base, web in (("hsign", s, 1.0, one, {}), ("hsignlit", s, 1.0, one, SELF), ("hprint", q, 1.0, one, dict(side="double")), ("hlit", q, 1.0, one, SELF),
                                       ("mosaic", tile, .8, K.mean_hex(tile[0]), {}), ("bronze", cop, 1.6, K.mean_hex(cop[0]), {}), ("stucco", stu, 1.6, K.mean_hex(stu[0]), {})):
            self.put(k, K.mat_paint("MAT_M16_" + k.capitalize(), *tx, span), base, web)


T.LIT = T.LIT + ("hsign", "hsignlit", "hlit", "hprint")


# ============================================================================ 小件：两档共用位置，近景用 m8_shop 的精细件，普通版用几块面片
SILL, DOORW, DOORH = .045, 1.86, 2.20                                                                      # 门槛离房子原点多高；店门净宽、净高
FACE = 3.30                                                                                                # 拱廊顶贴着墙的高度；店面的开口都在它下面，招牌从 3.42 往上


def tx(a, key, P, mat="hsign", page=None, rect=(0, 0, 1, 1), **k):
    """图集里的一格贴到四点上（左下、右下、右上、左上）。"""
    page = page or (PRINT if mat in ("hprint", "hlit") else SIGN)
    u0, v0, u1, v1 = rect
    a.put(T.quad(*[tuple(q) for q in P], page.uv(key, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])), mat, "#FFFFFF", 0, occ=k.pop("occ", .3), **k)


def flat(a, key, x0, x1, z0, z1, y, mat="hsign", back=False, **k):
    P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    tx(a, key, [P[1], P[0], P[3], P[2]] if back else P, mat, **k)


def letters(a, text, c, h, col, face="got", y=-.03, d=.022, mat="paint", vert=False, gap=1.10, wide=1.0):
    """凸出来的字：正面一层、四边一圈，立在招牌或墙面上。c =（中心 x, 中心 z）。"""
    for ch, gx, gz in spread(text, c[0], c[1], h, gap, vert, wide):
        V, F = glyph(ch, face)
        if not len(V):
            continue
        P = np.column_stack([V[:, 0] * h * wide + gx, np.full(len(V), y), V[:, 1] * h + gz])
        F = [f if np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])[1] < 0 else f[::-1] for f in F]
        a.put(K.Piece(P, F).box_uv(), mat, col, 0, occ=.15)
        if not HD:
            continue
        cnt = {}
        for f in F:
            for i in range(3):
                e = (f[i], f[(i + 1) % 3])
                cnt[e] = cnt.get(e, 0) + 1
        rim = [e for e in cnt if (e[1], e[0]) not in cnt]
        B = P + [0, d, 0]
        W, G = [], []
        for i, j in rim:
            n = len(W)
            W += [P[i], P[j], B[j], B[i]]
            G.append((n + 1, n, n + 3, n + 2))
        if W:
            a.put(K.Piece(W, G).box_uv(), mat, hexk(col, .66), 0, occ=.2)


def signboard(a, key, x0, x1, z0, z1, y=-.10, frame="#6B5344", lit=True, lamps=3, relief=True, depth=.11):
    """横招牌：框、画面、凸字（近景）、顶上铁皮披水、几盏弯脖子灯。"""
    m = "hsignlit" if lit else "hsign"
    flat(a, "b_" + key, x0, x1, z0, z1, y - depth, m)
    w = .055
    if not HD:
        a.b(x0 - w, x1 + w, y - depth + .012, y + .10, z0 - w, z1 + w, frame, "paint", "k", 0)
        for q in ((x0 - w, x1 + w, z0 - w, z0), (x0 - w, x1 + w, z1, z1 + w), (x0 - w, x0, z0, z1), (x1, x1 + w, z0, z1)):
            a.b(q[0], q[1], y - depth - .025, y - depth + .012, q[2], q[3], frame, "paint", "k", 0)
        return
    text, _, _, h, col, face, _, wide = SIGN.cells["b_" + key][4][0]
    if relief:
        s = (z1 - z0)
        asp = (x1 - x0) / (6.0 * s)                                                                      # 画面横向被拉伸了多少，字跟着一起
        cx = SIGN.cells["b_" + key][4][0][1]
        letters(a, text, (x0 + cx * s * asp, z0 + SIGN.cells["b_" + key][4][0][2] * s), h * s, col, face, y - depth - .024, .024, "paint", False, 1.10, wide * asp)
    a.b(x0, x1, y - depth + .004, y + .10, z0, z1, hexk(frame, .8), "paint", "f")
    for q in ((x0 - w, x1 + w, z0 - w, z0), (x0 - w, x1 + w, z1, z1 + w)):
        a.B(q[0], q[1], y - depth - .030, y + .10, q[2], q[3], frame, "paint", .012)
    for q in ((x0 - w, x0), (x1, x1 + w)):
        a.B(q[0], q[1], y - depth - .028, y + .10, z0, z1, frame, "paint", .012)
    n = max(2, int((x1 - x0) / 1.1))
    for i in range(n):
        p, q = lerp(x0 - .09, x1 + .09, i / n), lerp(x0 - .09, x1 + .09, (i + 1) / n)
        V = [(p, y - depth - .07, z1 + .050), (q, y - depth - .07, z1 + .050), (q, y + .10, z1 + .085), (p, y + .10, z1 + .085), (p, y - depth - .07, z1 + .022), (q, y - depth - .07, z1 + .022)]
        a.put(K.Piece(V, [(0, 1, 2, 3), (4, 5, 1, 0)], [0, .8]).box_uv(a.rng), "metal", hexk("#7E8E88", a.rng.normal(1, .07)), 0, occ=.4)
    for i in range(lamps):
        Q.goose(a, lerp(x0, x1, (i + .5) / lamps), y - depth + .02, z1 + w, "#3A4A46", .34, .10)


def upright(a, key, x, z0, z1, w=.62, reach=.16, t=.09, frame="#5B6463", lit=True):
    """伸出墙面的竖招牌：铁框、两面画、上下托架。离墙 reach，宽 w（往路心伸）。"""
    y1, y0, m = -reach, -reach - w, "hsignlit" if lit else "hsign"
    a.hold = getattr(a, "hold", []) + [(x - .30, x + .30, y0 - .15, z0 - .15, z1 + .60)]
    (a.B if HD else a.b)(x - t, x + t, y0, y1, z0, z1, frame, "metal", **({"b": .018} if HD else {}))
    for s in SIDES:
        u = x + s * (t + .006)
        P = [(u, y0 + .025, z0 + .03), (u, y1 - .025, z0 + .03), (u, y1 - .025, z1 - .03), (u, y0 + .025, z1 - .03)]
        tx(a, "v_" + key, P if s > 0 else [P[1], P[0], P[3], P[2]], m)
    for zz in (z0 + .30, z1 - .30):
        a.bar((x, y1, zz), (x, .02, zz), .045, .045, IRON, "metal")
        if HD:
            a.b(x - .07, x + .07, -.014, .01, zz - .08, zz + .08, IRON, "metal")
            g = np.linspace(.2, 4.6, 7)
            q = .055 * (1 - g / 7.5)
            a.put(K.tube(np.stack([0 * g + x, -.085 + q * np.cos(g), zz - .08 + q * np.sin(g)], 1), .007, 4, up=(1, 0, 0)), "metal", IRON, 0, smooth=True)
    if HD:
        a.B(x - t - .02, x + t + .02, y0 - .02, y1 + .02, z1, z1 + .04, "#7E8E88", "metal", .012)
        a.tube([(x, y0 + .05, z1 + .03), (x, -.01, z1 + .46)], .006, IRON, "metal", 3, False)


def skin(a, L, z0, z1, col, holes=(), kind="mortar", seed=0, rust=.6, top=None):
    """一面墙。kind：mortar 抹灰（会掉皮）、stucco 刷过漆的灰墙（只有水痕、细缝）、mosaic 瓷砖、tin 波纹铁皮、clap 横板、plank 立板、flat 素面。"""
    G = [(h[0] - .05, h[1] - .05, h[2] + .10, h[3] + .10) for h in holes]
    if kind in ("mortar", "stucco"):
        Q.plaster(a, L, z0, z1, col, holes, seed=seed, step=.66 if HD else 1.6, damp=.16, soot=.12, bump=.008 if HD else 0, mat="wall" if kind == "mortar" else kind)
        return
    Q.plaster(a, L, z0, z1, hexk(col, .82), holes, step=1.8, damp=0, soot=.05, bump=0)
    if kind == "tin":
        Q.tin(a, L, z0 + .06, z1, col, G, pitch=.32 if HD else .9, sheet=2.6 if HD else 9, rust=rust if HD else 0, seed=seed)
    elif kind == "clap":
        Q.clap(a, L, z0 + .06, z1, col, G, .20 if HD else .42, batten=.91 if HD else 0, tone=.07, old=.05 if HD else 0, bcol=hexk(col, .84), piece=.9 if HD else 3)
    elif kind == "plank":
        Q.planks_v(a, L, z0 + .06, z1, col, G, .26 if HD else .6, 0, "wood", HD, .08)
    elif kind == "mosaic":
        for u, v, p, q in Q.rects(0, L, z0, z1, [(h[0], h[1], h[2], h[3]) for h in holes]):
            m = max(1, int((v - u) / 1.2)), max(1, int((q - p) / 1.2))
            xs, zs = np.linspace(u, v, m[0] + 1), np.linspace(p, q, m[1] + 1)
            X_, Z = np.meshgrid(xs, zs)
            V = np.stack([X_.ravel(), np.full(X_.size, -.014), Z.ravel()], 1)
            F = [(j * (m[0] + 1) + i, j * (m[0] + 1) + i + 1, (j + 1) * (m[0] + 1) + i + 1, (j + 1) * (m[0] + 1) + i) for j in range(m[1]) for i in range(m[0])]
            pc = K.Piece(V, F)
            pc.uv = np.array([(V[i][0], V[i][2]) for f in F for i in f])
            k = 1 + .06 * Q.noise(V[:, 0], V[:, 2], .8, seed + 3) - .16 * np.clip(1 - (V[:, 2] - z0) / .5, 0, 1) - .10 * np.clip(1 - (z1 - V[:, 2]) / .4, 0, 1)
            a.put(pc, "mosaic", col, 0, k=k, occ=.35)


def pic(a, x0, x1, z0, z1, y, cell, rect=(0, 0, 1, 1), lit=True):
    Q.pane(a, x0, x1, z0, z1, y, cell, rect, lit)


def boxframe(a, x, z, w, h, col, f=.06, out=.04, mat="paint", sill=True):
    """普通版的窗套：四根方料，背面不要。"""
    for q in ((x - f, x + w + f, z + h, z + h + f), (x - f, x, z, z + h), (x + w, x + w + f, z, z + h)):
        a.b(q[0], q[1], -out, 0, q[2], q[3], col, mat, "k", 0)
    a.b(x - f - .02, x + w + f + .02, -out - (.04 if sill else 0), .0, z - f, z, col, mat, "k", 0)


def win(a, x, z, w, h, style="alu", cell="lace", lit=False, col="#CFCFC8", wallc=None, hood=None, rail=None, seed=0, grid=(2, 2), lattice=False):
    """二楼和侧面的窗。style：alu 铝窗、wood 木窗、steel 细铁窗、bay 出格子。"""
    if HD:
        if style == "alu":
            Q.alu(a, x, z, w, h, cell, lit, col, lattice, hood, wallc, seed)
        elif style == "wood":
            Q.woodwin(a, x, z, w, h, cell, lit, col, grid, True, seed)
        else:
            Q.reveal(a, x, z, w, h, .07, col, "paint")
            Q.casing(a, x, z, w, h, col, .045, .03, mat="paint")
            pic(a, x, x + w, z, z + h, .055, cell, (0, 0, 1, 1), lit)
            for i in range(1, grid[0]):
                a.b(x + w * i / grid[0] - .014, x + w * i / grid[0] + .014, .008, .05, z, z + h, col, "paint", "ktb", .02, .4)
            for i in range(1, grid[1]):
                a.b(x, x + w, .012, .05, z + h * i / grid[1] - .012, z + h * i / grid[1] + .012, col, "paint", "klr", .02, .4)
            Q.glints(a, x + .05, x + w - .05, z + .05, z + h - .05, .004, 3, seed=seed)
        if rail:
            Q.railing(a, x - .06, x + w + .06, z, .50, .19, rail)
        return
    Q.reveal(a, x, z, w, h, .06, col, "paint")
    pic(a, x, x + w, z, z + h, .055, cell, (0, 0, 1, 1), lit)
    boxframe(a, x, z, w, h, col, .06 if style != "steel" else .045, .04)
    for i in range(1, grid[0] if style != "alu" else 2):
        g = grid[0] if style != "alu" else 2
        a.b(x + w * i / g - .02, x + w * i / g + .02, .0, .05, z, z + h, col, "paint", "ktb", 0)
    if style == "wood":
        a.b(x, x + w, .0, .05, z + h * .72, z + h * .76, col, "paint", "klr", 0)
    if hood:
        a.put(T.slab([(x - .14, 0, z + h + .20), (x + w + .14, 0, z + h + .20), (x + w + .14, -.32, z + h + .10), (x - .14, -.32, z + h + .10)], .035), "metal", hood, 0)
    if rail:
        for zz in (.06, .28, .50):
            a.bar((x - .06, -.19, z + zz), (x + w + .06, -.19, z + zz), .022, .022, rail, "metal")


def entry(a, x, w=DOORW, h=DOORH, style="glass", col="#D9D4C6", cell="shop", note=None):
    """店门：两扇推拉，净宽 0.9 米以上。style：glass 铝框玻璃、wood 木格子。页面按门洞把门扇拆出来，两档的门面深度一致。"""
    if HD:
        if style == "wood":
            Q.koshi(a, x, w, h, SILL, col, cell, 7)
        else:
            if note == "closed":                                                                            # 挂了「準備中」就不再挂「営業中」
                hang_ = a.front
                a.front = lambda c, *p, **k: a if c == "open" else hang_(c, *p, **k)
            Q.shopdoor(a, x, SILL, w, h, col, cell)
            a.__dict__.pop("front", None)
        if note:
            flat(a, note, x + w - .36, x + w - .10, SILL + 1.36, SILL + 1.54, .018, "hprint")
        return
    m = "wood" if style == "wood" else "paint"
    Q.reveal(a, x, SILL, w, h, .11, col, m)
    boxframe(a, x, SILL, w, h, col, .08, .055, m, False)
    kick = .42 if style == "wood" else .34
    for i in range(2):
        p, y = x + w * i / 2 - (.03 if i else 0), .09 - .035 * (1 - i)
        q = p + w / 2 + .03
        pic(a, p + .03, q - .03, SILL + kick, SILL + h - .04, y - .006, cell, (i * .5, .12, i * .5 + .5, .98))
        for u in ((p, p + .06, .012, h), (q - .06, q, .012, h), (p + .06, q - .06, h - .06, h - .005), (p + .06, q - .06, .012, kick)):
            a.b(u[0], u[1], y - .034, y, SILL + u[2], SILL + u[3], col, m, "k", 0)
        if style == "wood":
            for u in np.linspace(p + .06, q - .06, 6)[1:-1]:
                a.b(u - .012, u + .012, y - .030, y - .008, SILL + kick, SILL + h - .06, col, m, "ktb", 0)
    a.b(x - .09, x + w + .09, -.10, .09, SILL - .06, SILL + .008, "#A39C8E", "stone", "b", 0)


def show(a, x, z, w, h, cell="shop", rows=(), col="#D9D4C6", panes=2, mat="paint", seed=0, kick=0.0):
    """橱窗。近景里面真摆货。"""
    if HD:
        Q.casing(a, x, z, w, h, col, .06, .045, mat=mat)
        Q.display(a, x, z, w, h, cell, list(rows), col, (1, 1), .24, panes, seed=seed, lamps=2, mat=mat, frame_=.045)
        return
    Q.reveal(a, x, z, w, h, .05, col, mat)
    pic(a, x, x + w, z, z + h, .05, cell, (.02, .10, .98, .98))
    boxframe(a, x, z, w, h, col, .06, .045, mat)
    for i in range(1, panes):
        a.b(x + w * i / panes - .022, x + w * i / panes + .022, .0, .05, z, z + h, col, mat, "ktb", 0)


def shutter(a, x, w, h, z=SILL, col="#A9B3AE", painted=None, half=None):
    """卷帘门：横棱、导轨、门盒，下沿一道把手；painted 时整面画着褪色的店名。"""
    n = 24 if HD else 5
    zs = np.linspace(z, z + h, n + 1)
    V, F, uv = [], [], []
    for i in range(n):
        b = len(V)
        V += [(x, .055, zs[i]), (x + w, .055, zs[i]), (x + w, .080, zs[i + 1]), (x, .080, zs[i + 1])]
        F.append((b, b + 1, b + 2, b + 3))
        uv += [(0, i / n), (1, i / n), (1, (i + 1) / n), (0, (i + 1) / n)]
        if HD:
            V += [(x, .080, zs[i]), (x + w, .080, zs[i])]
            F.append((b + 4, b + 5, b + 1, b))
            uv += [(0, i / n), (1, i / n), (1, i / n), (0, i / n)]
    if painted:
        a.put(K.Piece(V, F, None, PRINT.uv(painted, np.array(uv))), "hprint", "#FFFFFF", 0, k=1 + np.repeat(a.rng.normal(0, .03, n), 6 if HD else 4), occ=.35)
    else:
        a.put(K.Piece(V, F, np.tile([0, .5], n) if HD else None).box_uv(a.rng), "metal", col, 0, k=1 + np.repeat(a.rng.normal(0, .04, n), 6 if HD else 4), occ=.35)
    Q.reveal(a, x, z, w, h, .08, "#8E8B82", "metal")
    for u in (x - .07, x + w):
        a.b(u, u + .07, -.045, .0, z, z + h, "#8E9490", "metal", "k", 0)
    (a.B if HD else a.b)(x - .10, x + w + .10, -.165, 0, z + h, z + h + .28, "#9AA5A2", "metal", **({"b": .025} if HD else {}))
    if HD:
        a.b(x, x + w, .035, .058, z, z + .07, hexk(col, .8), "metal", "k", 0, .6)
        for u in (x + w * .35, x + w * .65):
            a.tube([(u - .07, .045, z + .10), (u - .07, .015, z + .12), (u + .07, .015, z + .12), (u + .07, .045, z + .10)], .008, IRON, "metal", 4)


def line(a, x0, x1, z, prof, col, mat="wall"):
    """横线脚。普通版压成一根方条。"""
    if HD:
        Q.moulding(a, x0, x1, z, prof, col, mat, max(2, int((x1 - x0) / 1.4)))
    else:
        d, h = max(p for p, _ in prof), prof[-1][1]
        a.b(x0, x1, -d, 0, z, z + h, col, mat, "k", 0)


COR = [(.0, 0), (.070, .010), (.085, .045), (.125, .070), (.125, .105), (.0, .125)]                      # 檐口线脚
BAND = [(.0, 0), (.050, .008), (.050, .035), (.080, .055), (.080, .085), (.0, .105)]                    # 腰线


# 背面的墙：按每家的编号换料子和颜色（None 跟侧墙一样）
BACKS = {1: ("stucco", "#CFC5AE"), 2: ("tin", "#9FB0AA"), 3: ("clap", "#7E674E"), 4: ("tin", "#A3A99E"), 5: ("stucco", "#C9B79C"), 6: ("clap", "#A79C88"), 7: ("stucco", "#C6C2B0"), 8: ("tin", "#8FA3A8"), 9: ("stucco", "#D3D2C6"), 10: ("stucco", "#A9B6BA"), 11: ("clap", "#6E5A46"), 12: ("tin", "#B4BDB8")}


class Shop:
    """一栋店：先立外壳（石脚、两侧和背面、屋顶），正面留给各家自己画。开口记进 open，给 rooms.json 用。"""

    def __init__(self, a, w, dep, z, zf=None, wall="#D9D2C2", side="tin", roof="flat", roofc="#8A8F8B", sidec=None, seed=0, tan=.46, ov=.50):
        self.a, self.w, self.dep, self.z, self.zf, self.open, self.wall, self.roof, self.tan, self.ov, self.roofc = a, w, dep, z, zf or z + .30, [], wall, roof, tan, ov, roofc
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1 = -w / 2, w / 2, -dep / 2, dep / 2
        self.S = T.sides(x0, x1, y0, y1)
        r, sidec = a.rng, sidec or hexk(wall, .97)
        top = z + (ov * tan - .15 if roof == "gable" else .25)
        self.top = top
        # 石脚：往下多埋半米，街面有坡也不露底；正面多伸出来一条，接住人行道的边
        a.b(x0 - .010, x1 + .010, y0 - .01, y1 + .03, -.65, .06, CONC, "stone", "bt", .02)
        n = max(2, int(round(w / .9))) if HD else 1
        for i in range(n):
            (a.B if HD else a.b)(lerp(x0 - .01, x1 + .01, i / n) + .002, lerp(x0 - .01, x1 + .01, (i + 1) / n) - .002, y0 - .66, y0 + .02, -.34, -.003, hexk("#B9B3A4", r.normal(1, .05)), "stone", **({"b": .012} if HD else {"skip": "bk"}))
        # 侧面：外墙离边线两厘米，挨着邻居也不碰
        mid = 1 if dep > 7 else 0
        H = dict(R=[(1.4, 4.35, 1.1, .8)] if mid else [], L=[(dep - 2.6, 4.35, 1.1, .8)] if mid else [], B=[(.7, SILL, .95, 2.0), (w - 2.3, 1.45, 1.3, .85), (.9, 4.2, 1.4, 1.05), (w - 2.5, 4.2, 1.4, 1.05)])
        if w < 5.6:
            H["B"] = [(.5, SILL, .95, 2.0), (w - 1.9, 1.45, 1.2, .85), (w / 2 - .7, 4.2, 1.4, 1.05)]
        for n, k in enumerate("RLB"):
            L = self.S[k][2]
            with a.at(*self.S[k][:2]):
                ztop = top
                with a.at((0, .028 if k != "B" else 0, 0)):
                    skin(a, L, .02, ztop, sidec if k != "B" or BACKS[seed][1] is None else BACKS[seed][1], H[k], (side if side != "mortar" else "stucco") if k != "B" else BACKS[seed][0], seed + n, rust=.6 if k != "B" else .35)
                    if roof == "gable" and k in "RL":
                        T.gable(a, L, ztop, tan, sidec, n=6)
                    for i, h in enumerate(H[k]):
                        if h[3] == 2.0:
                            if HD:
                                Q.sidedoor(a, h[0], h[1], h[2], h[3], "#8E9A94", None)
                            else:
                                a.b(h[0], h[0] + h[2], .06, .08, h[1], h[1] + h[3], "#8E9A94", "metal", "k", 0)
                                boxframe(a, *h, "#8E8A82", .06, .03)
                            self.log("door", k, h)
                        else:
                            win(a, *h, "alu", ("frost", "lace", "blind", "drape")[(i + n + seed) % 4], None if HD else i == 1, seed=seed + i, lattice=h[3] < .9 and k == "B")
                            self.log("win", k, h)
                if k == "B":
                    self.backside(seed)
                if k in "RL":                                                                               # 侧墙上钉着的旧搪瓷牌、手写看板：只比墙面高出一点，不碰邻居
                    x = 1.0 if k == "R" else L - 2.2
                    for i in range(3):
                        flat(a, "enamel%d" % (1 + (i + seed) % 3), x + i * .34, x + i * .34 + .26, 1.42 + .05 * (i % 2), 2.07 + .05 * (i % 2), -.018, "hprint")
                    if seed in (1, 3, 4, 6, 8, 10, 11):
                        flat(a, "kanban", x + 1.5 if k == "R" else x - 2.6, x + 3.7 if k == "R" else x - .4, 1.30, 2.40, -.018)
        if HD:
            Q.outdoor(a, x0 + w * .60, y1 + .24, 0, pi, lite=True)
            Q.gasset(a, x0 + .55, y1 + .22, 0, 2)
            Q.pipe(a, [(x1 - .22, y1 + .07, top), (x1 - .22, y1 + .07, .12)], "#8A857B")
        else:
            a.B(x0 + w * .60 - .4, x0 + w * .60 + .4, y1 + .08, y1 + .38, .05, .66, "#D9D6CB", "paint", .02)
        if roof == "gable":
            self.gable_roof()
        else:
            self.flat_roof()

    def backside(self, seed):
        """店背面过日子的东西：后门雨棚、排风扇、热水器、二楼外机、晾衣杆、线管。局部坐标：x 沿墙（从房子的左后角往右），−y 朝外。"""
        a, w, r, deep = self.a, self.w, self.a.rng, self.dep > 7
        dx, wx = (.7 if w >= 5.6 else .5), (w - 2.3 if w >= 5.6 else w - 1.9)                              # 后门、厨房窗的左边
        zp = min(5.34, self.top - (.22 if self.roof != "gable" else .42))
        pal = [("#F1EDE2", "#8FA9C4", "#C9707C"), ("#E4CD8E", "#F1EDE2", "#7E9C8A"), ("#B9CDD8", "#F4EEE0", "#C97A4A")][seed % 3]
        px0, px1 = (.55, min(3.1, w - 2.3)) if w >= 5.6 else (.5, 2.9)                                     # 晾衣杆架在二楼窗外
        if not HD:
            a.b(dx - .14, dx + 1.09, -.62, 0, 2.38, 2.44, "#7E9A90", "metal", "k")
            for i in range(3):
                a.b(lerp(px0, px1, (i + .2) / 3), lerp(px0, px1, (i + .85) / 3), -.46, -.44, zp - .62, zp, pal[i], "cloth", "lrtb", 0)
            return
        Q.hood(a, dx - .16, dx + 1.11, 2.56, .56, ("#7E9A90", "#8C6A50", "#8A9AA6")[seed % 3], .16)
        a.B(dx + .08, dx + .87, -.62, -.31, .005, .030, "#7A5A46", "cloth", .008)                          # 门口的脚垫
        Q.meterbox(a, w * .52, 1.5, 3.4)
        z = 3.40                                                                                           # 沿墙一根线管，接线盒分到两头
        a.tube([(dx + .2, -.035, z), (w - .35, -.035, z)], .014, "#B9B4A4", "paint", 5, False)
        for x in (dx + .2, w * .52 - .05, w - .35):
            a.B(x - .055, x + .055, -.075, 0, z - .055, z + .055, "#C9C5B6", "paint", .010)
        fx = wx - .42                                                                                      # 厨房窗边的排风扇：方框、斜百叶、底下一道油渍
        if seed % 4 == 1:                                                                                  # 或者一根弯上去的排烟管
            a.tube([(fx, .0, 2.35), (fx, -.20, 2.35), (fx, -.26, 2.45), (fx, -.26, min(4.0, self.top - .6))], .075, "#A9B0AE", "metal", 9)
            a.put(K.lathe([(.12, 0), (.13, .05), (.02, .16), (.001, .16)], 9).move(fx, -.26, min(4.0, self.top - .6) + .02), "metal", "#8E9694", 0, smooth=True)
            a.b(fx - .03, fx + .03, -.24, 0, 3.10, 3.13, IRON, "metal", "")
        else:
            a.B(fx - .19, fx + .19, -.07, 0, 2.02, 2.40, "#C9CCC6", "metal", .012), a.b(fx - .155, fx + .155, -.074, -.07, 2.055, 2.365, "#3E4446", "paint", "k", 0)
            for i in range(5):
                q = 2.06 + i * .062
                a.put(T.quad((fx - .155, -.125, q), (fx + .155, -.125, q), (fx + .155, -.072, q + .052), (fx - .155, -.072, q + .052)), "metal", "#B9BDB8", .03, occ=.3)
            for q in SIDES:
                a.b(fx + q * .17 - .015, fx + q * .17 + .015, -.13, -.07, 2.04, 2.38, "#B4B8B3", "metal", "k", 0)
        if w >= 6.0:                                                                                       # 热水器：排气口、三根水管
            hx = dx + 1.42
            a.B(hx - .18, hx + .18, -.17, 0, 1.22, 1.84, "#E3E0D4", "paint", .018), a.b(hx - .12, hx + .12, -.176, -.17, 1.68, 1.77, "#4A4F50", "paint", "k", 0), a.b(hx - .05, hx + .05, -.175, -.17, 1.30, 1.36, "#C9402E", "paint", "k", 0)
            for i, c in enumerate(("#B98A5C", "#C9CCC6", "#B98A5C")):
                a.tube([(hx - .10 + .10 * i, -.08, 1.22), (hx - .10 + .10 * i, -.08, .95 - .06 * i), (hx - .10 + .10 * i, -.02, .90 - .06 * i)], .013, c, "metal", 5, False)
        if seed % 2 == 0 and self.top > 5.9:                                                               # 二楼的外机架在铁托上
            ax = w - .95
            Q.outdoor(a, ax, -.24, 3.50, 0, feet=False, lite=True)
            for q in (-.30, .30):
                a.bar((ax + q, .0, 3.485), (ax + q, -.42, 3.485), .035, .025, "#8E9694", "metal"), a.bar((ax + q, -.38, 3.47), (ax + q, 0, 3.18), .025, .020, "#8E9694", "metal")
            a.tube([(ax + .30, -.05, 3.62), (ax + .44, -.05, 3.55), (ax + .44, -.05, 2.70)], .026, "#E9E2D0", "cloth", 6, False)
        for x in (px0, px1):                                                                               # 晾衣杆：墙上两只铁臂，竹竿搭在钩里
            a.bar((x, 0, zp - .02), (x, -.50, zp - .02), .030, .018, "#8E9694", "metal"), a.bar((x, -.40, zp - .03), (x, 0, zp - .36), .022, .014, "#8E9694", "metal"), a.b(x - .03, x + .03, -.012, 0, zp - .42, zp + .06, "#8E9694", "metal", "k", 0)
        for i, y in enumerate((-.42, -.22)):
            a.tube([(px0 - .18, y, zp + .012), (px1 + .18, y, zp + .012)], .016, ("#C9B27A", "#C5C9C8")[i], "wood" if i == 0 else "metal", 6)
        n = 4
        for i in range(n):
            u, c, W_c = lerp(px0 + .12, px1 - .12, (i + .5) / n), pal[i % 3], (px1 - px0) / n
            if (i + seed) % 3 == 0:
                T.cloth(a, u, zp, W_c * .56, .58, c, -.42, .05, True)
            else:
                T.cloth(a, u - W_c * .40, zp + .01, W_c * .80, r.uniform(.52, .82), c, -.42, .05, nu=3, nv=3)
        for i in range(2):
            T.cloth(a, lerp(px0, px1, .25 + .42 * i) - .16, zp + .01, .30, .40, pal[(i + 1) % 3], -.22, .04, nu=2, nv=2)
        if seed % 3 == 0:                                                                                  # 墙脚的零碎：扫帚、桶、花盆、空箱
            Q.broom(a, dx + 1.10, -.10, 0, (0, .10))
        Q.bucket(a, wx + .30, -.26, 0, .13, .22, ("#8FA3A8", "#5F8F8C", "#C9583F")[seed % 3], "metal", seed % 2 == 0)
        a.tube([(wx + .62, -.03, .10), (wx + .62, -.05, .62), (wx + .62, -.14, .66), (wx + .62, -.16, .58)], .014, BRASS, "metal", 6)
        pots(a, [(wx + .92 + .30 * i, -.22 - .04 * (i % 2), .10 + .02 * (i % 2), .30, ("#B96F4E", "#8E9A94", "#7A5A46")[(i + seed) % 3], (None, "#E9596A", "#F6D65C")[(i + seed) % 3]) for i in range(2 if w < 6 else 3)])
        if seed % 4 == 3:
            Q.beercase(a, wx - .38, -.28, 0, "#D9A33E", .1), Q.beercase(a, wx - .36, -.28, .31, "#B5432F", -.05)

    def log(self, kind, k, h):
        """门窗登记：[类别, 中心 x, 中心 y, 朝外的方向角, 宽, 下沿, 高]，只记一楼的。"""
        if h[1] > 2.3:
            return
        t, yaw, _ = self.S[k]
        x = h[0] + h[2] / 2
        self.open.append([kind, round(t[0] + cos(yaw) * x, 2), round(t[1] + sin(yaw) * x, 2), round(math.atan2(-cos(yaw), sin(yaw)), 3), round(h[2], 2), round(h[1], 2), round(h[3], 2)])

    def flat_roof(self):
        a, x0, x1, y0, y1, z, zf, w = self.a, self.x0, self.x1, self.y0, self.y1, self.z, self.zf, self.w
        n = (6, 6) if HD else (2, 2)
        a.put(K.sheet(lambda p, q: np.stack([x0 + p * w, y0 + .16 + q * (y1 - y0 - .16), z + .10 - .10 * q + .008 * np.sin(p * 21) * np.sin(q * 9)], 1), *n, w, y1 - y0), "metal", self.roofc, 0, occ=.35)
        for i in range(9 if HD else 0):
            u = lerp(x0 + .3, x1 - .3, i / 8)
            a.bar((u, y0 + .20, z + .115), (u, y1 - .10, z + .018), .045, .035, hexk(self.roofc, a.rng.normal(1.04, .05)), "metal", wear=.6)
        for p, q in (((x1 - .08, y0 + .2), (x1 - .08, y1 - .08)), ((x1, y1 - .08), (x0, y1 - .08)), ((x0 + .08, y1 - .08), (x0 + .08, y0 + .2))):
            a.B(min(p[0], q[0]) - (.07 if p[0] == q[0] else 0), max(p[0], q[0]) + (.07 if p[0] == q[0] else 0), min(p[1], q[1]) - (.07 if p[1] == q[1] else 0), max(p[1], q[1]) + (.07 if p[1] == q[1] else 0), z + .10, z + .32, "#B9BDB4", "stone", .016)
        # 女儿墙背面
        a.put(T.poly([(x1, y0 + .20, z), (x0, y0 + .20, z), (x0, y0 + .20, zf), (x1, y0 + .20, zf)]), "wall", hexk(self.wall, .84), 0, occ=.3)
        for x, f in ((x0, 1), (x1, -1)):
            q = [(x, y0 + .20, z), (x, y0, z), (x, y0, zf), (x, y0 + .20, zf)]
            a.put(T.poly(q if f > 0 else q[::-1]), "wall", self.wall, 0, occ=.3)
        if HD:
            for i in range(3):
                u = lerp(x0 + .6, x1 - .6, i / 2)
                a.bar((u, y0 + .24, zf - .28), (u, y0 + .95, z + .14), .06, .05, "#7A6450", "wood")
            Q.outdoor(a, x0 + 1.1, .9, z + .06, .2, lite=True)
        T.dish(a, x1 - 1.0, self.y1 - 1.6, z + .02, .4)

    def cap(self, zf=None, col=None):
        """女儿墙的压顶。"""
        a, zf, col = self.a, zf or self.zf, col or hexk(self.wall, .9)
        with a.at((self.x0, self.y0, 0)):
            if HD:
                Q.copper_cap(a, -.015, self.w + .015, zf - .015, zf + .09, col, .07, .24)
            else:
                a.b(-.015, self.w + .015, -.07, .24, zf - .03, zf + .09, col, "metal", "b", 0)

    def gable_roof(self):
        """平入的瓦屋面：脊沿街，两侧山墙不出檐，挨着邻居不碰；正面出檐盖不到拱廊。"""
        a, x0, x1, y0, y1, z, tan, ov, col = self.a, self.x0, self.x1, self.y0, self.y1, self.z, self.tan, self.ov, self.roofc
        if HD:
            Y0, Y1, ym, c = y0 - ov, y1 + ov, 0.0, 1 / math.hypot(1, tan)
            zr, W = z + (ym - Y0) * tan, x1 - x0 + .03
            for o, u, d in (((x0 - .015, Y0, z), (1, 0, 0), (0, 1, 0)), ((x1 + .015, Y1, z), (-1, 0, 0), (0, -1, 0))):
                up = unit(A3(*d) + A3(0, 0, tan))
                Q.kawara(a, o, u, up, W, (ym - Y0) / c, col, seed=3, lite=True)
                Q.noki(a, o, u, up, W, col)
                dn = -np.cross(A3(*u), up) * .12
                q = [A3(*o) + dn, A3(*o) + dn + A3(*u) * W, A3(*o) + dn + A3(*u) * W + up * (ym - Y0) / c, A3(*o) + dn + up * (ym - Y0) / c]
                a.put(T.poly(q[::-1]), "wood", "#A98F6C", 0, occ=.5)
                for i in range(int(W / .455) + 1):                                                         # 椽子
                    s = min(.06 + i * .455, W - .06)
                    p = A3(*o) + dn * 1.35 + A3(*u) * s
                    a.bar(p + up * .02, p + up * (ov / c + .10), .050, .060, "#8A6E50", "wood", up=np.cross(A3(*u), up))
                a.beam(A3(*o) + [0, 0, -.075], A3(*o) + A3(*u) * W + [0, 0, -.075], .040, .15, "#6B5038", "wood")
                g = np.cross(A3(*u), A3(0, 0, 1)) * .085
                Q.gutter(a, A3(*o) + g + [0, 0, -.03], A3(*o) + A3(*u) * W + g + [0, 0, -.03])
                for s in (.03, W - .03):                                                                   # 两头的收边瓦和封檐板
                    p = A3(*o) + A3(*u) * s
                    a.tube([p + up * .04 + [0, 0, .07], p + up * (ym - Y0) / c + [0, 0, .07]], .060, hexk(col, .95), "tile", 6)
                    a.beam(p + [0, 0, -.06], p + up * (ym - Y0) / c + [0, 0, -.06], .045, .17, "#6B5038", "wood", up=np.cross(A3(*u), up))
            Q.mune(a, (x0, ym, zr), (x1, ym, zr), col, ends=(False, False))
        else:
            zr = T.gable_roof(a, x0 + .045, x1 - .045, y0, y1, ov, .045, z, tan, col, nu=5, e=.55, soff="#A98F6C", board="#6B5038", sag=0)
        self.zr = zr

    def boxes(self):
        """碰撞盒、能站的屋面。只有墙身一只大盒子（外加女儿墙），占地按它算。"""
        z, zf = self.z, self.zf
        c = [(self.x0, self.x1, self.y0, self.y1, 0, z + (.05 if self.roof != "gable" else .15))]
        if self.roof == "gable":
            return c, [T.gable_walk(self.x0, self.x1, self.y0, self.y1, self.ov, .02, z, self.tan)]
        return c + [(self.x0, self.x1, self.y0, self.y0 + .20, z, zf + .08)], [T.flat_walk(self.x0, self.x1, self.y0 + .2, self.y1, z + .08)]


# ============================================================================ 十二间店面
MID = 3.36


def front(s, low, lowk, lowc, up, upk, upc, seed=0, base=.72, basec=None):
    """正面两层墙：low、up 是开口 [(x, z, w, h)]。墙脚一截瓷砖或石板。"""
    a, w, zf = s.a, s.w, s.zf if s.roof != "gable" else s.top
    skin(a, w, .02, MID, lowc, low, lowk, seed)
    skin(a, w, MID, zf, upc, up, upk, seed + 1)
    if basec:
        for u, v, p, q in Q.rects(.02, w - .02, .02, base, [(h[0] - .09, h[1] - .08, h[2] + .18, h[3] + .2) for h in low]):
            n = max(1, int((v - u) / .5)) if HD else 1
            for i in range(n):
                (a.slab if HD else a.b)(lerp(u, v, i / n) + .003, lerp(u, v, (i + 1) / n) - .003, -.040, 0, p, q, hexk(basec, a.rng.normal(1, .05)), "stone", **({"b": .008} if HD else {"skip": "k"}))
    for h in low:
        s.log("lattice" if abs(h[1] - SILL) < .01 and h[3] == DOORH else "win", "F", h)


def drip(s, holes, col, k=.78):
    """窗台两角、招牌脚往下淌的水痕（近景）。"""
    if HD:
        for h in holes:
            for u in (h[0] - .05, h[0] + h[2] + .05):
                Q.streak(s.a, u, h[1] - .08, s.a.rng.uniform(.05, .10), s.a.rng.uniform(.3, .55), col, k, y=-.018)


def notice(a, x, z, cell, w, h, y=-.05, page="hprint"):
    """贴在墙上、玻璃上的告示和搪瓷牌。"""
    if HD:
        a.slab(x, x + w, y, y + .012, z, z + h, "#8E8A82", "metal", .004, 0)
    flat(a, cell, x, x + w, z, z + h, y - .002, page)


def pots(a, items):
    """门边的花盆。items = [(x, y, 半径, 高, 盆色, 花色)]。"""
    for x, y, r_, tall, c, fl in items:
        if HD:
            Q.pot(a, x, y, 0, r_, .22, c, tall, 20, flower=fl)
        else:
            T.pot(a, x, y, 0, r_, .22, c, n=8, tall=tall, flower=fl)


def crates(a, items):
    """门口的箱子：[(x, y, 层数, 颜色)]。"""
    for x, y, n, c in items:
        for i in range(n):
            if HD:
                Q.beercase(a, x + .02 * (i % 2), y, i * .32, c, .04 * (i - 1))
            else:
                T.crate(a, x, y, i * .32, .44, .36, .31, None, c)


def clockface(a, c, r, axis="y", thick=.16, ring="#4A4038", lit=True):
    """圆钟：木框或铁框、钟面、玻璃罩边。axis='y' 贴墙朝 −Y，'x' 是伸出来的两面钟。"""
    n = 32 if HD else 14
    t = np.arange(n) * TAU / n
    uv = SIGN.uv("dial", np.stack([.5 + .5 * np.cos(t), .5 + .5 * np.sin(t)], 1))
    faces = ((-1,) if axis == "y" else (-1, 1))
    for s in faces:
        if axis == "y":
            V = np.stack([c[0] + 1.02 * r * np.cos(t), np.full(n, c[1] - thick), c[2] + 1.02 * r * np.sin(t)], 1)
            P, U = K.Piece(V, [tuple(range(n))]), uv
        else:
            V = np.stack([np.full(n, c[0] + s * thick / 2), c[1] + s * r * np.cos(t), c[2] + r * np.sin(t)], 1)
            P, U = K.Piece(V, [tuple(range(n))]), uv
        P.uv = U
        a.put(P, "hsignlit" if lit else "hsign", "#FFFFFF", 0, occ=.2)
    prof = [(r * .97, -thick / 2 - .02), (r * 1.02, -thick / 2 - .045), (r * 1.13, -thick / 2 - .02), (r * 1.13, thick / 2 + .02), (r * 1.02, thick / 2 + .045), (r * .97, thick / 2 + .02)]
    p = K.lathe(prof, n)
    p.turn(pi / 2, 0, 0) if axis == "y" else p.turn(0, pi / 2, 0)
    a.put(p.move(c[0], c[1] - (thick / 2 if axis == "y" else 0), c[2]), "wood" if axis == "y" else "metal", ring, .02, smooth=True)


def clocks(a, x0, x1, z0, z1, y, n=(4, 2), seed=0):
    """橱窗里、墙上挂着的一排排钟。"""
    r = np.random.default_rng(seed)
    for j in range(n[1]):
        for i in range(n[0]):
            rr = r.uniform(.11, .17)
            clockface(a, (lerp(x0, x1, (i + .5) / n[0]) + r.normal(0, .02), y, lerp(z0, z1, (j + .5) / n[1]) + r.normal(0, .02)), rr, "y", .05, ("#6B4C36", "#B99C6E", "#8C3A30", "#3A4A46")[(i + j) % 4])


def HonA(a):
    """月見堂時計店：转角的灰泥洋风小楼，正面贴墙一只大钟，墙外再伸出一只两面钟，街上老远就看得见。"""
    s = Shop(a, 7.2, 8.4, 6.75, 7.75, "#DAD0B8", "mortar", seed=1, roofc="#7F8A88")
    WALL, TR = s.wall, "#C9BEA4"
    low = [(.45, .62, 2.15, 2.05), (2.98, SILL, DOORW, DOORH), (5.20, .62, 1.60, 2.05)]
    up = [(.80, 4.55, 1.30, 1.45), (5.10, 4.55, 1.30, 1.45)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "mortar", hexk(WALL, .95), up, "mortar", WALL, 11, .60, "#5B6E66")
        show(a, *low[0], "warm", (("ceramic", .0), ("boxes", 1.42)), "#5A4636", 2, seed=3)
        show(a, *low[2], "warm", (("ceramic", .0), ("boxes", 1.42)), "#5A4636", 1, seed=8)
        clocks(a, .55, 2.5, 1.05, 2.0, .20 if HD else .045, (4, 2) if HD else (3, 1), 1)
        clocks(a, 5.28, 6.72, 1.05, 2.0, .20 if HD else .045, (3, 2) if HD else (2, 1), 2)
        entry(a, 2.98, style="glass", col="#5A4636", cell="slats")
        for i, h in enumerate(up):
            win(a, *h, "wood", ("lace", "drape")[i], i == 0, "#6E6A58", seed=i, grid=(2, 3))
        drip(s, up, WALL)
        for u in (.12, 2.62, 4.62, s.w - .12):                                                             # 壁柱从石脚通到檐口
            (a.B if HD else a.b)(u - .11, u + .11, -.07, .01, .03 if u in (.12, s.w - .12) else MID + .92, s.zf - .30, TR, "wall", **({"b": .012} if HD else {}))
            if HD:
                for zz, ww, h, p_ in ((s.zf - .66, .13, .05, .09), (s.zf - .60, .15, .07, .11)):
                    a.B(u - ww, u + ww, -p_, .01, zz, zz + h, hexk(TR, 1.05), "wall", .010)
        line(a, -.01, s.w + .01, 4.22, BAND, TR)
        line(a, -.015, s.w + .015, s.zf - .30, COR, TR)
        if HD:
            for i in range(24):
                u = lerp(.25, s.w - .25, i / 23)
                a.b(u - .055, u + .055, -.062, 0, s.zf - .44, s.zf - .32, hexk(TR, a.rng.normal(1.03, .03)), "wall", "k", 0, .5, occ=.5)
        signboard(a, "A", 1.05, 6.15, 3.46, 4.18, -.02, "#6B4C36", lamps=4)
        clockface(a, (s.w / 2, -.03, 5.62), .74, "y", .15, "#5A4030")
        if HD:                                                                                              # 大钟四周的月桂浮雕和钟顶的小檐
            Q.ring_relief(a, s.w / 2, 5.62, .86, .95, hexk(TR, 1.05), "wall", .05)
            for k in SIDES:
                for i in range(7):
                    t = -pi / 2 + k * (.35 + i * .34)
                    a.put(K.Piece([(s.w / 2 + 1.02 * cos(t) - .05, -.02, 5.62 + 1.02 * sin(t)), (s.w / 2 + 1.02 * cos(t), -.055, 5.62 + 1.02 * sin(t) - .05), (s.w / 2 + 1.02 * cos(t) + .05, -.02, 5.62 + 1.02 * sin(t)), (s.w / 2 + 1.02 * cos(t), -.05, 5.62 + 1.02 * sin(t) + .09)], [(0, 1, 3), (1, 2, 3)]).box_uv(), "wall", hexk(TR, .92), 0, occ=.3)
        # 伸出墙外的两面钟：站在街上顺着街看得见
        xc, yc, zc = .42, -.92, 5.35
        clockface(a, (xc, yc, zc), .50, "x", .20, "#3A4A46")
        for zz, d in ((zc + .62, .0), (zc - .62, .0)):
            a.bar((xc, yc - .10, zz), (xc, .02, zz), .05, .05, IRON, "metal")
        a.bar((xc, yc, zc - .62), (xc, yc, zc - .55), .05, .05, IRON, "metal", up=(0, 1, 0)), a.bar((xc, yc, zc + .55), (xc, yc, zc + .62), .05, .05, IRON, "metal", up=(0, 1, 0))
        upright(a, "A", s.w - .42, 4.55, 6.75, .62)
        notice(a, 2.70, 1.25, "enamel1", .17, .44)
        pots(a, [(.20, -.24, .13, .40, "#8E9A94", "#E9B64A"), (5.02, -.24, .12, .34, "#B96F4E", "#E9596A")])
        if HD:
            Q.bench(a, 6.15, -.26, 1.15, .30, .40, "#8A6A4C")
            Q.lampbox(a, 2.78, 2.62), Q.lampbox(a, 5.03, 2.62)
    s.cap(col="#8FA39B")
    return s


def HonB(a):
    """美容室すみれ：通体青绿马赛克瓷砖，二楼一条横窗，竖着三道白肋。"""
    s = Shop(a, 6.0, 8.4, 6.45, 7.35, "#86B0A6", "tin", sidec="#C9CCC2", seed=2, roofc="#8C9490")
    low = [(.40, .86, 2.35, 1.75), (3.70, SILL, DOORW, DOORH)]
    up = [(.55, 4.62, 1.50, 1.20), (2.25, 4.62, 1.50, 1.20), (3.95, 4.62, 1.50, 1.20)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "mosaic", "#7BA59B", up, "mosaic", s.wall, 21)
        show(a, *low[0], "plant", (("vases", .0),), "#EDE7DA", 2, seed=5)
        entry(a, 3.70, style="glass", col="#D9707E", cell="plant", note="closed")
        for i, h in enumerate(up):
            win(a, *h, "steel", ("lace", "lace", "plant")[i], i == 1, "#F1ECE0", seed=20 + i, grid=(2, 2))
        for u in (.30, 2.15, 3.85, 5.70):                                                                   # 白肋
            (a.B if HD else a.b)(u - .055, u + .055, -.16, .0, 4.30, s.zf - .02, "#F1ECE0", "wall", **({"b": .02} if HD else {}))
        a.b(.20, 5.80, -.20, 0, 5.98, 6.08, "#F1ECE0", "wall", "k", 0)
        signboard(a, "B", .75, 5.25, 3.46, 4.16, -.02, "#F1ECE0", lamps=3)
        upright(a, "B", .20 + .14, 4.40, 6.40, .58)
        drip(s, up, "#6E968C", .80)
        notice(a, 3.06, 1.30, "film", .36, .60)
        pots(a, [(.36, -.24, .14, .44, "#F1ECE0", "#E9596A"), (2.98, -.22, .11, .30, "#D9707E", "#F6F2E8"), (5.76, -.22, .12, .42, "#F1ECE0", "#B98AC0")])
        if HD:
            Q.hangbasket(a, 3.30, -.30, 2.75, ("#E9596A", "#F6F2E8"), .8)
            Q.bench(a, 1.55, -.24, 1.3, .28, .38, "#E9DFC8")
    s.cap(col="#E6E1D4")
    return s


def eaves2(a, w, zt, col, wood):
    """木造的一二层之间：出梁和一排小椽头，挡在招牌后面。"""
    a.beam((0, -.05, zt), (w, -.05, zt), .12, .20, wood, "wood")
    if HD:
        for i in range(int(w / .60) + 1):
            u = min(.12 + i * .60, w - .12)
            a.b(u - .045, u + .045, -.20, 0, zt + .10, zt + .20, hexk(wood, 1.08), "wood", "k", .03, .5)


def bay(a, x, z, w, h, col, cell, lit, seed=0):
    """出格子：伸出墙面二十厘米的木格子窗，下面有托木，顶上一片薄檐。"""
    d = .20
    a.hold = getattr(a, "hold", []) + [(x - .15, x + w + .15, -.45, z - .25, z + h + .20)]
    pic(a, x + .04, x + w - .04, z + .05, z + h - .05, -.02 if HD else -d - .005, cell, (0, 0, 1, 1), lit)
    if not HD:
        for u in np.linspace(x, x + w, 7):
            a.b(u - .03, u + .03, -d - .03, -d, z, z + h, col, "wood", "ktb", 0)
        a.b(x - .03, x + w + .03, -d - .03, 0, z - .07, z, col, "wood", "k", 0), a.b(x - .05, x + w + .05, -d - .10, 0, z + h, z + h + .07, hexk(col, .9), "wood", "k", 0)
        for s in SIDES:
            u = x if s < 0 else x + w
            a.b(*sorted((u, u - s * .02)), -d, 0, z, z + h, hexk(col, .7), "wood", "ktb", 0)
        return
    for u in np.linspace(x + .02, x + w - .02, int(w / .088)):
        a.b(u - .012, u + .012, -d - .012, -d + .012, z, z + h, hexk(col, a.rng.normal(1.05, .06)), "wood", "tb", .03, .4)
    for s in SIDES:
        u = x if s < 0 else x + w
        for v in np.linspace(-d + .03, -.02, 3):
            a.b(u - .012, u + .012, v - .012, v + .012, z, z + h, col, "wood", "tb", .03, .4)
    for zz, t in ((z - .02, .05), (z + h * .5, .03), (z + h - .02, .05)):
        a.b(x - .02, x + w + .02, -d - .022, -d + .018, zz, zz + t, col, "wood", "", .03, .5)
    a.B(x - .05, x + w + .05, -d - .05, .01, z - .08, z - .02, hexk(col, 1.05), "wood", .010)
    a.B(x - .06, x + w + .06, -d - .13, .01, z + h + .03, z + h + .075, hexk(col, .92), "wood", .010)
    for u in np.linspace(x + .15, x + w - .15, 3):
        a.beam((u, .0, z - .15), (u, -d - .02, z - .10), .07, .09, col, "wood")


def HonC(a):
    """織物 山辺屋：织布人家的木造町家，低矮的二楼一整排出格子，瓦屋面，暖帘。"""
    s = Shop(a, 8.0, 8.4, 5.62, None, "#CDBE9E", "clap", "gable", "#5E666C", "#8A745A", 3, .46, .62)
    WOOD = "#5E4634"
    low = [(.55, .72, 2.20, 1.80), (3.32, SILL, DOORW, DOORH), (5.62, .52, 1.90, 2.05)]
    with a.at(*s.S["F"][:2]):
        front(s, low[1:], "mortar", "#D6C8A8", [], "mortar", "#CFC0A0", 31)
        s.log("win", "F", low[0])
        for u in (.09, 3.12, 5.40, s.w - .09):
            a.beam((u, -.035, .02), (u, -.035, s.top - .02), .17, .10, WOOD, "wood", up=(0, 1, 0))
        a.beam((0, -.035, 2.74), (s.w, -.035, 2.74), .10, .18, WOOD, "wood")
        eaves2(a, s.w, MID + .02, WOOD, WOOD)
        if HD:
            Q.clap(a, 3.02, .18, .66, "#7A6048", [], .16, x0=.20, batten=.40)
        bay(a, .62, .78, 2.05, 1.66, WOOD, "slats", True, 1)
        entry(a, 3.32, style="wood", col=WOOD, cell="slats")
        show(a, *low[2], "rice", (("covers", .0), ("covers", .42), ("boxes", .92)), WOOD, 1, "wood", 4)
        if HD:                                                                                              # 橱窗里一卷卷甲斐绢
            for i in range(9):
                c = ("#B5432F", "#33566F", "#E3B24C", "#5E7F54", "#8C5A7A", "#EDE3CC", "#3F7F7A", "#D98A92", "#6A4A34")[i]
                a.put(K.lathe([(.055, 0), (.055, .62)], 9).turn(0, .06 * (i % 3 - 1), 0).move(5.76 + i * .20, .10, .56), "cloth", c, .02, smooth=True)
        bay(a, .50, 4.46, 3.0, .86, WOOD, "shoji", True, 2)
        bay(a, 4.50, 4.46, 3.0, .86, WOOD, "shoji", False, 3)
        a.hold = getattr(a, "hold", []) + [(-.1, .3, -.62, 3.4, 5.9), (s.w - .3, s.w + .1, -.62, 3.4, 5.9)]
        for u in (.0, s.w - .16):                                                                          # 二楼两头的袖壁
            a.b(u, u + .16, -.48, .0, 3.62, s.z + .06, "#E3DBC6", "wall", "k", 0)
            a.b(u - .0, u + .16, -.52, -.48, 3.58, s.z + .08, WOOD, "wood", "", 0)
        signboard(a, "C", 1.55, 6.45, 3.50, 4.22, -.10, WOOD, lit=False, lamps=3)
        if HD:
            Q.norens(a, "noren_fuji", 3.36, 5.14, 1.72, 2.30, -.17, 4, inset=.08)
        upright(a, "C", s.w - .46, 4.30, 5.55, .40, .55, frame=WOOD)
        pots(a, [(3.02, -.26, .15, .52, "#6B5344", None), (5.42, -.24, .13, .40, "#8E9A94", "#D98AB0")])
        notice(a, 2.88, 1.35, "sashi", .17, .29)
        if HD:
            Q.bench(a, 1.62, -.40, 1.6, .28, .40, "#8A6A4C", felt="#B5432F")
            Q.lantern(a, 3.05, -.30, 2.62, "lant_red", .9)
    return s


def HonD(a):
    """金物店 マルトミ：晒白的波纹铁皮立面，往下淌锈，二楼挂着手写的旧看板，门口全是水桶扫帚。"""
    s = Shop(a, 6.6, 8.4, 6.05, 7.15, "#A9B4AE", "tin", sidec="#98A29C", seed=4, roofc="#94705E")
    low = [(.35, .50, 1.95, 2.15), (2.55, SILL, DOORW, DOORH), (4.70, .50, 1.55, 2.15)]
    up = [(.50, 4.60, 1.55, 1.10), (4.55, 4.60, 1.55, 1.10)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "clap", "#8A7A62", up, "tin", s.wall, 41)
        show(a, *low[0], "rice", (("cans", .0), ("boxes", .45), ("cans", .95), ("boxes", 1.4)), "#7C8683", 2, seed=6)
        show(a, *low[2], "shop", (("bottles", .0), ("boxes", .5), ("cans", 1.0)), "#7C8683", 1, seed=2)
        entry(a, 2.55, style="glass", col="#7C8683", cell="slats")
        for i, h in enumerate(up):
            win(a, *h, "alu", ("blind", "drape")[i], i == 1, hood="#7E8E88", seed=40 + i)
        flat(a, "kanban", 2.36, 4.24, 4.62, 5.58, -.075)
        (a.B if HD else a.b)(2.32, 4.28, -.070, -.03, 4.58, 5.62, "#7A6450", "wood", **({"b": .01} if HD else {}))
        signboard(a, "D", .55, 6.05, 3.46, 4.20, -.02, "#8C5A44", lit=False, lamps=3)
        upright(a, "D", .34, 4.35, 6.35, .58, lit=False)
        if HD:
            for u, z, h in ((1.0, 6.9, .9), (2.2, 6.95, .6), (4.4, 6.9, 1.1), (5.7, 6.95, .7), (3.3, 4.55, .4)):      # 锈水
                Q.streak(a, u, z, .10, h, "#9A7A62", .80, "metal", -.048, (1, .86, .74))
            for i, c in enumerate(("#8FA3A8", "#5F8F8C", "#C9583F")):
                Q.bucket(a, .55 + i * .34, -.30, 0, .13, .23, c, "metal", False)
            for i in range(4):
                Q.broom(a, 2.36 - i * .10, -.10, 0, (.02 * i, .10))
            for i in range(3):
                Q.bucket(a, 4.95, -.28, .02 + i * .07, .15, .24, "#8FA3A8", "metal", False)
            a.tube([(5.55, -.36, .02), (5.55, -.06, 2.30)], .022, "#C9A66C", "wood", 6), a.tube([(5.93, -.36, .02), (5.93, -.06, 2.30)], .022, "#C9A66C", "wood", 6)
            for k in range(7):                                                                              # 靠墙的木梯
                q = (k + .7) / 7.4
                a.bar((5.55, -.36 + .30 * q, .02 + 2.28 * q), (5.93, -.36 + .30 * q, .02 + 2.28 * q), .035, .022, "#B8925A", "wood")
        else:
            T.crate(a, .9, -.28, 0, .95, .32, .24, None, "#8FA3A8"), T.crate(a, 5.2, -.28, 0, .7, .3, .3, None, "#8FA3A8")
        notice(a, 4.46, 1.40, "enamel3", .16, .42)
    s.cap(col="#8C7A6A")
    return s


def HonE(a):
    """喫茶 ロマン：三层窄楼，驼色瓷砖，圆角长窗，一层是红砖门脸，竖招牌三米高。"""
    s = Shop(a, 5.6, 8.4, 9.55, 10.25, "#D2B493", "mortar", sidec="#CFC3AE", seed=5, roofc="#8F938E")
    low = [(.40, .92, 1.75, 1.60), (2.55, SILL, DOORW, DOORH)]
    up = [(.95, 4.58, 1.65, 1.25), (2.95, 4.58, 1.65, 1.25), (.95, 7.40, 1.65, 1.25), (2.95, 7.40, 1.65, 1.25)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "mosaic", "#8E4E3C", up, "mosaic", s.wall, 51)
        show(a, *low[0], "diner", (("food", .0), ("food", .55)), "#5A4030", 2, "wood", 3)
        entry(a, 2.55, style="wood", col="#5A4030", cell="diner")
        for i, h in enumerate(up):
            win(a, *h, "steel", ("warm", "plant", "lace", "blind")[i], i < 2, "#5F564C", seed=50 + i, grid=(2, 1))
        for z in (4.30, 7.12):                                                                              # 每层一道水平出檐，把两扇窗框成一条
            a.b(.60, 5.0, -.16, 0, z + 1.64, z + 1.74, "#E9DFC8", "wall", "k", 0)
            a.b(.60, 5.0, -.12, 0, z + .12, z + .20, "#E9DFC8", "wall", "k", 0)
        for z in (6.70,):
            line(a, -.01, s.w + .01, z, BAND, "#E9DFC8")
        line(a, -.015, s.w + .015, s.zf - .20, COR, "#E9DFC8")
        drip(s, up, "#B89B7C", .82)
        signboard(a, "E", .75, 4.85, 3.46, 4.12, -.02, "#5A4030", lamps=3)
        upright(a, "E", s.w - .36, 4.90, 7.90, .80, .18, .10, "#5A4030")
        if HD:                                                                                              # 橱窗下的砖花台
            Q.lampbox(a, 4.72, 2.30)
            for i in range(6):
                Q.pot(a, .52 + i * .30, -.22, .30, .085, .13, "#B96F4E", .24, 12, flower=("#E9596A", "#F6D65C", None)[i % 3])
            a.B(.36, 2.24, -.36, -.06, 0, .30, "#8E4E3C", "stone", .02)
        else:
            a.b(.36, 2.24, -.36, -.06, 0, .30, "#8E4E3C", "stone", "b", 0)
        notice(a, 4.55, 1.10, "sale", .38, .48)
        pots(a, [(5.10, -.28, .16, .70, "#5A4030", None)])
    s.cap(col="#8F8474")
    return s


def arch_top(a, w, z0, z1, rise, col, trim):
    """女儿墙中间拱起来的一段：墙面、压顶线。返回最高点。"""
    n = 18 if HD else 8
    x = np.linspace(0, w, n + 1)
    t = np.clip((x / w - .5) / .36, -1, 1)
    top = z1 + rise * (np.cos(t * pi) * .5 + .5)
    V = np.concatenate([np.stack([x, 0 * x, 0 * x + z0], 1), np.stack([x, 0 * x, top], 1)])
    m = n + 1
    a.put(K.Piece(V, [(i, i + 1, m + i + 1, m + i) for i in range(n)]).box_uv(a.rng), "wall", col, 0, occ=.3)
    a.put(K.Piece(V + [0, .20, 0], [(i + 1, i, m + i, m + i + 1) for i in range(n)]).box_uv(a.rng), "wall", hexk(col, .84), 0, occ=.3)
    for i in range(n):
        p, q = A3(x[i], .08, top[i] + .035), A3(x[i + 1], .08, top[i + 1] + .035)
        a.beam(p, q + (q - p) * .06, .36, .09, trim, "stone")
    return float(top.max())


def HonF(a):
    """湖月写真館：白灰泥的照相馆，女儿墙中间拱起，圆窗，橱窗里摆着一张张相框。"""
    s = Shop(a, 6.4, 8.4, 6.35, 7.20, "#E6E1D2", "clap", sidec="#C6C2B2", seed=6, roofc="#7E8C92")
    TR = "#5E7F92"
    low = [(.42, .80, 2.0, 1.85), (2.86, SILL, DOORW, DOORH), (5.02, .80, 1.0, 1.85)]
    up = [(.70, 4.50, 1.05, 1.65), (4.65, 4.50, 1.05, 1.65)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "mortar", "#DAD6C8", up, "mortar", s.wall, 61, .64, "#7E97A3")
        show(a, *low[0], "drape", (("covers", .02),), TR, 1, seed=7)
        show(a, *low[2], "drape", (("covers", .02),), TR, 1, seed=1)
        if HD:                                                                                              # 相框：借室内画的几张画
            for i, (cell_, x, z, w_, h) in enumerate((("fuji_dusk", .62, 1.55, .52, .40), ("post_card", 1.28, 1.62, .34, .46), ("post_hike", 1.78, 1.50, .42, .56), ("fuji_dusk", 5.22, 1.70, .58, .44))):
                R.frame(a, x, x + w_, z, z + h, .10, .035, .025, ("#6B4C36", "#C2A05C")[i % 2], "wood")
                a.front(cell_, x + .03, x + w_ - .03, z + .03, z + h - .03, .095, mat="lit", occ=.2)
        entry(a, 2.86, style="glass", col=TR, cell="drape")
        for i, h in enumerate(up):
            win(a, *h, "wood", ("drape", "lace")[i], i == 1, "#5E7F92", seed=60 + i, grid=(1, 3))
        for u in (.14, 2.40, 4.00, s.w - .14):
            (a.B if HD else a.b)(u - .10, u + .10, -.06, .01, .03 if u in (.14, s.w - .14) else 4.30, s.zf - .06, "#F0ECE0", "wall", **({"b": .012} if HD else {}))
        zt = arch_top(a, s.w, s.zf - .02, s.zf + .02, .85, s.wall, "#8FA6B0")
        # 中间的圆窗，外面一圈浮雕
        n = 24 if HD else 12
        t = np.arange(n) * TAU / n
        c = (s.w / 2, 5.55)
        a.put(K.Piece(np.stack([c[0] + .46 * np.cos(t), np.full(n, -.020), c[1] + .46 * np.sin(t)], 1), [tuple(range(n))], None, np.stack([(Q.GC["warm"][0] + .5 + .46 * np.cos(t)) / 4, (Q.GC["warm"][1] + .5 + .46 * np.sin(t)) / 4], 1)), "glass", "#FFFFFF", 0, occ=.3)
        p = K.lathe([(.46, .0), (.46, .06), (.58, .06), (.60, .0)], n).turn(pi / 2, 0, 0).move(c[0], 0, c[1])
        a.put(p, "wall", "#F0ECE0", 0, smooth=True)
        for q in (0, pi / 2):
            d = A3(cos(q), 0, sin(q)) * .45
            a.bar(A3(c[0], -.035, c[1]) - d, A3(c[0], -.035, c[1]) + d, .035, .03, TR, "paint", up=(0, 1, 0))
        line(a, -.01, s.w + .01, 4.24, BAND, "#F0ECE0")
        signboard(a, "F", 1.0, 5.4, 3.46, 4.14, -.02, TR, lamps=3)
        upright(a, "F", s.w - .36, 4.55, 6.55, .56, frame=TR)
        drip(s, up, s.wall)
        if HD:
            Q.crack(a, [(1.9, 6.9), (1.95, 6.5), (1.86, 6.1), (1.98, 5.7)])
            Q.emblem(a, s.w / 2, 6.72, "flower", s.wall, TR, "wall")
            Q.lampbox(a, 2.66, 2.42)
        notice(a, 4.80, 1.45, "film", .16, .27)
        pots(a, [(2.62, -.22, .12, .36, "#8FA6B0", "#F6F2E8"), (4.92, -.22, .12, .36, "#8FA6B0", "#E9596A"), (6.18, -.20, .10, .30, "#B96F4E", None)])
    s.zf2 = zt
    return s


def HonG(a):
    """大和屋酒店：象牙色铁皮的二层杂货酒店，整面玻璃，啤酒箱、旗子、旧香烟窗口。"""
    s = Shop(a, 7.4, 8.4, 6.0, 6.95, "#E2D9C0", "tin", sidec="#CFC7B0", seed=7, roofc="#8A8F8B")
    low = [(.35, .42, 2.55, 2.22), (3.10, SILL, DOORW, DOORH), (5.25, .42, 1.15, 2.22), (6.55, 1.02, .62, 1.05)]
    up = [(.70, 4.70, 1.7, 1.15), (2.95, 4.70, 1.5, 1.15), (5.05, 4.70, 1.7, 1.15)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "clap", "#B8A27E", up, "clap", s.wall, 71)
        show(a, *low[0], "tea", (("bottles", .0), ("bottles", .42), ("cans", .84), ("boxes", 1.16), ("bottles", 1.55)), "#E3DECF", 3, seed=1)
        show(a, *low[2], "shop", (("bottles", .0), ("bottles", .50), ("bottles", 1.0), ("boxes", 1.5)), "#E3DECF", 1, seed=5)
        entry(a, 3.10, style="glass", col="#E3DECF", cell="shop")
        # 香烟窗口：小木框、台板、玻璃后面一格格烟盒
        x, z, w_, h = low[3]
        Q.reveal(a, x, z, w_, h, .06, "#8E4E3C", "paint")
        pic(a, x, x + w_, z, z + h, .055, "shop", (.1, .3, .5, .9))
        boxframe(a, x, z, w_, h, "#8E4E3C", .06, .05)
        a.b(x - .06, x + w_ + .06, -.24, 0, z - .06, z - .02, "#8E4E3C", "wood", "", 0)
        flat(a, "tobacco", x - .04, x + w_ + .04, z + h + .12, z + h + .56, -.065, "hlit"), a.b(x - .06, x + w_ + .06, -.060, 0, z + h + .10, z + h + .58, "#8E4E3C", "paint", "k", 0)
        for i, h_ in enumerate(up):
            win(a, *h_, "alu", ("lace", "drape", "blind")[i], i == 0, rail="#7E8E88" if i != 1 else None, seed=70 + i)
        signboard(a, "G", .45, 6.95, 3.46, 4.34, -.02, "#9C2F26", lamps=5)
        upright(a, "G", .36, 4.55, 6.45, .58, .18, frame="#9C2F26")
        crates(a, [(.62, -.28, 3, "#D9A33E"), (1.14, -.28, 2, "#D9A33E"), (1.66, -.28, 2, "#B5432F"), (5.35, -.26, 1, "#D9A33E")])
        if HD:
            Q.futon(a, 5.25, 5.22, 1.2, .55, -.19, "#F1EDE2", "#8FA9C4")
            Q.gacha(a, 6.20, -.24, 0, "#C9402E")
            Q.sudare(a, .75, 2.3, 4.72, 5.85, -.09)
            for i in range(4):                                                                             # 日本酒的草包酒樽
                x, z = 2.32 + (i % 2) * .40, (i // 2) * .41
                a.put(K.lathe([(.16, 0), (.19, .06), (.19, .34), (.16, .40), (.001, .40)], 13).move(x, -.26, z), "straw", "#CDAE72", .05, smooth=True)
                for h in (.07, .33):
                    a.put(K.lathe([(.188, h - .018), (.206, h), (.188, h + .018)], 13).move(x, -.26, z), "straw", "#96763F", 0, smooth=True)
                g = np.linspace(-.75, .75, 5)
                p = K.Piece([(x + .194 * sin(t), -.26 - .194 * cos(t), z + zz) for zz in (.10, .30) for t in g], [(k, k + 1, 6 + k, 5 + k) for k in range(4)])
                p.uv = SIGN.uv("v_G", np.array([(q / 4 if q else .02, v) for k in range(4) for q, v in ((k, .16), (k + 1, .16), (k + 1, .84), (k, .84))]) * [.98, 1])
                a.put(p, "hsign", "#FFFFFF", 0, smooth=True, occ=.2)
        notice(a, 5.06, 1.20, "sale", .16, .40)
    s.cap(col="#A9A292")
    return s


def HonH(a):
    """洋品のハナブサ：早就歇业的小店，卷帘门上的字褪得差不多了，旁边的玻璃门还开着，挂着「準備中」。"""
    s = Shop(a, 5.2, 5.4, 5.75, 6.65, "#B4BDB4", "tin", sidec="#A3ABA2", seed=8, roofc="#94705E")
    low = [(2.92, SILL, DOORW, DOORH)]
    up = [(.55, 4.55, 1.6, 1.10), (3.05, 4.55, 1.6, 1.10)]
    with a.at(*s.S["F"][:2]):
        front(s, low + [(.38, SILL, 2.20, 2.45)], "mortar", "#A9AFA4", up, "tin", s.wall, 81)
        s.open.pop()                                                                                        # 卷帘门不是窗，也不是门
        shutter(a, .38, 2.20, 2.45, painted="shutter")
        entry(a, 2.92, style="glass", col="#8E9A94", cell="blind", note="closed")
        for i, h in enumerate(up):
            win(a, *h, "alu", ("drape", "blind")[i], False, hood="#8C7A6A" if i else None, seed=80 + i)
        signboard(a, "H", .40, 4.80, 3.46, 4.12, -.02, "#7E8886", lit=False, lamps=0)
        upright(a, "H", .32, 4.35, 6.15, .54, lit=False)
        if HD:
            for u, z, h in ((.9, 6.45, 1.1), (2.4, 6.5, .8), (4.2, 6.45, 1.0)):
                Q.streak(a, u, z, .10, h, "#94785F", .80, "metal", -.048, (1, .86, .74))
            Q.flake(a, 2.76, 2.98, .12, .10, "#A9AFA4")
            Q.icebox(a, .75, -.30, 0, 0)
        pots(a, [(2.72, -.22, .12, .40, "#8E9A94", None), (1.35, -.24, .13, .55, "#B96F4E", "#E9B64A"), (1.75, -.22, .11, .30, "#B96F4E", None)])
        if HD:
            T.laundry(a, .45, 2.35, -.42, 5.95, 3)
            for u in (.45, 2.35):
                a.bar((u, .0, 6.0), (u, -.46, 5.96), .03, .03, "#9AA39F", "metal")
        notice(a, 2.70, 1.35, "enamel1", .15, .40)
    s.cap(col="#94785F")
    return s


def HonI(a):
    """本町薬局：白瓷砖配绿腰线，墙角伸出一块绿十字，门口的体重秤和旗子。"""
    s = Shop(a, 6.2, 8.4, 6.55, 7.45, "#E9E8DF", "mortar", sidec="#D6D4C8", seed=9, roofc="#8A9490")
    GR = "#3F8A62"
    low = [(.38, .60, 2.45, 2.05), (3.25, SILL, DOORW, DOORH)]
    up = [(.55, 4.62, 2.2, 1.20), (3.45, 4.62, 2.2, 1.20)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "mosaic", "#DDDDD2", up, "mosaic", s.wall, 91)
        a.b(.02, s.w - .02, -.030, 0, .02, .46, GR, "mosaic", "k", 0)
        show(a, *low[0], "rice", (("tins", .0), ("boxes", .42), ("boxes", .84), ("bottles", 1.25)), "#F1EFE4", 2, seed=9)
        entry(a, 3.25, style="glass", col="#F1EFE4", cell="slats")
        for i, h in enumerate(up):
            win(a, *h, "steel", ("blind", "lace")[i], i == 0, "#F6F4EA", seed=90 + i, grid=(3, 1))
        for z, h_ in ((4.36, .10), (6.10, .10), (6.30, .05)):
            a.b(.0, s.w, -.05, 0, z, z + h_, GR, "wall", "k", 0)
        signboard(a, "I", .85, 5.35, 3.46, 4.16, -.02, "#F1EFE4", lamps=3)
        upright(a, "I", .34, 4.45, 6.40, .58, frame="#F1EFE4")
        # 绿十字：贴墙一只，夜里亮
        for q in ((-.36, .36, -.12, .12), (-.12, .12, -.36, .36)):
            a.b(5.72 + q[0] * .8, 5.72 + q[1] * .8, -.12, 0, 6.72 + q[2] * .8, 6.72 + q[3] * .8, GR, "paint", "k", 0)
        drip(s, up, "#CFCDC0", .84)
        if HD:
            with a.at((5.55, -.28, 0)):                                                                    # 旧体重秤
                a.B(-.20, .20, -.16, .16, 0, .10, "#C9402E", "metal", .02)
                a.B(-.05, .05, .05, .13, .10, 1.10, "#E9E4D6", "metal", .015)
                a.put(K.lathe([(.001, -.05), (.17, -.05), (.17, .05), (.001, .05)], 14).turn(pi / 2, 0, 0).move(0, .08, 1.24), "metal", "#E9E4D6", 0)
                a.disc("scale", (0, .026, 1.24), .15)
        notice(a, 2.98, 1.30, "enamel2", .17, .42)
        pots(a, [(3.02, -.24, .13, .44, "#F1EFE4", None), (5.95, -.24, .12, .38, "#F1EFE4", "#F6D65C")])
    s.cap(col=GR)
    return s


def HonJ(a):
    """靴とカバン フジヤ：褪色蓝的灰泥立面带竖肋，屋顶上立着三角小招牌，橱窗两进。"""
    s = Shop(a, 6.8, 8.4, 6.25, 7.60, "#8FA9B8", "tin", sidec="#BFC0B6", seed=10, roofc="#7E8C92")
    low = [(.35, .55, 2.15, 2.10), (2.82, SILL, DOORW, DOORH), (5.00, .55, 1.45, 2.10)]
    up = [(.85, 4.65, 1.45, 1.20), (2.68, 4.65, 1.45, 1.20), (4.50, 4.65, 1.45, 1.20)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "mosaic", "#D9C9A6", up, "mortar", s.wall, 101)
        show(a, *low[0], "sage", (("boxes", .0), ("ceramic", .55), ("boxes", 1.1)), "#E6DFCB", 2, seed=3)
        show(a, *low[2], "sage", (("boxes", .0), ("ceramic", .55), ("boxes", 1.1)), "#E6DFCB", 1, seed=6)
        entry(a, 2.82, style="glass", col="#E6DFCB", cell="slats")
        for i, h in enumerate(up):
            win(a, *h, "alu", ("lace", "sky", "drape")[i], i == 2, "#E6E3D8", seed=100 + i)
        for i in range(14 if HD else 7):                                                                   # 竖肋：窗上那一段
            u = lerp(.2, s.w - .2, (i + .5) / (14 if HD else 7))
            a.b(u - .045, u + .045, -.055, 0, 6.12, s.zf - .16, hexk(s.wall, 1.12), "wall", "k", .02, .5)
        line(a, -.01, s.w + .01, 6.02, BAND, "#D9E0E0")
        line(a, -.015, s.w + .015, s.zf - .16, COR, "#D9E0E0")
        signboard(a, "J", .60, 6.20, 3.46, 4.22, -.02, "#F1D27E", lamps=4)
        upright(a, "J", s.w - .36, 4.45, 6.45, .60, frame="#6B5344")
        drip(s, up, s.wall, .80)
        if HD:
            Q.flake(a, 2.45, 5.6, .14, .22, s.wall), Q.patch(a, 6.4, 5.4, .4, .5, hexk(s.wall, 1.06))
            with a.at((5.70, -.30, 0)):                                                                    # 门口的特价花车
                a.B(-.46, .46, -.20, .20, .42, .60, "#C9A66C", "wood", .012)
                for x, y in ((-.42, -.16), (.42, -.16), (-.42, .16), (.42, .16)):
                    a.b(x - .02, x + .02, y - .02, y + .02, 0, .42, "#A98660", "wood", "tb")
                for i in range(8):
                    c = ("#5A4030", "#8C4A36", "#2E2A28", "#A33F34")[i % 4]
                    for k in (0, 1):
                        a.put(R.ball(.036, .085, .040, 7, 4).move(-.38 + i * .108 + k * .046, -.06 + .12 * (i % 2), .625), "paint", c, 0, smooth=True)
                tx(a, "sale", [(-.16, -.21, .20), (.16, -.21, .20), (.16, -.21, .60), (-.16, -.21, .60)], "hprint")
        else:
            T.crate(a, 5.70, -.28, 0, .9, .36, .55, None, "#C9A66C")
        pots(a, [(2.62, -.22, .12, .40, "#E6DFCB", "#E9596A"), (4.86, -.22, .12, .40, "#E6DFCB", "#E9596A")])
    s.cap(col="#6E8492")
    return s


def HonK(a):
    """御菓子司 松風堂：焦褐木板的点心铺，瓦顶，白暖帘，檐下一排灯笼。"""
    s = Shop(a, 6.6, 8.4, 5.42, None, "#7A6048", "clap", "gable", "#6B6E70", "#7A6654", 11, .50, .62)
    WOOD = "#4E3A2C"
    low = [(.42, .62, 1.85, 1.95), (2.62, SILL, DOORW, DOORH), (4.82, .62, 1.35, 1.95)]
    up = [(.80, 4.44, 1.9, .84), (3.90, 4.44, 1.9, .84)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "clap", "#7A6048", [], "clap", "#7A6048", 111)
        for u in (.08, 2.46, 4.64, s.w - .08):
            a.beam((u, -.045, .02), (u, -.045, 2.74), .15, .10, WOOD, "wood", up=(0, 1, 0))
        a.beam((0, -.05, 2.74), (s.w, -.05, 2.74), .11, .18, WOOD, "wood")
        eaves2(a, s.w, MID + .02, WOOD, WOOD)
        show(a, *low[0], "slats", (("tea_bowls", .0), ("tins", .48), ("boxes", 1.0)), WOOD, 1, "wood", 2)
        show(a, *low[2], "tea", (("food", .0), ("tins", .52), ("boxes", 1.0)), WOOD, 1, "wood", 5)
        entry(a, 2.62, style="wood", col=WOOD, cell="slats")
        for i, h in enumerate(up):
            bay(a, h[0] - .05, h[1], h[2] + .1, h[3], WOOD, "shoji", i == 1, 110 + i)
        signboard(a, "K", 1.05, 5.55, 3.50, 4.20, -.10, "#8A6A4C", lit=False, lamps=2)
        if HD:
            Q.norens(a, "noren_tea", 2.66, 4.44, 1.74, 2.30, -.17, 4, inset=.08)
            for i in range(4):
                Q.lantern(a, .75 + i * 1.7 - (.05 if i else 0), -.105, 2.72, "lant_tea" if i % 2 else "lant_red", .65)
            Q.bench(a, 1.35, -.32, 1.5, .30, .40, "#8A6A4C", felt="#B5432F")
        upright(a, "K", .40, 4.30, 5.35, .36, .60, frame=WOOD)
        pots(a, [(2.40, -.24, .14, .55, "#4E5A54", None), (4.62, -.24, .13, .50, "#4E5A54", "#F6F2E8"), (6.20, -.24, .12, .34, "#8E9A94", None)])
        notice(a, 4.52, 1.55, "sashi", .16, .27, -.11)
    return s


def HonL(a):
    """理容サトウ：窄门脸的理发店，白铁皮配蓝边，门边转着三色灯柱。"""
    s = Shop(a, 5.4, 5.4, 5.95, 6.85, "#E3E5DE", "tin", sidec="#C3C7BE", seed=12, roofc="#8A9490")
    BL = "#3F6C9A"
    low = [(.42, .90, 1.95, 1.70), (2.95, SILL, DOORW, DOORH)]
    up = [(.60, 4.55, 1.7, 1.10), (3.10, 4.55, 1.7, 1.10)]
    with a.at(*s.S["F"][:2]):
        front(s, low, "mosaic", "#C9D6DC", up, "clap", s.wall, 121)
        show(a, *low[0], "frost", (("bottles", .0),), "#F1EFE4", 2, seed=4)
        entry(a, 2.95, style="glass", col="#F1EFE4", cell="frost")
        a.b(.02, s.w - .02, -.045, 0, .02, .28, BL, "stone", "k", 0)
        for i, h in enumerate(up):
            win(a, *h, "alu", ("drape", "lace")[i], i == 0, "#E6E8E2", rail=BL if i else None, seed=120 + i)
        signboard(a, "L", .55, 4.85, 3.46, 4.16, -.02, BL, lamps=3)
        upright(a, "L", s.w - .34, 4.35, 6.15, .54, frame=BL)
        # 三色灯柱
        x, z = 2.68, 1.55
        n = 14 if HD else 8
        g = np.linspace(-pi, pi, n + 1)
        V = [(x + .085 * sin(t), -.17 - .085 * cos(t), z + zz) for zz in (0, .62) for t in g]
        pc = K.Piece(V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
        pc.uv = PRINT.uv("pole", np.array([q for i in range(n) for q in ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))]))
        a.put(pc, "hlit", "#FFFFFF", 0, smooth=True, occ=.1)
        for zz in (z - .10, z + .62):
            a.put(K.lathe([(.05, -.02), (.11, 0), (.11, .08), (.06, .11), (.001, .115)], n).move(x, -.17, zz), "metal", "#C9CCC8", 0, smooth=True)
            a.b(x - .03, x + .03, -.12, 0, zz + .02, zz + .06, "#C9CCC8", "metal")
        pots(a, [(.35, -.22, .12, .36, "#F1EFE4", "#E9596A"), (5.02, -.22, .13, .50, "#3F6C9A", None)])
        notice(a, .14, 1.35, "enamel2", .16, .42)
        if HD:
            Q.bench(a, 1.45, -.26, 1.2, .28, .40, "#8E9A94")
            Q.streak(a, 1.0, 6.7, .09, .7, "#A98F74", .85, "wall", -.05, (1, .9, .8))
    s.cap(col=BL)
    return s


KINDS = [HonA, HonB, HonC, HonD, HonE, HonF, HonG, HonH, HonI, HonJ, HonK, HonL]
NAMES = [f.__name__ for f in KINDS]
LEAN = (.0015, .012)                                                                                       # 整屋微歪：挨得近，只歪一点点


# ============================================================================ 街道件：X 沿街，−Y 朝路心，原点在人行道面上
BLK, POLEC, BLUE_ = "#2C2928", "#4B3C34", "#6F8D9C"
WALLV, POSTY, LAMPV = 8.40, -2.40, 5.70                                                                    # 店面墙线、拱廊柱（相对墙线）、路灯和电杆离路心多远
HOOKS = dict(top=[(-.85, 10.42), (-.30, 10.42), (.85, 10.42)], mid=[(-.62, 9.42), (.62, 9.42)], low=[(-.17, 7.34), (-.17, 7.00)])      # 电杆上挂线的点（y, z）


def bell(a, x, y, z):
    """梯形的铃铛灯：上窄下宽的四面玻璃罩，黑铁框，顶上一只小帽。z 是挂点。"""
    t, b, h = .145, .268, .68
    z0 = z - .16
    lo, hi = [(sx * b, sy * b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(sx * t, sy * t) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4
        P = [(x + lo[i][0] * .96, y + lo[i][1] * .96, z0 - h), (x + lo[j][0] * .96, y + lo[j][1] * .96, z0 - h), (x + hi[j][0] * .96, y + hi[j][1] * .96, z0), (x + hi[i][0] * .96, y + hi[i][1] * .96, z0)]
        tx(a, "blank", P, "hlit", rect=(.2, .2, .8, .8), k=np.array([1.12, 1.12, 1.30, 1.30]))
        a.bar((x + lo[i][0], y + lo[i][1], z0 - h - .01), (x + hi[i][0], y + hi[i][1], z0 + .01), .026, .026, BLK, "metal")
        a.bar((x + lo[i][0], y + lo[i][1], z0 - h), (x + lo[j][0], y + lo[j][1], z0 - h), .036, .030, BLK, "metal")
        a.bar((x + hi[i][0], y + hi[i][1], z0), (x + hi[j][0], y + hi[j][1], z0), .030, .026, BLK, "metal")
        m = (A3(*lo[i], 0) + A3(*lo[j], 0)) / 2, (A3(*hi[i], 0) + A3(*hi[j], 0)) / 2                       # 每面中间一根细梃
        a.bar(A3(x, y, z0 - h) + m[0], A3(x, y, z0) + m[1], .014, .014, BLK, "metal", caps=False)
    a.put(K.lathe([(t * 1.55, -.015), (t * 1.50, .015), (t * .75, .075), (.035, .10), (.030, .16), (.001, .165)], 4).turn(0, 0, pi / 4).move(x, y, z0), "metal", BLK, 0)
    a.put(K.Piece([(x + p, y + q, z0 - h + .004) for p, q in lo], [(3, 2, 1, 0)], None, PRINT.uv("blank", np.full((4, 2), .5))), "hlit", "#FFF3D2", 0, occ=.1)


def Lamp(a):
    """本町通的路灯：细黑方柱，两道弯臂伸向路心，一高一低吊着两盏铃铛灯。"""
    a.B(-.055, .055, -.055, .055, .10, 6.05, BLK, "metal", .010)
    a.B(-.13, .13, -.13, .13, 0, .10, "#3A3635", "metal", .015)
    a.put(K.lathe([(.060, 0), (.075, .03), (.045, .07), (.020, .12), (.001, .13)], 8).move(0, 0, 6.05), "metal", BLK, 0, smooth=True)
    for z0, reach, drop in ((5.12, 1.55, .0), (4.18, .82, .0)):
        g = np.linspace(-pi / 2, 0, 7)
        r_ = .42 if reach > 1 else .34
        base = -(reach - r_ - .34)
        P = [(0, 0, z0), (0, base, z0)] + [(0, base + r_ * cos(t) * -1, z0 + r_ + r_ * sin(t)) for t in g[1:]]
        zt = z0 + r_ + .22
        P += [(0, base - r_, zt - .05)]
        for p, q in zip(P[:-1], P[1:]):
            a.bar(p, q, .044, .040, BLK, "metal", up=(1, 0, 0))
        a.bar((0, -.02, zt), (0, -reach - .16, zt), .050, .036, BLK, "metal")                              # 上面的横杆，灯挂在外头
        a.bar((0, -reach - .16, zt - .03), (0, -reach - .16, zt + .05), .05, .05, BLK, "metal", up=(0, 1, 0))
        a.tube([(0, -reach, zt), (0, -reach, zt - .10)], .012, BLK, "metal", 4)
        bell(a, 0, -reach, zt - .06)
        for zz in (z0, zt):
            a.b(-.075, .075, -.075, .075, zz - .045, zz + .045, "#3A3635", "metal")
    a.b(-.10, .10, -.062, -.056, 2.05, 2.36, "#8E9490", "metal", "k", 0)                                    # 编号牌
    a.b(-.05, .05, .056, .085, .62, .98, "#4A4644", "metal", "f", 0)                                         # 检修门
    a.tube([(.03, .075, .98), (.02, .075, 3.6), (.0, .06, 4.1)], .010, "#3E3A38", "paint", 3, False)
    return [("lantern", (0, -1.55, 5.10), 7.5), ("lantern", (0, -.82, 4.10), 6.0)], [(-.09, .09, -.09, .09, 0, 6.1), (-.05, .05, -1.72, 0, 5.62, 5.80), (-.05, .05, -1.0, 0, 4.62, 4.78)], []


def Pole(a):
    """老式电杆：褐漆钢管柱，两道横担、瓷瓶、变压器、一卷卷的通信线。"""
    r = a.rng
    zs = np.array([-.3, 1.4, 3.4, 5.6, 7.8, 9.6, 10.8])
    a.put(K.tube(np.stack([.010 * np.sin(zs * .6), .012 * np.sin(zs * .5 + 1), zs], 1), .165 - .006 * zs, 11, r, .003), "wood", POLEC, .02, smooth=True, k=1 + np.repeat(r.normal(0, .06, 7), 11))
    a.put(K.lathe([(.11, 0), (.10, .05), (.001, .07)], 10).move(0, 0, 10.78), "metal", "#6E625A", 0, smooth=True)
    for i in range(6):
        a.put(K.lathe([(.168, .30 + i * .26), (.166, .30 + (i + 1) * .26)], 11), "paint", ("#D9A840", "#3E3C3B")[i % 2], .02, smooth=True)
    a.b(-.10, .10, -.185, -.15, 2.30, 2.66, "#E6E3D8", "paint", "", 0)
    flat(a, "chome", -.095, .095, 2.52, 2.585, -.187, "hprint")
    a.front("notes", -.09, .09, 2.31, 2.50, -.187, mat="print", occ=.3)
    for i in range(12):
        z, s = 3.0 + i * .44, 1 if i % 2 else -1
        a.bar((s * .09, 0, z), (s * .28, 0, z + .015), .022, .022, "#5E5650", "metal")
    for z, hw in ((10.18, 1.05), (9.18, .82)):
        for dx in (-.115, .115):
            a.beam((dx, -hw, z), (dx, hw, z), .045, .085, "#6E625A", "metal", .008)
        for s in SIDES:
            a.bar((0, s * hw * .72, z - .03), (0, 0, z - .50), .032, .032, "#6E625A", "metal")
    for y, z in HOOKS["top"] + HOOKS["mid"]:
        Q.insulator(a, 0, y, z - .22, 1.0 if z > 10 else .8, n=8)
    for y in (-.42, .34):
        Q.insulator(a, 0, y, 9.20, .8, "#8A5E4A", 7)
    # 变压器和吊架
    for z in (7.62, 8.44):
        a.beam((.05, 0, z), (.05, .62, z), .30, .05, "#6E625A", "metal")
    a.put(K.lathe([(.24, 0), (.28, .05), (.29, .12), (.29, .80), (.31, .82), (.31, .88), (.20, .98), (.001, 1.01)], 13, r, .003).move(0, .50, 7.66), "metal", "#A7ACA6", 0, smooth=True)
    for i in range(8):
        t = TAU * i / 8 + .2
        c = A3(cos(t), sin(t), 0)
        a.bar(c * .305 + [0, .50, 7.84], c * .305 + [0, .50, 8.38], .028, .045, "#9BA09A", "metal", up=tuple(c), caps=False)
    for q in (-.12, .12):
        Q.insulator(a, q, .50, 8.64, .62, n=7)
        a.tube([(q, .50, 8.80), (q * 1.8, .55, 9.0), (q * .4, .36, 9.36)], .010, BLK, "paint", 3, False)
    # 通信线：线盒、盘着的余线
    a.B(-.42, .42, -.26, -.14, 7.22, 7.36, "#3E4042", "paint", .02), a.B(-.12, .12, -.34, -.14, 6.20, 6.56, "#B9B8AE", "metal", .02)
    for k in range(3):
        g = np.linspace(0, TAU, 12)
        a.put(K.tube(np.stack([.30 + .19 * np.cos(g + k), 0 * g - .17 - .02 * k, 6.62 + .21 * np.sin(g + k)], 1), .012, 3, caps=False, up=(0, 1, 0)), "paint", BLK, 0, smooth=True)
    a.tube([(.03, .14, 9.0), (.05, .16, 7.0), (.04, .165, 4.5), (.03, .17, 2.0)], .020, "#4A4442", "paint", 5)
    for z in (2.4, 4.4, 6.4):
        a.put(K.lathe([(.168 - .006 * z, -.025), (.176 - .006 * z, 0), (.168 - .006 * z, .025)], 11).move(0, 0, z), "metal", "#8E8A84", 0, smooth=True)
    for i in range(4):
        Q.tuft(a, .22 * cos(i * 1.6), .22 * sin(i * 1.6), 0, 4, .12)
    return [], [(-.17, .17, -.17, .17, 0, 10.8), (-.16, .16, -1.05, 1.05, 10.1, 10.3), (-.16, .16, -.82, .82, 9.1, 9.3), (-.32, .32, .18, .82, 7.6, 8.7)], []


def frame_(a, z0, z1, col):
    """拱廊的铁架：路缘一根细黑柱、两只斜撑，墙上和前沿各一道横梁，三根斜梁。z0 前沿、z1 墙边。"""
    y0, y1 = POSTY - .02, -.03
    zz = lambda y: lerp(z0, z1, (y - y0) / (y1 - y0))
    a.B(-.040, .040, POSTY - .040, POSTY + .040, .06, z0 - .04, col, "metal", .008)
    a.B(-.10, .10, POSTY - .10, POSTY + .10, 0, .06, "#4A4644", "metal", .012)
    for s in SIDES:
        a.bar((s * .03, POSTY, z0 - .62), (s * .46, POSTY, z0 - .10), .030, .024, col, "metal", up=(0, 1, 0))
    a.bar((0, POSTY + .03, z0 - .62), (0, POSTY + .52, zz(POSTY + .52) - .12), .030, .024, col, "metal", up=(1, 0, 0))
    a.beam((-1.995, POSTY, z0 - .065), (1.995, POSTY, z0 - .065), .055, .075, col, "metal", .008)
    a.beam((-1.995, y1 + .005, z1 - .10), (1.995, y1 + .005, z1 - .10), .045, .07, col, "metal", .008)
    a.beam((-1.995, -1.22, zz(-1.22) - .10), (1.995, -1.22, zz(-1.22) - .10), .035, .05, col, "metal", .006)
    for x in (-1.96, -.65, .65, 1.96):
        a.bar((x, POSTY, z0 - .075), (x, y1, z1 - .095), .030, .045, col, "metal")
    return zz


def cloth_arcade(cols, seed):
    def go(a):
        frame_(a, 2.60, 3.06, BLK)
        Q.awning(a, -1.995, 1.995, 3.07, 2.46, .40, cols, 16, .24, 1, False, .10, False, seed)
        for x in (-1.0, 1.0):                                                                              # 棚下的小吊灯
            a.tube([(x, -1.22, 2.74), (x, -1.22, 2.62)], .006, BLK, "paint", 3, False)
            a.put(K.lathe([(.11, -.06), (.05, 0), (.015, .02)], 9).move(x, -1.22, 2.62), "metal", "#5E7F74", 0, smooth=True)
            a.put(Q.litball(.040, .045, 7, 4).move(x, -1.22, 2.545), "lit", "#FFEFC8", 0, smooth=True)
        q = [(-2.0, -2.50, 2.68), (2.0, -2.50, 2.68), (2.0, -.02, 3.11), (-2.0, -.02, 3.11)]
        return [("lantern", (0, -1.22, 2.50), 5.0)], [(-.06, .06, POSTY - .06, POSTY + .06, 0, 2.6), (-2, 2, -2.48, -1.8, 2.52, 2.74), (-2, 2, -1.8, -.9, 2.68, 2.90), (-2, 2, -.9, -.02, 2.84, 3.08)], [[q]]
    return go


def ArcadeP(a):
    """铁皮拱廊：半透明的波纹板顶，前沿一道宽招牌梁，底下是日光灯管。"""
    zz = frame_(a, 2.78, 3.08, "#5E6A68")
    n = 26
    xs = np.linspace(-1.995, 1.995, n + 1)
    ys = np.linspace(-2.40, -.02, 5)
    w = .018 * np.where(np.arange(n + 1) % 2, 1, -1)
    V = np.array([(x, y, zz(y) + .02 + q) for y in ys for x, q in zip(xs, w)])
    m = n + 1
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(4) for i in range(n)]
    tone = np.repeat(np.clip(1 + .10 * np.sin(np.arange(m) * .9) + a.rng.normal(0, .03, m), .8, 1.2)[None], 5, 0).ravel() * np.repeat([.80, .92, 1.0, 1.0, .90], m)
    a.put(Q.turnuv(K.Piece(V, F).box_uv(a.rng)), "metal", "#C3D2C8", 0, k=tone, occ=.3)
    a.put(Q.turnuv(K.Piece(V - [0, 0, .012], [f[::-1] for f in F]).box_uv(a.rng)), "metal", "#D3DDD2", 0, k=tone, occ=.3)
    a.B(-1.995, 1.995, -2.48, -2.37, 2.52, 2.92, "#DAD5C4", "metal", .035)                                  # 招牌梁
    for z, c, h in ((2.56, "#4F7F74", .05), (2.84, "#4F7F74", .05), (2.66, "#C98A3E", .02)):
        a.b(-1.995, 1.995, -2.488, -2.478, z, z + h, c, "paint", "k", 0)
    for x in (-1.30, .0, 1.30):
        a.b(x - .36, x + .36, -2.492, -2.48, 2.69, 2.825, "#F1ECDC", "paint", "k", 0)
    letters_flat(a, "本町通り", (0, 2.758), .105, "#3E5E58", -2.495)
    for x in (-1.0, 1.0):
        a.B(x - .52, x + .52, -1.30, -1.18, 2.760, 2.800, "#E6E3D8", "paint", .012)
        a.tube([(x - .48, -1.24, 2.740), (x + .48, -1.24, 2.740)], .020, "#FFF6DE", "lit", 6)
    q = [(-2.0, -2.50, 2.93), (2.0, -2.50, 2.93), (2.0, -.02, 3.13), (-2.0, -.02, 3.13)]
    return [("lantern", (0, -1.22, 2.65), 5.5)], [(-.06, .06, POSTY - .06, POSTY + .06, 0, 2.7), (-2, 2, -2.50, -2.38, 2.52, 2.93), (-2, 2, -2.38, -1.3, 2.72, 2.98), (-2, 2, -1.3, -.02, 2.86, 3.10)], [[q]]


def letters_flat(a, text, c, h, col, y):
    global HD
    keep, HD = HD, False
    letters(a, text, c, h, col, "got", y, 0)
    HD = keep


def hang_sign(k):
    def go(a):
        """拱廊柱上的灯箱：黑铁框，两面灯片朝着街的两头，上下铁箍抱住柱子。原点和拱廊相同。"""
        yc, w, d, z0, z1 = POSTY + .27, .165, .075, 1.62, 2.44
        a.B(-d, d, yc - w, yc + w, z0, z1, BLK, "metal", .018)
        a.B(-d - .015, d + .015, yc - w - .015, yc + w + .015, z1, z1 + .035, BLK, "metal", .010)
        a.put(K.lathe([(w * 1.1, 0), (w * .7, .06), (.03, .09), (.001, .10)], 4).turn(0, 0, pi / 4).size(.62, 1, 1).move(0, yc, z1 + .035), "metal", BLK, 0)
        for s in SIDES:
            u = s * (d + .004)
            P = [(u, yc - w + .022, z0 + .025), (u, yc + w - .022, z0 + .025), (u, yc + w - .022, z1 - .025), (u, yc - w + .022, z1 - .025)]
            tx(a, "h_%d" % k, P if s > 0 else [P[1], P[0], P[3], P[2]], "hlit")
        for z in (z0 + .12, z1 - .12):
            a.bar((0, POSTY, z), (0, yc - w, z), .034, .020, BLK, "metal")
            a.b(-.055, .055, POSTY - .055, POSTY + .055, z - .02, z + .02, BLK, "metal")
        a.tube([(.03, yc + .05, z1 + .06), (.03, yc - .10, z1 + .20), (0, POSTY + .02, z1 + .26)], .007, "#3A3635", "paint", 3, False)
        return [("lantern", (0, yc, 2.0), 3.6)], [(-d - .02, d + .02, yc - w, yc + w, z0, z1 + .05)], []
    return go


def Gantry(a):
    """门架式路牌：蓝灰的钢柱立在路缘，两道横梁伸过车道，尽头挂着蓝底路牌，背面是灰的加强筋。正面朝 −X。"""
    c = BLUE_
    Q.stained(a, K.lathe([(.26, 0), (.26, .04), (.175, .06), (.165, 3.0), (.150, 6.7), (.001, 6.74)], 15, a.rng, .002), "metal", c, 0, 1.4)
    for i in range(6):
        t = i * TAU / 6
        Q.bolt(a, .215 * cos(t), .215 * sin(t), .045, .020, "z")
    for z in (5.42, 6.38):
        a.tube([(0, -.05, z), (0, -3.4, z + .05), (0, -6.75, z + .06)], [.100, .092, .080], c, "metal", 11)
        a.put(K.lathe([(.18, -.09), (.19, 0), (.18, .09)], 14).move(0, 0, z), "metal", hexk(c, .85), 0, smooth=True)
        a.put(R.ball(.082, n=9, m=5).move(0, -6.75, z + .06), "metal", c, 0, smooth=True)
    for y in (-1.6, -3.3):
        a.tube([(0, y, 5.45), (0, y, 6.42)], .045, c, "metal", 7)
    y0, y1, z0, z1 = -6.70, -3.78, 5.02, 6.86
    a.b(-.150, -.115, y0, y1, z0, z1, "#8E9A9E", "metal", "l", 0)
    tx(a, "route", [(-.152, y1, z0), (-.152, y0, z0), (-.152, y0, z1), (-.152, y1, z1)], "hsign")
    for q in ((y0, y0 + .03, z0, z1), (y1 - .03, y1, z0, z1), (y0, y1, z0, z0 + .03), (y0, y1, z1 - .03, z1)):
        a.b(-.160, -.112, q[0], q[1], q[2], q[3], "#C6CBC8", "metal")
    for z in np.linspace(z0 + .20, z1 - .20, 4):                                                            # 背面横筋、竖筋、抱箍
        a.b(-.114, -.085, y0 + .06, y1 - .06, z - .035, z + .035, "#9DA8AA", "metal", "l", .02, .5)
    for y in (y0 + .55, y1 - .55):
        a.b(-.088, -.045, y - .05, y + .05, z0 + .08, z1 - .08, "#87949A", "metal", "", .02, .5)
        for z in (5.47, 6.43):
            a.b(-.10, .10, y - .055, y + .055, z - .105, z + .105, hexk(c, .8), "metal")
    a.B(-.16, .16, .14, .36, 1.1, 1.75, "#B9C0BD", "metal", .02)
    return [], [(-.18, .18, -.18, .18, 0, 6.7), (-.11, .11, -6.8, 0, 5.3, 5.55), (-.11, .11, -6.8, 0, 6.28, 6.5), (-.16, -.04, -6.7, -3.78, 5.0, 6.88)], []


def Signal(a, key="honcho2", mat="hsignlit"):
    """路口的黄闪信号灯，灯臂上挂着「本町二丁目」。灯面朝 −X，臂伸向路心。"""
    with a.at((0, 0, 0), -pi / 2):
        Q.TrafficLight(a)
        a.B(1.02, 3.02, -.205, -.115, 4.92, 5.60, "#2E4A44", "paint", .02)
        for s in SIDES:
            y = -.16 + s * .052
            P = [(1.06, y, 4.96), (2.98, y, 4.96), (2.98, y, 5.56), (1.06, y, 5.56)]
            tx(a, key, P if s < 0 else [P[1], P[0], P[3], P[2]], mat)
    return [("lantern", (-.3, -2.0, 5.1), 4.5)], [(-.17, .17, -.17, .17, 0, 6.3), (-.16, .16, -4.6, 0, 5.2, 6.0)], []


def SignalT(a):
    """金鸟居外头那个路口的信号灯。"""
    return Signal(a, "kintorii", "hlit")


SPAN, TORII = 7.6, 9.88                                                                                    # 金鸟居：柱心离路心、总高


def Torii(a):
    """金鳥居：混凝土芯包铜板的明神鸟居，跨在整条街上。原点在路心，Y 是横过街的方向。"""
    r, CU = a.rng, ("#7F9A8C", "#74907F", "#8BA595", "#6B8577")
    zk, tilt = TORII, .022
    x_at = lambda z: SPAN - tilt * z                                                                       # 柱子往里收
    for s in SIDES:
        n, H = 22, 8.62
        zs = np.r_[.62, np.arange(1.5, 8.2, .95), H]
        for i, (p, q) in enumerate(zip(zs[:-1], zs[1:])):                                                  # 一圈圈铜皮，接口压一道箍
            rr = [.47 - .010 * z for z in (p, q)]
            t = K.lathe([(rr[0], p), (rr[1], q)], n)
            t.V[:, 1] += s * np.where(t.V[:, 2] < (p + q) / 2, x_at(p), x_at(q))
            a.put(t, "bronze", CU[(i * 3 + (s > 0)) % 4], .03, smooth=True, k=1 + r.normal(0, .05, len(t.V)))
            a.put(K.lathe([(rr[1] + .004, -.030), (rr[1] + .016, -.018), (rr[1] + .016, .018), (rr[1] + .004, .030)], n).move(0, s * x_at(q), q), "bronze", "#5F786B", .02, smooth=True)
        y = s * SPAN
        for i in range(2):                                                                                  # 两层石座：下层四块条石拼，上层八角
            for k in range(4):
                with a.at((0, y, 0), k * pi / 2):
                    e, z0, z1 = (.92, -.45, .14) if i == 0 else (.80, .14, .30)
                    a.B(-e + .30 + .004, e - .004, -e, -e + .30, z0, z1, hexk("#A9A698", r.normal(1, .05)), "stone", .022)
        a.b(-.62, .62, y - .62, y + .62, .05, .285, "#9A978A", "stone", "b")
        a.put(K.lathe([(.70, .28), (.72, .33), (.70, .44), (.62, .52), (.60, .54)], 8, r, .004).turn(0, 0, pi / 8).move(0, y, 0), "stone", "#B4B1A3", .02)
        for k in range(16):                                                                                 # 石缝里的青苔、石座角上的草
            t = k * TAU / 16 + r.uniform(-.1, .1)
            if k % 3 == 0:
                Q.tuft(a, .97 * max(-1, min(1, 1.4 * cos(t))), y + .97 * max(-1, min(1, 1.4 * sin(t))), 0, 4, .10)
        c0 = s * x_at(.8)
        a.put(K.lathe([(.60, .50), (.60, .56), (.555, .60), (.545, 1.30), (.575, 1.34), (.575, 1.40), (.49, 1.45)], n).move(0, c0, 0), "bronze", "#66806F", 0, smooth=True)       # 根卷：包铜的柱脚，上下两道箍，一圈乳钉
        for k in range(18):
            t = k * TAU / 18
            for z in (.68, 1.22):
                a.put(R.ball(.030, .030, .030, 6, 3).move(.548 * cos(t), c0 + .548 * sin(t), z), "bronze", "#8BA595", 0, smooth=True)
        for k in range(6):                                                                                  # 根卷上铸的一圈卷纹
            t = k * TAU / 6
            for q in range(5):
                g = q / 4 * 1.5 * pi
                a.put(R.ball(.026, .026, .026, 5, 3).move(.545 * cos(t + .12 * cos(g)), c0 + .545 * sin(t + .12 * cos(g)), .95 + .075 * sin(g) + .02 * q), "bronze", "#7F9A8C", 0, smooth=True)
        for x in (-1.28, 1.28):                                                                             # 防撞的矮石柱，挂一条铁链
            a.put(K.lathe([(.125, -.3), (.125, .50), (.105, .58), (.05, .64), (.001, .65)], 9, r, .003).move(x, y - s * .72, 0), "stone", "#A5A294", .02, smooth=True)
        g = np.linspace(0, 1, 12)
        a.tube(np.stack([lerp(-1.28, 1.28, g), 0 * g + y - s * .72 - s * .10, .52 - .16 * 4 * g * (1 - g)], 1), .014, IRON, "metal", 5)
        for i in range(4):                                                                                  # 柱子朝车道一面的反光贴
            z = 1.62 + i * .17
            t0 = -s * pi / 2
            tt = np.linspace(t0 - .62, t0 + .62, 6)
            q = .478 - .010 * z
            V = [(q * cos(k_), s * x_at(z) + q * sin(k_), zz) for zz in (z, z + .17) for k_ in tt]
            a.put(K.Piece(V, [(j, j + 1, 7 + j, 6 + j) for j in range(5)]).box_uv(), "paint", ("#D9A33E", "#2E2C2A")[i % 2], 0, smooth=True, occ=.2)
        a.put(K.lathe([(.40, H - .02), (.52, H + .05), (.52, H + .15), (.44, H + .18)], n).move(0, s * x_at(H), 0), "bronze", "#66806F", 0, smooth=True)       # 台轮
        for k in (-1, 1):                                                                                   # 贯穿柱子的楔
            a.B(-.27, .27, s * (x_at(7.3)) + k * .50 - .05, s * (x_at(7.3)) + k * .50 + .05, 7.62, 7.78, "#5F786B", "bronze", .015)
        letters_v(a, "冨士山北口" if s < 0 else "昭和卅二年再建", (-.475, y + s * -.03), 2.9, .30, "#4C6156", s)
    W = SPAN + 1.10                                                                                        # 贯
    a.beam((0, -W, 7.32), (0, W, 7.32), .30, .62, CU[1], "bronze", .02, segs=10)
    n = 26                                                                                                  # 岛木、笠木：两头翘起来，断面上宽下窄
    y = np.linspace(-1, 1, n + 1)
    up = .42 * np.abs(y) ** 3
    for half, z0, h, lo, hi, col in ((SPAN + 1.55, 8.78, .46, .21, .24, CU[0]), (SPAN + 2.10, 9.24, .38, .27, .36, CU[3])):
        sec = [(-lo, 0), (lo, 0), (hi, h), (hi * .2, h + .07), (-hi * .2, h + .07), (-hi, h)]
        cut = lambda t, zz: half * t + np.sign(t) * (abs(t) > .999) * (zz - h / 2) * .22                      # 端头斜切
        ring = [[(px, cut(t, pz), z0 + pz + u) for px, pz in sec] for t, u in zip(y, up)]
        p = K.Piece(np.array(ring).reshape(-1, 3), [(i * 6 + k, (i + 1) * 6 + k, (i + 1) * 6 + (k + 1) % 6, i * 6 + (k + 1) % 6) for i in range(n) for k in range(6)] + [tuple(range(5, -1, -1)), tuple(n * 6 + k for k in range(6))])
        f0 = p.V[list(p.F[1])]
        if np.cross(f0[1] - f0[0], f0[2] - f0[0]) @ (f0.mean(0) - [0, f0[:, 1].mean(), z0 + h / 2]) < 0:
            p.F = [f[::-1] for f in p.F]
        a.put(p.box_uv(r), "bronze", col, 0, k=1 + r.normal(0, .035, len(p.V)), smooth=True)
        for i in range(2, n, 3):
            px = hi + .006
            for s in SIDES:
                a.b(*sorted((s * px * .96, s * (px + .010))), half * y[i] - .012, half * y[i] + .012, z0 + up[i] + .02, z0 + up[i] + h - .02, "#5F786B", "bronze", "", 0)
    a.b(-.13, .13, -.32, .32, 7.60, 8.82, CU[2], "bronze", "tb", .02)                                        # 额束
    for s in SIDES:                                                                                         # 悬匾，两面都看得见：黑底金字，微微前倾
        with a.at((s * .30, 0, 8.16), s * pi / 2):
            with a.at((0, 0, 0), R=K.rot(.10, 0, 0)):
                a.B(-.50, .50, -.06, .05, -.78, .78, "#C2A05C", "bronze", .03)
                tx(a, "gaku", [(-.43, -.064, -.70), (.43, -.064, -.70), (.43, -.064, .70), (-.43, -.064, .70)], "hprint")
                for x, z, w, h in ((0, .80, .56, .09), (0, -.80, .56, .09), (-.52, 0, .09, .80), (.52, 0, .09, .80)):
                    a.B(x - w, x + w, -.095, .02, z - h, z + h, "#B08E4E", "bronze", .025)
    for s in SIDES:                                                                                         # 限高牌：贯底下两道吊杆，圆牌加一块字牌，来车方向看得见
        y = s * 3.05
        with a.at((-s * .34 if s > 0 else .34, y, 0), -pi / 2 if s > 0 else pi / 2):
            for x in (-.30, .30):
                a.bar((x, .34, 7.05), (x, .012, 6.62), .030, .030, "#8E9694", "metal")
                a.bar((x, .012, 6.62), (x, .012, 5.62), .030, .030, "#8E9694", "metal")
            tt = np.arange(18) * TAU / 18
            for q in ((0, 1),):
                a.put(K.lathe([(.001, .012), (.46, .012), (.465, 0), (.46, -.012)], 18).turn(pi / 2, 0, 0).move(0, 0, 6.18), "metal", "#A9B0AE", 0)
                a.put(K.Piece([(.455 * cos(k_), -.016, 6.18 + .455 * sin(k_)) for k_ in tt], [tuple(range(18))], None, PRINT.uv("limit", np.stack([.5 + .5 * np.cos(tt), .5 + .5 * np.sin(tt)], 1))), "hprint", "#FFFFFF", 0, occ=.1)
            a.b(-.56, .56, -.012, .010, 5.27, 5.69, "#A9B0AE", "metal"), flat(a, "limitt", -.555, .555, 5.275, 5.685, -.015, "hprint")
    # 注连绳：三股拧成，从贯底下挂过去，垂着稻草穗和纸垂
    P0, P1, sag, N_ = A3(-.02, -x_at(6.9) + .40, 6.92), A3(-.02, x_at(6.9) - .40, 6.92), .95, 70
    t = np.linspace(0, 1, N_)
    c = P0 + np.outer(t, P1 - P0) - np.outer(4 * sag * t * (1 - t), (0, 0, 1))
    tan = unit(np.gradient(c, axis=0))
    side = unit(np.cross(tan, (1.0, 0, 0)))
    b = np.cross(tan, side)
    RR = .13 * (.55 + .45 * np.sin(pi * t) ** .7)
    for k in range(3):
        g = t * 34 * TAU / 2 + k * TAU / 3
        a.put(K.tube(c + (RR * .55 * np.cos(g))[:, None] * side + (RR * .55 * np.sin(g))[:, None] * b, RR * .64, 6, r, .004), "straw", ("#DCC48C", "#D2B87C", "#E4CE9A")[k], .02, smooth=True)
    at_ = lambda u: P0 + (P1 - P0) * u - A3(0, 0, 4 * sag * u * (1 - u))
    for i in range(9):
        u = (i + .5) / 9
        p = at_(u)
        if i % 2 == 0:                                                                                      # 稻草穗
            a.put(K.lathe([(.08, 0), (.11, -.14), (.18, -.72), (.21, -1.12), (.03, -1.08)][::-1], 9, r, .06).move(p[0], p[1], p[2] - .06), "straw", "#D9C084", .03, smooth=True)
            a.put(K.lathe([(.115, -.22), (.125, -.18), (.115, -.14)], 9).move(p[0], p[1], p[2] - .06), "straw", "#B99C5E", 0, smooth=True)
        else:                                                                                               # 纸垂
            x, z = 0.0, 0.0
            for k in range(4):
                w, h, dx = .19, .24, .09 * (-1 if k % 2 else 1)
                q = [(p[0] - .02 * (k % 2), p[1] + x - w / 2, p[2] - .10 + z), (p[0] - .02 * (k % 2), p[1] + x + w / 2, p[2] - .10 + z), (p[0] - .02 * (k % 2) - .02, p[1] + x + w / 2, p[2] - .10 + z - h), (p[0] - .02 * (k % 2) - .02, p[1] + x - w / 2, p[2] - .10 + z - h)]
                a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(), "cloth", "#FBF8EE", 0, sway=np.array([.01, .01, .03, .03]) * (k + 1) * .5, occ=.1)
                x, z = x + dx, z - h * .86
    for s in SIDES:
        a.tube([(-.02, s * (x_at(6.9) - .42), 6.92), (0, s * (x_at(7.0) - .46), 7.06)], .05, "#D2B87C", "straw", 6)
    k = .92
    cols = [(-k, k, s * SPAN - k, s * SPAN + k, 0, .30) for s in SIDES] + [(-.62, .62, s * SPAN - .62, s * SPAN + .62, .30, 1.45) for s in SIDES] + [(x - .12, x + .12, s * (SPAN - .72) - .12, s * (SPAN - .72) + .12, 0, .65) for s in SIDES for x in (-1.28, 1.28)] + [(-.42, .42, s * (SPAN - .1) - .42, s * (SPAN - .1) + .42, .5, 8.7) for s in SIDES]
    cols += [(-.2, .2, -W, W, 7.0, 7.64), (-.36, .36, -SPAN - 1.6, SPAN + 1.6, 8.78, 9.7), (-.45, .45, -.6, .6, 7.3, 9.0)]
    return [], cols, []


def letters_v(a, text, at_, z, h, col, s):
    """柱身上竖刻的字，朝着街的来路（−X）。"""
    global HD
    keep, HD = HD, False
    with a.at((at_[0], at_[1], 0), -pi / 2):
        letters(a, text, (0, z), h, col, "min", 0, 0, "bronze", True, 1.18)
    HD = keep


def Marker(a):
    """鸟居旁的石碑和石灯。正面朝 −Y。"""
    r = a.rng
    a.B(-.42, .42, -.30, .30, -.2, .26, "#A9A698", "stone", .03)
    p = K.plank(r, 2.15, .46, .30, bevel=.03, segs=4, warp=.006, chip=.02).turn(K.frame((0, 0, 1), (0, -1, 0))).move(0, 0, .24)
    a.put(p, "stone", "#8E8F88", .02)
    letters_flat_v(a, "金鳥居", (0, 1.42), .36, "#E9E4D0", -.158)
    a.puff(-1.0, -.50, -.26, .24, -.1, .30, "#8E8F88", "stone"), a.puff(.52, .92, -.20, .24, -.1, .22, "#9A9A90", "stone")
    for i in range(7):
        Q.tuft(a, r.uniform(-1.1, 1.0), r.uniform(-.4, .4), 0, 6, .20)
    T.bush(a, (.95, .20, .36), (.42, .34, .30), 60, Q.LEAF, .10, .02, "#E9596A")
    return [], [(-.42, .42, -.30, .30, 0, 2.3)], []


def letters_flat_v(a, text, c, h, col, y):
    global HD
    keep, HD = HD, False
    letters(a, text, c, h, col, "min", y, 0, "paint", True, 1.12)
    HD = keep


def nobori(k):
    def go(a):
        """竖旗：注水底座、竹竿、一面布。"""
        h, w = 2.05, .50
        a.B(-.17, .17, -.17, .17, 0, .085, "#A3A49C", "paint", .035)
        a.tube([(0, 0, .06), (.004, 0, 1.05), (.012, 0, h + .13)], .014, "#E9E2CC", "paint", 6)
        a.tube([(0, 0, h + .06), (w + .02, 0, h + .055)], .008, "#E9E2CC", "paint", 4)
        hh = 1.52
        p = K.sheet(lambda s, t: np.stack([.028 + s * (w - .03) + .012 * np.sin(t * 6) * s, (.055 * np.sin(s * 3.2 + t * 4) + .02 * np.sin(s * 7)) * s, h + .04 - hh + t * hh - .02 * s * (1 - t)], 1), 5, 8, 1, 1)
        p.uv = PRINT.uv("f_" + k, p.uv)
        a.put(p, "hprint", "#FFFFFF", 0, sway=.11 * np.clip(p.V[:, 0] / w, 0, 1), k=.97 + .07 * np.sin(p.V[:, 0] * 14 + p.V[:, 2] * 3), smooth=True, occ=.3)
        for z in np.linspace(h - hh + .1, h - .02, 5):
            a.b(-.018, .040, -.018, .018, z - .018, z + .018, "#F1EADA", "cloth", "lr", 0)
        return [], [(-.17, .17, -.17, .17, 0, .2), (-.03, .03, -.03, .03, 0, 2.2)], []
    return go


def Stand(a):
    """门口的黑板立牌：两面木框，粉笔写的菜单。面朝 −X 和 +X，走在街上看得见。"""
    for s in SIDES:
        with a.at((s * .16, 0, 0), s * pi / 2):
            with a.at((0, 0, 0), R=K.rot(-.17, 0, 0)):
                for q in ((-.27, -.23, 0, .92), (.23, .27, 0, .92), (-.23, .23, .12, .17), (-.23, .23, .87, .92)):
                    a.B(q[0], q[1], -.02, .02, q[2], q[3], "#8A6242", "wood", .006)
                a.front("menu", -.23, .23, .17, .87, -.006, mat="print", occ=.2)
                a.b(-.23, .23, -.004, .010, .17, .87, "#2E3A36", "paint", "f", 0)
    a.bar((-.10, -.20, .30), (.10, -.20, .30), .012, .012, IRON, "metal")
    return [], [(-.18, .18, -.28, .28, 0, .95)], []


def bikes(c, box):
    def go(a):
        Q.bike(a, 0, 0, 0, c, .08, True, box, lite=True)
        return [], [(-.25, .25, -.80, .82, 0, 1.0)], []
    return go


def Banner(a):
    """横过街的布幅，原点在路心，挂在两边的电杆之间。面朝 −X 和 +X。"""
    z0, z1, W = 5.80, 6.66, 4.35
    for z in (z0, z1):
        a.tube([(0, -5.52, z + .12), (0, -W, z), (0, W, z), (0, 5.52, z + .12)], .010, BLK, "paint", 4, False)
    for s in SIDES:
        n = 16
        t = np.linspace(-1, 1, n + 1)
        V = np.concatenate([np.stack([s * .012 + .05 * np.sin(t * 7), t * W, 0 * t + z], 1) for z in (z0, z1)])
        m = n + 1
        uv = [q for i in range(n) for q in ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))]
        F = [(i, i + 1, m + i + 1, m + i) for i in range(n)]
        if s < 0:
            F, uv = [(i + 1, i, m + i, m + i + 1) for i in range(n)], [q for i in range(n) for q in ((1 - (i + 1) / n, 0), (1 - i / n, 0), (1 - i / n, 1), (1 - (i + 1) / n, 1))]
        p = K.Piece(V, F, None, PRINT.uv("banner", np.array(uv)))
        a.put(p, "hprint", "#FFFFFF", 0, sway=np.r_[np.full(m, .06), np.full(m, .02)], occ=.1)
    return [], [(-.05, .05, -W, W, z0, z1)], []


def Bulb(a):
    """路灯之间那串小灯泡里的一颗。"""
    a.put(K.lathe([(.016, -.055), (.013, .0)], 5), "paint", "#2E2C2A", 0, smooth=True)
    a.put(Q.litball(.030, .038, 6, 4).move(0, 0, -.085), "lit", "#FFEFC8", 0, smooth=True)
    return [], [], []


# ============================================================================ 空档：沿街没有店的几小块地。一块一件，照那里的地形、路、铁轨裁出形状
# [名, 左右, 沿街中点, 进深, 半宽]。局部坐标：原点在人行道外沿（离路心 8.3），x 沿街、−y 朝路心，y 从 .25 起
SITES = dict(LotYard=(1, 114.6, 4.9, 5.0), LotCorner=(1, 134.0, 8.4, 4.4), LotPark=(1, 182.8, 5.2, 5.4), LotVend=(-1, 185.6, 4.6, 4.6), LotPlay=(-1, 208.2, 10.4, 6.6), LotFence=(-1, 223.0, 4.0, 3.2), LotDye=(1, 227.2, 8.6, 3.2))
LOTV, WOODC = 8.3, ("#8E6F52", "#9A7A5A", "#7E6248")


def old_houses(M_):
    """附近原有的房子：[(名, u, v, 转角, 最小角, 最大角)]。"""
    f = M_.f
    lib = {o["name"]: o for k in ("jtown", "jshops") for o in json.load(open(X.OUT + "/%s.json" % k, encoding="utf-8"))["objects"]}
    out = []
    for r in np.fromfile(M_.dir + "/fuji-town.bin", "<f4").reshape(-1, 6):
        k = f["kinds"][int(r[4])]
        u, v = M_.uv(r[:2])
        if -20 < u < 330 and abs(v) < 60 and not k.startswith("Hon"):
            out.append((k, u, v, r[3] - M_.yaw, np.min([q["min"] for q in lib[k]["parts"]], 0), np.max([q["max"] for q in lib[k]["parts"]], 0)))
    return out


class Site:
    """一块空地：一排排量出能占多宽，地面顺着坡走。"""
    M_ = OLD_ = HERE = None

    def __init__(self, name):
        s, u0, D, W = SITES[name]
        if Site.M_ is None:
            Site.M_ = Map()
            Site.OLD_ = old_houses(Site.M_)
            Site.HERE = [(n, u, q) for n, u, q, z, t in place(Site.M_, plans_())]
        M_ = self.M = Site.M_
        self.s, self.u0, self.D = s, u0, D
        self.z0, self.tip = M_.top(u0, s * LOTV), (M_.top(u0 + 2, s * LOTV) - M_.top(u0 - 2, s * LOTV)) / 4 * s
        self.rows = []
        for y in np.arange(.25, D + .01, .5):
            e = []
            for d in (-1, 1):
                x = 0.0
                while x < W and self.free(d * (x + .1), y):
                    x += .1
                e.append(d * x)
            if e[1] - e[0] < 1.6:
                break
            self.rows.append([float(y), round(e[0], 2), round(e[1], 2)])
        for i in range(1, len(self.rows) - 1):                                                             # 边线理顺，不留锯齿
            for k, f in ((1, max), (2, min)):
                self.rows[i][k] = f(self.rows[i][k], (self.rows[i - 1][k] + self.rows[i + 1][k]) / 2)
        self.D = self.rows[-1][0]
        # 坡：外沿和人行道齐平，往里要么跟着地升，要么最多百分之四往下降，都高出原来的地面五厘米
        P = [(y, self.land(x, y)) for y, a, b in self.rows[2:] for x in np.linspace(a, b, 7)]
        self.k = max(-.04, max((z + .06 - .015) / y for y, z in P))

    def uv(self, x, y):
        return self.u0 + self.s * x, self.s * (LOTV + y)

    def land(self, x, y):
        return float(self.M.land(*self.uv(x, y))) - self.z0 - self.tip * x

    def free(self, x, y):
        u, v = self.uv(x, y)
        if self.M.clear(u, v) < .45 or self.M.track(u, v) < 3.35:
            return False
        for n, uh, q in self.HERE:
            if q * v > 0 and abs(u - uh) < plans_()[n].w / 2 + .25 and abs(v) < FRONT + plans_()[n].dep + 1.0:
                return False
        for k, ou, ov, ow, a, b in self.OLD_:
            dx, dy = u - ou, v - ov
            p, q = dx * cos(ow) + dy * sin(ow), -dx * sin(ow) + dy * cos(ow)
            if a[0] - 1.6 < p < b[0] + 1.6 and a[1] - 1.6 < q < b[1] + 1.6:
                return False
        return True

    def z(self, y):
        return .015 + self.k * max(0.0, y)

    def ends(self, y):
        r = self.rows
        return float(np.interp(y, [q[0] for q in r], [q[1] for q in r])), float(np.interp(y, [q[0] for q in r], [q[2] for q in r]))

    def pad(self, a, tile, cols, joint="#6E6A60", curb="#A9A698", hole=None):
        """铺地：底下一层深色的缝，上面一块块石板或水泥，斜边压一道路缘石，外圈往下埋到地里。tile = (宽, 深)。"""
        r, rows = a.rng, self.rows
        for (y0, a0, b0), (y1, a1, b1) in zip(rows[:-1], rows[1:]):
            q = [(a0, y0, self.z(y0) - .012), (b0, y0, self.z(y0) - .012), (b1, y1, self.z(y1) - .012), (a1, y1, self.z(y1) - .012)]
            a.put(T.quad(*q, [(p[0] * .7, p[1] * .7) for p in q]), "stone", joint, 0, occ=.5)
        tw, th = tile or (1, 1)
        if not tile:                                                                                        # 沙土地：整片起伏着深浅，不分块
            m = 14
            Y = np.linspace(rows[0][0], self.D, max(4, int(self.D / .5)))
            V = np.array([(lerp(self.ends(y)[0], self.ends(y)[1], i / m), y, self.z(y) + (0 if i in (0, m) else .004)) for y in Y for i in range(m + 1)])
            g = 1 + .10 * Q.noise(V[:, 0], V[:, 1], .9, 5) + .06 * Q.noise(V[:, 0], V[:, 1], 2.6, 9)
            pc = K.Piece(V, [(j * (m + 1) + i, j * (m + 1) + i + 1, (j + 1) * (m + 1) + i + 1, (j + 1) * (m + 1) + i) for j in range(len(Y) - 1) for i in range(m)])
            pc.uv = np.array([(V[i][0] * .55, V[i][1] * .55) for f in pc.F for i in f])
            a.put(pc, "stone", cols[0], 0, k=g, smooth=True, occ=.4)
        for j, y0 in enumerate(np.arange(rows[0][0], self.D - .05, th) if tile else ()):
            y1 = min(y0 + th, self.D)
            lo, hi = max(self.ends(y0)[0], self.ends(y1)[0]) + .10, min(self.ends(y0)[1], self.ends(y1)[1]) - .10
            x = math.floor(lo / tw) * tw + (tw / 2 if j % 2 else 0) - tw
            while x < hi:
                p, q = max(lo, x + .006), min(hi, x + tw - .006)
                x += tw
                if q - p < .06 or hole and hole((p + q) / 2, (y0 + y1) / 2):
                    continue
                z0, z1 = self.z(y0), self.z(y1)
                u, v = r.uniform(0, 3, 2)
                a.put(T.quad((p, y0 + .006, z0), (q, y0 + .006, z0), (q, y1 - .006, z1), (p, y1 - .006, z1), [(u, v), (u + q - p, v), (u + q - p, v + y1 - y0), (u, v + y1 - y0)]), "stone", cols[int(r.integers(len(cols)))], .03, occ=.5)
        ring = [(x0, y) for y, x0, x1 in rows] + [(x1, y) for y, x0, x1 in rows[::-1]]
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):                                          # 外圈的石边和埋下去的侧面
            z0, z1 = self.z(y0), self.z(y1)
            front_ = y0 == y1 == rows[0][0]
            n = max(1, round(math.hypot(x1 - x0, y1 - y0) / .9))
            for i in range(n):
                p, q = lerp(A3(x0, y0, z0), A3(x1, y1, z1), i / n), lerp(A3(x0, y0, z0), A3(x1, y1, z1), (i + 1) / n)
                if not front_:
                    a.beam(p + [0, 0, -.02], q + [0, 0, -.02], .13, .14, hexk(curb, r.normal(1, .05)), "stone")
                lo = min(self.land(*p[:2]), self.land(*q[:2]), min(p[2], q[2])) - .4
                pc = K.Piece([(p[0], p[1], p[2] - .02), (p[0], p[1], lo), (q[0], q[1], lo), (q[0], q[1], q[2] - .02)], [(0, 1, 2, 3)]).box_uv()
                g = np.cross(pc.V[1] - pc.V[0], pc.V[2] - pc.V[1])
                if g[:2] @ ((p + q)[:2] / 2 - [0, self.D / 2]) < 0:
                    pc.F = [(3, 2, 1, 0)]
                a.put(pc, "stone", hexk(curb, .82), 0, occ=.5)
        self.walks = [[(a0, y0, self.z(y0)), (b0, y0, self.z(y0)), (b1, y1, self.z(y1)), (a1, y1, self.z(y1))] for (y0, a0, b0), (y1, a1, b1) in zip(rows[:-1], rows[1:])]

    def line(self, p, q, h, t=.06):
        """斜着的围墙、树篱挡人的盒子：半米一只。"""
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(L / .45))
        out = []
        for i in range(n):
            x, y = lerp(p[0], q[0], (i + .5) / n), lerp(p[1], q[1], (i + .5) / n)
            ex, ey = max(t, abs(q[0] - p[0]) / n / 2), max(t, abs(q[1] - p[1]) / n / 2)
            out.append((x - ex, x + ex, y - ey, y + ey, self.z(y) - .1, self.z(y) + h))
        return out


_PLANS = None


def plans_():
    global _PLANS, HD
    if _PLANS is None:
        keep = HD
        _PLANS = plans()
        HD = keep
    return _PLANS


def boards(a, L, p, q, h, cols=WOODC, style="tate", cap=True):
    """一段木围墙，从 p 到 q：柱、横档、立板（有几块换过新的），顶上一条压板。朝走向的右手边是正面。"""
    r, d = a.rng, math.atan2(q[1] - p[1], q[0] - p[0])
    n_ = math.hypot(q[0] - p[0], q[1] - p[1])
    z = lambda t: L.z(p[1] + (q[1] - p[1]) * t / n_)
    with a.at((p[0], p[1], 0), d):
        for t in np.linspace(.05, n_ - .05, max(2, round(n_ / 1.6) + 1)):
            a.B(t - .045, t + .045, .02, .11, z(t) - .15, z(t) + h + .02, hexk(cols[2], .85), "wood", .010)
        for e in (.28, h - .25):
            a.bar((0, .015, z(0) + e), (n_, .015, z(n_) + e), .040, .070, hexk(cols[2], .92), "wood", up=(0, 0, 1))
        m = max(1, round(n_ / (.155 if style == "tate" else .24)))
        for i in range(m):
            t0, t1 = n_ * i / m, n_ * (i + 1) / m
            top = h + r.normal(0, .010)
            c = "#C9AE84" if r.random() < .07 else cols[int(r.integers(len(cols)))]
            z0, z1 = min(z(t0), z(t1)) + .05 + r.uniform(0, .02), z((t0 + t1) / 2) + top
            a.b(t0 + .004, t1 - .004, -.030 - .004 * (i % 2), -.010, z0, z1, hexk(c, r.normal(1, .06)), "wood", "", .03, .5)
        if cap:
            a.beam((-.03, 0, z(0) + h + .045), (n_ + .03, 0, z(n_) + h + .045), .15, .035, hexk(cols[2], .9), "wood")


def hedge(a, L, p, q, h=.85, t=.26, n=70, pal=None, flower=None):
    """修剪过的树篱：一排方方的叶团，底下露一点枝干。"""
    n_ = math.hypot(q[0] - p[0], q[1] - p[1])
    m = max(1, round(n_ / .55))
    for i in range(m):
        x, y = lerp(p[0], q[0], (i + .5) / m), lerp(p[1], q[1], (i + .5) / m)
        z = L.z(y)
        for k in range(2):
            a.tube([(x + .08 * (k - .5), y, z - .1), (x + .16 * (k - .5), y, z + h * .5)], .018, "#6B5344", "wood", 4, False)
        w = abs(q[0] - p[0]) / m / 2 + .10, abs(q[1] - p[1]) / m / 2 + .10                                  # 里头一团深色垫着，不透光
        a.put(R.ball(max(.20, min(.34, w[0] + .04)), max(.20, min(.34, w[1] + .04)), h * .36, 8, 5).move(x, y, z + h * .60), "cloth", "#3E6236", .03, smooth=True, occ=.6)
        T.bush(a, (x, y, z + h * .60), (max(t, w[0] + .08), max(t, w[1] + .08), h * .44), int(n * 1.5), pal or ("#4F7A3E", "#5E8A48", "#6E9A52", "#456B38"), .13, .012, flower)


def tree(a, x, y, z, h=4.2, r_=1.5, pal=("#5E8A44", "#6E9A4E", "#4F7A3C", "#7EA858"), fruit=None, n=60, bark="#6B5644"):
    """一棵街边的树：弯一点的树干，五六根枝，叶团大小不一。"""
    r = a.rng
    lean = r.uniform(-.12, .12, 2)
    P = [(x, y, z - .3), (x + lean[0] * .4, y + lean[1] * .4, z + h * .22), (x + lean[0], y + lean[1], z + h * .46), (x + lean[0] * 1.8, y + lean[1] * 1.8, z + h * .68)]
    a.tube(P, [.05 * h ** .5 * 1.5, .05 * h ** .5, .042 * h ** .5, .026 * h ** .5], bark, "wood", 9)
    top = A3(*P[2])
    c = [(0, 0, h * .84, .62)]
    for i in range(6):
        t = i * TAU / 6 + r.uniform(-.3, .3)
        q = r_ * r.uniform(.52, .74)
        e = A3(x + q * cos(t), y + q * sin(t), z + h * r.uniform(.56, .74))
        a.tube([tuple(top), tuple(lerp(top, e, .55) + [0, 0, .10]), tuple(e)], [.050, .034, .018], bark, "wood", 5, False)
        c.append((q * cos(t), q * sin(t), e[2] - z + .12, .52))
    c.append((lean[0], lean[1], h * .98, .42))
    for cx, cy, cz, k in c:
        rad = r_ * k * r.uniform(.9, 1.1)
        T.bush(a, (x + cx, y + cy, z + cz), (rad, rad, rad * .74), int(n * 1.45), pal, .29, .035)
        for i in range(3 if fruit else 0):
            t = r.uniform(0, TAU)
            a.put(R.ball(.055, .055, .048, 6, 4).move(x + cx + rad * .8 * cos(t), y + cy + rad * .8 * sin(t), z + cz - rad * .3 + r.uniform(-.1, .1)), "paint", fruit, .03, smooth=True)
    return (x - .16, x + .16, y - .16, y + .16, z - .2, z + 2.4)


def LotYard(a):
    """铁道边一家人的后院：木围墙、柿子树探出墙头，竹竿上晒着被单。"""
    L = Site("LotYard")
    L.pad(a, (.62, .5), ("#B9B09C", "#ADA48F", "#C2BAA6", "#A59C88"), "#7E7460", hole=lambda x, y: y > 1.2 and a.rng.random() < .28)
    (x0, x1), y0, D, r = L.ends(.35), .42, L.D, a.rng
    gate = x0 + 1.05
    cols = []
    for p, q in (((x0 + .10, y0), (gate - .55, y0)), ((gate + .55, y0), (x1 - .18, y0))):
        boards(a, L, p, q, 1.55), cols.extend(L.line(p, q, 1.6))
    for s in SIDES:                                                                                         # 院门：两根粗柱，一小片铁皮檐，门推开着
        a.B(gate + s * .55 - .06, gate + s * .55 + .06, y0 - .06, y0 + .08, L.z(y0) - .1, 2.18, "#6B5344", "wood", .012)
    Q.hood(a, gate - .80, gate + .80, 2.34, .42, "#7E9A90", .10, bracket=False), a.B(gate - .74, gate + .74, y0 - .06, y0 + .06, 2.12, 2.24, "#6B5344", "wood", .012)
    with a.at((gate + .48, y0 + .05, L.z(y0)), pi / 2 - .15):
        a.b(0, .88, -.02, .02, .08, 1.9, "#8E6F52", "wood", "", .03), a.b(.05, .83, -.032, .032, .35, .42, "#6B5344", "wood"), a.b(.05, .83, -.032, .032, 1.5, 1.57, "#6B5344", "wood")
    prev = None                                                                                             # 靠铁轨那条斜边、后边：矮一点的旧板墙
    pts = [(L.ends(y)[1] - .16, y) for y in np.linspace(y0 + .1, D - .15, 5)] + [(L.ends(D)[0] + .16, D - .15)]
    for q in pts:
        if prev and math.hypot(q[0] - prev[0], q[1] - prev[1]) > .3:
            boards(a, L, prev, q, 1.30, ("#8A7A66", "#96866F", "#7A6B58")), cols.extend(L.line(prev, q, 1.35))
        prev = q
    cols.append(tree(a, x0 + 2.75, 2.35, L.z(2.3), 4.6, 1.45, ("#5E8A44", "#6E9A4E", "#86A24C", "#4F7A3C"), "#D9772E"))
    y = 2.0                                                                                                 # 两根晾衣架，三根竹竿
    for x in (x0 + 4.0, min(x0 + 6.9, L.ends(2.6)[1] - .55)):
        a.tube([(x, y, L.z(y) - .1), (x, y, L.z(y) + 2.12)], .030, "#8E9694", "metal", 7), a.B(x - .16, x + .16, y - .16, y + .16, L.z(y) - .02, L.z(y) + .07, "#A9A498", "stone", .02)
        for k in range(3):
            a.bar((x, y - .22, L.z(y) + 1.50 + k * .28), (x, y + .22, L.z(y) + 1.50 + k * .28), .022, .022, "#8E9694", "metal")
        cols.append((x - .08, x + .08, y - .08, y + .08, 0, 2.1))
    xa, xb = x0 + 3.8, min(x0 + 7.1, L.ends(2.6)[1] - .35)
    for k, (yy, zz) in enumerate(((y - .18, 2.09), (y + .18, 2.09))):
        a.tube([(xa, yy, zz + L.z(y)), (xb, yy, zz + L.z(y))], .018, "#C9B27A", "wood", 6)
    w = (xb - xa) / 2
    T.cloth(a, xa + .15, 2.09 + L.z(y), w - .22, 1.36, "#F4F0E4", y - .18, .07, nu=6, nv=5), T.cloth(a, xa + w + .05, 2.09 + L.z(y), w - .25, 1.30, "#B9CDD8", y - .18, .07, nu=6, nv=5)
    for i, c in enumerate(("#E8C9C2", "#F1EDE2", "#8FA9C4")):
        T.cloth(a, xa + .42 + i * (xb - xa - .8) / 2.4, 2.09 + L.z(y), .40, .56, c, y + .18, .05, i != 1)
    pots(a, [(gate + .85 + .32 * i, .95, .12, .34, ("#B96F4E", "#8E9A94", "#7A5A46")[i % 3], (None, "#E9596A", "#F6D65C")[i % 3]) for i in range(4)])
    Q.bucket(a, gate + .30, 2.4, L.z(2.9), .15, .25, "#8FA3A8", "metal", True)
    for i in range(16):
        x = r.uniform(*[e * .9 for e in L.ends(2.5)])
        Q.tuft(a, x, r.uniform(1.0, D - .5), L.z(2.0), 5, .16)
    return [], cols, [L.walks]


def LotCorner(a):
    """红绿灯路口的街角：石板地、围着树的圆凳、立钟、饮水台，一圈矮树篱。贩卖机、告示板从街道件里借。"""
    L = Site("LotCorner")
    L.pad(a, (.60, .5), ("#BDB6A6", "#B0A998", "#C6C0B1", "#A8A08E", "#BCA993"))
    r, D, cols = a.rng, L.D, []
    x, y = sum(L.ends(4.3)) / 2, 4.3                                                                        # 树和圆凳
    z = L.z(y)
    cols.append(tree(a, x, y, z, 4.8, 1.7, ("#5E8A44", "#77A254", "#4F7A3C", "#8AB060")))
    a.put(K.lathe([(.62, -.05), (.62, .30), (.54, .34), (.50, .28), (.001, .26)], 16, r, .003).move(x, y, z), "stone", "#A9A698", .02), a.put(K.lathe([(.50, .27), (.30, .33), (.001, .34)], 14).move(x, y, z), "stone", "#6E5C48", .02)
    for k in range(16):
        t0, t1 = k * TAU / 16 + .02, (k + 1) * TAU / 16 - .02
        P = [(x + q * cos(t), y + q * sin(t), z + .43 + e) for e in (0, .045) for q, t in ((.60, t0), (1.02, t0), (1.02, t1), (.60, t1))]
        a.put(K.Piece(P, [(4, 5, 6, 7), (3, 2, 1, 0), (1, 2, 6, 5), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7)], [.6, 0, .5, 0, 0, 0]).box_uv(r), "wood", hexk("#A5825C", r.normal(1, .06)), 0)
        if k % 2 == 0:
            a.bar((x + .92 * cos(t0), y + .92 * sin(t0), z - .02), (x + .92 * cos(t0), y + .92 * sin(t0), z + .43), .045, .045, "#4A4C4E", "metal")
    cols.append((x - .95, x + .95, y - .95, y + .95, z - .1, z + .47))
    e0, e1 = L.ends(1.2)                                                                                    # 立钟
    cx, cy = e0 + .55, 1.35
    a.put(K.lathe([(.20, -.05), (.20, .10), (.11, .16), (.075, .24), (.065, 2.7)], 12).move(cx, cy, L.z(cy)), "metal", "#3F5F58", 0, smooth=True)
    a.put(K.lathe([(.31, -.09), (.33, -.05), (.33, .05), (.31, .09)], 20).turn(pi / 2, 0, 0).move(cx, cy, L.z(cy) + 3.0), "metal", "#3F5F58", 0, smooth=True)
    tt = np.arange(18) * TAU / 18
    for s in SIDES:
        P = K.Piece([(cx + s * -.30 * cos(t), cy + s * .092, L.z(cy) + 3.0 + .30 * sin(t)) for t in tt], [tuple(range(18))], None, SIGN.uv("dial", np.stack([.5 + .5 * np.cos(tt), .5 + .5 * np.sin(tt)], 1)))
        if (np.cross(P.V[1] - P.V[0], P.V[2] - P.V[1])[1] > 0) != (s > 0):
            P.V[:, 0] = 2 * cx - P.V[:, 0]
        a.put(P, "hsign", "#FFFFFF", 0, occ=.1)
    a.put(K.lathe([(.05, .30), (.03, .38), (.001, .46)], 8).move(cx, cy, L.z(cy) + 3.02), "metal", BRASS, 0, smooth=True)
    cols.append((cx - .2, cx + .2, cy - .2, cy + .2, -.1, 3.4))
    fx, fy = L.ends(6.6)[0] + .75, 6.6                                                                      # 石头饮水台
    z = L.z(fy)
    a.B(fx - .22, fx + .22, fy - .22, fy + .22, z - .1, z + .78, "#B4B1A3", "stone", .03), a.put(K.lathe([(.27, .78), (.29, .84), (.24, .87), (.12, .81), (.001, .80)], 14).move(fx, fy, z), "stone", "#C2BFB2", 0, smooth=True)
    a.tube([(fx + .10, fy, z + .84), (fx + .10, fy, z + .95), (fx + .03, fy, z + .98)], .016, BRASS, "metal", 6), a.tube([(fx, fy - .22, z + .55), (fx, fy - .32, z + .55), (fx, fy - .33, z + .49)], .016, BRASS, "metal", 6)
    cols.append((fx - .28, fx + .28, fy - .28, fy + .28, z - .1, z + .9))
    ring = [(L.ends(y)[1] - .34, y) for y in np.linspace(3.2, D - .34, 4)] + [(L.ends(D)[0] + .34, D - .34)] + [(L.ends(y)[0] + .34, y) for y in np.linspace(D - .8, 2.6, 4)]
    for p, q in zip(ring[:-1], ring[1:]):
        if math.hypot(q[0] - p[0], q[1] - p[1]) > .35:
            hedge(a, L, p, q, .80, .24, 60), cols.extend(L.line(p, q, .8, .24))
    a.B(L.ends(.6)[1] - 1.75, L.ends(.6)[1] - .55, .62, .70, .62, 1.07, "#6B5344", "wood", .015), flat(a, "park", L.ends(.6)[1] - 1.72, L.ends(.6)[1] - .58, .64, 1.05, .614, "hprint")
    for q in (-1.60, -.70):
        a.B(L.ends(.6)[1] + q - .045, L.ends(.6)[1] + q + .045, .70, .79, -.1, 1.0, "#5A4636", "wood", .012)
    cols.append((L.ends(.6)[1] - 1.8, L.ends(.6)[1] - .5, .60, .80, 0, 1.1))
    return [("lantern", (cx, cy + .3, 2.9), 4.0)], cols, [L.walks]


def LotPark(a):
    """月租停车场：水泥地分缝，三个车位，挡轮石，铁链拦着，牌子上写着空位。车由页面停进来。"""
    L = Site("LotPark")
    L.pad(a, (2.35, .75), ("#B4B0A4", "#AEAA9D", "#BAB6AA"), "#8E8A7E")
    r, D, cols = a.rng, L.D, []
    m = sum(L.ends(min(D, 4.4))) / 2
    for i in range(4):                                                                                      # 白线、挡轮石、车位号
        x = m - 3.45 + i * 2.3
        for y0, y1 in ((.7, 2.2), (2.3, 4.0)):
            if L.ends(y1)[0] + .15 < x < L.ends(y1)[1] - .15:
                a.put(T.quad((x - .05, y0, L.z(y0) + .006), (x + .05, y0, L.z(y0) + .006), (x + .05, y1, L.z(y1) + .006), (x - .05, y1, L.z(y1) + .006)), "paint", "#E9E6DA", 0, occ=.2)
        if i < 3:
            for q in (-.42, .42):
                yy = min(D - .55, 4.15)
                if L.ends(yy)[0] + .4 < x + 1.15 + q < L.ends(yy)[1] - .4:
                    a.B(x + 1.15 + q - .27, x + 1.15 + q + .27, yy, yy + .13, L.z(yy) - .02, L.z(yy) + .11, "#C6C2B4", "stone", .03)
            a.put(T.disc((x + 1.15 + r.uniform(-.2, .2), 1.9, L.z(1.9) + .004), .20, 11, "z", .13), "stone", "#8A857A", 0, k=.95, occ=.2)
    e0, e1 = L.ends(.7)
    for sgn, x in ((1, e0 + .35),):
        for q in (x, x + .72):
            a.B(q - .035, q + .035, .60, .67, -.1, 2.1, "#8E9694", "metal", .008)
        a.B(x - .02, x + .74, .575, .60, 1.05, 2.07, "#E9E6DA", "metal", .008), flat(a, "parking", x + .0, x + .72, 1.06, 2.06, .572, "hprint")
        cols.append((x - .05, x + .78, .55, .70, 0, 2.1))
    for y0, y1, k in ((1.2, D - .2, 0), (1.2, D - .2, 1)):                                                  # 两边的铁管栏杆，后边一溜矮树篱
        n = 5
        P = [(L.ends(lerp(y0, y1, i / n))[k] + (.16 if k == 0 else -.16), lerp(y0, y1, i / n)) for i in range(n + 1)]
        for i, (x, y) in enumerate(P):
            a.tube([(x, y, L.z(y) - .1), (x, y, L.z(y) + .78)], .026, "#D9D5C6", "metal", 6)
            if i:
                for h in (.42, .76):
                    a.tube([(P[i - 1][0], P[i - 1][1], L.z(P[i - 1][1]) + h), (x, y, L.z(y) + h)], .020, "#D9D5C6", "metal", 6)
                cols += L.line(P[i - 1], (x, y), .8, .04)
    b0, b1 = L.ends(D)
    if b1 - b0 > 1.2:
        hedge(a, L, (b0 + .35, D - .28), (b1 - .35, D - .28), .8, .22, 56), cols.extend(L.line((b0 + .3, D - .28), (b1 - .3, D - .28), .8, .2))
    return [], cols, [L.walks]


def LotVend(a):
    """贩卖机角：铁皮顶的自行车棚，旁边两台贩卖机、长椅（借的），垃圾箱。"""
    L = Site("LotVend")
    L.pad(a, (.42, .25), ("#B08A74", "#A47E69", "#BC9880", "#9A8A7C"), "#6E6258")
    r, D, cols = a.rng, L.D, []
    e0, e1 = L.ends(2.4)
    x0, x1, y0, y1 = max(e0 + .30, -3.6), max(e0 + .30, -3.6) + 2.7, 1.05, 2.95                              # 车棚
    for x in (x0, x1):
        for y in (y0 + .1, y1):
            a.tube([(x, y, L.z(y) - .1), (x, y, L.z(y) + (2.18 if y < 2 else 1.92))], .030, "#7E9A90", "metal", 7), cols.append((x - .05, x + .05, y - .05, y + .05, 0, 1.9))
        a.bar((x, y0 - .25, 2.24 + L.z(y0)), (x, y1 + .20, 1.90 + L.z(y1)), .040, .040, "#7E9A90", "metal")
    n = 18
    xs = np.linspace(x0 - .25, x1 + .25, n + 1)
    V = [(x, y, z + (.022 if i % 2 else 0)) for y, z in ((y0 - .30, 2.30 + L.z(y0)), (y1 + .25, 1.94 + L.z(y1))) for i, x in enumerate(xs)]
    F = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
    a.put(K.Piece(V, F).box_uv(r), "metal", "#8FA39B", 0, k=1 + r.normal(0, .05, len(V)), occ=.3), a.put(K.Piece([(p[0], p[1], p[2] - .008) for p in V], [f[::-1] for f in F]).box_uv(r), "metal", "#6E7E78", 0, occ=.6)
    for i in range(4):                                                                                      # 停车架
        x = x0 + .45 + i * .60
        g = np.linspace(0, pi, 7)
        a.tube(np.stack([0 * g + x, y1 - .22 + .20 * np.cos(g), L.z(y1) + .02 + .42 * np.sin(g)], 1), .014, "#B9BDBB", "metal", 5)
    a.bar((x0 + .2, y1 - .22, L.z(y1) + .03), (x1 - .2, y1 - .22, L.z(y1) + .03), .04, .03, "#B9BDBB", "metal")
    bx = x1 + .52                                                                                           # 瓶罐回收箱
    for i, c in enumerate(("#3F7FA8", "#C9583F")):
        x = bx + i * .46
        if x + .22 < L.ends(1.0)[1] - 1.2:
            a.B(x - .20, x + .20, .95, 1.33, L.z(1) - .02, L.z(1) + .86, c, "paint", .03), a.B(x - .21, x + .21, .94, 1.34, L.z(1) + .84, L.z(1) + .92, "#E9E6DA", "paint", .02)
            for q in (-.09, .09):
                a.put(T.disc((x + q, .945, L.z(1) + .68), .055, 10), "paint", "#26282A", 0, occ=.1)
            cols.append((x - .21, x + .21, .94, 1.34, 0, .95))
    b0, b1 = L.ends(D)
    p = [(b0 + .30, D - .30), (b1 - .30, D - .30)]
    if b1 - b0 > 1.0:
        hedge(a, L, *p, 1.0, .22, 64, flower="#E9596A"), cols.extend(L.line(*p, 1.0, .2))
    return [("lantern", (x0 + 1.3, 1.8, 2.0), 4.5)], cols, [L.walks]


def LotPlay(a):
    """本町广场：沙坑、滑梯、秋千，树下长椅，三面木栏和树篱。"""
    L = Site("LotPlay")
    L.pad(a, None, ("#C9B692",), "#A89878", "#A08A6A")
    r, D, cols = a.rng, L.D, []
    for x, y, h, q in ((L.ends(D - 1.7)[0] + 1.6, D - 1.7, 5.0, 1.8), (L.ends(D - 1.6)[1] - 1.6, D - 1.6, 4.6, 1.7), (L.ends(3.4)[1] - 1.0, 3.2, 3.8, 1.25)):
        cols.append(tree(a, x, y, L.z(y), h, q, ("#5E8A44", "#77A254", "#4F7A3C", "#8AB060") if x < 0 else ("#6E9A4E", "#8AB060", "#5E8A44", "#9ABB68")))
    x, y = -1.2, 7.0                                                                                        # 秋千
    z = L.z(y)
    for q in (x - 1.55, x + 1.55):
        for s in SIDES:
            a.tube([(q, y + s * .62, z - .1), (q, y, z + 2.25)], .034, "#C9583F", "metal", 7)
        a.bar((q, y - .32, z + 1.05), (q, y + .32, z + 1.05), .030, .030, "#C9583F", "metal")
        cols.append((q - .08, q + .08, y - .62, y + .62, z - .1, z + 2.2))
    a.tube([(x - 1.62, y, z + 2.25), (x + 1.62, y, z + 2.25)], .040, "#C9583F", "metal", 8)
    for i, q in enumerate((x - .72, x + .72)):
        t = (.10, -.05)[i]
        for w in (-.21, .21):
            a.tube([(q + w, y, z + 2.22), (q + w, y + t * 4.2, z + .44)], .009, "#8E9694", "metal", 4, False)
        a.B(q - .24, q + .24, y + t * 4.2 - .09, y + t * 4.2 + .09, z + .41, z + .45, ("#8A6242", "#3F6C9A")[i], "wood", .010)
    x, y = L.ends(5.0)[1] - 2.1, 5.6                                                                        # 滑梯：四根柱、踏梯、弯槽
    z = L.z(y)
    for px in (-.30, .30):
        for py in (-.30, .30):
            a.tube([(x + px, y + py, z - .1), (x + px, y + py, z + (2.15 if py > -1 else 1.4))], .028, "#3F6C9A", "metal", 7)
    a.B(x - .34, x + .34, y - .34, y + .34, z + 1.32, z + 1.37, "#D9A33E", "metal", .008)
    for h in (1.75, 2.1):
        for px in (-.30, .30):
            a.tube([(x + px, y - .30, z + h), (x + px, y + .30, z + h)], .018, "#3F6C9A", "metal", 5)
    for i in range(5):
        a.B(x - .24, x + .24, y + .34 + (4 - i) * .17, y + .52 + (4 - i) * .17, z + .22 + i * .23, z + .26 + i * .23, "#D9A33E", "metal", .006)
    for px in (-.26, .26):
        a.bar((x + px, y + 1.20, z - .05), (x + px, y + .32, z + 1.36), .035, .05, "#3F6C9A", "metal")
    g = np.linspace(0, 1, 9)
    sy, sz = y - .34 - 2.35 * g, z + 1.36 - 1.16 * np.sin(np.clip(g * 1.08, 0, 1) * pi / 2) ** 1.25
    for u0, u1, z0, z1 in ((-.24, .24, 0, 0), (-.28, -.24, .16, 0), (.24, .28, 0, .16)):
        V = [(x + u, yy, zz + e) for yy, zz in zip(sy, sz) for u, e in ((u0, z0), (u1, z1))]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(8)]
        for f in (F, [q[::-1] for q in F]):
            a.put(K.Piece(V, f).box_uv(r), "metal", "#C9CCC8" if u1 - u0 > .3 else "#C9583F", 0, smooth=True, occ=.3)
    cols += [(x - .36, x + .36, y - .36, y + 1.2, z - .1, z + 1.37), (x - .3, x + .3, y - 1.4, y - .36, z - .1, z + .8), (x - .3, x + .3, y - 2.7, y - 1.4, z - .1, z + .30)]
    x, y = L.ends(4.0)[0] + 2.0, 3.7                                                                        # 沙坑
    z = L.z(y)
    for q in ((x - 1.1, x + 1.1, y - .85, y - .70), (x - 1.1, x + 1.1, y + .70, y + .85), (x - 1.1, x - .95, y - .70, y + .70), (x + .95, x + 1.1, y - .70, y + .70)):
        a.B(*q, z - .1, z + .20, hexk("#A5825C", r.normal(1, .05)), "wood", .02)
    f = lambda s, t: np.stack([x - .95 + 1.9 * s, y - .70 + 1.4 * t, z + .08 + .07 * np.sin(s * 9) * np.sin(t * 7) + .05 * np.sin(s * 4 + 1)], 1)
    a.put(K.sheet(f, 8, 6, 1.9, 1.4), "stone", "#DCC9A0", 0, smooth=True, occ=.3), Q.bucket(a, x + .4, y + .2, z + .10, .08, .12, "#C9583F", "metal", False), a.bar((x - .3, y - .1, z + .14), (x - .05, y + .1, z + .17), .03, .02, "#3F6C9A", "paint")
    cols.append((x - 1.1, x + 1.1, y - .85, y + .85, z - .1, z + .15))
    ring = [(L.ends(y)[0] + .34, y) for y in np.linspace(1.3, D - .34, 5)] + [(L.ends(D)[1] - .34, D - .34)] + [(L.ends(y)[1] - .34, y) for y in np.linspace(D - 1.0, 1.3, 4)]
    for p, q in zip(ring[:-1], ring[1:]):
        if math.hypot(q[0] - p[0], q[1] - p[1]) > .35:
            hedge(a, L, p, q, .85, .24, 52), cols.extend(L.line(p, q, .85, .22))
    e0, e1 = L.ends(.6)                                                                                     # 沿街两小段木栏，中间留口子
    for p, q in (((e0 + .15, .55), (-1.0, .55)), ((1.0, .55), (e1 - .15, .55))):
        if q[0] - p[0] > .5:
            for t in np.linspace(0, 1, max(2, round((q[0] - p[0]) / 1.1) + 1)):
                a.put(K.lathe([(.065, -.2), (.065, .62), (.045, .68), (.001, .69)], 9, r, .003).move(lerp(p[0], q[0], t), .55, 0), "wood", "#8A6A4C", .03, smooth=True)
            for h in (.26, .52):
                a.tube([(p[0], .55, h), (q[0], .55, h)], .040, "#9A7A5A", "wood", 7)
            cols += L.line(p, q, .7, .07)
    for i in range(26):
        y = r.uniform(1.6, D - .8)
        Q.tuft(a, r.uniform(L.ends(y)[0] + .6, L.ends(y)[1] - .6), y, L.z(y), 5, .15)
    return [], cols, [L.walks]


def LotFence(a):
    """路口剩下的一小角：板墙后头一棵大树探出来，墙上钉着旧牌子。"""
    L = Site("LotFence")
    L.pad(a, (.62, .5), ("#B9B09C", "#ADA48F", "#C2BAA6"), "#7E7460")
    r, D, cols = a.rng, L.D, []
    e0, e1 = L.ends(1.3)
    p, q = (e0 + .15, 1.3), (e1 - .15, 1.3)
    boards(a, L, p, q, 1.75, ("#5E4A3A", "#66513F", "#554234")), cols.extend(L.line(p, q, 1.8))
    m = (p[0] + q[0]) / 2
    for i, k in enumerate(("enamel1", "enamel3", "enamel2")):
        flat(a, k, m - .75 + i * .40, m - .45 + i * .40, .98 + L.z(1.3), 1.55 + L.z(1.3), 1.3 - .042, "hprint")
    cols.append(tree(a, (L.ends(2.6)[0] + L.ends(2.6)[1]) / 2, min(2.6, D - .6), L.z(2.6), 5.4, 1.7, ("#4F7A3C", "#5E8A44", "#3F6A34", "#6E9A4E")))
    pots(a, [(p[0] + .35 + .36 * i, .85, .13 + .02 * (i % 2), .36, ("#B96F4E", "#8E9A94", "#7A5A46", "#A0654A")[i % 4], (None, "#E9596A", "#F6D65C", "#F6F2E8")[i % 4]) for i in range(max(2, int((q[0] - p[0]) / .6)))])
    a.B(q[0] - .95, q[0] - .05, .72, 1.0, .02, .30, "#A9A698", "stone", .02), Q.cat(a, q[0] - .50, .86, .30, .3)
    cols.append((q[0] - .95, q[0] - .05, .72, 1.0, 0, .3))
    return [], cols, [L.walks]


def LotDye(a):
    """染坊的晒场：高竹架上搭下来一条条刚染好的长布，底下是染缸。"""
    L = Site("LotDye")
    L.pad(a, (.62, .5), ("#B4AC9C", "#A89F8E", "#BDB6A7", "#A39B8A"), "#6E675A")
    r, D, cols = a.rng, L.D, []
    H = 4.3
    for j, y in enumerate((2.5, 5.0)):
        if y > D - .6:
            break
        e0, e1 = L.ends(y)[0] + .45, L.ends(y)[1] - .45
        z = L.z(y)
        for x in (e0, e1):
            for s in SIDES:
                a.tube([(x, y + s * .55, z - .1), (x, y - s * .06, z + H + .30)], .040, "#A58E5E", "wood", 7)
            a.tube([(x, y - .30, z + 1.9), (x, y + .30, z + 1.9)], .026, "#A58E5E", "wood", 6)
            cols.append((x - .08, x + .08, y - .55, y + .55, z - .1, z + 2.2))
        for s in (-.10, .10):
            a.tube([(e0 - .35, y + s, z + H), (e1 + .35, y + s, z + H)], .032, "#B99C6E", "wood", 7)
        n = max(3, int((e1 - e0) / .58))
        for i in range(n):
            c = ("#2F4F7A", "#8C3A44", "#D9A441", "#4F7A6A", "#6A4A7A", "#C9704E")[(i + j * 3) % 6]
            x0, w, h, f = lerp(e0 + .12, e1 - .12, i / n), (e1 - e0 - .24) / n - .10, r.uniform(2.75, 3.25), r.uniform(0, 6)
            for s in SIDES:                                                                                 # 搭在竿上，前后两幅；越往下颜色越淡，是还没干透的
                hh = h * (1 if s < 0 else .82)
                p = K.sheet(lambda u, t: np.stack([x0 + u * w, y + s * (.115 + .05 * np.sin(u * 4 + f + t * 3) * (1 - t)), z + H + .03 - hh * (1 - t)], 1), 4, 10, 1, 1)
                t = (p.V[:, 2] - (z + H + .03 - hh)) / hh
                a.put(p, "cloth", c, .01, k=.90 + .30 * (1 - t) + .05 * np.sin(p.V[:, 0] * 22), sway=.16 * (1 - t), smooth=True, occ=.25)
            a.b(x0, x0 + w, y - .125, y + .125, z + H + .025, z + H + .042, hexk(c, .9), "cloth", "b", 0)
    for i, (x, y) in enumerate(((L.ends(1.3)[0] + .60, 1.35), (L.ends(1.3)[0] + 1.42, 1.25))):               # 染缸
        z = L.z(y)
        a.put(K.lathe([(.24, -.02), (.33, .20), (.35, .48), (.31, .60), (.33, .64), (.29, .64), (.27, .56), (.001, .54)], 14, r, .003).move(x, y, z), "paint", ("#6B4A36", "#5A5048")[i], .03, smooth=True), a.put(T.disc((x, y, z + .555), .27, 14, "z"), "paint", ("#22375A", "#7A2E3A")[i], 0, occ=.2)
        a.tube([(x + .10, y, z + .50), (x + .42, y + .05, z + 1.15)], .016, "#C9A673", "wood", 5)
        cols.append((x - .34, x + .34, y - .34, y + .34, z - .1, z + .65))
    e0, e1 = L.ends(D - .2)
    p, q = (e1 - .12, D - .18), (e0 + .12, D - .18)
    boards(a, L, (e0 + .12, D - .18), (e1 - .12, D - .18), 1.5), cols.extend(L.line(p, q, 1.55))
    for k in (0, 1):
        P = [(L.ends(y)[k] + (.14 if k == 0 else -.14), y) for y in np.linspace(3.4, D - .2, 3)]
        for u, v in zip(P[:-1], P[1:]):
            (boards(a, L, v, u, 1.4) if k == 0 else boards(a, L, u, v, 1.4)), cols.extend(L.line(u, v, 1.45))
    Q.bench(a, L.ends(1.2)[1] - 1.1, 1.15, 1.5, .36, .42, "#A07E5A", 0)
    cols.append((L.ends(1.2)[1] - 1.85, L.ends(1.2)[1] - .35, .97, 1.33, 0, .45))
    return [], cols, [L.walks]


LOTS = dict(LotYard=LotYard, LotCorner=LotCorner, LotPark=LotPark, LotVend=LotVend, LotPlay=LotPlay, LotFence=LotFence, LotDye=LotDye)
STREET = dict(Lamp=Lamp, Pole=Pole, ArcadeS=cloth_arcade(["#783629", "#C4A07E"], 3), ArcadeT=cloth_arcade(["#6B7F62", "#DCD3B6"], 7), ArcadeP=ArcadeP, **{"Hang%d" % k: hang_sign(k) for k in range(6)}, Gantry=Gantry, Signal=Signal,
              Torii=Torii, Marker=Marker, FlagRetro=nobori("retro"), FlagUdon=nobori("udon"), FlagSake=nobori("sake"), Stand=Stand, BikeA=bikes("#5F8F8C", None), BikeB=bikes("#8C3A30", "#A98660"), Banner=Banner, Bulb=Bulb, SignalT=SignalT, **LOTS)


def honcho(coll):
    """街道件一包。标记和碰撞盒都带着件名，坐标是包里的（件的原点见物体矩阵）。"""
    global HD
    HD = True
    for i, (n, fn) in enumerate(STREET.items()):
        if ONLY and n not in ONLY:
            continue
        a, pos = Q.Asm(n, 1801 + 13 * i), ((i % 6) * 22.0, (i // 6) * 24.0, 0)
        marks, cols, walks = fn(a)
        a.done(coll, pos, None, occ=.6)
        for m, (kind, p, reach) in enumerate(marks):
            T.mark(coll, "%s_%s_%d" % (kind, n, m), A3(*pos) + p, 0.0, of=n, reach=reach)
        for j, c in enumerate(cols):
            T.put_col(coll, n, j + 1, pos, *c)
        for j, c in enumerate(walks):
            T.put_walk(coll, n, j + 1, pos, c)
        print("  %-10s 三角 %6d" % (n, a.tris), flush=True)


# ============================================================================ 远景剪影
def jhon_far(coll):
    """十二间店的远景：盒子加屋顶，颜色取近景的平均色，招牌和窗各几块。"""
    mat = T.far_mat()
    spec = dict(HonA=("#D3C9B0", "#C6BCA2", "#E9DFC4"), HonB=("#7BA59B", "#7BA59B", "#D9707E"), HonC=("#CDBE9E", "#8A745A", "#5A4434"), HonD=("#A3AEA8", "#84745C", "#C9C6B8"), HonE=("#C9AB8A", "#8E4E3C", "#7A3B2E"), HonF=("#DDD8C8", "#D2CEC0", "#EDE7D6"),
                HonG=("#DAD1B8", "#AE997A", "#F0E6C8"), HonH=("#ADB6AD", "#A3A99E", "#A9B4AE"), HonI=("#E2E1D8", "#D6D6CB", "#F3F2E8"), HonJ=("#8FA9B8", "#D2C2A0", "#39617F"), HonK=("#745B44", "#745B44", "#6B4C36"), HonL=("#DADCD5", "#C2CFD5", "#E8ECE6"))
    global HD
    HD = False
    for i, fn in enumerate(KINDS):
        n = fn.__name__
        s = fn(Q.Asm(n, 1610 + 17 * i))
        f, (wall, low, sign) = T.Far(), spec[n]
        x0, x1, y0, y1, z = s.x0, s.x1, s.y0, s.y1, s.z
        zt = s.top if s.roof == "gable" else s.zf
        f.poly([(x0, y0, 0), (x1, y0, 0), (x1, y0, MID), (x0, y0, MID)], low)
        f.poly([(x0, y0, MID), (x1, y0, MID), (x1, y0, zt), (x0, y0, zt)], wall)
        f.box(x0, x1, y0, y1, 0, zt if s.roof == "gable" else z + .25, hexs(wall, .92), "rkl")
        if s.roof == "gable":
            for P in T.gable_walk(x0, x1, y0, y1, s.ov, 0, z, s.tan, .05):
                f.poly(P, s.roofc)
            for x, P in ((x1, [(x1, y0, zt), (x1, y1, zt), (x1, 0, s.zr)]), (x0, [(x0, y1, zt), (x0, y0, zt), (x0, 0, s.zr)])):
                f.poly(P, hexs(wall, .92))
        else:
            f.poly([(x0, y0 + .2, z + .1), (x1, y0 + .2, z + .1), (x1, y1, z), (x0, y1, z)], s.roofc)
            f.poly([(x1, y0 + .2, z), (x0, y0 + .2, z), (x0, y0 + .2, zt), (x1, y0 + .2, zt)], hexs(wall, .85))
        S_ = T.sides(x0, x1, y0, y1)
        f.poly([(x0 + .7, y0 - .14, 3.44), (x1 - .7, y0 - .14, 3.44), (x1 - .7, y0 - .14, 4.2), (x0 + .7, y0 - .14, 4.2)], sign)
        w = s.w
        f.win(S_["F"], w * .06, w * .94, .7, 2.6, "#6E6A5A")
        for u in ((w * .10, w * .42), (w * .58, w * .90)):
            f.win(S_["F"], *u, 4.6, 5.75)
            if zt > 9:
                f.win(S_["F"], *u, 7.4, 8.6)
        f.done(n + "_far", coll, (i * 12.0, 0, 0), T.warper(1650 + i, *LEAN), mat)
        print("  %-10s 三角 %3d" % (n + "_far", f.tris), flush=True)


def hexs(c, k):
    v = np.clip(K.srgb(c) * k, 0, 1)
    return "#%02X%02X%02X" % tuple(int(round(255 * q)) for q in v)


def honcho_far(coll):
    """街道件的远景：细柱、棚顶、灯、鸟居。灯片 occ=1，夜里跟着窗一起亮。"""
    mat, out = T.far_mat(), {}
    box = lambda f, x0, x1, y0, y1, z0, z1, c, faces="frklt": f.box(x0, x1, y0, y1, z0, z1, c, faces)
    f = out["Lamp"] = T.Far()
    box(f, -.06, .06, -.06, .06, 0, 6.05, BLK, "frkl")
    for y, z in ((-1.55, 5.76), (-.82, 4.74)):
        box(f, -.03, .03, y - .1, 0, z - .03, z + .03, BLK, "tblr")
        P, q = [(-.23, -.23), (.23, -.23), (.23, .23), (-.23, .23)], .5
        for i in range(4):
            (ax, ay), (bx, by) = P[i], P[(i + 1) % 4]
            f.poly([(ax, y + ay, z - .80), (bx, y + by, z - .80), (bx * q, y + by * q, z - .20), (ax * q, y + ay * q, z - .20)], "#F1E9D2", True)
    f = out["Pole"] = T.Far()
    box(f, -.12, .12, -.12, .12, 0, 10.8, POLEC, "frkl")
    for z, w in ((10.18, 1.05), (9.18, .82)):
        box(f, -.12, .12, -w, w, z - .05, z + .05, "#6E625A", "rltb")
    box(f, -.28, .28, .22, .78, 7.66, 8.6, "#A7ACA6")
    for n, c, e in (("ArcadeS", "#AE8068", "#8E4E3C"), ("ArcadeT", "#97A084", "#6B7F62"), ("ArcadeP", "#BCCBC1", "#D3CEBD")):
        f = out[n] = T.Far()
        P = [(-2, -2.46, 2.68), (2, -2.46, 2.68), (2, -.02, 3.10), (-2, -.02, 3.10)]
        f.poly(P, c), f.poly([(p[0], p[1], p[2] - .03) for p in P[::-1]], hexs(c, .55))
        for y, fl in ((-2.48, 0), (-2.46, 1)):
            q = [(-2, y, 2.40), (2, y, 2.40), (2, y, 2.70 if n != "ArcadeP" else 2.92), (-2, y, 2.70 if n != "ArcadeP" else 2.92)]
            f.poly(q[::-1] if fl else q, e)
        box(f, -.05, .05, POSTY - .05, POSTY + .05, 0, 2.8, BLK, "frkl")
    f = out["Gantry"] = T.Far()
    box(f, -.16, .16, -.16, .16, 0, 6.7, BLUE_, "frkl")
    for z in (5.45, 6.42):
        box(f, -.09, .09, -6.75, 0, z - .09, z + .09, BLUE_, "rltb")
    box(f, -.15, -.09, -6.7, -3.78, 5.02, 6.86, "#8E9A9E")
    f.poly([(-.16, -3.78, 5.02), (-.16, -6.7, 5.02), (-.16, -6.7, 6.86), (-.16, -3.78, 6.86)], "#2F5F9A")
    f = out["Torii"] = T.Far()
    c, d = "#77917F", "#66806F"
    for s in SIDES:
        for i in range(6):
            t0, t1 = i * TAU / 6, (i + 1) * TAU / 6
            f.poly([(.45 * cos(t0), s * SPAN + .45 * sin(t0), 0), (.45 * cos(t1), s * SPAN + .45 * sin(t1), 0), (.40 * cos(t1), s * (SPAN - .19) + .40 * sin(t1), 8.8), (.40 * cos(t0), s * (SPAN - .19) + .40 * sin(t0), 8.8)], c)
    box(f, -.15, .15, -SPAN - 1.1, SPAN + 1.1, 7.01, 7.63, d, "frkltb")
    y = np.linspace(-1, 1, 9)
    for a_, b_ in zip(y[:-1], y[1:]):
        for half, z0, z1, w in ((SPAN + 1.55, 8.78, 9.24, .22), (SPAN + 2.1, 9.24, 9.66, .33)):
            u0, u1 = .42 * abs(a_) ** 3, .42 * abs(b_) ** 3
            Y0, Y1 = a_ * half, b_ * half
            for s in SIDES:
                q = [(s * w, Y0, z0 + u0), (s * w, Y1, z0 + u1), (s * w, Y1, z1 + u1), (s * w, Y0, z1 + u0)]
                f.poly(q if s > 0 else q[::-1], c if z0 > 9 else d)
            f.poly([(-w, Y0, z1 + u0), (w, Y0, z1 + u0), (w, Y1, z1 + u1), (-w, Y1, z1 + u1)], c)
            f.poly([(-w, Y1, z0 + u1), (w, Y1, z0 + u1), (w, Y0, z0 + u0), (-w, Y0, z0 + u0)], d)
    box(f, -.35, .35, -.5, .5, 7.5, 8.95, "#2A3834", "frkl")
    t = np.linspace(0, 1, 11)
    yy, zz = lerp(-SPAN + .6, SPAN - .6, t), 6.92 - 4 * .95 * t * (1 - t)
    for i in range(10):
        for s in SIDES:
            q = [(0, yy[i], zz[i] - .1), (0, yy[i + 1], zz[i + 1] - .1), (0, yy[i + 1], zz[i + 1] + .1), (0, yy[i], zz[i] + .1)]
            f.poly(q if s > 0 else q[::-1], "#D2B87C")
    for i, (n, f) in enumerate(out.items()):
        f.done(n + "_far", coll, (i * 14.0, 0, 0), lambda V: V, mat)
        print("  %-12s 三角 %3d" % (n + "_far", f.tris), flush=True)


def shops(coll, names, hd):
    """盖店：hd 是近景，否则普通版。返回 {名: Shop}。碰撞盒、屋面只随普通版走一份。"""
    global HD
    HD, out = hd, {}
    for i, fn in enumerate(KINDS):
        n = fn.__name__
        if n not in names or ONLY and n not in ONLY:
            continue
        a, pos, w = Q.Asm(n, 1610 + 17 * i), (i * 12.0, 0, 0), T.warper(1650 + i, *LEAN)
        s = out[n] = fn(a)
        a.done(coll, pos, w, occ=.85 if hd else .9)
        cloth = Q.noren_ob(coll, n, a, pos, w, 1700 + 17 * i) if hd and hasattr(a, "noren") else 0
        cols, walks = s.boxes()
        if not hd:
            for j, q in enumerate(cols):
                T.put_col(coll, n, j + 1, pos, *q)
            for j, q in enumerate(walks):
                T.put_walk(coll, n, j + 1, pos, q, w)
        print("  %-6s %s 三角 %6d  %.1f × %.1f × %.1f  暖帘 %d" % (n, "近景" if hd else "普通", a.tris, s.w, s.dep, s.zf if s.roof != "gable" else s.zr, cloth), flush=True)
    return out


# ============================================================================ 检查图
VIEWS = dict(a=((-6.0, -11.5, 3.2), (0, 0, None), 30), n=((.8, -8.0, 1.65), (.2, -4.2, 1.9), 24), b=((8, 12, 7.0), (0, 0, None), 32), f=((0, -17, 3.6), (0, -4, 3.9), 40),
             w=((-1.6, -6.9, 1.6), (-2.4, -4.2, 1.45), 30), u=((1.2, -9.5, 2.6), (.6, -4.2, 5.2), 36), s=((-9.5, -7.2, 1.7), (2.5, -4.2, 3.2), 26), z=((7, -10, 15), (0, 1, 5.5), 35))


def look(coll, tag=""):
    for m in bpy.data.materials:                                                                            # 和网页一样剔掉背面
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    obs = [q for q in coll.objects if q.type == "MESH"]
    for ob in obs:
        if ob.name.startswith(("COL_", "WALK_", "NOREN_")):
            ob.hide_render = True
    for ob in [q for q in obs if not q.hide_render]:
        for q in obs:
            q.hide_render = q is not ob
        no = bpy.data.objects.get("NOREN_" + ob.name)
        if no:
            no.hide_render = False
        c, hh = np.array(ob.location), max(p[2] for p in ob.bound_box)
        for v in os.environ.get("M16_VIEW", "a,n").split(","):
            eye, to, lens = VIEWS[v]
            if ob.name.split("_")[0] in STREET:
                lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
                m, sz = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
                eye, to, lens = tuple(m + unit(A3(*dict(a=(-1, -.75, .30), n=(-1, -.35, -.05), b=(.8, .8, .5)).get(v, (-1, -.7, .3)))) * sz * 1.5), tuple(m), 42
            K.shoot("%s/%s%s_%s.png" % (SHOT, ob.name, tag, v), tuple(c + eye), tuple(c + (to[0], to[1], hh * .44 if to[2] is None else to[2])), lens, (1200, 950), 12)


def write(name, coll):
    """先写到旁边再换上，页面不会读到半截。"""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(X.OUT)) as tmp:
        st = X.export(name, coll, tmp)
        for e in (".bin", ".json"):
            os.replace(os.path.join(tmp, name + e), os.path.join(X.OUT, name + e))
    print("【%s】三角 %d，bin %.2f MB" % (name, st["tris"], st["bytes"] / 1e6), flush=True)
    if st["bytes"] > (70000 if name.endswith("_far") else 5000000):
        raise SystemExit(name + " 超限")


# ============================================================================ 排街
UNDER = os.path.join(S, "geo", "honcho.json")
SCR = "/private/tmp/claude-503/s/209260745629/scratchpad"
RUNS = [(1, 14.5, "ACEGBDF"), (1, 85.7, "JBLH"), (1, 149.7, "GK"), (1, 202.0, "H"), (1, 230.6, "L"), (1, 264.1, "DFLK"),
        (-1, 14.2, "KLHJD"), (-1, 69.1, "FGCDBLKIJE"), (-1, 172.6, "C"), (-1, 231.8, "GFICD")]            # 每一段从哪里起、挨个是哪几家
# 富士急行线原来斜着穿过街东侧那排店的位置（离路心 12–16 米）。往东挪到店后面、老房子前面，再照原来的角度过街：两头接回原线，中间最多挪九米。页面开场时由 fujitown.js 的 bendRail 照这份改
RAIL = [(-53.4, 20.3), (-46.0, 19.8), (-36.0, 19.8), (-24.0, 20.0), (-10.0, 20.3), (4.0, 20.4), (94.5, 20.4)] + [(94.5 + 45 * sin(q), -24.6 + 45 * cos(q)) for q in np.radians(np.linspace(5.8, 34.8, 6))] + [(151.5, -9.4)]
GAP, FRONT = .15, 8.60                                                                                     # 两家之间的缝；店面离路心
CROSS = 143.4                                                                                               # 有红绿灯的大路口，那一对灯由 fujitown.js 摆


class Map:
    """开发用的地图：高度、路、旧房子。坐标换成沿街 u、离路心 v（左正右负）。"""

    def __init__(self):
        d = next(p for p in (os.environ.get("M16_MAP", ""), WEB + "/assets/fuji", SCR + "/fuji1") if p and '"late"' in open(p + "/fuji.json", encoding="utf-8").read())
        self.dir, self.f = d, json.load(open(d + "/fuji.json", encoding="utf-8"))
        f, L = self.f, self.f["late"]["honcho"]
        N = f["n"]
        self.H = np.fromfile(d + "/fuji-height.bin", "<u2").reshape(N, N) / 65535 * (f["zmax"] - f["zmin"]) + f["zmin"]
        self.a, self.d = np.array(L["a"]), np.array(L["d"])
        self.d = self.d / np.hypot(*self.d)
        self.n, self.half, self.walk = np.array([-self.d[1], self.d[0]]), L["half"], 3.0                    # 人行道宽 3 米：fuji.js 里大路两边都是这个数
        self.yaw = math.atan2(self.d[1], self.d[0])
        big = set(f["big"])
        self.lines = []
        for r in f["roads"]:
            q = self.uv(r["p"])
            if r["town"] == "富士吉田" and r["main"] and np.abs(q[0]).max() < .1:
                self.len, self.m = float(np.hypot(*(q[-1] - q[0]))), r
                continue
            w = r["w"] / 2 + ((3.0 if r["main"] else 1.8) if r["w"] > 6.9 and r["town"] in big else 0)
            self.lines += [(p, e, w) for p, e in zip(q[:-1], q[1:]) if max(p[0], e[0]) > -40 and min(p[0], e[0]) < 345 and (min(abs(p[1]), abs(e[1])) < 70 or p[1] * e[1] < 0)]
        self.rail = []
        for r in f["rails"]:
            q = self.uv(r["p"])
            i, j = (int(np.hypot(*(q - e).T).argmin()) for e in (RAIL[0], RAIL[-1]))
            if max(np.hypot(*(q[i] - RAIL[0])), np.hypot(*(q[j] - RAIL[-1]))) < .6:                            # 认得出原线才改
                a, b, mid = min(i, j), max(i, j), np.array(RAIL[1:-1] if i < j else RAIL[1:-1][::-1])
                self.bend = [self.xy(*q[a]).round(1).tolist(), self.xy(*q[b]).round(1).tolist(), [self.xy(*e).round(2).tolist() for e in mid]]
                q = np.concatenate([q[:a + 1], mid, q[b:]])
            self.rail += [(p, e) for p, e in zip(q[:-1], q[1:]) if min(abs(p[1]), abs(e[1])) < 90 and max(p[0], e[0]) > -80 and min(p[0], e[0]) < 380]
        k = max(1, round(self.len / 6))                                                                    # 公路每六米左右一个断面，路面在断面之间是直的
        self.sec = np.linspace(0, self.len, k + 1)

    def uv(self, p):
        q = np.asarray(p, float)[..., :2] - self.a
        return np.stack([q @ self.d, q @ self.n], -1)

    def xy(self, u, v):
        return self.a + np.multiply.outer(np.asarray(u, float), self.d) + np.multiply.outer(np.asarray(v, float), self.n)

    def land(self, u, v):
        f, p = self.f, self.xy(0, 0) + np.asarray(u, float)[..., None] * self.d + np.asarray(v, float)[..., None] * self.n
        gx, gy = (p[..., 0] - f["x0"]) / f["cell"], (p[..., 1] - f["y0"]) / f["cell"]
        i, j = gx.astype(int), gy.astype(int)
        x, y, z = gx - i, gy - j, self.H
        a, d = z[j, i], z[j + 1, i + 1]                                                                     # 和页面 fuji.js 的 ground 同一种剖分
        return np.where(x >= y, a + (z[j, i + 1] - a) * x + (d - z[j, i + 1]) * y, a + (d - z[j + 1, i]) * x + (z[j + 1, i] - a) * y)

    def top(self, u, v):
        """路面、人行道面有多高（fujitown.js 的 createRoads：大路抬 10 厘米，人行道再高 13 厘米，断面之间拉直）。"""
        u, v = float(u), float(v)
        if abs(v) > self.half + self.walk or not 0 <= u <= self.len:
            return float(self.land(u, v))
        i = min(int(np.searchsorted(self.sec, u, "right")) - 1, len(self.sec) - 2)
        t, out = (u - self.sec[i]) / (self.sec[i + 1] - self.sec[i]), []
        for s in self.sec[i:i + 2]:
            e = np.array([-8.5, -5.5, 0, 5.5, 8.5])
            h = np.maximum(self.land(np.full(5, s), e), self.land(s, 0) - .5)
            out.append(np.interp(v, e, h) + .10 + (.13 if abs(v) > self.half + .015 else 0))
        return float(max(out[0] * (1 - t) + out[1] * t, self.land(u, v) + .03))

    def track(self, u, v):
        """离铁轨中线多远。"""
        P, m = np.array([u, v], float), 99.0
        for A, B in self.rail:
            d = B - A
            t = np.clip((P - A) @ d / max(d @ d, 1e-9), 0, 1)
            m = min(m, float(np.hypot(*(P - A - d * t))))
        return m

    def clear(self, u, v):
        """离别的路边还有多远（负数 = 压在路上）。"""
        P, m = np.array([u, v], float), 99.0
        for A, B, w in self.lines:
            d = B - A
            t = np.clip((P - A) @ d / max(d @ d, 1e-9), 0, 1)
            m = min(m, float(np.hypot(*(P - A - d * t))) - w)
        return m


def plans():
    """每种店的尺寸和开口（用普通版盖一遍，不留物体）。"""
    global HD
    HD = False
    return {fn.__name__: fn(Q.Asm(fn.__name__, 1610 + 17 * i)) for i, fn in enumerate(KINDS)}


def place(M_, P):
    """房子落位 → [(名, 沿街中点, 左右, 门口高, 色调)]。"""
    out, rng = [], np.random.default_rng(29)
    for s, u, seq in RUNS:
        for ch in seq:
            q = P["Hon" + ch]
            door = next(o for o in q.open if o[0] == "lattice")
            uc = u + q.w / 2
            ud = uc + s * door[1]
            out.append(("Hon" + ch, uc, s, M_.top(ud, s * 8.3) + .03, round(float(rng.random()), 3)))
            u += q.w + GAP
    return out


def layout(coll):
    """写两份：geo/honcho.json 给 m5_fuji 并进 fuji-town.bin；roam/honcho.json 给 honcho.js 摆街道件。"""
    M_, P = Map(), plans()
    H = place(M_, P)
    rows = []
    for n, u, s, z, tone in H:
        x, y = M_.xy(u, s * (FRONT + P[n].dep / 2))
        rows.append([round(float(x), 3), round(float(y), 3), round(z, 3), round(M_.yaw + (0 if s > 0 else pi), 5), n, tone])
    with open(UNDER, "w", encoding="utf-8") as h:
        json.dump(dict(kinds=NAMES, rows=rows), h, ensure_ascii=False, separators=(",", ":"))
    # —— 街道件：[件名, 沿街 u, 离路心 v, 转多少（0 = 左侧朝路心，右侧由页面再转半圈）] ——
    it, spans = [], []
    put = lambda k, u, v, yaw=0.0: it.append([k, round(float(u), 2), round(float(v), 2), round(float(yaw), 3)])
    ok = lambda u, v, r=.5: M_.clear(u, v) > r and M_.track(u, v) > r + 2.9 and not 136.6 < u < 150.2 and 12 < u < 301
    ends = [(s, next(q for q in H if q[2] == s and abs(q[1] - P[q[0]].w / 2 - u0) < .01), u0, sum(P["Hon" + c].w + GAP for c in seq) - GAP) for s, u0, seq in RUNS]
    kinds = {(1, 14.5): "ArcadeS", (1, 85.7): "ArcadeS", (1, 149.7): "ArcadeP", (1, 264.1): "ArcadeT", (-1, 14.2): "ArcadeT", (-1, 69.1): "ArcadeP", (-1, 231.8): "ArcadeS"}
    bays, hung = [], 0
    for s, _, u0, L in ends:                                                                               # 拱廊四米一节，一段店面排满为止
        if (s, u0) not in kinds:
            continue
        m = int((L + .5) // 4)
        for i in range(m):
            u = u0 + (L - m * 4) / 2 + 2 + i * 4
            if s < 0 and u0 < 20 and i < 1:                                                                 # 街口右侧第一节空着：出生点站在这一侧，不让棚子挡住富士山
                continue
            if min(M_.track(u + e, s * v) for e in (-2, 2) for v in (6, 8.4)) < 3.4:                          # 过铁轨的地方不搭
                continue
            if (s, u0, i) in ((-1, 69.1, 6), (-1, 69.1, 7)):                                  # 断开几节，露出门脸
                continue
            put(kinds[s, u0], u, s * WALLV)
            bays.append((s, u))
            if i % 2 == (0 if s > 0 else 1):
                put("Hang%d" % (hung % 6), u, s * WALLV)
                hung += 1
    signs = [("Gantry", 49.6, -6.05), ("Gantry", 82.6, 6.05), ("Gantry", 184.0, -6.05), ("Signal", 63.3, 6.05), ("Signal", 69.4, -6.05)]
    lamps = {}
    for s in SIDES:
        L = []
        for u in np.arange(17.0, 300, 11.6):
            for d in (0, 1.2, -1.2, 2.4, -2.4):
                if ok(u + d, s * LAMPV, .5) and abs(u + d - 293) > 2.2 and not any(q == s and abs(b - u - d) < .30 for q, b in bays) and all(abs(q[1] - u - d) > .9 or q[2] * s < 0 for q in signs) and abs(u + d - 232.6) > .9:
                    L.append(u + d)
                    break
        lamps[s] = L
        for u in L:
            put("Lamp", u, s * LAMPV)
        spans += [["bulbs", round(a, 2), round(b, 2), round(s * (LAMPV - .75), 2), 5.72] for a, b in zip(L[:-1], L[1:]) if b - a < 17]
    poles = {}
    for s, want in ((1, (22.6, 48.4, 79.4, 101.0, 121.8, 154.0, 180.2, 204.5, 232.6, 258.0, 283.0)), (-1, (34.2, 57.4, 81.0, 107.0, 133.8, 153.0, 177.0, 209.0, 232.6, 256.0))):
        L = []
        for u in want:
            for d in (0, .8, -.8, 1.6, -1.6, 2.4, -2.4, 3.2, -3.2, 4.4, -4.4):
                if ok(u + d, s * 5.68, .45) and all(abs(q - u - d) > .9 for q in lamps[s]) and not any(q == s and abs(b - u - d) < .55 for q, b in bays) and all(abs(q[1] - u - d) > 1.2 or q[2] * s < 0 for q in signs):
                    L.append(round(u + d, 2))
                    break
        poles[s] = L
        for u in L:
            put("Pole", u, s * 5.68)
    # —— 电线：[u0, v0, h0, u1, v1, h1, 垂多少]，h 从各自杆脚的路面量起 ——
    wires = []
    for s in SIDES:
        for a, b in zip(poles[s][:-1], poles[s][1:]):
            if b - a > 48:
                continue
            over = min(M_.track(u, s * 5.7) for u in np.linspace(a, b, 40)) < 1                               # 这一档跨着铁轨：接触网的线有八米半高，低的几根不拉，高的绷紧些
            for grp, sag in (("top", .45), ("mid", .30)) if over else (("top", .70), ("mid", .62), ("low", .42)):
                wires += [[a, s * (5.68 + y), z, b, s * (5.68 + y), z, round(sag * (b - a) / 32, 2)] for y, z in HOOKS[grp]]
    solid_ = []                                                                                             # 竖招牌、伸出来的屋檐占的地方：[u0, u1, 离路心, z0, z1, 左右]
    for n, u, q, z, t in H:
        g, zz = P[n], lambda h: h + z - M_.top(u, q * 8.3)
        for x0, x1, y0, z0, z1 in g.a.hold:
            c = sorted((u + q * (x0 - g.w / 2), u + q * (x1 - g.w / 2)))
            solid_.append((*c, FRONT + y0, zz(z0), zz(z1), q))
        if g.roof == "gable":
            solid_.append((u - g.w / 2 - .1, u + g.w / 2 + .1, FRONT - g.ov - .3, g.z - .35, 12.0, q))
        if n == "HonA":
            c = u + q * (.42 - g.w / 2)
            solid_.append((c - .35, c + .35, FRONT - 1.65, 4.5, 6.4, q))

    def free(w):
        """引线中间一段不碰招牌、屋檐、别的杆和灯。"""
        c = np.array([lerp(A3(*w[:3]), A3(*w[3:6]), t) - A3(0, 0, w[6] * 4 * t * (1 - t)) for t in np.linspace(.04, .985, 60)])
        for u0, u1, v0, z0, z1, q in solid_:
            if ((c[:, 0] > u0) & (c[:, 0] < u1) & (c[:, 1] * q > v0) & (c[:, 2] > z0) & (c[:, 2] < z1)).any():
                return False
        for q in SIDES:
            for p in poles[q]:
                if abs(p - w[0]) > .1 and ((np.abs(c[:, 0] - p) < .5) & (np.abs(c[:, 1] - q * 5.68) < 1.3)).any():
                    return False
            for p in lamps[q]:
                if ((np.abs(c[:, 0] - p) < .4) & (c[:, 1] * q < 6.0) & (c[:, 1] * q > 3.7) & (c[:, 2] < 6.4)).any():
                    return False
        return True
    face = [(u, q, P[n]) for n, u, q, z, t in H]
    for s in SIDES:                                                                                         # 引进各家的线，和斜着横过街面的线
        for u in poles[s]:
            for side, start, count, reach in ((s, (5.84, 6.95), 3, 9), (-s, (5.06, 9.30), 2, 17)):
                got = 0
                for c, q, g in sorted(face, key=lambda f: abs(f[0] - u)):
                    if q != side or abs(c - u) > reach or got >= count:
                        continue
                    lid = (g.zf if g.roof != "gable" else g.z - .45) - .45
                    for x in sorted(np.linspace(c - g.w / 2 + .5, c + g.w / 2 - .5, 9), key=lambda x: abs(x - u) if side == s else abs(x - c)):
                        w = next((w for h in (lid, min(lid, 6.0), min(lid, 5.4), 4.42) for w in [[u, s * start[0], start[1], round(float(x), 2), side * 8.56, round(float(h), 2), .16 if side == s else .35]] if free(w)), None)
                        if w:
                            wires.append(w)
                            got += 1
                            break
    for i, u in enumerate(poles[1]):                                                                        # 两边电杆之间的横街线
        o = min(poles[-1], key=lambda q: abs(q - u))
        if abs(o - u) < 26:
            wires += [[u, 5.68 + y, 9.42, o, -5.68 + e, 9.42, .40] for y, e in ((-.62, .62), (.62, -.62))]
            wires.append([u, 4.85, 10.42, o, -4.85, 10.42, .5])
    # —— 牌子、信号灯、鸟居、横幅 ——
    for q in signs:
        put(*q)
    put("Torii", 293.0, 0.0, 0.0)
    put("Marker", 297.4, 9.7), put("Banner", 232.6, 0.0)
    for u, v in ((300.4, 6.05), (298.6, -6.05)):                                                             # 鸟居外头路口的信号灯
        if M_.clear(u, v) > .3:
            put("SignalT", u, v)
        else:
            print("  路口信号灯放不下", u, v, round(M_.clear(u, v), 2))
    # —— 空档的小块地，连同借来摆在里头的贩卖机、长椅。第五个数是比原来的地面高多少 ——
    lots, cars = [], []
    for n, (s, u0, D, W) in SITES.items():
        L = Site(n)
        put(n, u0, s * LOTV)
        lots.append([round(u0, 2), s, [[round(q, 2) for q in r] for r in L.rows]])
        lift = lambda x, y: round(L.z0 + L.tip * x + L.z(y) - M_.top(*L.uv(x, y)), 3)
        e0, e1 = L.ends(1.0)
        more = dict(LotCorner=[("Vending", e0 + 1.75, .95, 0), ("Vending", e0 + 2.85, .95, 0), ("Bench", L.ends(7.2)[1] - 1.6, 7.0, 0)], LotVend=[("Vending", e1 - .75, 1.0, 0), ("Vending", e1 - 1.85, 1.0, 0)],
                    LotPlay=[("Bench", L.ends(D - 1.0)[0] + 4.0, D - 1.3, 0), ("NoticeBoard", e1 - 1.0, 1.25, 0)]).get(n, [])
        if n == "LotVend":
            x0 = max(L.ends(2.4)[0] + .30, -3.6)
            more += [("BikeA", x0 + .75, 1.62, 0), ("BikeB", x0 + 1.95, 1.58, 0)]
        for k, x, y, w in more:
            u, v = L.uv(x, y)
            it.append([k, round(u, 2), round(v, 2), w, round(lift(x, y) + (.030 if k[:4] == "Bike" else .014), 3)])
        if n == "LotPark":                                                                                  # 车头朝外停：[车型, u, v, 高, 朝向（相对街向）, 深浅]
            m = sum(L.ends(min(L.D, 4.4))) / 2
            for i, k in enumerate(("KeiWagon", None, "KeiTruck")):
                u, v = L.uv(m - 2.3 + i * 2.3, 2.45)
                if k:
                    cars.append([k, round(u, 2), round(v, 2), round(L.z0 + L.tip * (m - 2.3 + i * 2.3) + L.z(2.45) - M_.top(u, v), 3), 0, (.35, 0, .72)[i]])
        print("  %-10s 进深 %.1f 宽 %.1f–%.1f 坡 %.3f" % (n, L.D, min(r[2] - r[1] for r in L.rows), max(r[2] - r[1] for r in L.rows), L.k))
    # —— 路缘一侧的小件：都在两节拱廊接缝那里，离柱子两米 ——
    ring, j = ("BikeA", "FlagRetro", "FlowerBox", "Stand", None, "BikeB", "Planter", "FlagUdon", None, "FlowerBox", "FlagSake", "Bollard"), 0
    taken = [(q[1], q[2]) for q in it if q[0] in ("Lamp", "Pole", "Gantry", "Signal")]
    for s, b in bays:
        u, k = b + 2.0, ring[j % len(ring)]
        j += 1
        if k and ok(u, s * 6.25, .9) and all(abs(u - a) > (1.2 if k[0] in "BFP" else .8) or a_v * s < 0 for a, a_v in taken) and (s, round(b + 4, 2)) in {(q, round(e, 2)) for q, e in bays}:
            put(k, u, s * (6.32 if k not in ("Planter", "FlowerBox") else 6.30), pi / 2 if k.startswith("Bike") else 0)
    # —— 几处空角：贩卖机、电话亭、邮筒、告示板、长椅（jstreet_hd 里的件，正面朝 −Y） ——
    for k, u, v in (("NoticeBoard", 11.4, -9.6), ("Planter", 8.6, -9.2), ("PostBox", 47.6, -8.9), ("Vending", 49.3, -9.3), ("Vending", 50.6, -9.3), ("NoticeBoard", 53.4, -9.4), ("Bench", 56.4, -9.2), ("PhoneBox", 70.8, 9.4), ("Bench", 83.4, 9.0), ("Vending", 296.2, -9.1), ("Bench", 295.6, 9.6),
                    ("NoticeBoard", 291.2, 9.7), ("Planter", 299.6, 9.2), ("FlowerBox", 290.8, -9.0), ("NoticeBoard", 299.4, -9.4)):
        if M_.clear(u, v) > .7 and M_.track(u, v) > 4:
            put(k, u, v)
    zebra = [[8.4, 11.6], [57.6, 60.8], [73.4, 76.6]]
    diamond = [[24.0, 2.75], [31.0, 2.75], [40.0, -2.75], [47.0, -2.75]]
    doc = dict(note="富士吉田本町通的街道件，scripts/m16_honcho.py layout 写的，不要手改。u 沿街、v 离路心（左正右负），原点和方向在 fuji.json 的 late.honcho", rail=dict(a=M_.bend[0], b=M_.bend[1], p=M_.bend[2]), items=it, wires=[[round(float(q), 2) for q in w] for w in wires], bulbs=[q[1:] for q in spans], zebra=zebra, diamond=diamond, flags=[[290.0, 296.0]], lots=lots, cars=cars,
               props=[[round(u, 2), s, round(P[n].w, 2)] for n, u, s, z, t in H])
    with open(WEB + "/roam/honcho.json", "w", encoding="utf-8") as h:
        json.dump(doc, h, ensure_ascii=False, separators=(",", ":"))
    cnt = {}
    for q in it:
        cnt[q[0]] = cnt.get(q[0], 0) + 1
    print("房子 %d 栋：%s" % (len(rows), {n: sum(r[4] == n for r in rows) for n in NAMES}))
    print("街道件 %d：%s；电线 %d 根，灯串 %d 段" % (len(it), cnt, len(wires), len(spans)), flush=True)


# ============================================================================ 门窗、户型 → rooms.json
def rooms(coll):
    """开口照普通版画门窗时记下的；墙外的东西（花盆、长凳、招牌脚）用 m7_openings 那套烘成小盒子。只替换 Hon 开头的几条。"""
    P = plans()
    src = open(S + "/m7_openings.py", encoding="utf-8").read().split("\nfor f in T.HOUSES:")[0].replace('("jtown", "jshops", "jtown_hd", "jshops_hd")', '("jhon", "jhon_hd1", "jhon_hd2", "jhon_hd3")')
    keep = {k: getattr(T, k) for k in ("window", "door", "lattice_door", "M")}
    ns = {"__file__": S + "/m7_openings.py", "__name__": "m7_part"}
    exec(compile(src, "m7_openings.py", "exec"), ns)
    for k, v in keep.items():
        setattr(T, k, v)
    path = WEB + "/roam/rooms.json"
    doc = json.load(open(path, encoding="utf-8"))
    SHOP = dict(HonA=["=Register", "ShelfGoods", "^ClockPendulum", "^ClockPendulum", "Chadansu", "^CalendarWall", "*PendantLamp"], HonB=["=Register", "Mirror3", "Mirror3", "SofaWood", "PlantBig", "*CeilingLight"],
                HonC=["=GuestDesk", "FabricShelf", "~Loom", "SpoolRack", "SilkRack", "DressForm", "*PendantPaper"], HonD=["=Register", "~ShelfGoods", "ShelfGoods", "CrateStack", "Workbench", "FarmTools", "*PendantLamp"],
                HonE=["=CounterBar", "!KitchenWall", "~TableShop", "~TableShop", "PianoUp", "^MenuWall", "*PendantLamp"], HonF=["=Register", "SofaWood", "FloorLamp", "^ArtFuji", "^ArtSet", "PlantBig", "*CeilingLight"],
                HonG=["=Register", "~ShelfGoods", "!FridgeShow", "ShelfGoods", "CrateStack", "CrateStack", "*CeilingLight"], HonH=["=Register", "DressForm", "FabricShelf", "Mirror3", "CrateStack", "*CeilingLight"],
                HonI=["=Register", "ShelfGoods", "ShelfGoods", "~ShelfGoods", "PlantSmall", "^CalendarWall", "*CeilingLight"], HonJ=["=Register", "~ShelfGoods", "ShelfGoods", "ShoeCabinet", "ShoeCabinet", "SofaWood", "*CeilingLight"],
                HonK=["=TeaCounter", "Chadansu", "~TableShop", "ShelfGoods", "^ArtFuji", "*PendantPaper"], HonL=["=Register", "Mirror3", "Mirror3", "SofaWood", "FanOld", "^ClockPendulum", "*CeilingLight"])
    for n, s in P.items():
        dim = dict(x0=round(s.x0, 2), x1=round(s.x1, 2), y0=round(s.y0, 2), y1=round(s.y1, 2), z=round(s.z, 2))
        a, b, c, d, m = dim["x0"] + .1, dim["x1"] - .1, dim["y0"] + .1, dim["y1"] - .1, round((s.x1 - s.x0) * .06, 2)
        r = lambda *v: [round(float(q), 2) for q in v]
        if s.dep > 7:                                                                                      # 前店后家：店堂在前，后面一间榻榻米、一间厨房
            plan = dict(rooms=[["shop", *r(a, c, b, 1.0)], ["tatami", *r(a, 1.0, m, d)], ["kitchen", *r(m, 1.0, b, d)]], ways=[["shop", "tatami", *r((a + m) / 2, 1.4), "noren"], ["shop", "kitchen", *r((m + b) / 2, 1.2), "noren"]])
        else:
            plan = dict(rooms=[["shop", *r(a, c, b, d)]], ways=[])
        doc[n] = dict(dim=dim, open=[list(o) for o in s.open], skirt=ns["skirt"](n, dim), plan=plan, shop=SHOP[n])
        print("  %s 开口 %d，墙外小盒 %d" % (n, len(s.open), len(doc[n]["skirt"]) // 6), flush=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as h:
        json.dump(doc, h, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


# ============================================================================ 核对：照真实落点拼整条街，出图、数穿模
def points(ob, step=.05):
    """物体表面点（自己的坐标），step 米一个。"""
    me = ob.data
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    t = co.reshape(-1, 3)[t.reshape(-1, 3)]
    n = np.maximum(1, np.ceil(np.linalg.norm(t[:, [1, 2, 0]] - t, axis=2).max(1) / step)).astype(int)
    out = []
    for m in np.unique(n):
        i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1))
        k = i + j <= m
        u, w = (i[k] / m)[None, :, None], (j[k] / m)[None, :, None]
        q = t[n == m]
        out.append((q[:, None, 0] * (1 - u - w) + q[:, None, 1] * u + q[:, None, 2] * w).reshape(-1, 3))
    return np.concatenate(out)


BIT = .06
grit = lambda p: np.unique((np.floor(p[:, 0] / BIT).astype(np.int64) + 4096) * 67108864 + (np.floor(p[:, 1] / BIT).astype(np.int64) + 4096) * 8192 + np.floor(p[:, 2] / BIT).astype(np.int64) + 512)


def apart(g, h):
    """两团点真正离多近（米）。格子只用来粗筛，差几厘米的在这里说清楚。"""
    from mathutils.kdtree import KDTree
    lo, hi = np.maximum(g.min(0), h.min(0)) - .08, np.minimum(g.max(0), h.max(0)) + .08
    g, h = (q[(q > lo).all(1) & (q < hi).all(1)] for q in (g, h))
    if not len(g) or not len(h):
        return 9.0
    t = KDTree(len(h))
    for i, p in enumerate(h):
        t.insert(p, i)
    t.balance()
    return min(t.find(p)[2] for p in g[:: max(1, len(g) // 6000)])


def spin(p, yaw, t):
    c, n = cos(yaw), sin(yaw)
    return np.stack([p[:, 0] * c - p[:, 1] * n + t[0], p[:, 0] * n + p[:, 1] * c + t[1], p[:, 2] + t[2]], 1)


def unspin(p, yaw, t):
    q = p - np.asarray(t)
    c, n = cos(yaw), sin(yaw)
    return np.stack([q[:, 0] * c + q[:, 1] * n, -q[:, 0] * n + q[:, 1] * c, q[:, 2]], 1)


def seat(M_, q):
    """街道件摆到哪：和 honcho.js 的 seat 同一套算法。返回 (位置（u, v, z）, 转角, 顺坡倾角)。"""
    k, u, v, w = q[:4]
    s = -1 if v < 0 else 1
    long = k.startswith(("Arcade", "Hang"))
    foot = s * 6.0 if long else v
    z = M_.top(u, foot) + (q[4] if len(q) > 4 else 0)
    tip = (M_.top(min(u + 2, M_.len), foot) - M_.top(max(u - 2, 0), foot)) / 4 if long or k.startswith("Lot") else 0.0
    return (u, v, z), (0 if v >= 0 else pi) + w, tip * s


def strand(M_, w, n=17):
    u0, v0, h0, u1, v1, h1, sag = w
    foot = lambda u, v: M_.top(u, max(-8.4, min(8.4, v)))
    P, Q_ = A3(u0, v0, foot(u0, v0 if abs(v0) > 5.6 else math.copysign(5.7, v0)) + h0), A3(u1, v1, foot(u1, v1 if abs(v1) > 5.6 else math.copysign(5.7, v1)) + h1)
    t = np.linspace(0, 1, n)[:, None]
    return P + (Q_ - P) * t - np.array([0, 0, 1]) * sag * 4 * t * (1 - t)


def check(coll):
    """坐标用（沿街 u, 离路心 v, 高）：X 朝富士山，Y 朝左。"""
    M_, P = Map(), plans()
    H = place(M_, P)
    doc = json.load(open(WEB + "/roam/honcho.json", encoding="utf-8"))
    src = K.ensure_coll("SRC")
    lib = K.ensure_coll("SRC_street")
    shops(src, NAMES, os.environ.get("M16_LOW") is None)
    honcho(lib)
    proto = {o.name: o for o in list(src.objects) + list(lib.objects) if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_"))}
    base = float(M_.top(0, 0))
    skins = {n: points(proto[n], .03) for n in NAMES}
    body = {n: grit(q) for n, q in skins.items()}
    box = {n: (np.array(proto[n].bound_box).min(0), np.array(proto[n].bound_box).max(0)) for n in NAMES}
    ST = [(n, u, s, (u, s * (FRONT + P[n].dep / 2), z), 0 if s > 0 else pi) for n, u, s, z, t in H]
    bad = dict(house_house=0, house_old=0, house_road=0, item_house=0, item_road=0, item_item=0, wire_house=0, wire_item=0, rail=0)
    # 房子和房子：每家的模型伸出左右边线多少，两家伸出来的加起来要小于中间的缝
    over = {n: (-P[n].w / 2 - box[n][0][0], box[n][1][0] - P[n].w / 2) for n in NAMES}
    print("  各家伸出边线（厘米）", {n: (round(100 * a_, 1), round(100 * b_, 1)) for n, (a_, b_) in over.items()})
    for i, (n, u, s, p, w) in enumerate(ST):
        for m, u2, s2, p2, w2 in ST[:i]:
            if s2 == s and abs(u2 - u) < 12:
                gap = abs(u2 - u) - P[n].w / 2 - P[m].w / 2
                a_, b_ = (n, m) if (u > u2) == (s > 0) else (m, n)                                          # a_ 的左边挨着 b_ 的右边（各自的坐标）
                left = gap - over[a_][0] - over[b_][1]
                if left < .005:
                    bad["house_house"] += 1
                    print("  房子碰房子", n, round(u, 1), m, round(u2, 1), round(left, 3))
    # 房子和旧房子、路
    f = M_.f
    T_ = np.fromfile(M_.dir + "/fuji-town.bin", "<f4").reshape(-1, 6)
    OLD = {o["name"]: o for k in ("jtown", "jshops") for o in json.load(open(X.OUT + "/%s.json" % k, encoding="utf-8"))["objects"]}
    old = []
    for r in T_:
        k = f["kinds"][int(r[4])]
        u, v = M_.uv(r[:2])
        if -20 < u < 330 and abs(v) < 60 and not k.startswith("Hon"):
            lo, hi = np.min([q["min"] for q in OLD[k]["parts"]], 0), np.max([q["max"] for q in OLD[k]["parts"]], 0)
            old.append((k, u, v, r[3] - M_.yaw, lo, hi))
    corners = lambda u, v, w, lo, hi, m=7: np.array([[u + x * cos(w) - y * sin(w), v + x * sin(w) + y * cos(w)] for x in np.linspace(lo[0], hi[0], m) for y in np.linspace(lo[1], hi[1], m)])
    for n, u, s, p, w in ST:
        lo, hi = box[n]
        c = corners(p[0], p[1], w, lo, hi, 15)
        for k, ou, ov, ow, a_, b_ in old:
            d = np.array([[(x - ou) * cos(ow) + (y - ov) * sin(ow), -(x - ou) * sin(ow) + (y - ov) * cos(ow)] for x, y in c])
            if ((d > a_[:2]) & (d < b_[:2])).all(1).any():
                bad["house_old"] += 1
                print("  压到旧房子", n, round(u, 1), s, k, round(float(ou), 1), round(float(ov), 1))
        g = corners(p[0], p[1], w, (-P[n].w / 2, -P[n].dep / 2 - .1), (P[n].w / 2, P[n].dep / 2 + .1), 15)
        m = min(M_.clear(x, y) for x, y in g)
        if m < .2 or np.abs(g[:, 1]).min() < 8.45:
            bad["house_road"] += 1
            print("  压路", n, round(u, 1), s, round(m, 2))
        m = min(M_.track(x, y) for x, y in corners(p[0], p[1], w, lo, hi, 15))
        if m < 2.5:                                                                                         # 车身半宽 1.46 米，弯道里往内侧再探 0.6 米
            bad["rail"] += 1
            print("  压铁轨", n, round(u, 1), s, round(m, 2))
    for k, ou, ov, ow, a_, b_ in old:
        m = min(M_.track(x, y) for x, y in corners(ou, ov, ow, a_, b_, 9))
        if m < 2.2:
            bad["rail"] += 1
            print("  老房子挨着铁轨", k, round(float(ou), 1), round(float(ov), 1), round(m, 2))
    # 街道件和房子、路、别的件
    done, near = [], lambda u: [q for q in ST if abs(q[1] - u) < 14]
    clouds = {}
    for q in doc["items"]:
        if q[0] not in proto:
            continue
        p, w, tip = seat(M_, q)
        if q[0] not in clouds:
            clouds[q[0]] = points(proto[q[0]], .05)
        g = clouds[q[0]].copy()
        g[:, 2] += g[:, 0] * tip
        g = spin(g, w, p)
        for n, u, s, hp, hw in near(q[1]) + ([z for z in ST if abs(z[1] - q[1]) < 14] if q[0] == "Torii" else []):
            e = unspin(g, hw, hp)
            lo, hi = box[n]
            e = e[(e > lo - .06).all(1) & (e < hi + .06).all(1)]
            if not len(e):
                continue
            k = int(np.isin(grit(e), body[n]).sum())
            i = int(((np.abs(e[:, 0]) < P[n].w / 2) & (np.abs(e[:, 1]) < P[n].dep / 2) & (e[:, 2] < P[n].z)).sum())
            if i or k and apart(e, skins[n]) < .012:
                bad["item_house"] += 1
                print("  件穿房子", q[:3], n, round(u, 1), k, i, "高", np.round([e[:, 2].min(), e[:, 2].max()], 2))
        if q[0] not in ("Torii", "Banner") and (M_.clear(q[1], q[2]) < .15 or abs(q[2]) < 5.6):
            bad["item_road"] += 1
            print("  件压路", q[:3], round(M_.clear(q[1], q[2]), 2))
        if not q[0].startswith("Hang") and M_.track(q[1], q[2]) < (3.0 if q[0] != "Torii" else 9):
            bad["rail"] += 1
            print("  件挨着铁轨", q[:3], round(M_.track(q[1], q[2]), 2))
        for o, og, r in done:
            if abs(o[1] - q[1]) > 7 or {o[0][:4], q[0][:4]} == {"Arca"} or {o[0][:4], q[0][:4]} == {"Hang", "Arca"} and abs(o[1] - q[1]) < .01:
                continue
            a_, b_ = np.maximum(g.min(0), og.min(0)) - .02, np.minimum(g.max(0), og.max(0)) + .02
            if (a_ > b_).any():
                continue
            k = int(np.isin(grit(g[(g > a_).all(1) & (g < b_).all(1)] + [0, 20, 0]), r).sum())
            if k and {o[0], q[0]} != {"Banner", "Pole"} and apart(g, og) < .012:
                bad["item_item"] += 1
                print("  件碰件", q[:3], o[:3], k)
        done.append((q, g, grit(g + [0, 20, 0])))
    for w in doc["wires"]:
        c = strand(M_, w, 40)
        c = np.concatenate([lerp(a_, b_, t)[None] for a_, b_ in zip(c[:-1], c[1:]) for t in np.linspace(0, 1, max(2, int(np.linalg.norm(b_ - a_) / .05)))])
        c0 = c[(np.linalg.norm(c - c[0], axis=1) > .35) & (np.linalg.norm(c - c[-1], axis=1) > .35)]
        for n, u, s, hp, hw in ST:
            if u + 8 < min(w[0], w[3]) or u - 8 > max(w[0], w[3]):
                continue
            e = unspin(c0, hw, hp)
            if len(e) and np.isin(grit(e), body[n]).any() and apart(e, skins[n]) < .02:
                bad["wire_house"] += 1
                print("  线穿房子", w, n, round(u, 1), np.round(e[np.isin((np.floor(e[:, 0] / BIT).astype(np.int64) + 4096) * 67108864 + (np.floor(e[:, 1] / BIT).astype(np.int64) + 4096) * 8192 + np.floor(e[:, 2] / BIT).astype(np.int64) + 512, body[n])][0], 2))
        for o, og, r in done:
            if o[0] in ("Pole",) and min(abs(o[1] - w[0]), abs(o[1] - w[3])) < .05 or abs(o[1] - w[0]) > 60:
                continue
            if np.isin(grit(c0 + [0, 20, 0]), r).any():
                bad["wire_item"] += 1
                print("  线碰件", w, o[:3])
    print("核对：", bad, flush=True)
    json.dump(bad, open(SCR + "/out/honcho/check.json", "w"))
    if os.environ.get("M16_COUNT"):
        return
    street(M_, ST, doc, proto, base)


def street(M_, ST, doc, proto, base):
    """摆出来拍照。整条街转到世界方向，太阳和页面一致。"""
    sc = bpy.context.scene
    stage = K.ensure_coll("STREET")
    root = bpy.data.objects.new("ROOT", None)
    stage.objects.link(root)
    root.rotation_euler = (0, 0, M_.yaw)
    for o in proto.values():
        o.hide_render = True
    for m in bpy.data.materials:
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    from mathutils import Matrix

    def add(o, p, w, tip=0.0):
        q = bpy.data.objects.new(o.name + "_i", o.data)
        stage.objects.link(q)
        q.parent = root
        q.matrix_local = Matrix.Translation((p[0], p[1], p[2] - base)) @ Matrix.Rotation(w, 4, "Z") @ Matrix.Rotation(-math.atan(tip), 4, "Y")
        return q
    for n, u, s, p, w in ST:
        add(proto[n], p, w)
        if "NOREN_" + n in proto:
            o = proto["NOREN_" + n]
            add(o, spin(np.array([[o["ox"], o["oy"], o["oz"]]]), w, p)[0], w)
    for q in doc["items"]:
        if q[0] in proto:
            p, w, tip = seat(M_, q)
            add(proto[q[0]], p, w, tip)
    # 电线、灯串
    g = K.Geo()
    for w in doc["wires"]:
        g.add(K.tube(strand(M_, w, 9) - [0, 0, base], .011, 4, caps=False), K.to_lin("#2A2A2C"))
    mat = K.mat_flat("MAT_M16_ShotWire", "#2A2A2C")
    ob = g.to_object("SHOT_wires", stage, mat)
    ob.parent = root
    for a, b, v, h in doc["bulbs"]:
        c = strand(M_, [a, v, h, b, v, h, .42], 9)
        t = K.Geo()
        t.add(K.tube(c - [0, 0, base], .007, 3, caps=False), K.to_lin("#2A2A2C"))
        q = t.to_object("SHOT_cord", stage, mat)
        q.parent = root
        L = strand(M_, [a, v, h, b, v, h, .42], int((b - a) / .55))
        for p in L[1:-1]:
            add(proto["Bulb"], p, 0)
    # 路面、人行道、地、富士山
    def patch(us, vs, fn, col, tex_, span, name):
        V = np.array([(u, v, fn(u, v) - base) for v in vs for u in us])
        m = len(us)
        F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(len(vs) - 1) for i in range(m - 1)]
        k = K.Geo()
        k.add(K.Piece(V, F).box_uv(), K.tint_of(col, K.mean_hex(K.tex(tex_)[0])), 0, True)
        o = k.to_object(name, stage, K.mat_paint("MAT_M16_" + name, *K.tex(tex_), span))
        o.parent = root
    patch(np.linspace(-40, 304.7, 120), np.linspace(-5.5, 5.5, 5), lambda u, v: M_.top(max(u, 0), v), "#8B8D92", "TEX_M13_Rail_Asphalt", 2.0, "ShotRoad")
    for s in SIDES:
        patch(np.linspace(0, 304.7, 110), np.sort(s * np.linspace(5.53, 8.5, 4)), M_.top, "#C9C0AE", "TEX_M4_Stone", 1.6, "ShotWalk%d" % s)
        patch(np.linspace(0, 304.7, 110), np.sort(s * np.array([5.50, 5.54])), lambda u, v: M_.top(u, 6.0 * s) - (.14 if abs(v) < 5.52 else 0), "#B5AFA0", "TEX_M4_Stone", 1.6, "ShotKerb%d" % s)
        patch(np.linspace(-60, 420, 60), np.sort(s * np.array([8.5, 12, 18, 30, 60, 110])), lambda u, v: float(M_.land(np.float64(u), np.float64(v))) - .02, "#7FA84E", "TEX_M4_StageGrass", 9.0, "ShotLand%d" % s)
    k = K.Geo()                                                                                             # 路面标线
    for u0, u1 in doc["zebra"]:
        for v in np.arange(-4.75, 5, .95):
            V = [(u, y, M_.top(u, y) + .015 - base) for u, y in ((u0, v - .22), (u1, v - .22), (u1, v + .22), (u0, v + .22))]
            k.add(K.Piece(V, [(0, 1, 2, 3)]), K.to_lin("#E9E7DE"))
    for u in np.arange(14, 300, 10):
        k.add(K.Piece([(q, y, M_.top(q, y) + .012 - base) for q, y in ((u, -.07), (u + 5, -.07), (u + 5, .07), (u, .07))], [(0, 1, 2, 3)]), K.to_lin("#E1DFD6"))
    for u, v in doc["diamond"]:
        for i in range(4):
            c = [(-1.5, 0), (0, -.72), (1.5, 0), (0, .72)]
            (a, b), (d, e) = c[i], c[(i + 1) % 4]
            k.add(K.Piece([(u + x * r_, v + y * r_, M_.top(u + x * r_, v + y * r_) + .014 - base) for x, y, r_ in ((a, b, 1), (d, e, 1), (d, e, .80), (a, b, .80))], [(0, 1, 2, 3)]), K.to_lin("#E9E7DE"))
    o = k.to_object("SHOT_lines", stage, K.mat_flat("MAT_M16_ShotLine", "#E9E7DE"))
    o.parent = root
    f = M_.f                                                                                                # 富士山：取开发地图的真高程
    sx, sy, sz = f["summit"]
    st = 60.0
    xs, ys = np.arange(sx - 3300, sx + 3300, st), np.arange(sy - 1500, sy + 3000, st)
    X_, Y_ = np.meshgrid(xs, ys)
    i, j = ((X_ - f["x0"]) / f["cell"]).round().astype(int).clip(0, f["n"] - 1), ((Y_ - f["y0"]) / f["cell"]).round().astype(int).clip(0, f["n"] - 1)
    Z = M_.H[j, i]
    V = np.stack([X_.ravel() - M_.a[0], Y_.ravel() - M_.a[1], Z.ravel() - base], 1)
    m = len(xs)
    F = [(b * m + a, b * m + a + 1, (b + 1) * m + a + 1, (b + 1) * m + a) for b in range(len(ys) - 1) for a in range(m - 1)]
    t = np.clip((Z.ravel() - 640 - 60 * np.sin(X_.ravel() / 130) - 40 * np.sin(Y_.ravel() / 70 + X_.ravel() / 90)) / 60, 0, 1)[:, None]
    k = K.Geo()
    k.add(K.Piece(V, F), K.to_lin("#5F7F92") * (1 - t) + K.to_lin("#F6F7F8") * t, 0, True)
    k.to_object("SHOT_fuji", stage, K.mat_plant("MAT_M16_ShotFuji"))
    at_ = lambda u, v, h: tuple(np.array([u * cos(M_.yaw) - v * sin(M_.yaw), u * sin(M_.yaw) + v * cos(M_.yaw), M_.top(min(max(u, 0), 304), v) - base + h]))
    top = lambda u, h: tuple(np.array([u * cos(M_.yaw), u * sin(M_.yaw), h]))
    SH = dict(classic=(at_(2.0, 2.4, 1.6), top(120, 7.2), 58, (1040, 1300)), spawn=(at_(0, -6.4, 1.6), top(110, 8.0), 30, (1300, 820)), eye=(at_(5.5, -4.9, 1.6), top(100, 6.0), 30, (1300, 850)), left=(at_(27, 3.4, 1.6), at_(41, 9, 3.0), 24, (1300, 850)), right=(at_(20, -2.2, 1.6), at_(34, -9, 2.8), 24, (1300, 850)),
              under=(at_(16.5, 7.1, 1.6), at_(40, 7.2, 1.7), 24, (1300, 850)), torii=(at_(262, .5, 1.6), top(320, 12.5), 28, (1300, 850)), torii2=(at_(276, -3.0, 1.6), at_(293, 1.0, 7.2), 24, (1300, 850)), top=(at_(-26, 0, 42), at_(60, 0, 0), 30, (1300, 900)), aerial=(at_(150, -52, 60), at_(150, 2, 0), 24, (1300, 900)),
              mid=(at_(66, -3.0, 1.6), top(190, 8.0), 34, (1300, 850)), back=(at_(140, 2.0, 1.6), at_(60, -1, 4), 34, (1300, 850)), behind=(at_(66, 34, 9), at_(100, 14, 3), 28, (1300, 850)), corner=(at_(12.0, 2.6, 1.6), at_(17.6, 9.2, 3.7), 24, (1040, 1100)), far=(at_(150, 3, 1.6), top(290, 10), 40, (1300, 850)))
    for n, (s_, u0, D, W) in SITES.items():
        SH[n] = (at_(u0 - 6.5, -s_ * 1.5, 2.2), at_(u0 + .6, s_ * (LOTV + D * .45), 1.3), 24, (1200, 800))
        SH[n + "2"] = (at_(u0 + 5.5, s_ * (LOTV - 1.6), 1.7), at_(u0 - .6, s_ * (LOTV + D * .7), 1.0), 22, (1200, 800))
    SH["base"], SH["limit"] = (at_(289.4, 4.6, 1.5), at_(293.0, 7.5, .75), 30, (1200, 800)), (at_(281.0, 1.6, 1.6), at_(293, 2.6, 6.4), 42, (1200, 800))
    for n in os.environ.get("M16_VIEW", "classic,spawn,left,right").split(","):
        eye, to, lens, res = SH[n]
        K.shoot("%s/街_%s.png" % (SHOT or SCR + "/out/honcho", n), eye, to, lens, res, 12)


HDS = dict(jhon_hd1=NAMES[:4], jhon_hd2=NAMES[4:8], jhon_hd3=NAMES[8:])


def main():
    todo = [q for q in K.argv() if not q.startswith("-")]
    for n in todo:
        K.stage(floor="#6BAC27" if SHOT else None)
        for m in [m for m in bpy.data.materials if m.name.startswith(("MAT_M8_S", "MAT_M16_", "MAT_M5_Town_Far"))]:
            bpy.data.materials.remove(m)
        Q.M = T.M = Mats()
        if n == "tex":
            continue
        coll = K.ensure_coll("AST_M16_" + n)
        print("【%s】" % n, flush=True)
        if n in ("layout", "rooms", "check"):
            globals()[n](coll)
            continue
        if n == "jhon":
            shops(coll, NAMES, False)
        elif n in HDS:
            shops(coll, HDS[n], True)
        else:
            globals()[n](coll)
        if not ONLY:
            write(n, coll)
        if SHOT:
            look(coll, "_lo" if n == "jhon" else "")
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
