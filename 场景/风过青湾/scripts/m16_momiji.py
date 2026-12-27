"""《风过青湾》M16 河口湖北岸 もみじ回廊：momiji 场地（沟、步道、桥、栏杆）、momiji2 小摊、momiji3 溪水和春夏沟坡上的花草（一个包装不下，坐标相同，sights.js 叠在一起载入）、momiji_far 远景剪影、maple 枫树（三种大树形加一种小树，各两级精度）。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python m16_momiji.py -- maple momiji momiji2 momiji3 momiji_far

坐标：Z 朝上、米；场地原点在正中，沟顺着 Y 走，−Y 是游客来的方向，+Y 朝富士山。工具全借 m13_waters（和它带进来的 m8_bath、m5_town、m5_pagoda、m4_stonehouse）。
调试：M16_SHOT=<目录> 出检查图；M16_VIEWS=a,b 只出这几张；M16_DRAFT=1 不烘遮蔽、不导出；M16_PART=ground,works 只建几块。M16_SEASON=winter 等看别的季节。

枫树不进 momiji 包：场地里只有 MARK_maple（位置、树形、朝向、缩放、色相），网页 roam/maples.js 按它摆 maple 包里的树。叶子不是一团球：每根细枝上插一片片“小枝”（卡片），图上画着几十片掌状枫叶，
只存形状（R 叶形距离场，G 每片叶子一个号，B 叶脉和叶缘的深浅，近 0 是细枝），颜色由着色器按季节、按树、按枝、按叶四级错开。冬天按叶子的号一片片落掉，细枝留着。
落叶也不分两张图：地面材质 litter 的贴图画满落叶，顶点色存底下的土色，网页按季节和离沟的远近决定盖住几成（LITTER）。

尺寸：没有查到公布的实测数字。按参考照片里站着的人（1.65 米）量：沟口宽 9.5 米、深约 3 米、步道约 3 米、树高 9–12 米。小摊的商品和字号都是虚构的。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m13_waters", S + "/m13_waters.py")
W = importlib.util.module_from_spec(spec)
sys.modules["m13_waters"] = W
spec.loader.exec_module(W)
BA, T, K, X, PG, SH = W.BA, W.T, W.K, W.X, W.PG, W.SH
spec = importlib.util.spec_from_file_location("m16_bits", S + "/m16_bits.py")
BT = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BT)
BT.setup(W)

import bpy
import numpy as np
from mathutils import Matrix, Vector

pi, cos, sin, TAU, A3, UP = math.pi, math.cos, math.sin, 2 * math.pi, W.A3, W.UP
unit, mix, nz, ss, SIDES = W.unit, W.mix, W.nz, W.ss, W.SIDES
solid, mark, deck, words = W.solid, W.mark, W.deck, W.words
PRE = "TEX_M16_momiji_"
SHOT, DRAFT = os.environ.get("M16_SHOT", ""), bool(os.environ.get("M16_DRAFT"))
PART = [p for p in os.environ.get("M16_PART", "").split(",") if p]
SEASON = os.environ.get("M16_SEASON", "autumn")
W.DRAFT = DRAFT

# ============================================================================ 沟的断面（网页 LITTER 里有同一式，改了要一起改）
HX, HY = 15.0, 48.0
Y0, Y1 = -42.0, 43.0                                                          # 两头涵洞的石墙
RIM, FLAT, DEEP = 4.75, 1.35, 3.0                                              # 沟口半宽、沟底半宽、深
FALLS = [(31.5, .12), (12.0, .10), (-6.5, .13), (-24.5, .11)]                     # 四级小跌水：(y, 落差)，水往 −Y 流
BRIDGE = (-31.0, 23.0)                                                         # 两座木桥的 y


def xc(y):
    return .55 * np.sin(np.asarray(y, float) * .055 + .6)


def bank(d):
    """离沟心 d 米处比沟口低多少：上沿磨圆，坡中段最陡，坡脚摊开。"""
    t = np.clip((np.asarray(d, float) - FLAT) / (RIM - FLAT), 0, 1)
    return -DEEP * (1 - (.42 * t + .58 * t * t * (3 - 2 * t)))


def wl(y):
    """水面高：过一级跌水低一截。"""
    y = np.asarray(y, float)
    return -3.03 - sum(h * (1 - ss(q - .10, q + .02, y)) for q, h in FALLS)


def channel(y):
    """浅流的断面：(宽窄系数, 水深)。跌水底下冲出一个宽一点、深一点的小潭。"""
    y = np.asarray(y, float)
    pool = sum(np.exp(-((y - q + .75) / .62) ** 2) for q, h in FALLS)
    return 1 + .22 * nz(y, y * 0 + 2.0, .30, 69) + .34 * pool, .085 + .035 * nz(y, y * 0 + 5.0, .8, 70) + .085 * pool


# 秋色由红到绿的一条带：0 深红、1 还没变的黄绿。网页 maples.js 的 HUES 是同一份
HUES = [(0.0, "#A8202B"), (.17, "#D0352A"), (.34, "#E8622B"), (.52, "#F0913A"), (.68, "#F0B848"), (.84, "#CDBF50"), (1.0, "#8FA845")]


# ============================================================================ 贴图
LOBES = ((0, 1.0), (.70, .93), (-.70, .93), (1.40, .72), (-1.40, .72), (2.15, .40), (-2.15, .40))


def star(u, v):
    """掌状枫叶：七片尖头裂片并在一起。(u, v) 以叶尖为 1，返回离边多远（里正外负）。"""
    out = .13 - np.hypot(u, v)
    for a, L in LOBES:
        s, n = u * sin(a) + v * cos(a), u * cos(a) - v * sin(a)
        t = np.clip(s / L, 0, 1)
        hw = .185 * L ** .6 * np.sin(pi * t ** .62) ** .85
        out = np.maximum(out, np.where((s > 0) & (s < L), hw - np.abs(n), -np.hypot(np.maximum(np.maximum(s - L, -s), 0), n)))
    return out


def tex_leaf():
    """小枝四种，各占 512 见方：根在下边正中，梢朝上。写成 PNG 直接放进网页贴图目录（只有形状，没有颜色）。"""
    path = os.path.join(X.OUT, "tex", PRE + "Leaf.png")
    name = PRE + "Leaf"
    if name in bpy.data.images:
        return bpy.data.images[name]
    if not os.path.exists(path) or os.environ.get("M16_REPAINT"):
        N = 512
        out = np.zeros((2 * N, 2 * N, 3), np.float32)
        out[..., 1:] = .5
        for c in range(4):
            r = np.random.default_rng(1600 + c)
            im = np.zeros((N, N, 3), np.float32)
            im[..., 1:] = .5
            yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)

            def stroke(p, q, w0, w1):
                p, q = np.asarray(p, float) * N, np.asarray(q, float) * N
                d = q - p
                L = max(np.hypot(*d), 1e-3)
                t = np.clip(((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / L ** 2, 0, 1)
                e = np.hypot(xx - p[0] - d[0] * t, yy - p[1] - d[1] * t)
                v = np.clip(.5 + (w0 + (w1 - w0) * t - e) / 5.0, 0, 1)
                m = v > im[..., 0]
                im[..., 0][m] = v[m]
                im[..., 2][m & (v > .5)] = .03
            # 主枝略弯，左右交错出小枝；每根小枝上成对长叶，梢上一片
            bend = r.uniform(-.10, .10)
            mid = lambda t: np.array([.5 + bend * np.sin(t * 2.6), .015 + .80 * t])
            ts = np.linspace(0, 1, 9)
            for a, b in zip(ts[:-1], ts[1:]):
                stroke(mid(a), mid(b), 3.0 * (1 - a) + 1.1, 3.0 * (1 - b) + 1.1)
            spots, m = [], (8, 7, 7, 6)[c]
            for i in range(m):
                t = np.clip(.10 + .84 * i / (m - 1) + r.normal(0, .035), .06, .96)
                sd = 1 if i % 2 else -1
                L = (.46 - .26 * t) * r.uniform(.62, 1.10)
                a = sd * r.uniform(.65, 1.40)
                p, d = mid(t), np.array([sin(a), cos(a)])
                q = p + d * L + np.array([0, -.04 * L])
                h = (p + q) / 2 + np.array([-d[1], d[0]]) * r.uniform(-.02, .02)
                stroke(p, h, 2.0, 1.5)
                stroke(h, q, 1.5, 1.0)
                k = max(2, int(round(L / (.062, .068, .074, .086)[c])))
                for j in range(k):
                    u = (j + .8) / k
                    e_ = p + (q - p) * u
                    for e in (-1, 1):
                        spots.append((e_ + np.array([-d[1], d[0]]) * e * r.uniform(.015, .085) + d * r.normal(0, .022), a + e * r.uniform(.2, 1.7)))
                spots.append((q, a + r.normal(0, .3)))
            for t in np.linspace(.2, 1, 12):
                spots.append((mid(t) + r.normal(0, .045, 2), r.normal(0, 1.2)))
            spots.append((mid(1.0) + [0, .02], bend * 2))
            r.shuffle(spots)
            for k, (p, a) in enumerate(spots):
                R_ = r.uniform(.058, .092) * N
                p = np.clip(np.asarray(p) + np.array([sin(a), cos(a)]) * .012, .094, .906) * N
                x0, x1, y0, y1 = int(max(0, p[0] - R_ - 5)), int(min(N, p[0] + R_ + 6)), int(max(0, p[1] - R_ - 5)), int(min(N, p[1] + R_ + 6))
                dx, dy = xx[y0:y1, x0:x1] - p[0], yy[y0:y1, x0:x1] - p[1]
                squash = r.uniform(.74, 1.0)                                     # 叶子侧过来一点就窄一点
                u, v = (dx * cos(a) - dy * sin(a)) / squash / R_, (dx * sin(a) + dy * cos(a)) / R_
                val = np.clip(.5 + star(u, v) * R_ / 7.0, 0, 1)
                box = im[y0:y1, x0:x1]
                sh = np.clip(.5 + star(u - 2.5 / R_, v + 4.0 / R_) * R_ / 9.0, 0, 1)                       # 压在下面那片上的影
                box[..., 2] *= 1 - .34 * sh * (box[..., 0] > .5) * (box[..., 2] > .1)
                vein = np.zeros_like(u)
                for la, L in LOBES[:5]:
                    s_, n_ = u * sin(la) + v * cos(la), u * cos(la) - v * sin(la)
                    vein = np.maximum(vein, np.clip(1.25 - np.abs(n_) * R_, 0, 1) * (s_ > 0) * (s_ < L * .84))
                q = np.hypot(u, v)
                tone = np.clip(.58 + .30 * q + r.uniform(-.10, .10) + (.06 if r.random() < .5 else -.04) * np.sign(u) - .20 * vein, .22, 1)
                on = val > .5
                box[..., 0] = np.maximum(box[..., 0], val)
                box[..., 1][on] = np.round(r.random() * 15) / 15
                box[..., 2][on] = np.round(tone[on] * 24) / 24
            out[(c // 2) * N:(c // 2 + 1) * N, (c % 2) * N:(c % 2 + 1) * N] = im
        px = np.ones((2 * N, 2 * N, 4), np.float32)
        px[..., :3] = out
        im = bpy.data.images.new("TMP_leaf", 2 * N, 2 * N, alpha=False)
        im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(px.ravel())
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.file_format, im.filepath_raw = "PNG", path
        im.save()
        bpy.data.images.remove(im)
        print("画完", path, os.path.getsize(path), flush=True)
    im = bpy.data.images.load(path)
    im.name = name
    im.colorspace_settings.name = "Non-Color"
    return im


def tex_bark():
    """老枫树皮：灰褐，竖着的浅裂，成片的灰白地衣，几个疤。一格 1.2 m。"""
    def paint():
        p, r = K.Painter(PRE + "Bark", 512, 1.2, "#8E8273", seed=1611), np.random.default_rng(1612)
        t = ["#988B7B", "#8E8273", "#82766A", "#A09484", "#7A6F64"]
        up = 0.0                                                                  # 贴图的横向顺着干走
        p.strokes(80, (.35, .9), (.10, .26), t, ang=(up, .14), brush="wash", alpha=.95, brk=(.2, .8))
        p.strokes(420, (.14, .42), (.020, .050), t, ang=(up, .10), brush="dry", grain=.14, jit=.03, brk=(.05, .95))
        p.strokes(150, (.10, .34), (.006, .013), ["#5D5249", "#665A50", "#544A43"], ang=(up, .10), brush="leaf", brk=(0, .2))
        p.strokes(130, (.08, .24), (.005, .011), ["#B9AE9C", "#C4BAA8"], ang=(up, .10), brush="leaf", brk=(.8, 1))
        p.strokes(26, (.10, .30), (.05, .13), ["#AEAC9A", "#B9B6A5", "#A2A48E"], ang=(up, .4), brush="wash", alpha=.75, brk=(.6, .9))
        p.strokes(150, (.012, .040), (.008, .020), ["#B9B7A5", "#C6C4B2", "#A9AC93"], ang=(up, .8), brush="dab", brk=(.6, .95))
        p.strokes(26, (.02, .05), (.014, .030), ["#C2C0AF", "#B0B09B", "#959B7C"], ang=(0, 2), brush="dab", brk=(.6, .95))
        for x, y in r.uniform(0, 1.2, (2, 2)):                                       # 疤：一道凹进去的横口
            for L, c in ((.12, "#74685C"), (.08, "#5E5349")):
                p.strokes(1, (L * .45,) * 2, (L,) * 2, [c], xy=[(x, y)], ang=(.1, .2), brush="leaf", brk=(.1, .5))
        return p.render()
    return K.tex(PRE + "Bark", paint)


def tex_litter():
    """落叶铺满的地：一格 2 m。先铺一层压碎的旧叶，再一片片画掌状的新叶：每片一笔影、五笔裂片、一点亮。"""
    def paint():
        p, r = K.Painter(PRE + "Litter", 1024, 2.0, "#8E3F28", seed=1621), np.random.default_rng(1622)
        old = ["#8A3A27", "#9C4A2C", "#7A3226", "#A65A33", "#6E3A2B", "#944030"]
        p.strokes(240, (.3, .8), (.18, .4), old, ang=(0, 2), brush="wash", alpha=.9, brk=(.2, .7))
        p.strokes(5200, (.025, .065), (.014, .034), old + ["#5A2D24", "#B8683A"], ang=(0, 2), brush="leaf", grain=.10, jit=.05, brk=(.05, .6))
        pal = np.array([K.srgb(c) for c in ("#C23A2B", "#D24A2C", "#B02E2A", "#DD6A31", "#E48A3C", "#9E2A29", "#C95530", "#E3A94C", "#D0402B", "#B9532F")])
        n = 1500
        q = r.uniform(0, 2.0, (n, 2))
        for i in range(n):
            R_, a, c = r.uniform(.034, .056), r.uniform(0, TAU), pal[r.integers(len(pal))] * r.normal(1, .07) * (.80 + .28 * i / n)
            o = np.array([(0, 1.0), (.66, .92), (-.66, .92), (1.32, .72), (-1.32, .72)])
            th = a + o[:, 0]
            L = R_ * o[:, 1]
            at = q[i] + np.stack([np.cos(th), np.sin(th)], 1) * L[:, None] * .5
            for j in range(5):
                p.strokes(1, (L[j] * 1.25,) * 2, (R_ * .46,) * 2, ["#4A221C"], xy=[at[j] + (.004, -.006)], ang=(th[j], 0), brush="leaf", brk=(0, .15), flip=False)
            for j in range(5):
                p.strokes(1, (L[j] * 1.22,) * 2, (R_ * .42,) * 2, None, rgb=np.clip(c[None], 0, 1), xy=[at[j]], ang=(th[j], 0), brush="leaf", brk=(.35, .8), jit=.05, flip=False)
            if i % 2:
                p.strokes(1, (L[0] * .9,) * 2, (R_ * .10,) * 2, None, rgb=np.clip(c[None] * 1.35, 0, 1), xy=[at[0]], ang=(th[0], 0), brush="leaf", brk=(.85, 1), flip=False)
        return p.render()
    return K.tex(PRE + "Litter", paint)


# ============================================================================ 材质
# 落叶盖住几成：沟里、坡上、树根边厚，步道中间踩散了，桥头和两头的路面薄。秋天慢慢铺满，冬天发褐、薄一些，春夏露出底下的土和苔
LITTER = """{ vec2 lp = wbO.xy; float lx = lp.x - .55 * sin(lp.y * .055 + .6), lq = abs(lx), n1 = wbSnN(lp * .83 + 3.0) * .6 + wbSnN(lp * 3.1) * .4, ends = max(smoothstep(-42.4, -44.0, lp.y), smoothstep(43.4, 45.0, lp.y)), tk = abs(lx - .35 * sin(lp.y * .21) - .20 * sin(lp.y * .5));
  float trod = smoothstep(6.3, 7.0, lq) * (1.0 - smoothstep(9.2, 10.1, lq)), thick = mix(.93, .46, trod) - .12 * smoothstep(9.8, 13.5, lq) - .34 * ends - .30 * (1.0 - smoothstep(.30, .75, tk)) * step(wbO.z, -2.5) - .60 * (1.0 - smoothstep(.42, .60, tk)) * step(wbO.z, -2.98);
  float fall = clamp(wbYear.z + wbYear.w * .84, 0.0, 1.0), kk = smoothstep(-.06, .10, thick * fall - (1.0 - fall) * .4 - n1 * .62 - (.5 - brk) * .34 + .02) * step(.01, fall);
  vec3 soil = wbTint * (.64 + .72 * brk) * (.88 + .24 * n1); float green = (1.0 - trod) * (1.0 - ends) * smoothstep(.36, .62, n1 + (brk - .5) * .25) * (wbYear.x * .75 + wbYear.y * .9 + wbYear.z * .3); soil = mix(soil, vec3(.075, .135, .030) * (.55 + .95 * brk) * mix(1.0, .72, wbYear.y), green * .72);
  float bare = clamp(wbYear.x + wbYear.y, 0.0, 1.0) * (1.0 - trod) * (1.0 - ends), side = smoothstep(1.35, 1.9, lq) * (1.0 - smoothstep(4.5, 5.3, lq));
  if (bare > .01) { vec2 sp = vec2(lp.y, lq * 1.35); float g1 = wbSnN(sp * .62 + 31.0), g2 = wbSnN(sp * 2.3 + 7.0), g3 = wbSnN(sp * 7.0 + 3.0), run = wbSnN(vec2(lp.y * 2.6 + g2 * .8, lq * .42 + 5.0));
    vec3 hill = mix(vec3(.175, .118, .068), vec3(.290, .205, .118), smoothstep(.30, .68, g1 * .6 + g3 * .4)); hill = mix(hill, vec3(.110, .078, .052), smoothstep(.56, .70, run) * .7);
    hill = mix(hill, mix(vec3(.105, .190, .035), vec3(.205, .310, .062), smoothstep(.35, .7, g3)) * mix(vec3(1.10, 1.06, .9), vec3(.80, .92, .85), wbYear.y), smoothstep(.44, .52, g2 * .55 + g1 * .33 + (g3 - .5) * .28 + .22 * smoothstep(3.0, 4.7, lq) + .16 * (1.0 - smoothstep(1.6, 2.5, lq))));
    hill = mix(hill, vec3(.300, .395, .085) * mix(1.0, .82, wbYear.y), smoothstep(.66, .71, g3 * .5 + g1 * .5) * .8); vec3 st = mpPeb(sp * vec2(5.2, 6.1)); hill = mix(hill, vec3(.235, .200, .150) * (1.2 - st.x) * (.7 + .6 * brk), smoothstep(.36, .30, st.x) * step(.90, st.y) * .75); soil = mix(soil, hill * (.62 + .76 * brk), side * bare * .92); }
  if (wbO.z < -2.86) { vec3 a1 = mpPeb(lp * vec2(8.5, 7.4)), a2 = mpPeb(lp * vec2(19.0, 16.5) + 9.0); vec3 peb = mix(vec3(.205, .185, .155), vec3(.360, .345, .315), a1.y); peb = mix(peb, vec3(.215, .245, .262), step(.62, fract(a1.y * 7.3)) * .8); peb = mix(peb, vec3(.330, .245, .165), step(.78, fract(a1.y * 13.1)) * .7) * (1.22 - .85 * a1.x); vec3 grit = mix(vec3(.150, .128, .100), vec3(.300, .272, .230), a2.y) * (1.2 - .9 * a2.x); vec3 bed = mix(grit, peb, smoothstep(.52, .44, a1.x) * step(.26, fract(a1.y * 3.7))); bed *= 1.0 - .38 * (1.0 - smoothstep(.55, .72, tk)); soil = mix(soil, bed * (.80 + .4 * brk), smoothstep(.98, .70, tk + (n1 - .5) * .35)); }
  float hq = wbSnN(lp * .27 + 9.0); vec3 lf = tx.rgb * mix(vec3(1.10, .74, .78), vec3(1.10, 1.32, .92), smoothstep(.30, .72, hq)); lf = mix(lf, dot(lf, vec3(.30, .59, .11)) * vec3(1.62, 1.02, .66), wbYear.w * .82);
  base = mix(soil, lf, kk); occ *= .8; wear = 0.0; }"""
# 卵石的格子：x 离这颗石头中心多远（.5 左右是边），y 是它的号
PEBBLE = """vec3 mpPeb(vec2 p) { vec2 i = floor(p), f = fract(p); float m = 9.0, id = 0.0; for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) { vec2 g = vec2(float(a), float(b)), h = fract(sin(vec2(dot(i + g, vec2(127.1, 311.7)), dot(i + g, vec2(269.5, 183.3)))) * 43758.5453), q = g + .2 + .6 * h - f; float r = length(q * vec2(1.0, .82 + .36 * h.y)); if (r < m) { m = r; id = h.x; } } return vec3(m, id, 0.0); }"""
# 夜里地灯照着的坡和树根：灯沿沟边七米一盏，两边错开
GLOW = """{ vec2 lp = wbO.xy; float lx = lp.x - .55 * sin(lp.y * .055 + .6), s = lx < 0.0 ? 0.0 : 3.5, dy = (fract((lp.y + s) / 7.0 + .5) - .5) * 7.0, dd = length(vec2(dy, abs(lx) - 5.2)), in1 = step(abs(lp.y - .5), 42.0); c += base * vec3(1.10, .66, .30) * wbNight * in1 * (exp(-dd * dd * .22) * 1.5 + .16) / max(wbLampMul(P).r, 1.0); }"""


def mat_litter(name):
    col, brk = tex_litter()
    m, nt = K.B.new_mat("MAT_M16_momiji_" + name)
    c, b = K.tex_pair(nt, col, brk, 2.0)
    soil = K.mul(nt, K.attr(nt, "col", "Color"), (1, 1, 1))
    k = nt.math("ADD", .64, nt.math("MULTIPLY", b, .72))
    cm = nt.node("ShaderNodeCombineXYZ")
    for i in range(3):
        nt.link(k, cm.inputs[i])
    soil = nt.mix(1.0, soil, cm.outputs[0], "MULTIPLY")
    on = dict(autumn=1.0, winter=.84).get(SEASON, 0.0)
    kk = nt.smooth(nt.math("ADD", nt.math("MULTIPLY", K.attr(nt, "dens"), on), nt.math("MULTIPLY", nt.math("SUBTRACT", b, .5), .34)), -.04 if on else 5, .12 if on else 6)
    base = nt.mix(kk, soil, c if on > .9 else K.mul(nt, c, (.62, .80, .95)))
    nt.emit(nt.haze(K.paint_light(nt, base, b, wear=False), 11000.0))
    m["wb_web"] = json.dumps(dict(tex=col.name[:-4], span=2.0, box=False, helpers=PEBBLE, body=LITTER, tail=GLOW))
    return m


# 贴着石头的白沫：里圈实、外圈碎，顺着水流一涌一涌
FOAM = "{ float w1 = wbSnN(vec2(uv.y * 2.2 + wbTime * .35, uv.x * 1.6 - wbTime * .8)), w2 = wbSnN(vec2(uv.y * 5.0 - wbTime * .5, uv.x * 3.0 - wbTime * 1.3)); if (w1 * .62 + w2 * .38 < .30 + uv.x * .34) discard; N = vec3(0.0, 0.0, 1.0); wear = 0.0; brk = .6; }"
# 散在路上、石头上的一片片落叶：秋冬才有，wear 是这一片的先后
LEAFBIT = "if (clamp(wbYear.z + wbYear.w * .7, 0.0, 1.0) < wear * .96 + .02) discard; if (!gl_FrontFacing) N = -N; base = mix(base, dot(base, vec3(.30, .59, .11)) * vec3(1.62, 1.02, .66), wbYear.w * .8); wear = 0.0;"


class Mats(W.Mats):
    def __init__(self):
        super().__init__()
        self.put("litter", mat_litter("Litter"), np.ones(3))
        self.put("lawn", mat_litter("LitterLawn"), np.ones(3))
        self.put("farleaf", PG.mat_vcol("MAT_M16_momiji_Far"), np.ones(3), dict(body=FARLEAF))
        self.put("mbark", K.mat_paint("MAT_M16_momiji_Bark", *tex_bark(), (1.2, 1.2)), K.mean_hex(tex_bark()[0]))
        self.put("leafbit", BA.mat_leaf("MAT_M16_momiji_Bit"), np.ones(3), dict(body=LEAFBIT))
        self.put("spray", mat_spray(), np.ones(3))
        cl = K.tex("TEX_M4_Stonehouse_Cloth")
        self.put("brook", PG.mat_vcol("MAT_M16_momiji_Brook"), np.ones(3))
        self.put("foam", PG.mat_vcol("MAT_M16_momiji_Foam"), np.ones(3), dict(side="double", body=FOAM))
        self.put("ember", K.mat_paint("MAT_M16_momiji_EmberLight", *cl, 2.0), K.mean_hex(cl[0]), dict(glow=1, glowColor="#F0582A"))


def mat_spray():
    """枫叶小枝：检查图用的材质，颜色的算法和 maples.js 同一套（按季节、树、枝、叶错开）。"""
    m, nt = K.B.new_mat("MAT_M16_momiji_Spray")
    im = nt.node("ShaderNodeTexImage", image=tex_leaf(), interpolation="Linear", extension="CLIP")
    nt.link(nt.node("ShaderNodeUVMap", uv_map="UVMap").outputs[0], im.inputs["Vector"])
    sp = nt.node("ShaderNodeSeparateColor")
    nt.link(im.outputs["Color"], sp.inputs[0])
    va = nt.node("ShaderNodeSeparateColor")
    nt.link(K.attr(nt, "col", "Color"), va.inputs[0])
    hue = nt.node("ShaderNodeObjectInfo").outputs["Color"]
    hs = nt.node("ShaderNodeSeparateColor")
    nt.link(hue, hs.inputs[0])
    h = nt.math("ADD", hs.outputs[0], nt.math("MULTIPLY", nt.math("SUBTRACT", va.outputs[0], .5), .62))
    h = nt.math("ADD", h, nt.math("MULTIPLY", nt.math("SUBTRACT", sp.outputs[1], .5), .20), clamp=True)
    c = nt.ramp(h, HUES)
    if SEASON in ("spring", "summer"):
        c = nt.ramp(h, [(0, "#6FA03C"), (.5, "#8DBB48"), (1, "#B5D060")] if SEASON == "spring" else [(0, "#3F7238"), (.5, "#578A3C"), (1, "#7BA548")])
    k = nt.math("ADD", .42, nt.math("MULTIPLY", sp.outputs[2], .80))
    cm = nt.node("ShaderNodeCombineXYZ")
    for i in range(3):
        nt.link(k, cm.inputs[i])
    c = nt.mix(1.0, c, cm.outputs[0], "MULTIPLY")
    twig = nt.math("LESS_THAN", sp.outputs[2], .12)
    c = nt.mix(twig, c, "#5C4A3E")
    lit = nt.smooth(nt.math("SUBTRACT", K.raw_light(nt), nt.math("MULTIPLY", K.attr(nt, "occ"), .35)), .40, 1.10)
    c = nt.mix(lit, K.mul(nt, c, (.44, .40, .42)), K.mul(nt, c, (1.12, 1.08, .96)))
    e, t, mx, o = nt.node("ShaderNodeEmission"), nt.node("ShaderNodeBsdfTransparent"), nt.node("ShaderNodeMixShader"), nt.node("ShaderNodeOutputMaterial")
    nt.link(nt.haze(c, 11000.0), e.inputs[0])
    a = nt.math("GREATER_THAN", sp.outputs[0], .5)
    if SEASON == "winter":
        a = nt.math("MULTIPLY", a, nt.math("MAXIMUM", twig, nt.math("LESS_THAN", sp.outputs[1], .04)))
    nt.link(a, mx.inputs[0])
    nt.link(t.outputs[0], mx.inputs[1])
    nt.link(e.outputs[0], mx.inputs[2])
    nt.link(mx.outputs[0], o.inputs["Surface"])
    m.surface_render_method = "DITHERED"
    m["wb_web"] = json.dumps(dict(side="double"))
    return m


def use_mats():
    T.M = PG.M = SH.M = Mats()
    for m in T.M.list:
        m.use_backface_culling = json.loads(m["wb_web"]).get("side") != "double"
    T.LIT = ("lamp", "cold")


class Asm(W.Asm):
    """多记一个 dens（落叶厚薄，只给检查图用，网页按坐标自己算）。"""


# ============================================================================ 枫树
# 四种树形，都朝 +X（沟那边）斜：vase 一丛四五根干，twin 一根粗干离地一米多分三叉，reach 两根干低低地探出去，slim 直立的小树
FORMS = {
    "vase": dict(seed=11, h=10.8, stems=[(-62, .50), (-18, .74), (24, .66), (74, .46), (165, .30)], r=.150, fork=.52, reach=4.0),
    "twin": dict(seed=23, h=11.6, stems=[(-48, .62), (30, .70), (142, .46)], r=.215, trunk=(1.55, .33), fork=.42, reach=4.4),
    "reach": dict(seed=37, h=9.4, stems=[(-22, 1.02), (34, .92), (118, .42)], r=.185, trunk=(.75, .27), fork=.46, reach=4.2),
    "slim": dict(seed=51, h=7.4, stems=[(-70, .34), (60, .38), (180, .30)], r=.095, trunk=(1.3, .15), fork=.45, reach=2.6),
}


def grow(form):
    """长出骨架：返回 (干和枝 [(级, 点, 半径)], 小枝卡片的落点 [(根, 朝向, 长)])。"""
    f = FORMS[form]
    r = np.random.default_rng(f["seed"])
    wood, tips = [], []
    H = f["h"]

    def limb(p, d, L, r0, r1, lv, seg, lift, wob):
        P, d = [np.asarray(p, float)], unit(np.asarray(d, float))
        for i in range(seg):
            t = (i + 1) / seg
            d = unit(d + A3(*r.normal(0, wob, 3)) + UP * lift(t))
            P.append(P[-1] + d * L / seg)
        P = np.array(P)
        wood.append((lv, P, np.linspace(r0, r1, seg + 1)))
        return P, d

    def boughs(P, k0, n, L, rr, out):
        """第二级横枝：左右错开，先平伸再微微下垂，一层层铺开。"""
        for i in range(n):
            t = k0 + (1 - k0) * (i + r.uniform(.2, .8)) / n
            j = t * (len(P) - 1)
            q = P[int(j)] + (P[min(int(j) + 1, len(P) - 1)] - P[int(j)]) * (j % 1)
            w = unit((P[min(int(j) + 1, len(P) - 1)] - P[int(j)]) * [1, 1, 0] + out * .35 + 1e-6)
            a = (1 if i % 2 else -1) * r.uniform(.55, 1.25)
            d = A3(w[0] * cos(a) - w[1] * sin(a), w[0] * sin(a) + w[1] * cos(a), r.uniform(.12, .42))
            l = L * r.uniform(.72, 1.15) * (1.12 - .45 * t)
            Q, e = limb(q, d, l, rr, .010, 2, 4, lambda t: -.10 - .05 * t, .09)
            m = max(4, int(round(l / .19)))
            for k in range(m):
                u = .22 + .78 * (k + .5) / m
                v = u * (len(Q) - 1)
                b = Q[int(v)] + (Q[min(int(v) + 1, len(Q) - 1)] - Q[int(v)]) * (v % 1)
                g = unit((Q[-1] - Q[0]) * [1, 1, 0])
                a = (1 if k % 2 else -1) * r.uniform(.45, 1.35)
                tips.append((b, A3(g[0] * cos(a) - g[1] * sin(a), g[0] * sin(a) + g[1] * cos(a), r.normal(-.04, .14)), r.uniform(.74, 1.08)))
            tips.append((Q[-1], unit(g + UP * r.normal(-.08, .1)), r.uniform(.9, 1.25)))
    base = A3(0, 0, -.35)
    if "trunk" in f:
        zt, rt = f["trunk"]
        P, _ = limb(base, A3(.16, r.normal(0, .06), 1), zt + .35, rt * 1.12, rt * .80, 0, 5, lambda t: .05, .04)
        wood[-1][2][-1] *= .30                                                    # 顶上收口，藏进三根干里
        base = P[-2] + (P[-1] - P[-2]) * .25
    for i, (az, lean) in enumerate(f["stems"]):
        a = math.radians(az + r.uniform(-8, 8))
        out = A3(cos(a), sin(a), 0)
        L = (H - base[2]) * f["fork"] * 1.12
        q = base + out * (f["trunk"][1] * .30 if "trunk" in f else r.uniform(.16, .34))
        k = f["r"] * r.uniform(.84, 1.12)
        P, d = limb(q, out * lean + UP * .95, L, k, k * .62, 0, 7, lambda t, lean=lean: .10 - .10 * lean * t, .055)
        o = unit(d * [1, 1, 0] + out * .3)
        for j in range(3):                                                       # 一根干顶上分三枝，中间那枝最高
            b = (j - 1) * r.uniform(.55, .85) + r.normal(0, .12)
            e = A3(o[0] * cos(b) - o[1] * sin(b), o[0] * sin(b) + o[1] * cos(b), 0)
            l = f["reach"] * r.uniform(.82, 1.10) * (1.08 if j == 1 else .95)
            Q, _ = limb(P[-1] - d * .06 * j, e * (.62 if j == 1 else .95) + UP * (1.0 if j == 1 else .62), l, k * .56, .022, 1, 6, lambda t: .02 - .16 * t, .075)
            boughs(Q, .14, 8, f["reach"] * .50, .030, e)
        for j in range(2):                                                       # 干的上半截再横着出两枝，压低的那层叶子靠它
            s = P[int(len(P) * (.56 + .20 * j))]
            b = (1 if (i + j) % 2 else -1) * r.uniform(.7, 1.2)
            e = A3(out[0] * cos(b) - out[1] * sin(b), out[0] * sin(b) + out[1] * cos(b), 0)
            Q, _ = limb(s, e + UP * .50, f["reach"] * r.uniform(.62, .86), k * .38, .018, 1, 5, lambda t: -.02 - .10 * t, .08)
            boughs(Q, .24, 5, f["reach"] * .44, .024, e)
    return wood, tips


def wood_mesh(form, wood, lod, coll):
    a = Asm("%s_wood%d" % (form, lod), 1630 + lod)
    r = a.rng
    f = FORMS[form]
    for lv, P, R_ in wood:
        if lod and lv == 2 and r.random() < .35:
            continue
        n = ((10, 6, 4), (6, 4, 3))[lod][lv]
        Q, q = (P, R_) if not lod else (P[::2] if len(P) % 2 else np.vstack([P[:-1:2], P[-1:]]), None)
        if q is None:
            q = R_[::2] if len(P) % 2 else np.r_[R_[:-1:2], R_[-1:]]
        q = np.asarray(q, float).copy()
        if lv == 0 and Q[0][2] < 0:                                                # 根部张开
            q[0] *= 1.55
            q[1] *= 1.12
        p = K.tube(Q, q * (1 + r.normal(0, .05 if lv == 0 else 0, len(q))), n, r if lv < 2 else None, .05 if lv == 0 else 0, caps=False)
        z = p.V[:, 2]
        c = np.tile(K.srgb("#8F8374" if lv < 2 else "#75675B"), (len(p.V), 1))
        c = mix(c, "#B3B09C", .55 * np.clip(nz(p.V[:, 0] * 1.4 + p.V[:, 1], z, .9, 31) * 1.6 + .02, 0, 1))          # 灰白的地衣
        c = mix(c, "#6E7A4A", .60 * (1 - ss(.0, 1.5, z)) * np.clip(.5 + nz(p.V[:, 0] * 2, p.V[:, 1] * 2 + z, 1.3, 32), 0, 1))     # 脚下的苔
        c = c * (.80 + .20 * ss(-.1, 1.2, z))[:, None]
        a.paint(p, c, "mbark", smooth=True, occ=.8)
    if not lod or form != "slim":
        n = 6 if form != "slim" else 4                                            # 露在地上的根
        R0 = max(np.hypot(*P[0][:2]) + q[0] for lv, P, q in wood if lv == 0 and P[0][2] < 0) * .9
        for i in range(n):
            t = i * TAU / n + r.uniform(-.35, .35)
            d = A3(cos(t), sin(t), 0)
            L = R0 * r.uniform(1.6, 3.6) + .20
            s = A3(-sin(t), cos(t), 0) * r.uniform(-.25, .25) * L
            k = max(.05, R0 * .24) * r.uniform(.7, 1.25)
            P = np.array([d * R0 * .30 + UP * .62, d * R0 * .80 + UP * .20, d * (R0 * 1.1 + L * .30) + s * .3 + UP * .015, d * (R0 + L * .7) + s * .8 - UP * .035, d * (R0 + L) + s - UP * .12])
            p = K.tube(P, [k * 1.3, k * 1.5, k * 1.05, k * .72, k * .4], 6 if not lod else 4, r, .06, caps=False)
            a.paint(p, mix(np.tile(K.srgb("#877A6A"), (len(p.V), 1)), "#6E7A4A", np.clip(.35 + nz(p.V[:, 0] * 2, p.V[:, 1] * 2, 1.4, 33), 0, .7)), "mbark", smooth=True, occ=.8)
    return a.close(coll, occ=.7 if not lod else 0, sharp=70)


def spray_mesh(form, tips, lod, coll):
    """小枝卡片：每张六个点，中脊略拱、两边垂一点。顶点色 r 色相偏移（.5 不偏）、g 朝外几分、b 随机数。lod=1 只留三成多、放大。"""
    f = FORMS[form]
    r = np.random.default_rng(f["seed"] + 700)
    B_ = np.array([q[0] for q in tips])
    D = unit(np.array([q[1] for q in tips]))
    L = np.array([q[2] for q in tips])
    keep = B_[:, 2] > (3.35 if form != "slim" else 2.95)
    B_, D, L = B_[keep], D[keep], L[keep]
    o = r.permutation(len(B_))
    B_, D, L = B_[o], D[o], L[o]
    if lod:
        k = int(len(B_) * .36)
        B_, D, L = B_[:k], D[:k], L[:k] * 1.62
        B_ = B_ - D * L[:, None] * .20
    n = len(B_)
    C = B_ + D * L[:, None] * .5
    c0 = np.array([np.median(C[:, 0]), np.median(C[:, 1]), np.percentile(C[:, 2], 30)])
    sp = np.array([np.std(C[:, 0]), np.std(C[:, 1]), np.std(C[:, 2])]) * 2.0 + .3
    e = (C - c0) / sp
    rad = np.linalg.norm(e, axis=1)
    out = np.clip(rad, 0, 1.3) / 1.3
    # 头顶还压着多少叶子：离得近、比自己高的越多越暗
    over = np.zeros(n)
    for i in range(0, n, 200):
        d = C[None] - C[i:i + 200, None]
        q = np.hypot(d[..., 0], d[..., 1]) < 1.1
        over[i:i + 200] = (q & (d[..., 2] > .35)).sum(1)
    over = np.clip(over / np.percentile(over, 92), 0, 1)
    # 卡片平面：大致水平，跟着树冠的弧面往外低一点，再各自歪一点
    N = unit(np.column_stack([e[:, 0] * .30, e[:, 1] * .30, np.ones(n)]) + r.normal(0, .26, (n, 3)) * [1, 1, .3])
    N = unit(N - D * (N * D).sum(1)[:, None])
    Sd = np.cross(D, N)
    w = L * r.uniform(.86, 1.02, n) * r.choice([-1, 1], n)
    cell = np.where(out > .72, r.integers(1, 4, n), r.integers(0, 3, n))
    V, F, UV, col, nr, sw = [], [], [], [], [], []
    hue = .5 + .30 * (.45 - np.clip((C[:, 2] - C[:, 2].min()) / np.ptp(C[:, 2]), 0, 1)) + .22 * (over - .4) + r.normal(0, .075, n) + .16 * nz(C[:, 0], C[:, 1] + C[:, 2], .33, f["seed"])   # 顶上晒得多先红，底下还黄绿；一枝一枝成片
    sn = unit(e * [.75, .75, .9] + [0, 0, .55])
    for i in range(n):
        u0, v0 = (cell[i] % 2) * .5, (cell[i] // 2) * .5
        for t in (0.0, 1.0):
            for s in (-.5, 0, .5):
                h = .10 * L[i] * (0 if s == 0 else -1) - .09 * L[i] * t * t
                V.append(B_[i] - D[i] * L[i] * .02 + D[i] * L[i] * t + Sd[i] * w[i] * s + N[i] * h)
                UV.append((u0 + .5 * (.5 + s * .985), v0 + .5 * (.008 + .984 * t)))
                sw.append(.022 + .050 * t)
        k = 6 * i
        F += [(k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]
        col += [(np.clip(hue[i], 0, 1), out[i], r.random())] * 6
        nr += [sn[i]] * 6
    V, UV = np.array(V), np.array(UV)
    p = K.Piece(V, F, None, np.array([UV[i] for f_ in F for i in f_]))
    a = W.T.Asm("%s_leaf%d" % (form, lod), 1)
    a.put(p, "spray", "#FFFFFF", 0, k=np.array(col), smooth=True, nrm=np.array(nr), occ=1, sway=np.array(sw))
    ob = a.done(coll, occ=0)
    at = ob.data.attributes.get("occ") or ob.data.attributes.new("occ", "FLOAT", "POINT")
    at.data.foreach_set("value", np.repeat(over * .85, 6).astype(np.float32))
    ob["h"], ob["r"], ob["cards"] = float(C[:, 2].max()), float(np.percentile(np.hypot(C[:, 0], C[:, 1]), 97)), n
    ob["cx"], ob["cy"] = float(c0[0]), float(c0[1])
    print("   %-14s %d 张小枝，树冠中心 (%.1f, %.1f)，x %.1f~%.1f y %.1f~%.1f z %.1f~%.1f" % (ob.name, n, c0[0], c0[1], *(q for k in range(3) for q in np.percentile(V[:, k], (1, 99)))), flush=True)
    return ob


def maple(coll):
    at = 0
    for form in FORMS:
        wood, tips = grow(form)
        for lod in (0, 1):
            for ob in (wood_mesh(form, wood, lod, coll), spray_mesh(form, tips, lod, coll)):
                ob["form"], ob["lod"] = form, lod
        stems = [(P, R_) for lv, P, R_ in wood if lv == 0]                          # 树干的碰撞：离地 2.4 米以内每 80 厘米一截
        k = 0
        for P, R_ in stems:
            z = P[:, 2]
            for z0 in (0, .8, 1.6):
                if z.max() < z0 + .3:
                    continue
                q = [np.interp(z0 + .4, z, P[:, j]) for j in (0, 1)]
                w = max(float(np.interp(z0 + .4, z, R_)), .06)
                mark_plain(coll, "trunk_%s_%d" % (form, k), (*q, z0), form=form, r=round(w * 1.05, 3))
                k += 1


def mark_plain(coll, name, p, **props):
    ob = bpy.data.objects.new("MARK_" + name, None)
    ob.location = p
    for k, v in props.items():
        ob[k] = v
    coll.objects.link(ob)




# ============================================================================ 场地
STAIR = dict(y0=-39.4, n=18, tread=.31, rise=.1685, d0=2.35, d1=3.55)                 # 西岸南头下沟的石阶：顺着坡往 +Y 下，d 是离沟心多远
LAND = (-40.75, -39.4)                                                               # 石阶顶上的平台
trick = lambda y: xc(y) + .35 * np.sin(np.asarray(y, float) * .21) + .20 * np.sin(np.asarray(y, float) * .5)     # 浅流的中线
S_END = STAIR["y0"] + (STAIR["n"] - 1) * STAIR["tread"]
FOOT = S_END + 1.45                                                                  # 石阶脚下的小平台到这里为止：从这儿往沟心走出去
STALLS = [(-24.6, "だんご", "#2F7D5B"), (-18.0, "やきいも", "#C23B30"), (-7.4, "くだもの", "#2F7D5B"), (4.4, "手しごと", "#E9E2D0"), (11.4, "ほうとう", "#B9402F")]
PARASOLS = [(-12.7, 11.4), (-1.5, 11.2), (16.6, 11.4)]
LAMPS = [(-1, 7.0 * k) for k in range(-6, 7) if abs(7.0 * k) < 43] + [(1, 7.0 * k + 3.5) for k in range(-6, 6)]
RED = ["#C23A2B", "#D24A2C", "#B02E2A", "#DD6A31", "#E48A3C", "#9E2A29", "#C95530", "#E3A94C", "#D0402B", "#D9A03C"]


def stair_z(y):
    k = np.clip(np.floor((np.asarray(y, float) - STAIR["y0"]) / STAIR["tread"]), 0, STAIR["n"] - 1)
    return .04 - STAIR["rise"] * (k + 1)


def px(u, y):
    """场地横坐标：离沟心 u 米，靠近场地外沿时弯度收掉。"""
    u = np.asarray(u, float)
    return u + xc(y) * (1 - ss(10, 14.6, np.abs(u)))


def ground_z(u, y, cut=True):
    """u 离沟心（东正西负）。"""
    u, y = np.broadcast_arrays(np.asarray(u, float), np.asarray(y, float))
    d = np.abs(u)
    x = px(u, y)
    e = np.minimum(HX - d, HY - np.abs(y))
    trod = ss(6.2, 6.9, d) * (1 - ss(9.3, 10.0, d))
    top = .05 + .045 * nz(x, y, .35, 61) * (1 - trod) + .012 * nz(x, y, .9, 62) - .02 * trod + .05 * ss(4.75, 5.3, d) * (1 - ss(5.9, 6.6, d))
    top = top * ss(0, 2.2, e)
    inside = (y > Y0) & (y < Y1)
    q = np.abs(x - trick(y))
    b = bank(d) + .07 * nz(x * 1.0 + 3, y, .55, 63) * ss(1.4, 2.4, d) * (1 - ss(4.0, 4.7, d))
    k, dep = channel(y)
    b = np.where(d < FLAT + .3, np.minimum(b, -2.96) - (dep - 2.96 - wl(y)) * (1 - ss(.16, .90, q / k)) + .02 * nz(x, y, 1.3, 64), b)
    z = np.where(inside & (d < RIM), b, top)
    if cut:
        s = inside & (u < 0) & (d > STAIR["d0"] - .02) & (d < STAIR["d1"] + .04) & (y >= LAND[0] - .001) & (y < S_END + .001)
        z = np.where(s, np.where(y < STAIR["y0"], -.22, stair_z(y) - .26), z)
        z = np.where((u < 0) & (d > STAIR["d0"] - .02) & (d < RIM + .01) & (y >= LAND[0] - .001) & (y < LAND[1] + .001), -.22, z)
        s = (u < 0) & (d > .62) & (d < STAIR["d1"] + .04) & (y >= S_END - .001) & (y < FOOT + .001)
        z = np.where(s, np.minimum(z, -2.985), z)
    return z


def g_at(x, y):
    """场地坐标 (x, y) 处的地面高。"""
    u = x - xc(y)
    for _ in range(2):
        u = x - xc(y) * (1 - ss(10, 14.6, np.abs(u)))
    return float(ground_z(u, y, False))


def dens(x, y, z):
    """落叶厚薄，和 LITTER 里的式子一致（只给检查图）。"""
    u = x - xc(y)
    d = np.abs(u)
    ends = np.maximum(ss(-42.4, -44.0, y), ss(43.4, 45.0, y))
    trod = ss(6.3, 7.0, d) * (1 - ss(9.2, 10.1, d))
    n1 = np.clip(.5 + .8 * nz(x, y, .83, 65) + .4 * nz(x, y, 3.1, 66), 0, 1)
    return .93 * (1 - trod) + .46 * trod - .12 * ss(9.8, 13.5, d) - .34 * ends - .30 * (1 - ss(.30, .75, np.abs(x - trick(y)))) * (z < -2.5) - n1 * .62


def ground(coll, others):
    a = Asm("GROUND_momiji", 1641)
    half = [0, .14, .28, .42, .56, .72, .92, 1.12, 1.35, 1.85, 2.33, 2.95, 3.57, 3.70, 4.15, 4.50, 4.75, 5.0, 5.5, 6.2, 6.9, 7.8, 8.7, 9.6, 10.4, 11.4, 12.6, 13.8, 14.5, 15.0]
    U = np.r_[-np.array(half[:0:-1]), half]
    keep = [LAND[0], STAIR["y0"], S_END, FOOT]
    rows = []
    for a0, a1, m in ((-HY, Y0, 7), (Y0, Y1, 176), (Y1, HY, 6)):
        r_ = np.linspace(a0, a1, m)
        if a0 == Y0:
            r_[0], r_[-1] = Y0 + 1e-4, Y1 - 1e-4                                       # 石墙那条线上，沟里、沟外各一排点
            for k in keep:
                r_[np.abs(r_ - k).argmin()] = k
            r_ = np.sort(np.r_[r_, S_END - .02, FOOT + .02, LAND[0] - .02])
        rows.append(r_)
    n = len(U)
    for i, r_ in enumerate(rows):
        X_, Y_ = np.meshgrid(U, r_)
        x = px(X_, Y_).ravel()
        y = np.clip(Y_.ravel(), -HY, HY)
        z = ground_z(X_, Y_).ravel()
        V = np.column_stack([x, y, z])
        F = np.array([(j * n + k, j * n + k + 1, (j + 1) * n + k + 1, (j + 1) * n + k) for j in range(len(r_) - 1) for k in range(n - 1)])
        N = BA.area_normals(V, F)
        u = X_.ravel()
        d = np.abs(u)
        n1, n2 = nz(x, y, .32, 67), nz(x, y, 1.1, 68)
        slope = mix("#6B5741", "#83694E", np.clip(.5 + n1 + .5 * n2, 0, 1))
        slope = mix(slope, "#6E7045", .5 * np.clip(.35 + 1.2 * n1, 0, 1))
        bed = mix("#6F675A", "#8A8170", np.clip(.5 + 1.2 * n2, 0, 1))
        path = mix("#9C8868", "#B09C7B", np.clip(.5 + n1 + .4 * n2, 0, 1))
        lawn = mix("#6E6A3E", "#7F7A48", np.clip(.5 + n1, 0, 1))
        road = mix("#8F877A", "#A1998A", np.clip(.5 + n1 + .4 * n2, 0, 1))
        c = mix(slope, bed, 1 - ss(1.2, 1.9, d))
        c = mix(c, slope * 1.05, ss(4.4, 5.0, d))
        c = mix(c, path, ss(6.1, 6.9, d) * (1 - ss(9.4, 10.2, d)))
        c = mix(c, lawn, ss(9.6, 10.6, d))
        c = mix(c, "#4E463B", .55 * (1 - ss(.35, .62, np.abs(x - trick(y)))) * (z < -2.5))        # 水边湿的泥
        c = mix(c, road, np.maximum(ss(-42.6, -43.6, y), ss(43.6, 44.6, y)))
        fu = np.abs(u[F].mean(1))
        fy = y[F].mean(1)
        lawn_f = (fu > 10.4) & (np.abs(fy) < 42.6) & ((u[F].mean(1) < 0) | (fy > 19) | (fy < -28.5))         # 草坪：网页会在上面长真草（材质名里带 Lawn）
        for mat, m in (("litter", ~lawn_f), ("lawn", lawn_f)):
            if not m.any():
                continue
            f = F[m]
            q, inv = np.unique(f, return_inverse=True)
            a.paint(K.Piece(V[q], [tuple(int(k) for k in t) for t in inv.reshape(-1, 4)], None, V[f.ravel()][:, :2]), c[q], mat, smooth=True, nrm=N[q], occ=.8)
    ob = a.close(coll, occ=1.3, others=others)
    return W.walkable(ob)


def water(coll):
    """五段水面，一段一个高度。uv =（离中线几米, 沿沟的 y）；occ 存白沫多少，maples.js 的溪水材质按它画。网面比水宽，边上由河床自己切出来。"""
    ends = [Y1 + 1.4] + [q for q, h in FALLS] + [Y0 - 1.4]
    for i, (y1, y0) in enumerate(zip(ends[:-1], ends[1:])):
        z = float(wl((y0 + y1) / 2))
        last = i == len(ends) - 2
        ys = np.linspace(y1 - (.09 if i else 0), y0 + (0 if last else .12), max(4, int((y1 - y0) / .34)))
        dz = np.zeros(len(ys))
        if not last:                                                               # 水舌：翻过石坎落到下一段
            h = FALLS[i][1]
            ys, dz = np.r_[ys, y0 + .05, y0 - .01, y0 - .055, y0 - .08], np.r_[dz, -.006, -.25 * h, -.75 * h, -h - .012]
        U = np.linspace(-1, 1, 7)
        half = .78 * channel(ys)[0]
        c = trick(ys)
        n, m = len(ys), len(U)
        V = np.array([(c[j] + u * half[j], ys[j], dz[j]) for j in range(n) for u in U])
        F = [(j * m + k, (j + 1) * m + k, (j + 1) * m + k + 1, j * m + k + 1) for j in range(n - 1) for k in range(m - 1)]
        uv = np.array([(V[t][0] - c[t // m], V[t][1]) for f in F for t in f])
        a = Asm("WATER_nashigawa%d" % i, 1645)
        a.paint(K.Piece(V, F, None, uv), np.tile(K.srgb("#7FA7AE"), (len(V), 1)), "brook", smooth=True, nrm=np.tile(UP, (len(V), 1)))
        ob = a.close(coll, occ=0)
        me = ob.data                                                               # 装配器收尾时会重算 occ，所以等它写完再填白沫
        yy = np.array([v.co.y for v in me.vertices])
        foam = sum(np.where(yy < q, np.exp(-np.abs(q - yy) / .60), np.exp(-np.abs(yy - q) / .12)) for q, h in FALLS)
        if me.attributes.get("occ"):
            me.attributes.remove(me.attributes["occ"])
        me.attributes.new("occ", "FLOAT", "POINT").data.foreach_set("value", np.clip(foam, 0, 1).astype(np.float32))
        ob.location = (0, 0, z)
        ob["tint"], ob["flow_x"], ob["flow_y"], ob["pool"] = "#7FA7AE", 0.0, -.3, "梨川"


def brook(coll):
    """溪里的东西：跌水的石坎、河床卵石、水草、贴着石头的白沫。"""
    a = Asm("BROOK_momiji", 1646)
    r = a.rng
    foam = []
    DARK = ["#6E6A62", "#7C776C", "#5F5E5A", "#857F72"]
    for q, h in FALLS:                                                           # 石坎：一排扁石横在水里，中间留出过水的豁口
        k = float(channel(q)[0])
        for u, w, up in ((-1.0, .50, .10), (-.62, .34, .03), (-.22, .36, -.055), (.16, .36, -.050), (.56, .34, .02), (.94, .50, .12)):
            W.stone_at(a, float(trick(q)) + u * .62 * k, q + .04 + r.normal(0, .03), float(wl(q + 1)) + up - .24, (w * .72 * k, .34, .24), wl=float(wl(q + 1)), moss=.2, base=DARK[int(r.integers(4))], yaw=r.normal(0, .15), near=.3)
        for i in range(5):
            x, y = float(trick(q - .4)) + r.uniform(-.5, .5), q - r.uniform(.25, .7)
            W.stone_at(a, x, y, float(wl(q - 1)) - .07, r.uniform(.14, .22), wl=float(wl(q - 1)), moss=.1, base=DARK[i % 4], near=.6)
            foam.append((x, y, .11))
    for i in range(230):                                                         # 河床、水边的卵石
        y = r.uniform(Y0 + .4, Y1 - .4)
        u = r.normal(0, .42)
        x = float(trick(y)) + u
        z = g_at(x, y)
        w = r.uniform(.05, .13)
        p = K.lathe([(w * .66, -.4 * w), (w * .62, .10 * w), (w * .34, .32 * w), (.002, .37 * w)], 7, r, .08)      # 只做露出来的上半颗
        p.V[:, 0] *= r.uniform(1.1, 1.5)
        a.put(p.turn(0, 0, r.uniform(0, 3)).move(x, y, z), "rock", ["#A79F90", "#8B8E8C", "#B9AE99", "#7B8488", "#96836F", "#C4BCAC"][int(r.integers(6))], .06, smooth=True, occ=.3)
    for i in range(64):                                                          # 水里冒头的石头
        y = r.uniform(Y0 + .8, Y1 - .8)
        x = float(trick(y)) + (1 if i % 2 else -1) * r.uniform(.24, .74)
        w, z = r.uniform(.14, .34), float(wl(y))
        W.stone_at(a, x, y, z - .10, w, wl=z, moss=.25, near=.6)
        if abs(x - float(trick(y))) < .56:
            foam.append((x, y, w * .56))
    V, F, uv = [], [], []
    for x, y, q in foam:                                                         # 白沫：绕石头一圈，顺水拖出一条尾巴
        n = 14
        b, z = len(V), float(wl(y)) + .007
        for j in range(n + 1):
            t = TAU * j / n - pi / 2
            for k in (0, 1):
                e = q * (.86 if k == 0 else 1.28)
                tail = (1.9 if k else 1.05) if sin(t) < -.2 else 1.0
                V.append((x + e * cos(t) * (1.0 if sin(t) > -.2 else .82), y + e * sin(t) * tail, z))
                if j < n and k == 0:
                    F.append((b + 2 * j, b + 2 * j + 1, b + 2 * j + 3, b + 2 * j + 2))
    U_ = np.array([(i % 2, (i % 30) // 2 / 2.0) for i in range(len(V))], float)
    a.paint(K.Piece(np.array(V), F, None, np.array([U_[t] for f in F for t in f])), np.tile(K.srgb("#EEF4F2"), (len(V), 1)), "foam", nrm=np.tile(UP, (len(V), 1)), occ=0)
    P, D, L, C = [], [], [], []                                                 # 水草：一束束顺着水流的长叶，贴在水面下
    for i in range(46):
        y = r.uniform(Y0 + 2, Y1 - 1)
        if min(abs(y - q + .3) for q, h in FALLS) < .8:
            continue
        x = float(trick(y)) + r.uniform(-.34, .34)
        c = K.srgb(["#4C7A36", "#5E8F3E", "#3E6A34", "#77A048"][int(r.integers(4))])
        for j in range(16):
            P.append((x + r.normal(0, .035), y + r.normal(0, .05), float(wl(y)) - r.uniform(.012, .045)))
            D.append((r.normal(0, .13), -1, r.uniform(-.02, .02)))
            L.append(r.uniform(.22, .52)), C.append(c * r.normal(1, .1))
    BA.leaves(a, np.array(P), np.array(D), np.array(L), .017, np.array(C), nrm=np.tile(UP, (len(P), 1)), sway=.012)
    return a.close(coll, occ=.5)


def culvert(a, pv, coll, y, s):
    """沟头的石墙和涵洞。s=1 朝 +Y，−1 朝 −Y。"""
    r = a.rng
    with a.at((float(xc(y)), y, 0), yaw=pi if s > 0 else 0), pv.at((float(xc(y)), y, 0), yaw=pi if s > 0 else 0):
        hw, zs = 1.15, -2.25
        top = lambda u: zs + .78 * np.sqrt(np.maximum(0, 1 - (np.asarray(u) / hw) ** 2))
        col = ["#8E887B", "#9A9486", "#827C70", "#A39C8C", "#77736A"]
        SH.stones(a, r, SH.rubble(r, -5.25, 5.25, -3.80, -.02, (.66, .40), holes=[(-hw - .12, hw + .12, -3.9, zs + .55)]), col=col, depth=.11, bevel=.035, lean=True, moss=lambda u, v: .55 * float(ss(-1.2, -3.0, v)) + .12)
        SH.panel(a, r, -5.3, 5.3, -3.85, -.02, "#4E4B42", "rock", step=.6, holes=[(-hw, hw, -3.9, zs + .62)])
        for i in range(11):                                                       # 拱券：一圈楔石
            t0, t1 = pi * i / 11, pi * (i + 1) / 11
            q = [(hw * cos(t), zs + .78 * sin(t)) for t in (t0, t1)] + [((hw + .30) * cos(t), zs + 1.10 * sin(t)) for t in (t1, t0)]
            c = np.mean(q, 0)
            q = [tuple(c + (np.array(p) - c) * .955) for p in q]
            V = [(u, -.17, v) for u, v in q] + [(u, .06, v) for u, v in q]
            a.put(K.Piece(V, SH.orient(V, [(0, 1, 2, 3)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]), [.5] + [.2] * 4).box_uv(r), "rock", col[i % 5], .05)
        for e in SIDES:                                                           # 拱脚的立石
            a.put(W.stub(r, .30, .30, 1.55, .03).move(e * (hw + .15), -.03, zs - .765), "rock", col[1], .05)
        tn = np.linspace(0, pi, 9)                                               # 洞身，进去两米多就全黑
        ring = [(hw * 1.02, -3.80)] + [(hw * 1.02 * cos(t), zs + .80 * sin(t)) for t in tn] + [(-hw * 1.02, -3.80)]
        m = len(ring)
        V = [(u, yy, v) for yy in (-.02, 1.2, 2.6) for u, v in ring]
        F = [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(2) for k in range(m - 1)] + [tuple(2 * m + k for k in range(m)), (0, m - 1, 2 * m - 1, m), (m, 2 * m - 1, 3 * m - 1, 2 * m)]
        kk = np.repeat([.50, .16, .03], m)
        p = K.Piece(V, F).box_uv(r)
        a.paint(p, K.srgb("#6E6A60") * kk[:, None], "rock", occ=.3)
        for e in SIDES:
            solid(a, coll, "culvert", (e * 3.2, .30, -1.6), (4.1, .7, 3.3))
        solid(a, coll, "culvert", (0, .35, -.72), (2.5, .7, 1.5))
        solid(a, coll, "culvert", (0, 2.4, -2.4), (2.6, .4, 2.0))
        # 压顶石和一道矮铁栏
        u = -5.3
        while u < 5.2:
            w = min(r.uniform(.8, 1.25), 5.3 - u)
            pv.put(W.stub(r, w - .015, .52, .24, .04, .010).move(u + w / 2, .06, .06), "step", ["#A9A496", "#B4AFA0", "#9C978A"][int(r.integers(3))], .04)
            u += w
        iron(a, coll, [(-5.2, .10), (5.2, .10)], lambda x, yy: .17, .78, "headrail")
        for u in (-3.6, 3.4):                                                     # 泄水管
            a.put(K.lathe([(.055, 0), (.055, .20), (.038, .20), (.038, .02)], 9).turn(pi / 2, 0, 0).move(u, -.08, -1.35 + .2 * (u > 0)), "iron", "#6E6A63", .05)


def iron(a, coll, P, zf, h, tag, step=1.9, gaps=()):
    """黑铁管栏：立柱带底盘，上下两道横管，柱顶小圆头。"""
    r = a.rng
    Q = BA.resample(np.asarray(P, float), step, False)
    z = [float(zf(*q)) for q in Q]
    c = ["#2E2D2C", "#353331", "#292827"]
    for i, q in enumerate(Q):
        a.put(K.tube([(*q, z[i] - .10), (*q, z[i] + h + .03)], .026, 7, caps=False), "iron", c[i % 3], .04, smooth=True)
        a.put(K.lathe([(.034, 0), (.036, .03), (.020, .055), (.002, .062)], 7).move(q[0], q[1], z[i] + h + .02), "iron", c[1], .03, smooth=True)
        a.put(K.lathe([(.075, -.02), (.072, .014), (.030, .022)], 8).move(q[0], q[1], z[i]), "iron", "#3A3835", .03)
    for i in range(len(Q) - 1):
        p, q = A3(*Q[i], z[i]), A3(*Q[i + 1], z[i + 1])
        for v, R_ in ((h - .02, .021), (h * .52, .015)):
            a.put(K.tube([p + UP * v, q + UP * v], R_, 6, caps=False), "iron", c[i % 3], .04, smooth=True)
        m = (p + q) / 2
        solid(a, coll, tag, (m[0], m[1], m[2] + (h + .12) / 2), (float(np.linalg.norm((q - p)[:2])) + .04, .10, h + .22), math.atan2(q[1] - p[1], q[0] - p[0]))


def ropes(a, coll, P, zf, tag, h=.78, step=1.95):
    """木桩绳栏：桩头削尖抹圆，粗麻绳穿过去、微微垂着。"""
    r = a.rng
    Q = BA.resample(np.asarray(P, float), step, False)
    z = [float(zf(*q)) for q in Q]
    for i, q in enumerate(Q):
        t = r.normal(0, .012, 2)
        H = h + r.uniform(.02, .08)
        a.put(K.tube([(q[0], q[1], z[i] - .3), (q[0] + t[0] * .5, q[1] + t[1] * .5, z[i] + H * .5), (q[0] + t[0], q[1] + t[1], z[i] + H - .02), (q[0] + t[0], q[1] + t[1], z[i] + H + .012)], [.066, .063, .060, .040], 8, r, .03), "bark", W.LOG[int(r.integers(4))], .05, smooth=True)
        for v in (h - .10, h * .48):                                             # 绳子在桩上缠一圈
            a.put(K.lathe([(.068, -.022), (.078, 0), (.068, .022)], 8).move(q[0] + t[0], q[1] + t[1], z[i] + v), "straw", "#B49C72", .04, smooth=True)
    for i in range(len(Q) - 1):
        p, q = A3(*Q[i], z[i]), A3(*Q[i + 1], z[i + 1])
        for v, sag in ((h - .10, .085), (h * .48, .06)):
            t = np.linspace(0, 1, 7)
            a.put(K.tube((p + UP * v) * (1 - t[:, None]) + (q + UP * v) * t[:, None] - np.outer(4 * t * (1 - t) * sag * r.uniform(.7, 1.3), UP), .017, 5, caps=False), "straw", ["#BFA87C", "#B09A70"][i % 2], .04, smooth=True)
        m = (p + q) / 2
        solid(a, coll, tag, (m[0], m[1], m[2] + (h + .16) / 2), (float(np.linalg.norm((q - p)[:2])) + .04, .12, h + .24), math.atan2(q[1] - p[1], q[0] - p[0]))


def runs(y0, y1, holes):
    """一段栏杆让开桥头、石阶口。"""
    out, y = [], y0
    for a_, b_ in sorted(holes):
        if a_ > y:
            out.append((y, a_))
        y = max(y, b_)
    return out + [(y, y1)] if y < y1 else out


def works(coll):
    a, pv = Asm("WORKS_momiji", 1651), Asm("PAVE_momiji", 1652)
    r = pv.rng = a.rng
    for y, s in ((Y0, 1), (Y1, -1)):
        culvert(a, pv, coll, y, s)
    # ---- 桥
    for k, y in enumerate(BRIDGE):
        c = float(xc(y))
        W.arch_bridge(a, coll, (c - 5.55, y), (c + 5.55, y), 2.0, .34, z0=.09, tag="bridge%d" % k, h=.92)
        zf = lambda x: .34 * math.sin(pi * np.clip((x + 5.55) / 11.1, 0, 1)) ** 1.15
        for e in (-.32, .32):                                                    # 桥底再加两根通长的梁
            a.put(K.tube([(c + x, y + e, zf(x) - .06) for x in np.linspace(-5.3, 5.3, 9)], .11, 7, r, .02), "bark", "#7A6149", .04, smooth=True)
        for x in (-2.35, 2.35):                                                  # 沟里两排木架
            zb = float(bank(abs(x)))
            for e in (-.78, .78):
                a.put(K.tube([(c + x * 1.04, y + e * 1.18, zb - .4), (c + x, y + e, zf(x) - .22)], [.105, .092], 8, r, .03), "bark", W.LOG[(k + int(e > 0)) % 4], .05, smooth=True)
            a.put(K.tube([(c + x, y - 1.08, zf(x) - .26), (c + x, y + 1.08, zf(x) - .26)], .10, 7, r, .02), "bark", "#7F654C", .04, smooth=True)
            for e in SIDES:
                a.put(K.tube([(c + x * 1.03, y - e * .84, zb + .25), (c + x * 1.005, y + e * .80, zf(x) - .55)], .050, 6, r, .02), "bark", W.LOG[1], .05, smooth=True)
            solid(a, coll, "trestle", (c + x, y, (zb + zf(x)) / 2 - .2), (.22, 1.9, zf(x) - zb))
        for e in SIDES:                                                          # 桥头踏石和望柱
            pv.put(W.stub(r, .62, 2.3, .22, .04, .012).move(c + e * 5.72, y, .025), "step", "#A7A294", .03)
            for q in SIDES:
                a.put(K.tube([(c + e * 5.45, y + q * 1.02, -.2), (c + e * 5.45, y + q * 1.02, 1.18)], [.095, .088], 8, r, .02), "bark", W.LOG[0], .04, smooth=True)
                a.put(K.lathe([(.105, 0), (.11, .035), (.07, .10), (.002, .12)], 8).move(c + e * 5.45, y + q * 1.02, 1.17), "iron", "#4B4742", .03, smooth=True)
    # ---- 沟边的栏杆：西岸木桩绳栏，东岸黑铁栏
    line = lambda u, y0, y1: [(float(xc(y)) + u, y) for y in np.linspace(y0, y1, max(2, int((y1 - y0) / 2)))]
    gz = lambda x, y: g_at(x, y)
    for y0, y1 in runs(Y0 + .25, Y1 - .25, [(b - 1.12, b + 1.12) for b in BRIDGE] + [(LAND[0] - .1, LAND[1] + .1)]):
        ropes(a, coll, line(-5.02, y0, y1), gz, "rope")
    for y0, y1 in runs(Y0 + .25, Y1 - .25, [(b - 1.12, b + 1.12) for b in BRIDGE]):
        iron(a, coll, line(5.02, y0, y1), gz, .80, "ironrail")
    # ---- 下沟的石阶
    st, d0, d1 = STAIR, STAIR["d0"], STAIR["d1"]
    for i in range(st["n"]):
        y = st["y0"] + (i + .5) * st["tread"]
        z = .04 - st["rise"] * (i + 1)
        c = float(xc(y)) - (d0 + d1) / 2
        if i < st["n"] - 1 or True:
            m = 2 if i % 3 else 1
            e = np.r_[-(d1 - d0) / 2, [r.uniform(-.2, .2)] * (m - 1), (d1 - d0) / 2]
            for p, q in zip(e[:-1], e[1:]):
                pv.put(W.stub(r, q - p - .012, st["tread"] + .05, .24, .025, .007).move(c + (p + q) / 2, y + .02, z - .12), "step", ["#A39D8E", "#AFA999", "#959082"][int(r.integers(3))], .05)
    ys = np.linspace(st["y0"], S_END + .18, 14)
    prof = lambda s: stair_z(st["y0"] + np.asarray(s)) + .02
    BA.rubble(a, r, np.column_stack([xc(ys) - d0 + .02, ys]), -3.12, lambda s: prof(s) - .03, (.46, .30), 0.0, .10, moss=.4, out=-1)
    up_ = lambda s: np.asarray(bank(d1 + .10)) + .06 + 0 * np.asarray(s)
    k = int(np.ceil((.04 - float(up_(0))) / st["rise"]))                          # 从这一级起，坡比石阶高，靠坡一侧砌挡墙
    yy = np.linspace(st["y0"] + (k - 1) * st["tread"], FOOT + .02, 10)
    BA.rubble(a, r, np.column_stack([xc(yy) - d1 - .02, yy]), lambda s: stair_z(yy[0] + np.asarray(s)) - .10, up_, (.40, .26), 0.0, .07, moss=.4, out=-1)
    q = np.linspace(d1 + .10, FLAT + .05, 6)                                      # 小平台北头：顺着坡势收下去的端墙
    BA.rubble(a, r, np.column_stack([float(xc(FOOT)) - q, np.full(6, FOOT)]), -3.10, lambda s: bank(d1 + .10 - np.asarray(s)) + .05, (.42, .28), 0.0, .08, moss=.35, out=-1)
    for x0, x1, y0, y1 in ((-d1, -2.62, S_END + .22, S_END + .82), (-2.60, -1.72, S_END + .16, S_END + .84), (-d1 + .02, -2.50, S_END + .84, FOOT - .06), (-2.48, -1.58, S_END + .86, FOOT - .10), (-1.68, -1.05, S_END + .22, S_END + .80), (-1.52, -.98, S_END + .88, FOOT - .2)):
        pv.put(W.stub(r, x1 - x0, y1 - y0, .16, .03, .012).move(float(xc(S_END)) + (x0 + x1) / 2, (y0 + y1) / 2, -2.995), "step", ["#A39D8E", "#AFA999", "#959082"][int(r.integers(3))], .05)
    c = float(xc(LAND[0]))
    BA.rubble(a, r, np.array([(c - d0 + .02, LAND[0]), (c - d0 + .02, LAND[1])]), -3.05, -.02, (.50, .32), 0.0, .10, moss=.35, out=-1)
    BA.rubble(a, r, np.array([(c - RIM, LAND[0]), (c - d0, LAND[0])]), -3.05, -.02, (.50, .32), 0.0, .10, moss=.35, out=-1)
    BA.rubble(a, r, np.array([(c - d1 - .02, LAND[1] + .02), (c - RIM, LAND[1] + .02)]), -1.4, -.02, (.45, .30), 0.0, .08, moss=.35, out=-1)
    e = np.linspace(-5.05, -d0 - .02, 4)
    for i in range(3):
        for y0, y1 in ((LAND[0] - .06, -40.05), (-40.05, LAND[1])):
            pv.put(W.stub(r, e[i + 1] - e[i] - .015, y1 - y0 - .015, .26, .03, .006).move(c + (e[i] + e[i + 1]) / 2, (y0 + y1) / 2, -.075), "step", ["#A39D8E", "#AFA999", "#959082"][(i + int(y0 > -40.2)) % 3], .04)
    iron(a, coll, [(c - d0 - .05, LAND[0] + .02), (c - RIM + .1, LAND[0] + .02)], lambda x, y: .05, .80, "landrail", 1.3)
    iron(a, coll, [(c - d0 - .06, LAND[0] + .02), (c - d0 - .06, LAND[1] - .05)], lambda x, y: .05, .80, "landrail", 1.3)
    for i in range(0, st["n"] - 1, 4):                                           # 石阶外侧的扶手
        p, q = (st["y0"] + (j + .1) * st["tread"] for j in (i, min(i + 4, st["n"] - 1)))
        P = [A3(float(xc(v)) - d0 - .07, v, float(stair_z(v + .02))) for v in (p, q)]
        a.put(K.tube([P[0] - UP * .05, P[0] + UP * .82], .022, 6, caps=False), "iron", "#2E2D2C", .03, smooth=True)
        a.put(K.tube([P[0] + UP * .80, P[1] + UP * .80], .020, 6, caps=False), "iron", "#32302E", .03, smooth=True)
        if i + 4 >= st["n"] - 1:
            a.put(K.tube([P[1] - UP * .05, P[1] + UP * .82], .022, 6, caps=False), "iron", "#2E2D2C", .03, smooth=True)
        m = (P[0] + P[1]) / 2
        solid(a, coll, "stairrail", (m[0], m[1], m[2] + .45), (.08, abs(q - p), .95))
    # ---- 老石砌：坡脚一溜旧护脚石，一两层，缺一段有一段，上面多半被落叶埋着
    STONE = ["#8F8574", "#837A6B", "#9A9080", "#8B7C69", "#7B766C"]
    for u in SIDES:
        y = Y0 + .7
        while y < Y1 - .6:
            w = r.uniform(.30, .78)
            y += w * r.uniform(.86, 1.25)
            gone = float(nz(y, u * 7.0, .13, 71)) + r.normal(0, .20)
            if gone < -.02 or (u < 0 and LAND[0] - .4 < y < FOOT + .3) or min(abs(y - b) for b in BRIDGE) < .7:
                continue
            for k in range(2 if gone > .22 else 1):
                d = 1.46 + .30 * k + r.normal(0, .09)
                h = w * r.uniform(.50, .80)
                W.stone_at(a, float(xc(y)) + u * (d + .06), y + .4 * k * w, float(bank(d)) - h * .42, (w, w * r.uniform(.62, .85), h), moss=.05, base=STONE[int(r.integers(5))], yaw=pi / 2 + r.normal(0, .5), lean=tuple(r.normal(0, .10, 2)), near=.52)
    # ---- 沟口、沟底的散石
    for i in range(74):
        s = 1 if i % 2 else -1
        y = r.uniform(Y0 + 1, Y1 - 1)
        if min(abs(y - b) for b in BRIDGE) < 1.4 or (s < 0 and LAND[0] - .5 < y < FOOT):
            continue
        W.stone_at(a, float(xc(y)) + s * r.uniform(4.50, 4.80), y, -.24 + r.uniform(-.05, .02), r.uniform(.24, .44), moss=.5, near=.7)
    for d, dy, w in ((1.55, -.10, .62), (2.0, -.22, .50), (1.25, .10, .40), (2.28, -.05, .36)):          # 石阶脚边压着坡脚断面的几块
        W.stone_at(a, float(xc(S_END)) - d, S_END + dy, float(bank(d)) - .34, (w, w * .8, w * .85), moss=.15, near=.5)
    # ---- 地灯
    for s, y in LAMPS:
        x, y = lamp_at(s, y)
        z = g_at(x, y)
        a.put(K.tube([(x, y, z - .1), (x, y, z + 1.02)], .024, 7, caps=False), "iron", "#262524", .02, smooth=True)
        a.put(K.lathe([(.085, -.02), (.08, .02), (.03, .03)], 8).move(x, y, z), "iron", "#2E2C2A", .02)
        with a.at((x, y, z + 1.10), R=K.rot(0, s * .52, 0)):                       # 灯头朝斜上方的树冠
            a.put(K.lathe([(.002, -.11), (.055, -.10), (.075, .02), (.092, .10), (.092, .13), (.080, .13), (.078, .112)], 10), "iron", "#262524", .02, smooth=True)
            a.put(K.Piece([(.079 * cos(t), .079 * sin(t), .114) for t in np.arange(10) * TAU / 10], [tuple(range(10))]).box_uv(), "lamp", "#FFF1CF", 0)
        solid(a, coll, "lamp", (x, y, z + .6), (.12, .12, 1.3))
        if (int(round(y / 3.5)) // 2) % 2 == 0:
            mark(a, coll, "lantern", (x, y, z + 1.5), 0, reach=8.0)
    furniture(a, pv, coll)
    ob = a.close(coll, occ=.8)
    pave = W.walkable(pv.close(coll, occ=.7, others=[ob]))
    return ob, pave


def furniture(a, pv, coll):
    """牌子、长凳、垃圾箱、车挡、自行车、井盖、路边沟。"""
    r = a.rng
    gz = lambda x, y: max(0.0, g_at(x, y))
    # 入口的大木牌：两根带皮原木、厚板、小屋檐
    with a.at((-9.9, -44.6, 0), yaw=.42):
        for s in SIDES:
            a.put(K.tube([(s * 1.02, .05, -.4), (s * 1.0, .05, 2.18)], [.115, .10], 9, r, .04), "bark", W.LOG[0], .04, smooth=True)
        PG.bar(a, r, (-1.0, -.02, 1.30), (1.0, -.02, 1.30), .07, .86, ["#8C6B4C"], "wood", bevel=.015, segs=3, up=(0, 0, 1))
        words(a, "もみじ回廊", (0, 1.44), .31, "#F6EFDC", y=-.075)
        words(a, "MOMIJI CORRIDOR", (0, 1.16), .085, "#EBDFC4", y=-.075)
        words(a, "河口湖北岸 梨川", (0, 1.00), .085, "#EBDFC4", y=-.075)
        for y0, y1, z0, z1 in ((-.42, .05, 2.12, 2.36), (.52, .05, 2.12, 2.36)):
            for i in range(8):
                x0, x1 = -1.3 + 2.6 * i / 8, -1.3 + 2.6 * (i + 1) / 8
                V = [(x0 + .01, y0, z0), (x1 - .01, y0, z0), (x1 - .01, y1, z1), (x0 + .01, y1, z1)]
                V += [(p[0], p[1], p[2] - .035) for p in V]
                a.put(K.Piece(V, SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])).box_uv(r), "wood", ["#7A5F48", "#6B523E"][i % 2], .06)
        PG.bar(a, r, (-1.36, .05, 2.37), (1.36, .05, 2.37), .12, .07, ["#5F4936"], "wood", bevel=.012)
        solid(a, coll, "board", (0, 0, 1.1), (2.3, .26, 2.3))
    # 导览图：铁架上一块画着沟、桥、小摊的板
    with a.at((6.9, -45.4, 0), yaw=-.35):
        for s in SIDES:
            a.put(K.tube([(s * .62, .02, -.2), (s * .62, .02, 1.62)], .028, 7, caps=False), "iron", "#4A4B46", .02, smooth=True)
        PG.bar(a, r, (-.70, -.01, 1.14), (.70, -.01, 1.14), .05, .92, ["#6B5442"], "wood", bevel=.012)
        a.b(-.64, .64, -.050, -.040, .74, 1.54, "#EFE6CF", "tone", skip="k", j=0)
        q = np.linspace(-.56, .56, 15)
        path_ = np.column_stack([q, 1.14 + .05 * np.sin(q * 5)])
        for w, c in ((.17, "#C9B48C"), (.075, "#8FB7C4")):
            P = np.vstack([path_ + [0, w], (path_ - [0, w])[::-1]])
            a.put(K.Piece(np.column_stack([P[:, 0], np.full(len(P), -.053 - (w < .1) * .002), P[:, 1]]), [(k, k + 1, len(P) - 2 - k, len(P) - 1 - k) for k in range(14)]).box_uv(), "tone", c, 0)
        for i in range(26):
            t, e = r.uniform(-.55, .55), (1 if i % 2 else -1) * r.uniform(.12, .25)
            z = 1.14 + .05 * math.sin(t * 5) + e
            k = np.arange(7) * TAU / 7
            a.put(K.Piece(np.column_stack([t + .028 * np.cos(k), np.full(7, -.057), z + .028 * np.sin(k)]), [tuple(range(7))]).box_uv(), "tone", RED[int(r.integers(10))], 0)
        words(a, "もみじ回廊 案内図", (0, 1.47), .07, y=-.058)
        words(a, "現在地", (-.50, .82), .05, "#C23A2B", y=-.058)
        solid(a, coll, "map", (0, 0, .85), (1.45, .14, 1.75))
    W.signpost(a, coll, 6.55, -28.4, gz(6.55, -28.4), [("もみじ茶屋", 1), ("湖畔", -1)], pi / 2, 2.15)
    W.signpost(a, coll, -6.5, 25.6, gz(-6.5, 25.6), [("湖畔", -1), ("入口", 1)], -pi / 2, 2.15)
    # 长凳朝着沟
    for x, y, yaw in ((-9.95, -21.5, pi / 2), (-9.95, -7.5, pi / 2), (-9.95, 6.0, pi / 2), (-9.95, 17.0, pi / 2), (-9.95, 32.5, pi / 2), (9.95, 28.5, -pi / 2), (9.95, 36.0, -pi / 2), (9.95, -36.0, -pi / 2)):
        W.bench(a, coll, x, y, gz(x, y), yaw, 1.75)
    # 垃圾箱：两只一组，木格外壳
    for x, y, yaw in ((9.9, 8.0, -pi / 2), (-9.9, -30.6, pi / 2)):
        with a.at((x, y, gz(x, y)), yaw=yaw):
            for k, (c, t) in enumerate((("#5C7F55", "もえる"), ("#5A7C96", "びん・缶"))):
                u = -.31 + .62 * k
                a.b(u - .25, u + .25, -.20, .20, .06, .82, "#6E5A47", "wood", skip="b")
                for j in range(6):
                    v = u - .235 + .094 * j
                    a.b(v - .034, v + .034, -.222, -.20, .08, .78, "#8F745A", "wood", skip="k")
                a.b(u - .27, u + .27, -.23, .22, .82, .87, c, "glaze", skip="")
                a.b(u - .12, u + .12, -.236, -.229, .70, .77, "#EFE9DA", "tone", skip="k", j=0)
                words(a, t, (u, .735), .052, y=-.240)
            solid(a, coll, "bin", (0, 0, .45), (1.15, .46, .92))
    # 南头路口：车挡、井盖、雨水箅子、自行车
    for x in (-4.4, -2.2, 0, 2.2, 4.4):
        a.put(K.lathe([(.085, -.1), (.085, .62), (.07, .70), (.002, .74)], 10).move(x, -47.2, 0), "step", "#B9B3A4", .03, smooth=True)
        a.put(K.lathe([(.088, .50), (.088, .57)], 10).move(x, -47.2, 0), "iron", "#C24432", .02, smooth=True)
        solid(a, coll, "bollard", (x, -47.2, .35), (.18, .18, .8))
    for x, y in ((1.6, -44.9), (-2.9, 45.9)):
        t = np.arange(18) * TAU / 18
        pv.put(K.lathe([(.36, -.03), (.36, .016), (.31, .020), (.30, .012), (.002, .012)], 18).move(x, y, .045), "iron", "#6B675F", .03)
        for k in range(5):
            pv.put(T.box(x - .24 + .12 * k - .02, x - .24 + .12 * k + .02, y - .20, y + .20, .055, .064, "b", .2, r), "iron", "#7A766D", .03)
    for x, y in ((9.75, -43.4), (-9.6, 44.2)):
        for k in range(7):
            pv.put(T.box(x - .30, x + .30, y - .21 + .065 * k, y - .18 + .065 * k, .0, .05, "b", .2, r), "iron", "#5E5B55", .03)
        for e in SIDES:
            pv.put(T.box(x + e * .33 - .03, x + e * .33 + .03, y - .24, y + .24, .0, .055, "b", .3, r), "step", "#A19B8D", .03)
    for i, (x, yaw, c) in enumerate(((11.0, .10, "#4F7F86"), (11.75, .02, "#B5533F"), (12.6, .14, "#7C8A5A"))):
        cycle(a, x, -45.6, gz(x, -45.6), yaw, c)
    solid(a, coll, "bikes", (11.8, -45.6, .5), (2.2, 1.7, 1.0))


FLAGS = ((-6.6, -44.0, .2), (5.6, -44.2, -.2), (10.2, -28.0, -pi / 2), (10.2, -14.8, -pi / 2), (10.2, .9, -pi / 2), (10.2, 14.4, -pi / 2), (-10.0, -13.6, pi / 2), (-10.0, 11.4, pi / 2), (-6.4, 44.6, pi - .2))


def flags(coll):
    """红叶祭的旗子只在秋天挂：页面 sights.js 按季节显示 BED_ 开头的物体，BED_kochia 是秋天，冬天是 BED_bare（空着的旗座）；春夏的 BED_tulip、BED_lavender 在 momiji2 包里。"""
    a, b = Asm("BED_kochia", 1655), Asm("BED_bare", 1656)
    for i, (x, y, yaw) in enumerate(FLAGS):
        z = max(0.0, g_at(x, y))
        for q in (a, b):
            with q.at((x, y, z), yaw=yaw):
                q.put(K.lathe([(.16, -.03), (.155, .03), (.05, .06), (.03, .16), (.018, .16)], 10), "iron", "#6E6C66", .03, smooth=True)
        with a.at((x, y, z), yaw=yaw):
            a.put(K.tube([(0, 0, .02), (0, 0, 2.55)], .013, 6, caps=False), "iron", "#D9D6CC", 0, smooth=True)
            a.put(K.tube([(-.02, 0, 2.46), (.50, 0, 2.46)], .009, 5), "iron", "#D9D6CC", 0)
            p = K.sheet(lambda u, v: np.stack([.02 + .46 * u, .03 * np.sin(u * 5 + v * 4 + i) * u, 2.45 - 1.75 * v], 1), 3, 7, .46, 1.75, flip=True)
            a.put(p, "cloth", ["#C8402F", "#E07A2E", "#B9302C"][i % 3], .02, smooth=True, occ=.2)
            for k, ch in enumerate("もみじまつり"):
                words(a, ch, (.25, 2.24 - .265 * k), .22, "#FBF3E0", "tone", y=-.045)
    b.close(coll, occ=0)
    a.close(coll, occ=0)


def cycle(a, x, y, z, yaw, col):
    """停在路口的自行车（简）。车头朝 −Y。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        with a.at(R=K.rot(0, .09, 0)):
            Rl = .33
            for cy in (-.53, .50):
                g = np.linspace(0, TAU, 17)
                a.put(K.tube(np.stack([0 * g, cy + Rl * np.cos(g), Rl + Rl * np.sin(g)], 1), .019, 5, caps=False, up=(1, 0, 0)), "iron", "#2F2E2E", 0, smooth=True)
                a.put(K.lathe([(.028, -.04), (.028, .04), (.001, .042)], 6).turn(0, pi / 2, 0).move(0, cy, Rl), "iron", "#A9ACA8", 0, smooth=True)
                for i in range(8):
                    t = i * TAU / 8 + .2
                    a.put(K.tube([(0, cy, Rl), (0, cy + (Rl - .02) * cos(t), Rl + (Rl - .02) * sin(t))], .0035, 3, caps=False), "iron", "#C6C8C4", 0)
            H, S_, BB, RW = A3(0, -.36, .82), A3(0, .17, .58), A3(0, .07, .29), A3(0, .50, Rl)
            for P, q in (([H, (0, -.18, .50), BB], .021), ([BB, S_, (0, .20, .78)], .017), ([S_, RW], .010), ([BB, RW], .011), ([(0, -.32, .98), H, (0, -.45, .56), (0, -.53, Rl)], .015)):
                a.put(K.tube(P, q, 6), "glaze", col, .02, smooth=True)
            a.put(K.tube([(-.27, -.12, 1.0), (-.24, -.24, 1.01), (0, -.33, .98), (.24, -.24, 1.01), (.27, -.12, 1.0)], .011, 5), "iron", "#B9BCB8", 0, smooth=True)
            a.put(K.stone(r, .15, .26, .07, n=2, corner=.36, rough=.004, cuts=0, wear=0, skew=.01).move(0, .22, .80), "cloth", "#4A3A32", 0, smooth=True)
            for u0, u1, v0, v1 in ((-.17, .17, -.72, -.70), (-.17, .17, -.44, -.42), (-.18, -.16, -.72, -.42), (.16, .18, -.72, -.42)):
                a.b(u0, u1, v0, v1, .76, .97, "#C9BE9E", "straw", skip="")
            a.b(-.17, .17, -.71, -.43, .755, .765, "#B5AA8A", "straw", skip="")


def potato(a, x, y, z, L, e, yaw, col):
    """一只番薯：中间鼓、两头尖，微微弯。"""
    t = np.linspace(-1, 1, 7)
    P = np.column_stack([L * t, .16 * L * np.sin(t * 2 + yaw * 7), .06 * L * np.cos(t * 3)]) @ np.array(K.rot(0, 0, yaw)).T + [x, y, z]
    a.put(K.tube(P, e * np.sqrt(np.clip(1.015 - np.abs(t) ** 2.4, .02, 1)), 7), "glaze", col, .07, smooth=True, occ=.3)


def heap(a, x, y, z, w, d, h, cols, kind="ball", q=.042, wood="#B8946A"):
    """木筐里堆着的果子，一颗一颗摆。kind：ball 圆果、potato 番薯、grape 一串串葡萄。"""
    r = a.rng
    a.b(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + .015, "#8E6E4C", "wood", skip="b")
    for s in SIDES:
        a.b(x - w / 2, x + w / 2, y + s * d / 2 - .008, y + s * d / 2 + .008, z, z + h * (.62 if s < 0 else .9), wood, "wood", skip="b")
        a.b(x + s * w / 2 - .008, x + s * w / 2 + .008, y - d / 2, y + d / 2, z, z + h * .75, wood, "wood", skip="b")
    m, n = max(2, round((w - .04) / (q * 2.05))), max(2, round((d - .04) / (q * 2.05)))
    if kind == "potato":
        for k in range(int(w * d * 95)):
            u, v = x + r.uniform(-w / 2 + .09, w / 2 - .09), y + r.uniform(-d / 2 + .06, d / 2 - .06)
            potato(a, u, v, z + h * (.45 + .55 * (k / (w * d * 95))) + r.uniform(0, .02), r.uniform(.075, .10), r.uniform(.028, .038), r.normal(0, .5), cols[int(r.integers(len(cols)))])
        return
    if kind == "grape":
        for i in range(3):
            for j in range(2):
                u, v = x + (i - 1) * w * .29, y + (j - .5) * d * .42
                c = cols[(i + j) % len(cols)]
                for k in range(15):
                    t, g = k * 2.4, .055 * math.sqrt((k + .5) / 15)
                    a.put(ball(.0165, 5, 4).move(u + g * cos(t), v + 1.25 * g * sin(t), z + h * .72 + .030 * (1 - (g / .055) ** 2)), "glaze", c, .10, smooth=True, occ=.25)
                BT.tube(a, [(u, v + .03, z + h * .8), (u + .01, v + .06, z + h * .8 + .05)], .004, "#6E5A3C", "wood", 4)
        return
    for lay in range(2):
        for i in range(m - lay):
            for j in range(n - lay):
                u, v = x + (i - (m - lay - 1) / 2) * q * 2.05, y + (j - (n - lay - 1) / 2) * q * 2.05
                e = q * r.uniform(.92, 1.06)
                p = (u + r.normal(0, .003), v + r.normal(0, .003), z + .015 + h * .30 + q + lay * q * 1.45)
                a.put(ball(e, 8, 4, .92).move(*p), "glaze", cols[int(r.integers(len(cols)))], .07, smooth=True, occ=.3 if lay else .55)
                if lay:
                    BT.turned(a, [(.012, 0), (.006, .004), (.002, .016)], p[0], p[1], p[2] + e * .84, "#5E5A32", "wood", 4, 0)


def worktop(a, coll, x0, x1, y0, y1, h=.74):
    """摊子里头靠后的操作台：台面、四条腿、底下一层搁板。"""
    a.b(x0, x1, y0, y1, h - .035, h, "#B08E66", "wood", skip="")
    a.b(x0 + .04, x1 - .04, y0 + .04, y1 - .04, .16, .185, "#97795A", "wood", skip="")
    for x in (x0 + .04, x1 - .08):
        for y in (y0 + .03, y1 - .07):
            a.b(x, x + .04, y, y + .04, -.03, h - .035, "#8A6A4C", "wood", skip="tb")
    solid(a, coll, "worktop", ((x0 + x1) / 2, (y0 + y1) / 2, h / 2), (x1 - x0, y1 - y0, h))


def stall(coll, i, y, name, col):
    """东岸的小摊：四脚棚，朝沟（−X）开。棚布一条条、绷在骨架上起褶，檐口波浪；拉绳和地钉；柜台、货、价目木牌、串灯；里头一张操作台，背幕后面堆着箱子、水桶、煤气罐。"""
    a = Asm("STALL_%d" % i, 1660 + i)
    r = a.rng
    x0 = float(xc(y)) * .4 + 12.15
    z0 = g_at(x0, y)
    pale = col == "#E9E2D0"
    with a.at((x0, y, z0), yaw=-pi / 2):                                            # 局部 −Y 朝沟
        w, d, h = 1.62, 1.18, 2.18
        for sx in SIDES:
            for sy in SIDES:
                a.b(sx * w - .02, sx * w + .02, sy * d - .02, sy * d + .02, -.1, h, "#BFC1BC", "iron", skip="tb")
                a.b(sx * w - .10, sx * w + .10, sy * d - .10, sy * d + .10, -.02, .03, "#8E8B84", "iron")
                a.put(W.stub(r, .26, .26, .16, .02).move(sx * (w + .02), sy * (d + .17), .07), "step", "#B0AA9B", .04)      # 压脚的水泥块
                BT.tube(a, [(sx * w, sy * d, .55), (sx * (w + .02), sy * (d + .17), .16)], .007, "#D9CDB0", "straw", 5, False)
                for v in (h - .10, h - .16):                                      # 棚布用绳子绑在柱头
                    BT.turned(a, [(.030, -.010), (.038, 0), (.030, .010)], sx * w, sy * d, v, "#E3D8BC", "straw", 7)
                BT.tube(a, [(sx * w, sy * d, h - .55), (sx * (w - .42), sy * d, h - .03)], .010, "#A9ACA8", "iron", 5, False)      # 柱头的斜撑
                BT.tube(a, [(sx * w, sy * d, h - .02), (0, 0, h + .70)], .012, "#A9ACA8", "iron", 5, False)      # 棚顶的四根斜骨
        a.put(K.tube([(0, 0, h + .30), (0, 0, h + .74)], .018, 6), "iron", "#A9ACA8", 0, smooth=True)
        for sx in SIDES:                                                          # 后面两角拉绳，地钉
            q = (sx * (w + .50), d + .62, .02)
            BT.rope(a, (sx * w, d, h - .06), q, .007, "#E3D8BC")
            BT.tube(a, [(q[0] - sx * .02, q[1] - .02, -.12), (q[0] + sx * .02, q[1] + .03, .13)], .012, "#8E8B84", "iron", 5)
            solid(a, coll, "peg", (sx * (w + .44), d + .54, .25), (.18, .20, .5))
        for p, q in (((-w, -d), (w, -d)), ((w, -d), (w, d)), ((w, d), (-w, d)), ((-w, d), (-w, -d))):
            a.put(K.tube([(*p, h - .02), (*q, h - .02)], .016, 5, caps=False), "iron", "#BFC1BC", .02)
        # 顶：四坡，布绷在骨架上：中间塌、檐边起一道道细褶，往尖上收
        top, W_, D_ = h + .78, w + .20, d + .22
        c2 = "#F1EADA" if not pale else "#C9B089"
        for k in range(4):
            L, M = (W_, D_) if k % 2 == 0 else (D_, W_)
            with a.at(yaw=k * pi / 2):
                n, m, g = 6, 7, 5
                for j in range(n):                                               # 一幅幅布，深浅相间
                    e0, e1 = -L + 2 * L * j / n, -L + 2 * L * (j + 1) / n
                    P, C = [], []
                    for v in np.linspace(0, 1, m):
                        for t in np.linspace(0, 1, g):
                            e = e0 + (e1 - e0) * t
                            fold = .5 + .5 * math.sin(e * 13 + k * 1.7 + 1.2 * math.sin(e * 5 + k))
                            s = .055 * math.sin(pi * v) * (1 - (abs(e) / L) ** 2) + .030 * fold * (1 - v) ** 1.5 * min(1, v * 9) + .014 * math.sin(pi * t) * (1 - v)
                            P.append((e * (1 - v), -M * (1 - v), h + .02 + (top - h) * v ** 1.12 - s))
                            C.append(1.08 - .26 * fold * (1 - v) - .10 * (t in (0, 1)))
                    F = [(q * g + u, q * g + u + 1, q * g + g + u + 1, q * g + g + u) for q in range(m - 1) for u in range(g - 1)]
                    a.put(K.Piece(P, F).box_uv(r), "cloth", col if (j + k) % 2 == 0 or not pale else c2, .03, smooth=True, k=np.array(C), occ=.3)
                    P = [(e0, -M - .005, h + .03), ((e0 + e1) / 2, -M - .010, h + .03), (e1, -M - .005, h + .03)]
                    for t in np.linspace(1, 0, 7):                               # 檐口的波浪边：半圆的牙子
                        P.append((e0 + (e1 - e0) * t, -M - .012 - .016 * math.sin(pi * t), h - .13 - .11 * math.sin(pi * t) ** .7))
                    a.put(K.Piece(P, [tuple(range(9, -1, -1))]).box_uv(r), "cloth", col if j % 2 == 0 else c2, .03, sway=np.array([0, 0, 0] + [.012, .016, .020, .022, .020, .016, .012]), occ=.3)
        a.put(K.lathe([(.05, 0), (.055, .05), (.002, .09)], 7).move(0, 0, top - .02), "iron", "#BFC1BC", .02)
        # 招牌、背幕
        a.b(-w + .12, w - .12, -d - .275, -d - .25, h - .02, h + .36, "#7A5F48", "wood", skip="")
        a.b(-w + .17, w - .17, -d - .283, -d - .274, h + .03, h + .31, "#F2E8D2" if not pale else "#7E4E35", "paper", skip="k", j=0)
        words(a, name, (0, h + .165), .24, "#8E2B22" if not pale else "#F6EFDC", y=-d - .288)
        for sx in SIDES:                                                          # 招牌两头的小枫叶
            t = np.arange(12)
            q = np.array([1.0, .42, .92, .40, .72, .26, .16, .26, .72, .40, .92, .42]) * .085
            e = np.array([0, .33, .70, 1.05, 1.45, 2.35, pi, -2.35, -1.45, -1.05, -.70, -.33]) + pi / 2
            a.put(K.Piece(np.column_stack([sx * (w - .42) + q * np.cos(e), np.full(12, -d - .288), h + .165 + q * np.sin(e)]), [tuple(t)]).box_uv(), "tone", "#C9502E" if not pale else "#E3A94C", 0, occ=0)
        for k, (u0, u1) in enumerate(((-w, -w / 3), (-w / 3, w / 3), (w / 3, w))):
            fn = lambda u, v, u0=u0, u1=u1: np.stack([u0 + (u1 - u0) * u, d + .012 + .020 * np.sin(u * 17 + k * 2 + .6 * np.sin(v * 5)) * (1 - .55 * v) + .010 * np.sin(v * 9 + u * 6), .10 + (h - .12) * v], 1)
            p = K.sheet(fn, 12, 6, u1 - u0, h, flip=False)
            a.put(p, "cloth", "#F2E8D2" if k == 1 else c2 if not pale else "#E6D9BA", .02, smooth=True, k=.90 + .16 * np.sin((p.V[:, 0] - u0) / (u1 - u0) * 17 + k * 2), sway=.015 * np.clip(1 - p.V[:, 2] / h, 0, 1), occ=.3)
        for u in np.linspace(-w + .08, w - .08, 9):                               # 背幕的绳扣
            BT.turned(a, [(.020, -.008), (.028, 0), (.020, .008)], u, d, h - .02, "#E3D8BC", "straw", 6)
        # 柜台
        a.b(-w + .06, w - .06, -d + .02, -d + .66, .80, .84, "#A9835C", "wood", skip="")
        for sx in SIDES:
            a.b(sx * (w - .14) - .03, sx * (w - .14) + .03, -d + .10, -d + .58, .0, .80, "#8A6A4C", "wood", skip="tb")
        a.b(-w + .12, w - .12, -d + .14, -d + .58, .34, .36, "#97795A", "wood", skip="")      # 柜台底下的搁板：纸箱、备用的袋子
        for u, t in ((-1.05, "包材"), (-.45, None), (.50, "紙コップ"), (1.10, None)):
            BT.carton(a, u, -d + .37, .36, pi, .40, .30, .26, t)
        BT.crate(a, -.75, -d + .36, .0, 0, ["#D9A33E", "#C2553F", "#4E86A6"][i % 3])
        BT.carton(a, .10, -d + .36, .0, pi, .46, .34, .28)
        g = 9
        for k in range(g):
            u0, u1 = -w + .05 + (2 * w - .10) * k / g, -w + .05 + (2 * w - .10) * (k + 1) / g
            p = K.sheet(lambda u, v, u0=u0, u1=u1, k=k: np.stack([u0 + (u1 - u0) * u, -d - .005 - .018 * np.sin(u * pi) * (1 - .5 * v), .10 + .735 * v], 1), 2, 2, u1 - u0, .74)
            a.put(p, "cloth", ["#B5392C", "#2F6F52", "#8E5A34", "#3E5E86", "#7E3A2C"][i], .02, smooth=True, k=np.tile([.80, 1.06, .80], 3), sway=np.repeat([.012, .006, 0], 3), occ=.3)
        words(a, name, (0, .47), .30, "#F6EFDC", y=-d - .040, gap=1.5)               # 柜台布上印的大字
        for v in (.735, .205):
            a.b(-w + .08, w - .08, -d - .038, -d - .034, v - .008, v + .008, "#F6EFDC", "tone", skip="k", j=0)
        solid(a, coll, "stall", (0, -d + .34, .45), (2 * w, .72, .95))
        solid(a, coll, "stall", (0, d + .03, 1.0), (2 * w, .10, 2.1))
        for sx in SIDES:
            solid(a, coll, "stallpost", (sx * w, -d, 1.0), (.10, .10, 2.2))
        GOODS[i](a, r, w, d, coll)
        # 背幕后面：备货的纸箱、周转箱、水桶、煤气罐、盖着布的一堆
        yb = d + .42
        BT.carton(a, -1.20, yb, -.03, .06, .48, .36, .34, ["だんご粉", "さつまいも", "りんご", "工芸品", "かぼちゃ"][i])
        BT.carton(a, -1.16, yb + .01, .31, -.10, .42, .32, .26, open_=True)
        BT.crate(a, -.62, yb, -.03, .04, ["#4E86A6", "#D9A33E", "#5C7F55"][i % 3], fill="#5E8A5A" if i % 2 else "#C9702E")
        BT.bucket(a, -.16, yb + .02, -.03, ["#4E86A6", "#C2553F"][i % 2])
        BT.bucket(a, .16, yb - .05, -.03, "#8FA0A4", water=False, r_=.13, h=.24)
        BT.gas(a, .62, yb, -.03, .3)
        if i in (0, 1, 4):
            BT.gas(a, .98, yb + .02, -.03, -.5, "#7E8A86")
        else:
            BT.sack(a, 1.00, yb, -.03, .15, text="米" if i == 2 else None)
        solid(a, coll, "backstock", (-.62, yb, .28), (1.70, .46, .62))
        solid(a, coll, "backstock", (.72, yb, .40), (.95, .42, .85))
        # 灯：柜台上方三只大泡，檐下一串小灯
        for k in (-.95, .0, .95):
            a.put(K.tube([(k, -d + .10, h - .03), (k, -d + .10, h - .22)], .005, 4, caps=False), "iron", "#2E2C2A", 0)
            a.put(K.lathe([(.018, .05), (.040, .015), (.044, -.02), (.026, -.055), (.002, -.062)][::-1], 8).move(k, -d + .10, h - .26), "lamp", "#FFF3D2", 0, smooth=True)
        T4 = ["#FFE9BE", "#FFD08A", "#FFF3D2"]
        BT.strings(a, ((-w - .16, -d - .20, h - .02), (w + .16, -d - .20, h - .02)), 13, .07, tint=T4)
        for sx in SIDES:
            BT.strings(a, ((sx * (w + .16), -d - .18, h - .02), (sx * (w + .16), d + .16, h - .02)), 8, .09, tint=T4)
        W.paperlamp(a, coll, w + .02, -d - .16, h - .52, .13, .34, "#C8402F" if not pale else "#F3E6C8", None, lit=5.5)
        W.paperlamp(a, coll, -w - .02, -d - .16, h - .52, .13, .34, "#F3E6C8", None, lit=5.5)
        BT.nobori(a, -w - .52, -d - .02, -.02, 0, name, ["#2F7D5B", "#B9402F", "#C9702E", "#3E5E86", "#8E2B22"][i], seed=i)
        solid(a, coll, "nobori", (-w - .52, -d - .02, .6), (.34, .28, 1.3))
        H_ = [tuple(a.world(q)) for q in ((-w - .2, -d - .22, h + .06), (w + .2, -d - .22, h + .06), (w + .2, d + .22, h + .06), (-w - .2, d + .22, h + .06), (0, 0, h + .74))]
        W.walkmesh(coll, "tent", [(H_[k], H_[(k + 1) % 4], H_[4]) for k in range(4)])                    # 棚顶是布，页面量屋顶时不认，这里直接给可站面
    return a.close(coll, occ=.7)


def keepers(coll):
    """摊主：m5_fuji.py 只从 momiji 包里读站人的点，所以不跟着小摊放进 momiji2。"""
    t = Asm("TMP", 1697)
    for y, *_ in STALLS:
        x0 = float(xc(y)) * .4 + 12.15
        with t.at((x0, y, g_at(x0, y)), yaw=-pi / 2):
            mark(t, coll, "folk", (0, .05, .02), 0, role="keeper", pose="idle")


def tag_(a, u, y, z, text, w=.22):
    """价签：斜立的小纸牌。"""
    a.put(K.Piece([(u - w / 2, y - .01, z), (u + w / 2, y - .01, z), (u + w / 2, y + .03, z + .11), (u - w / 2, y + .03, z + .11)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "paper", "#F6EFDC", 0, occ=.2)
    with a.at((u, y - .013, z), R=K.rot(-.35, 0, 0)):
        words(a, text, (0, .058), .052, "#A5382B", y=-.004)


ball = BT.ball


def g_dango(a, r, w, d, coll):
    y = -d + .34
    a.b(-1.40, .10, y - .20, y + .20, .84, 1.00, "#3A3734", "iron", skip="b")
    a.b(-1.36, .06, y - .16, y + .16, .985, 1.004, "#5A2A1E", "iron", skip="b")
    for k in range(40):                                                          # 炭：灰里透红
        a.put(K.stone(r, .06, .05, .04, n=1, corner=.2, rough=.08, cuts=0, wear=0, skew=.1).move(r.uniform(-1.32, .02), y + r.uniform(-.13, .13), 1.004), "ember" if k % 3 == 0 else "rock", "#C2532A" if k % 3 == 0 else "#4A4440", .06)
    for k in range(13):                                                          # 炭火上一排三色团子
        u = -1.30 + k * .105
        a.put(K.tube([(u, y - .30, 1.045), (u, y + .14, 1.045)], .006, 4), "wood", "#D9C08E", 0)
        for j, c in enumerate(("#E8D7B0", "#C98B45", "#B5713A") if k % 3 else ("#E9A9B4", "#F3EEDD", "#93B36A")):
            a.put(ball(.034).move(u, y - .10 + .075 * j, 1.052), "glaze", c, .04, smooth=True)
            if k % 3:                                                            # 酱汁：上面一层油亮的褐
                a.put(ball(.024, 7, 4).move(u, y - .10 + .075 * j, 1.066), "glaze", "#8A4A1E", .04, smooth=True)
    for k in range(3):
        a.put(K.lathe([(.05, 0), (.14, .012), (.15, .03), (.13, .022), (.002, .014)], 12).move(.38 + .36 * k, y - .02, .845), "glaze", ["#6E8E92", "#EFE8D8", "#8A5A44"][k], .02, smooth=True)
        for j in range(4):
            a.put(ball(.036).move(.38 + .36 * k + .055 * cos(j * 1.6), y - .02 + .055 * sin(j * 1.6), .895), "glaze", ["#E8D7B0", "#C98B45", "#93B36A"][k], .04, smooth=True)
    BT.pot(a, 1.32, y + .12, .84, .14, .17, "#3D3833", soup="#F1EAD6")            # 甘酒锅
    BT.ladle(a, (1.30, y + .10, 1.00), (1.44, y + .02, 1.26))
    BT.pot(a, .30, y + .25, .84, .065, .09, "#7A4632", soup="#4A2414")
    BT.tube(a, [(.30, y + .25, .90), (.38, y + .20, 1.05)], .008, "#D9BE94", "wood", 5)
    BT.cups(a, .72, y + .24, .84, 3)
    BT.tray(a, 1.38, -d + .12, .84)
    tag_(a, -.70, -d + .02, .84, "だんご 三百円", .40)
    tag_(a, .72, -d + .02, .84, "あまざけ", .28)
    # 操作台：蒸笼、灶上的锅、调料、碗、纸袋
    worktop(a, coll, -1.42, 1.02, .66, 1.08)
    BT.steamer(a, -1.12, .87, .74, .17, 3, lid=False)
    BT.steamer(a, -.76, .90, .74, .13, 2, fill="#F0C9CE")
    BT.stove(a, -.32, .87, .74)
    BT.pot(a, -.32, .87, .865, .14, .15, soup="#5A2C18")
    BT.ladle(a, (-.30, .87, .99), (-.17, .80, 1.25))
    BT.sauces(a, .02, .80, .74, 5, .078)
    BT.bowls(a, .10, .98, .74, 2, .065)
    BT.bags(a, .56, .78, .74, 6)
    BT.papers(a, .82, .88, .74, 7, .24, .30)
    BT.sack(a, -1.05, .88, .185, .2, "#F1EADA", "粉", .34, .24, .40)
    BT.carton(a, -.45, .88, .185, 0, .46, .32, .28, "上新粉")
    BT.carton(a, .30, .88, .185, 0, .50, .32, .30)
    BT.slats(a, -.10, d - .035, 2.04, [("みたらし", "300"), ("よもぎ", "300"), ("ごま", "350"), ("三色", "350"), ("あまざけ", "250"), ("お茶", "150")])
    BT.cooler(a, 1.30, .84, -.02, -pi / 2)
    BT.chair(a, 1.22, .22, -.02, pi / 2, "#B5543C")


def g_imo(a, r, w, d, coll):
    y = -d + .34
    a.B(-1.20, -.36, y - .16, y + .54, -.03, .40, "#8E877A", "step", b=.02)      # 炉子坐在水泥墩上
    a.put(K.lathe([(.36, 0), (.40, .10), (.42, .42), (.40, .60), (.34, .64)], 16).move(-.78, y + .12, .84 - .45), "rock", "#8A7A68", .02, smooth=True)          # 石烤炉
    for v in (.52, .74, .98):
        BT.turned(a, [(.415, -.014), (.430, 0), (.415, .014)], -.78, y + .12, v, "#4A4644", "iron", 18)
    BT.turned(a, [(.06, 0), (.06, .02), (.002, .022)], -.78, y + .12, .39, "#2A2826", "iron", 8)
    a.put(K.lathe([(.35, .0), (.002, .0)], 16).move(-.78, y + .12, 1.00), "rock", "#4A4038", 0)
    for k in range(34):                                                          # 炉里的小石子
        t, q = k * 2.4, .33 * math.sqrt((k + .5) / 34)
        a.put(K.stone(r, .045, .04, .03, n=1, corner=.3, rough=.05, cuts=0, wear=0, skew=.1).move(-.78 + q * cos(t), y + .12 + q * sin(t), 1.008), "rock", ["#5A524A", "#6E655A"][k % 2], .06)
    for k in range(17):
        t = k * 2.4
        q = .29 * math.sqrt((k + .5) / 17)
        potato(a, -.78 + q * cos(t), y + .12 + q * sin(t), 1.045 + .02 * (k % 3), .10, .042, t + 1.2, ["#8E4A52", "#7E3E48", "#9A5A58"][k % 3])
    BT.tube(a, [(-1.05, y + .30, 1.06), (-1.30, y + .44, 1.20)], .009, "#B4B9B6", "iron", 5)
    for k in range(4):
        heap(a, .05 + .40 * k, y - .03, .84, .36, .34, .12, [("#8E4A52", "#9A5A58", "#7E3E48"), ("#C9A24E", "#D9B45E", "#B98E42")][k % 2], "potato")
    for k in range(3):                                                           # 装好袋的
        BT.openbag(a, .02 + .17 * k, y + .22, .84, fill=("#8E4A52", "#D9A33E"), yaw=.1 * k)
    BT.scale(a, .72, y + .20, .84)
    BT.tray(a, 1.38, y + .18, .84)
    BT.bags(a, 1.06, y + .14, .84, 5)
    tag_(a, -.72, -d + .02, .84, "石焼き芋", .30)
    tag_(a, .66, -d + .02, .84, "一本 四百円", .34)
    # 操作台：旧报纸、黄油和盐、备着的生番薯
    worktop(a, coll, -.30, 1.42, .66, 1.08)
    BT.papers(a, -.08, .88, .74, 12)
    BT.papers(a, .22, .86, .74, 5, .24, .30, "#D9B98C")
    for k in range(3):
        heap(a, .56 + .34 * k, .88, .74, .32, .34, .15, ("#8E4A52", "#9A5A58", "#7E3E48"), "potato")
    BT.bottle(a, 1.36, .74, .74, .03, .16, "#E9E0CC", "#5C7F55")
    BT.carton(a, .0, .88, .185, 0, .46, .32, .30, "紅はるか")
    BT.carton(a, .52, .88, .185, .05, .46, .32, .30, "安納芋")
    BT.sack(a, 1.05, .88, .185, .1, "#C9B384", "芋", .36, .24, .42)
    BT.logs(a, -.92, .86, -.02, 0, .84, 5, .36)
    solid(a, coll, "logs", (-.92, .86, .25), (.88, .40, .52))
    BT.slats(a, .20, d - .035, 2.04, [("紅はるか", "400"), ("安納芋", "450"), ("大学いも", "350"), ("バター", "50"), ("お茶", "150")])
    BT.chair(a, 1.24, .20, -.02, pi / 2, "#5C7F55")
    BT.extinguisher(a, -1.46, .66, -.02)


def g_fruit(a, r, w, d, coll):
    y = -d + .34
    for k, (c, t) in enumerate(((("#5B3A66", "#6E4A7C", "#4C3158"), "ぶどう"), (("#C9402F", "#D9553A", "#B5332A"), "りんご"), (("#E48A2E", "#EE9C3E", "#D97C28"), "柿"), (("#A9B45A", "#BCC46C", "#97A44E"), "洋なし"), (("#E48A2E", "#D97C28", "#EE9C3E"), "干し柿"))):
        with a.at((-1.25 + .62 * k, y + .01, .845), R=K.rot(.16, 0, 0)):              # 斜着摆，路上一眼看得见
            heap(a, 0, 0, .035, .54, .42, .11, c, "grape" if k == 0 else "ball", .046 if k != 4 else .034)
        a.b(-1.25 + .62 * k - .25, -1.25 + .62 * k + .25, y + .12, y + .16, .84, .895, "#97795A", "wood", skip="b")
        tag_(a, -1.25 + .62 * k, -d + .025, .84, t, .24)
    for k in range(11):                                                          # 檐下挂一串串干柿子
        u = -1.35 + .27 * k
        a.put(K.tube([(u, -d + .06, 2.12), (u, -d + .06, 1.62)], .004, 3, caps=False), "straw", "#C9B384", 0)
        for j in range(4):
            a.put(ball(.030, 7, 4).move(u + .012 * (-1) ** j, -d + .06, 1.98 - .11 * j), "glaze", ["#C9702E", "#B5602A", "#D9843A"][(k + j) % 3], .05, smooth=True)
            BT.turned(a, [(.018, 0), (.010, .008), (.002, .010)], u + .012 * (-1) ** j, -d + .06, 2.006 - .11 * j, "#6E7A3E", "plant", 5, 0)
    # 操作台：秤、鲜榨果汁、纸杯、果酱、装好的礼袋
    worktop(a, coll, -1.42, 1.02, .66, 1.08)
    BT.scale(a, -1.22, .86, .74)
    BT.turned(a, [(.10, 0), (.11, .02), (.11, .20), (.07, .24)], -.88, .88, .74, "#5C6162", "iron", 12)      # 榨汁机
    BT.turned(a, [(.075, .24), (.10, .28), (.10, .40), (.03, .42), (.002, .43)], -.88, .88, .74, "#DCE6E4", "glaze", 12)
    BT.cups(a, -.62, .80, .74, 3)
    for k in range(6):
        BT.bottle(a, -.30 + .085 * k, .94, .74, .034, .25, ["#C9702E", "#8E2F3A", "#D9B45E"][k % 3], "#F1EDE2", "#F6EFDC")
        BT.turned(a, [(.034, 0), (.038, .01), (.038, .07), (.030, .08), (.034, .082), (.034, .10), (.002, .104)], -.30 + .085 * k, .78, .74, ["#8E2F3A", "#C9702E", "#D9A33E"][k % 3], "glaze", 9)
    BT.bags(a, .34, .80, .74, 6, "#E9E2D0", "#C9702E")
    for k in range(3):
        BT.openbag(a, .56 + .15 * k, .80, .74, "#E9E2D0", fill=("#C9402F", "#E48A2E", "#A9B45A")[k:k + 1] * 2)
    for k in range(3):
        W.crate(a, -1.12 + .62 * k, .88, .185, .52, .36, .22, [("#C9402F", "#D9553A", "#B5332A"), ("#E48A2E", "#EE9C3E", "#D97C28"), ("#A9B45A", "#BCC46C", "#97A44E")][k], 12)
    BT.till(a, .80, .90, .74, pi)
    BT.slats(a, -.10, d - .035, 2.04, [("ぶどう", "800"), ("りんご", "200"), ("柿", "150"), ("洋なし", "300"), ("干し柿", "600"), ("ジュース", "350")])
    BT.cooler(a, 1.30, .84, -.02, -pi / 2, "#C2553F")
    BT.chair(a, 1.22, .20, -.02, pi / 2)
    # 摊子外头一只开着的冰桶：插着果汁瓶
    BT.cooler(a, w + .50, -d + .20, -.03, 0, "#4E86A6", .62, .40, .42, True)
    solid(a, coll, "cooler", (w + .50, -d + .20, .25), (.68, .46, .55))


def g_craft(a, r, w, d, coll):
    y = -d + .34
    for j, (zz, dy) in enumerate(((.84, -.14), (.98, .02), (1.12, .18))):          # 三级木架：木娃娃、枫叶书签、陶铃
        a.b(-1.45, 1.45, y + dy - .08, y + dy + .10, zz, zz + .02, "#C2A077", "wood", skip="k")
        if j:
            a.b(-1.45, 1.45, y + dy - .078, y + dy - .066, .84, zz, "#A5835C", "wood", skip="kt")
        n = 23 - j * 3
        for k in range(n):
            u = -1.38 + 2.76 * k / (n - 1)
            c = ["#C23A2B", "#E3A94C", "#4F6E86", "#93A45A", "#EFE3CB", "#8A5A5E"][(k * 5 + j) % 6]
            if (k + j) % 4 == 0:
                a.put(K.lathe([(.030, 0), (.034, .05), (.022, .075)], 8).move(u, y + dy, zz + .02), "glaze", c, .03, smooth=True)
                a.put(ball(.030, 8, 5).move(u, y + dy, zz + .118), "glaze", "#EFD9B8", .02, smooth=True)
                a.put(K.lathe([(.031, 0), (.020, .022), (.002, .028)], 8).move(u, y + dy, zz + .128), "glaze", "#3A2E2A", 0, smooth=True)
                for s in SIDES:
                    a.put(ball(.0045, 4, 3).move(u + s * .011, y + dy - .029, zz + .120), "glaze", "#2A2220", 0)
            elif (k + j) % 4 == 1:
                a.b(u - .045, u + .045, y + dy - .035, y + dy + .035, zz + .02, zz + .085, c, "paper", skip="b")
                a.b(u - .012, u + .012, y + dy - .037, y + dy + .037, zz + .02, zz + .087, "#F6F1E4", "paper", skip="bk", j=0)
            elif (k + j) % 4 == 2:
                a.put(K.lathe([(.034, 0), (.036, .03), (.016, .062), (.002, .066)], 8).move(u, y + dy, zz + .02), "glaze", c, .03, smooth=True)
                BT.turned(a, [(.006, .066), (.010, .074), (.002, .082)], u, y + dy, zz + .02, "#C23A2B", "cloth", 5, 0)
            else:                                                                # 立着的明信片、书签
                with a.at((u, y + dy, zz + .02), R=K.rot(-.22, 0, 0)):
                    a.b(-.030, .030, -.003, .003, 0, .10, "#F6F1E4", "paper", skip="b", j=0)
                    q = np.array([1.0, .42, .92, .40, .72, .26, .16, .26, .72, .40, .92, .42]) * .024
                    e = np.array([0, .33, .70, 1.05, 1.45, 2.35, pi, -2.35, -1.45, -1.05, -.70, -.33]) + pi / 2
                    a.put(K.Piece(np.column_stack([q * np.cos(e), np.full(12, -.006), .058 + q * np.sin(e)]), [tuple(range(12))]).box_uv(), "tone", RED[k % 10], 0, occ=0)
    BT.tray(a, 1.34, -d + .10, .84)
    tag_(a, -.8, -d + .02, .84, "木の人形", .28)
    tag_(a, .8, -d + .02, .84, "もみじ しおり", .46)
    # 背后整面货架；一侧挂着手巾
    BT.shelf(a, -1.42, .98, .74, 1.06, .0, 1.72, 5, 3)
    solid(a, coll, "shelf", (-.22, .90, .86), (2.42, .34, 1.72))
    BT.slats(a, 1.27, d - .035, 2.04, [("手ぬぐい", "900"), ("木の人形", "1200")])
    with a.at((-w + .06, 0, 0), yaw=pi / 2):
        BT.tube(a, [(-.42, 0, 2.02), (.66, 0, 2.02)], .010, "#8A6A4C", "wood", 6)
        for k, (c, q) in enumerate((("#3E5E86", "#F1EADA"), ("#F1EADA", "#C23A2B"), ("#C9702E", "#F6EFDC"))):
            BT.tenugui(a, -.38 + .35 * k, -.07 + .35 * k, 0, 2.02, .86, c, q, k)
    BT.till(a, 1.26, .84, .76, pi)
    a.b(1.08, 1.46, .66, 1.02, .0, .76, "#A9835C", "wood", skip="b")
    solid(a, coll, "tillbox", (1.27, .84, .4), (.40, .38, .8))
    BT.chair(a, 1.20, .18, -.02, pi / 2, "#7A5A8E")
    # 摊子外头一只转架：明信片和钥匙扣
    with a.at((w + .48, -d + .15, -.02)):
        BT.turned(a, [(.22, 0), (.21, .025), (.04, .05), (.02, .08)], 0, 0, 0, "#3A3C3E", "iron", 14)
        BT.tube(a, [(0, 0, .05), (0, 0, 1.52)], .014, "#B4B9B6")
        for s in range(4):
            with a.at(yaw=s * pi / 2 + .3):
                a.b(-.15, .15, -.155, -.145, .50, 1.46, "#D9D2C2", "glaze", skip="")
                for j in range(4):
                    for k in range(3):
                        if j < 3:
                            a.b(-.13 + .09 * k, -.055 + .09 * k, -.164, -.156, .58 + .23 * j, .73 + .23 * j, BT.GOODS[(j * 3 + k * 5 + s) % 10], "paper", skip="k", j=.03)
                        else:
                            a.put(ball(.018, 6, 4).move(-.09 + .09 * k, -.168, 1.34), "glaze", BT.GOODS[(k * 3 + s) % 10], .03, smooth=True)
        solid(a, coll, "spinner", (0, 0, .75), (.40, .40, 1.5))


def g_hoto(a, r, w, d, coll):
    y = -d + .34
    BT.turned(a, [(.24, 0), (.26, .02), (.26, .06), (.20, .07)], -.70, y + .10, .80, "#5C6162", "iron", 18)      # 锅底下的灶圈
    a.put(K.lathe([(.18, 0), (.33, .05), (.40, .18), (.42, .30), (.44, .32), (.41, .325), (.39, .26)], 18).move(-.70, y + .10, .86), "iron", "#35312E", .02, smooth=True)       # 大铁锅
    a.put(K.lathe([(.395, 0), (.002, .006)], 18).move(-.70, y + .10, 1.11), "glaze", "#D9B26A", 0, smooth=True)
    for k in range(26):                                                          # 南瓜、葱、香菇、宽面
        t = k * 2.4
        q = .35 * math.sqrt((k + .5) / 26)
        u, v = -.70 + q * cos(t), y + .10 + q * sin(t)
        if k % 4 == 1:
            a.put(K.tube([(u - .06, v, 1.118), (u, v + .02, 1.128), (u + .06, v - .01, 1.118)], .012, 4), "glaze", "#F0E2C0", .03, smooth=True)
        else:
            a.b(u - .03, u + .03, v - .02, v + .02, 1.110, 1.128, ["#E07A2E", "#F0E2C0", "#7E9A4E", "#8A5A3C"][k % 4], "glaze", skip="b")
    BT.ladle(a, (-.52, y + .12, 1.12), (-.34, y - .06, 1.46), "#C2A077")
    for k in range(8):
        u, v = .02 + .26 * (k % 4), y - .12 + .22 * (k // 4)
        a.put(K.lathe([(.045, 0), (.085, .03), (.10, .075), (.092, .072), (.002, .058)], 11).move(u, v, .845), "glaze", ["#7A3B2C", "#2F3E46"][k % 2], .03, smooth=True)
        if k in (1, 2, 5):                                                       # 三碗已经盛好
            a.put(K.lathe([(.090, 0), (.002, .004)], 11).move(u, v, .912), "glaze", "#D9B26A", 0, smooth=True)
            for j, c in enumerate(("#E07A2E", "#F0E2C0", "#7E9A4E")):
                a.put(ball(.020, 6, 4, ).move(u + .035 * cos(j * 2.1), v + .035 * sin(j * 2.1), .918), "glaze", c, .04, smooth=True)
    for u, c in ((1.12, "#6E4A32"), (1.24, "#4E6E5A")):                           # 筷筒、七味粉
        BT.turned(a, [(.038, 0), (.040, .01), (.040, .12), (.034, .12), (.034, .03)], u, y + .16, .84, c, "glaze", 10)
        for k in range(9):
            BT.tube(a, [(u + .02 * cos(k * 2.4), y + .16 + .02 * sin(k * 2.4), .87), (u + .032 * cos(k * 2.4), y + .16 + .032 * sin(k * 2.4), 1.06)], .004, "#D9BE94", "wood", 4)
    BT.sauces(a, 1.10, y - .04, .84, 3)
    BT.tray(a, 1.38, y - .20, .84)
    tag_(a, -.70, -d + .02, .84, "ほうとう", .28)
    tag_(a, .55, -d + .02, .84, "八百円", .22)
    mark(a, coll, "mist", (-.70, y + .10, 1.10), 0, r=.42)
    # 操作台：两眼灶、案板上的南瓜和葱、一摞摞碗、托盘
    worktop(a, coll, -1.42, 1.02, .66, 1.08)
    for u, q in ((-1.14, "#E9D9B0"), (-.64, None)):
        BT.stove(a, u, .88, .74)
        BT.pot(a, u, .88, .865, .17, .20, soup=q, lid=q is None)
    BT.ladle(a, (-1.10, .88, 1.04), (-.96, .80, 1.32))
    a.B(-.36, .10, .72, 1.02, .74, .765, "#E3CFA4", "wood", b=.008)
    BT.turned(a, [(.05, .0), (.11, .03), (.13, .08), (.10, .13), (.02, .14)], -.24, .90, .765, "#4F7A3C", "glaze", 12, .06)
    for k in range(4):
        a.put(K.lathe([(.07, 0), (.075, .012), (.002, .014)], 9).move(-.06 + .035 * k, .92 - .02 * k, .768 + .010 * k), "glaze", "#E9A23A", .04)
    for k in range(4):
        BT.tube(a, [(-.32, .75 + .012 * k, .776), (-.02, .755 + .012 * k, .776), (.09, .75 + .016 * k, .782)], .010, "#E9EFDC" if k % 2 else "#6E9A44", "glaze", 5)
    a.b(-.10, .06, .80, .83, .768, .772, "#C9CCC8", "iron", skip="b")
    BT.bowls(a, .24, .94, .74, 4, .078, tall=6)
    for k in range(5):
        a.B(.20, .58, .70, .84, .74 + .016 * k, .752 + .016 * k, ["#6E3A2C", "#7E4634"][k % 2], "wood", b=.004)
    BT.papers(a, .84, .78, .74, 6, .22, .18)
    BT.carton(a, -1.0, .88, .185, 0, .50, .32, .32, "ほうとう麺")
    for k in range(3):
        BT.turned(a, [(.05, .0), (.13, .04), (.15, .10), (.11, .17), (.02, .18)], -.38 + .31 * k, .88, .185, ["#4F7A3C", "#D9802E", "#5E8A44"][k], "glaze", 12, .06)
    BT.sack(a, .66, .88, .185, 0, "#E9E2D0", "味噌", .36, .24, .42)
    BT.slats(a, -.10, d - .035, 2.04, [("ほうとう", "800"), ("かぼちゃ", "900"), ("きのこ", "900"), ("おにぎり", "200"), ("豚汁", "400"), ("お茶", "150")])
    BT.cooler(a, 1.30, .84, -.02, -pi / 2)
    BT.chair(a, 1.22, .20, -.02, pi / 2, "#B5543C")
    BT.extinguisher(a, -1.46, .30, -.02)


GOODS = [g_dango, g_imo, g_fruit, g_craft, g_hoto]


def tea(coll):
    """小摊之间的野点席：红伞、铺红毡的床几。"""
    a = Asm("TEA_momiji", 1671)
    r = a.rng
    for i, (y, x) in enumerate(PARASOLS):
        z = g_at(x, y)
        n = len(BA.CAPS), len(BA.COL) if hasattr(BA, "COL") else 0
        BA.parasol(a, x, y, z, 1.42, 2.62)
        solid(a, coll, "parasol", (x, y, z + 1.2), (.16, .16, 2.4))
        for dx, dy, yaw in ((-.15, -1.02, 0.0), (-.15, 1.02, pi)):
            with a.at((x + dx, y + dy, z), yaw=yaw):
                a.put(K.stone(r, 1.72, .62, .09, n=2, corner=.20, rough=.003, cuts=0, wear=0, skew=.004).move(0, 0, .415), "cloth", "#C8382E", .01, smooth=True)
                for s in SIDES:
                    a.b(-.86, .86, s * .31 - .006, s * .31 + .006, .22, .42, "#B8322A", "cloth", skip="tb")
                    a.b(s * .86 - .006, s * .86 + .006, -.31, .31, .22, .42, "#B8322A", "cloth", skip="tb")
                    for t in SIDES:
                        a.b(s * .74 - .035, s * .74 + .035, t * .22 - .035, t * .22 + .035, -.05, .38, "#6E5440", "wood", skip="t")
                solid(a, coll, "bench", (0, 0, .22), (1.75, .64, .46))
                mark(a, coll, "seat", (-.38 if i % 2 else .38, -.02, .46), 0, high=.44)
                a.put(K.lathe([(.11, 0), (.13, .015), (.12, .02)], 12).move(.02, .04, .462), "glaze", "#3A2A24", 0, smooth=True)      # 漆盘上一盏茶、一碟团子
                a.put(K.lathe([(.024, 0), (.036, .05), (.032, .05), (.002, .035)], 9).move(-.03, .02, .475), "glaze", "#7E9A6A", 0, smooth=True)
                for k in range(3):
                    a.put(ball(.018, 7, 4).move(.055, .02 + .032 * k, .497), "glaze", ["#E9A9B4", "#F3EEDD", "#93B36A"][k], 0, smooth=True)
    return a.close(coll, occ=.6)


# ---------------------------------------------------------------------------- 枫树的位置、灌木、落叶、人
_STEM = {}


def stems(form):
    """树干上几个高度的点（树自己的坐标）：[(x, y, 半径, 高)]。"""
    if form not in _STEM:
        out = []
        for lv, P, R_ in grow(form)[0]:
            if lv == 0:
                for zz in (.1, .6, 1.2, 1.8, 2.3):
                    if P[:, 2].min() - .1 < zz < P[:, 2].max():
                        out.append((*(float(np.interp(zz, P[:, 2], P[:, k])) for k in (0, 1)), float(np.interp(zz, P[:, 2], R_)), zz))
        _STEM[form] = np.array(out)
    return _STEM[form]


def stems_at(x, y, f, yaw, s):
    q = stems(f) * s
    return np.column_stack([x + q[:, 0] * cos(yaw) - q[:, 1] * sin(yaw), y + q[:, 0] * sin(yaw) + q[:, 1] * cos(yaw), q[:, 2], q[:, 3]])


def lamp_at(s, y):
    if min(abs(y - b) for b in BRIDGE) < 1.3:
        y += 1.6
    return float(xc(y)) + s * 5.32, y


def tree_spots():
    """[(x, y, z, 树形, 朝向, 缩放, 色相)]：两岸各一排贴着沟边往沟里斜，外侧零星几棵小树。树干让开灯、桥、石阶口。"""
    r = np.random.default_rng(1681)
    out, forms = [], ("vase", "twin", "reach")
    hues = dict(w=[.40, .62, .30, .55, .72, .46, .28, .60, .44, .70, .36, .52, .58], e=[.24, .50, .14, .36, .66, .20, .42, .12, .56, .30, .48, .18, .40])
    L_ = np.array([lamp_at(*q) for q in LAMPS])

    def room(T_):
        g = (np.hypot(T_[:, None, 0] - L_[None, :, 0], T_[:, None, 1] - L_[None, :, 1]) - T_[:, None, 2]).min() - .16
        for b in BRIDGE:
            g = min(g, (np.maximum(np.abs(T_[:, 1] - b) - 1.20, np.abs(T_[:, 0] - xc(b)) - 6.4) - T_[:, 2]).min())
        c = xc(LAND[0])
        g = min(g, (np.maximum(np.maximum(LAND[0] - .1 - T_[:, 1], T_[:, 1] - LAND[1] - .1), np.maximum(c - 7.2 - T_[:, 0], T_[:, 0] - c + 2.2)) - T_[:, 2]).min())
        return min(g, (Y1 - .3 - T_[:, 1]).min(), (T_[:, 1] - Y0 - .3).min())
    for s, key in ((-1, "w"), (1, "e")):
        y, i = Y0 + (1.4 if s < 0 else 2.6), 0
        while y < Y1 - 1.0:
            f, w, k, u = forms[(i + (0 if s < 0 else 1)) % 3], (0 if s < 0 else pi) + r.uniform(-.45, .45), r.uniform(.94, 1.12), s * (5.95 + r.uniform(-.12, .22))
            best = max(np.arange(-18, 19) * .15, key=lambda d: min(room(stems_at(float(px(u, y + d)), y + d, f, w, k)), .12) - .012 * abs(d))
            yy = float(y + best)
            out.append((float(px(u, yy)), yy, f, w, k, hues[key][i % 13]))
            y += r.uniform(6.3, 7.4)
            i += 1
    for u, y, f, sc, h in ((-12.4, -34.5, "slim", 1.0, .34), (-12.6, -15.6, "slim", 1.1, .60), (-12.3, 1.2, "slim", .95, .20), (-12.6, 12.6, "slim", 1.1, .44), (-12.4, 25.4, "slim", 1.0, .74), (-12.4, 37.6, "slim", 1.08, .28),
                         (12.4, -33.0, "slim", 1.08, .52), (12.5, 21.6, "slim", 1.0, .24), (12.4, 32.4, "slim", 1.1, .64), (12.5, 40.2, "slim", 1.0, .38)):
        out.append((u, y, f, r.uniform(0, TAU), sc, h))
    return [(x, y, g_at(x, y) - .04, f, w, s, h) for x, y, f, w, s, h in out]


def leaf_star(r, p, R_, n=None):
    """一片落叶：五裂，边上微微卷起来。返回 10 个点。"""
    t = r.uniform(0, TAU)
    a_ = t + np.array([0, .33, .70, 1.05, 1.45, 2.35, pi, -2.35, -1.45, -1.05, -.70, -.33])
    q = R_ * np.array([1.0, .42, .92, .40, .72, .26, .16, .26, .72, .40, .92, .42])
    curl = r.uniform(.10, .45)
    z = curl * R_ * (q / R_) ** 2 * (np.cos(2 * (a_ - t)) * .5 + .5)
    V = np.stack([q * np.cos(a_), q * np.sin(a_), z], 1)
    if n is not None:
        V = V @ K.frame(np.cross([0, 1, 0], n) if abs(n[1]) < .9 else np.array([1.0, 0, 0]), n).T
    return V + p


def bits(coll, others):
    """一片片落叶：往下打射线落在地面、石阶、桥板、长凳、棚顶上。"""
    from mathutils.bvhtree import BVHTree
    tri, nr = [], []
    for o in others:
        M = np.array(o.matrix_world)
        V = np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]
        o.data.calc_loop_triangles()
        tri.append(V[np.array([t.vertices[:] for t in o.data.loop_triangles])])
    P = np.concatenate(tri).reshape(-1, 3)
    bv = BVHTree.FromPolygons(P.tolist(), [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(P) // 3)])
    a = Asm("BITS_momiji", 1691)
    r = a.rng
    V, F, C, N, S_ = [], [], [], [], []
    spots = []
    for i in range(760):                                                          # 步道、沟边
        y = r.uniform(-47, 47)
        spots.append((float(px((1 if i % 2 else -1) * r.uniform(4.6, 10.4), y)), y))
    for b in BRIDGE:
        spots += [(r.uniform(-5.4, 5.4), b + r.uniform(-.85, .85)) for _ in range(70)]
    spots += [(float(xc(y)) - r.uniform(2.4, 3.5), y) for y in r.uniform(LAND[0], S_END + .6, 110)]
    spots += [(float(px(u, y)), y) for u, y in zip(r.uniform(-14.4, 14.4, 380), r.uniform(-47, 47, 380))]
    spots += [(float(trick(y)) + r.normal(0, .5), y) for y in r.uniform(Y0 + .5, Y1 - .5, 260)]
    for y, x in PARASOLS:
        spots += [(x + r.normal(0, .7), y + r.normal(0, .8)) for _ in range(22)]
    for x, y in spots:
        h, n, *_ = bv.ray_cast(Vector((x, y, 6)), Vector((0, 0, -1)), 12)
        if h is None or n.z < .25:
            continue
        z = max(h.z, float(wl(y)) + .004) if abs(x - float(trick(y))) < .75 and h.z < -2.9 else h.z
        q = leaf_star(r, A3(x, y, z + .010), r.uniform(.034, .058), np.array(n) if n.z < .97 else None)
        k = len(V)
        V += list(q)
        F.append(tuple(range(k, k + 12)))
        c = K.srgb(RED[int(r.integers(10))]) * r.normal(1, .08)
        C += [c * (1.06 if j % 2 == 0 else .88) for j in range(12)]
        N += [np.array(n)] * 12
        S_.append(r.random())
    p = K.Piece(np.array(V), F, np.array(S_), np.zeros((12 * len(F), 2)))
    a.paint(p, np.array(C), "leafbit", nrm=np.array(N), occ=0)
    return a.close(coll, occ=0)


def plants(coll):
    a = Asm("PLANTS_momiji", 1695)
    r = a.rng
    n = 0
    for s in SIDES:                                                              # 外沿一排修成圆丘的满天星（秋天变红）
        y = -41.0
        while y < 42:
            u = s * (14.1 + r.uniform(-.15, .15))
            if not (s > 0 and any(abs(y - q[0]) < 2.4 for q in STALLS)):
                x = float(px(u, y))
                W.shrub(a, x, y, g_at(x, y) - .05, r.uniform(.60, .85), r.uniform(.7, 1.05), r.uniform(.62, .95), flower=None, n=34)
                n += 1
            y += r.uniform(2.3, 4.4)
    pts = []
    for i in range(150):
        s = 1 if i % 2 else -1
        y = r.uniform(-41, 42)
        u = s * (r.uniform(4.80, 5.7) if i % 3 else r.uniform(10.2, 13.6))
        if any(abs(y - b) < 1.4 for b in BRIDGE) or (s < 0 and LAND[0] - .2 < y < LAND[1] + .2):
            continue
        x = float(px(u, y))
        pts.append((x, y, g_at(x, y), r.uniform(.8, 1.6)))
    BA.tufts(a, pts, .20, ("#5F7E38", "#6E8C40", "#8A9A50"), 6)
    ferns = []
    for i in range(34):                                                          # 坡脚石缝里的蕨
        s = 1 if i % 2 else -1
        y = r.uniform(-40, 41)
        d = r.uniform(1.5, 2.6)
        if s < 0 and LAND[0] - .5 < y < FOOT + .3:
            continue
        ferns.append((float(xc(y)) + s * d, y, float(bank(d)) + .04, r.uniform(.6, 1.0)))
    BA.ferns(a, ferns, .34)
    return a.close(coll, occ=.6)


def people(coll):
    t = Asm("TMP", 1699)
    T_, L_ = np.concatenate([stems_at(x, y, f, w, s) for x, y, z, f, w, s, h in tree_spots()]), np.array([lamp_at(*q) for q in LAMPS])
    for x, y, yaw, kw in ((-5.65, -26.6, pi / 2, dict(pose="photo")), (-5.7, -24.0, pi / 2 + .3, dict(pose="photo")), (-5.6, -19.2, pi / 2 - .2, {}), (-5.75, -14.9, pi / 2, dict(pose="photo")), (-5.6, -11.4, pi / 2 + .5, {}), (-5.7, -4.6, pi / 2, dict(pose="photo")),
                          (-5.65, 2.4, pi / 2 - .3, {}), (-5.7, 9.2, pi / 2, dict(pose="photo")), (5.7, -13.6, -pi / 2, dict(pose="photo")), (5.7, 6.4, -pi / 2, {}), (7.9, -20.4, pi, dict(pose="walk")), (8.6, -9.0, 0, dict(pose="walk")), (-8.0, -17.0, 0, dict(pose="walk")), (-7.6, 14.0, pi, dict(pose="walk")),
                          (10.0, -17.6, pi / 2, {}), (10.0, 4.8, pi / 2, {}), (.4, 23.3, 0, dict(pose="photo")), (-1.0, 22.8, pi, {}), (-7.7, -36.4, 0, dict(pose="walk")), (1.2, -45.4, pi, dict(pose="walk"))):
        if 5 < abs(x) < 6.5:                                                     # 站在树和灯之间的空当里
            near = lambda v: min((np.hypot(T_[:, 0] - x, T_[:, 1] - v) - T_[:, 2]).min(), (np.hypot(L_[:, 0] - x, L_[:, 1] - v) - .05).min(), 9 if x > 0 or not LAND[0] - .6 < v < LAND[1] + .6 else 0)
            y = float(max(y + np.arange(-12, 13) * .2, key=lambda v: min(near(v), .62) - .01 * abs(v - y)))
        z = .43 if abs(y - BRIDGE[1]) < 1 and abs(x) < 3 else g_at(x, y)
        mark(t, coll, "folk", (x, y, z), yaw, **kw)


def momiji(coll):
    todo = PART or ["works", "stalls", "tea", "plants", "ground", "bits", "marks"]
    obs, shop = [], []
    if "works" in todo:
        obs += works(coll)
    if "stalls" in todo:                                                         # 小摊放在 momiji2 包里：这里建一遍只为地面的遮蔽和落叶，用完就删
        shop = [stall(K.ensure_coll("TMP_shop"), i, *q) for i, q in enumerate(STALLS)]
        obs += shop
        keepers(coll)
    if "tea" in todo:
        obs.append(tea(coll))
    if "plants" in todo:
        plants(coll)
    if "works" in todo:
        flags(coll)
    if "ground" in todo:
        g = ground(coll, obs)
        obs.append(g)
        me = g.data
        at = me.attributes.new("dens", "FLOAT", "POINT")
        V = np.array([v.co[:] for v in me.vertices])
        at.data.foreach_set("value", dens(*V.T).astype(np.float32))
    if "bits" in todo:
        bits(coll, obs)
    for o in list(bpy.data.collections["TMP_shop"].objects) if shop else []:
        bpy.data.objects.remove(o)
    t = Asm("TMP", 1698)
    for i, (x, y, z, f, yaw, s, h) in enumerate(tree_spots()):
        mark(t, coll, "maple", (x, y, z), yaw, form=f, s=round(float(s), 3), hue=h)
    people(coll)


# ---------------------------------------------------------------------------- 春夏的沟坡
def cl_grass(a, n=17, L=.36, pal=("#5E8636", "#74993F", "#4C7430"), w=.026, bend=.55):
    """一丛细叶草、苔草：叶子散开，梢头弯下来。"""
    r = a.rng
    D = np.column_stack([r.normal(0, .55, (n, 2)), np.ones(n)])
    P = np.column_stack([r.normal(0, .035, (n, 2)), np.full(n, -.04)])
    BA.leaves(a, P, D, r.uniform(.6, 1.2, n) * L, w, BA.shades_of(r, pal, n), nrm=D * [.4, .4, 1], sway=.022, fold=bend)


def cl_cover(a, n=30, R_=.27, pal=("#4F7F3A", "#6B9A45", "#3F6E34", "#83AC50"), L=.085, up=.35):
    """贴地的一片小圆叶。"""
    r = a.rng
    t, q = r.uniform(0, TAU, n), R_ * np.sqrt(r.uniform(0, 1, n))
    P = np.column_stack([q * np.cos(t), q * np.sin(t), .02 + .05 * (1 - (q / R_) ** 2) + r.uniform(0, .02, n)])
    D = np.column_stack([np.cos(t), np.sin(t), r.uniform(0, 2 * up, n)])
    BA.leaves(a, P, D, r.uniform(.8, 1.3, n) * L, L * .72, BA.shades_of(r, pal, n), nrm=D * .3 + UP, sway=.004, fold=.15)


def cl_hosta(a, n=11, L=.27):
    """玉簪：一圈宽叶。"""
    r = a.rng
    t = np.arange(n) * 2.4
    D = np.column_stack([np.cos(t), np.sin(t), np.linspace(.25, 1.5, n)])
    BA.leaves(a, np.column_stack([.03 * np.cos(t), .03 * np.sin(t), np.zeros(n)]), D, L * r.uniform(.8, 1.15, n), L * .46, BA.shades_of(r, ("#5E8F48", "#79A657", "#4C7C40"), n), nrm=D * .35 + UP, sway=.008, fold=.35)


def cl_flower(a, cols, n=6, h=.26, size=.040, petals=5, pal=("#5E8636", "#74993F", "#4C7430")):
    """几枝小花，底下一把叶。"""
    r = a.rng
    cl_grass(a, 9, h * .85, pal, .020, .4)
    for i in range(n):
        t = r.uniform(0, TAU)
        p = A3(.10 * cos(t) * r.uniform(.3, 1.2), .10 * sin(t) * r.uniform(.3, 1.2), h * r.uniform(.72, 1.15))
        a.put(K.tube([(p[0] * .3, p[1] * .3, -.02), tuple(p)], .0035, 3, caps=False), "plant", "#5E7D3C", .03, sway=np.repeat([.0, .012], 3), occ=.3)
        q = np.arange(petals) * TAU / petals + r.uniform(0, 1)
        e = np.column_stack([np.cos(q), np.sin(q), np.full(petals, .35)])
        BA.leaves(a, np.tile(p, (petals, 1)), e, size, size * .72, np.tile(K.srgb(cols[int(r.integers(len(cols)))]) * r.normal(1, .05), (petals, 1)), nrm=np.tile(UP + A3(cos(t), sin(t), 0) * .3, (petals, 1)), sway=.014, fold=.05)
        a.put(ball(size * .24, 5, 3).move(*(p + UP * .006)), "plant", "#F0CE58", 0, sway=.014, occ=0)


def slope_things(a):
    """春夏露出来的：树根顺坡爬下来、旧石砌、零星的石头。秋冬都埋在落叶底下，所以跟着季节走。"""
    r = a.rng
    zz = lambda x, y: g_at(x, y)
    for x, y, z, f, yaw, sc, h in tree_spots():
        if f == "slim":
            continue
        s = 1 if x > 0 else -1
        for i in range(4):
            u0, v0 = x - s * .20 * sc, y + (i - 1.5) * .20 * sc
            n = int(r.integers(7, 11))
            P = [(u0, v0)]
            dy = (i - 1.5) * .26 + r.normal(0, .10)
            for k in range(1, n):
                dy = dy * .82 + r.normal(0, .13)
                P.append((P[-1][0] - s * r.uniform(.22, .34), P[-1][1] + dy))
            P = np.array(P)
            if s < 0 and ((P[:, 1] > LAND[0] - .3) & (P[:, 1] < FOOT + .2)).any():
                continue
            t = np.linspace(0, 1, n)
            R_ = (.085 * (1 - t) ** .8 + .012) * sc * r.uniform(.75, 1.15)
            Z_ = np.array([zz(*q) for q in P]) + R_ * (.35 - .9 * (np.sin(t * 9 + i) > .55)) - .10 * (t == 1)
            a.put(K.tube(np.column_stack([P, Z_]), R_, 6, r, .05), "mbark", ["#8E8172", "#7D7164", "#9A8D7C"][i % 3], .05, smooth=True, occ=.4)
    for s, ys in ((1, (-36.5, -20.5, -9.5, 2.6, 14.0, 28.6, 36.0)), (-1, (-24.0, -13.4, -3.0, 8.4, 18.2, 30.4, 38.2))):         # 旧石砌：早年护坡剩下的几段，边上塌了
        for k, y in enumerate(ys):
            L, d1, d0 = r.uniform(2.2, 3.8), r.uniform(3.0, 3.5), r.uniform(1.9, 2.3)
            yy = np.linspace(y - L / 2, y + L / 2, 7)
            low, high = float(bank(d0)), float(bank(d1))
            slope = (d1 - d0) / (high - low)
            path = np.column_stack([xc(yy) + s * (d1 - .10), yy])
            edge = lambda q, L=L: 1 - (2 * np.abs(np.asarray(q) / L - .5)) ** 5
            BA.rubble(a, r, path, low - .05, lambda q, low=low, high=high, k=k: low + (high - low) * np.clip(edge(q) * (.92 + .16 * np.sin(np.asarray(q) * 3.1 + k)), .18, 1), (.40, .27), slope, .13, moss=.55, out=1 if s > 0 else -1, back=False)
    for i in range(70):
        s = 1 if i % 2 else -1
        y, d = r.uniform(Y0 + 1, Y1 - 1), r.uniform(1.9, 4.4)
        if s < 0 and LAND[0] - .5 < y < FOOT + .3:
            continue
        w = r.uniform(.12, .30)
        W.stone_at(a, float(xc(y)) + s * d, y, float(bank(d)) - w * .34, w, moss=.6, near=.7)


def banks(coll):
    """春、夏的坡：蕨、苔草、贴地的小叶、玉簪、零星小花，一种一份原型，页面照 at 摆实例。秋冬没有这两样东西，坡面照旧。"""
    flagpole = lambda q: [(q.put(K.lathe([(.16, -.03), (.155, .03), (.05, .06), (.03, .16), (.018, .16)], 10).move(x, y, max(0.0, g_at(x, y))), "iron", "#6E6C66", .03, smooth=True)) for x, y, _ in FLAGS]
    MIX = {"tulip": [(cl_grass, (15, .32)), (cl_grass, (18, .22, ("#7FA548", "#94B858", "#6B933F"))), ("fern", .36), ("fern", .52), (cl_cover, ()), (cl_cover, (24, .20, ("#83AC50", "#9CC063", "#6C9A44"), .07)), (cl_hosta, ()), (cl_flower, (("#8E7CC2", "#A894D4"), 6, .17, .034)), (cl_flower, (("#F6F1E4", "#EDE6F2"), 5, .30, .050, 6)), (cl_flower, (("#F2CE4A", "#F6DC6E"), 6, .20, .034))],
           "lavender": [(cl_grass, (20, .44, ("#4C7A34", "#5F8E3C", "#3F6A2E"))), (cl_grass, (18, .30, ("#5E8636", "#74993F", "#4C7430"))), ("fern", .44), ("fern", .64), (cl_cover, (32, .30, ("#3F7238", "#4F8540", "#35632F", "#6B9A45"))), (cl_cover, (26, .22)), (cl_hosta, (13, .32)), (cl_flower, (("#4E7FC8", "#6A97D6"), 6, .20, .030)), (cl_flower, (("#F6F1E4",), 6, .36, .040)), (cl_flower, (("#E8783A", "#EE9450"), 4, .38, .055, 6))]}
    W8 = np.array([.20, .16, .12, .07, .17, .11, .05, .05, .035, .035])
    for q, (kind, protos) in enumerate(MIX.items()):
        c = W.Clumps(kind, 1710 + 40 * q)
        for fn, arg in protos:
            c.add((lambda a, s0: BA.ferns(a, [(0, 0, 0, 1.0)], s0)) if fn == "fern" else fn, *((arg,) if fn == "fern" else arg))
        r = np.random.default_rng(1720)
        n = 0
        while n < (900 if q else 780):
            s, y, d = (1 if r.random() < .5 else -1), r.uniform(Y0 + .5, Y1 - .5), 1.55 + 3.9 * r.random() ** .85
            if s < 0 and LAND[0] - .5 < y < FOOT + .4 or min(abs(y - b) for b in BRIDGE) < 1.0 and d > 4.2:
                continue
            x = float(xc(y)) + s * d
            m = float(nz(x, y, .42, 171)) + .5 * float(nz(x, y, 1.3, 172))                    # 成片长，片与片之间露出土
            if m < -.16 + .35 * (d > 5.0):
                continue
            wt = W8 * np.array([1, 1, 1.6 if d < 3 else .5, 1.8 if d < 2.6 else .3, 1, 1, 1.5 if d < 3 else .4, 1, 1, 1]) * (1 + 5 * (np.abs(np.arange(10) - (7 + int(3 * (.5 + .5 * math.sin(y * .31 + s))) % 3)) < 1) * (np.arange(10) > 6))
            i = int(r.choice(10, p=wt / wt.sum()))
            c.put(i, x, y, g_at(x, y) + .005, r.uniform(0, TAU), r.uniform(.95, 1.65))
            n += 1
        c.close(coll, occ=.45)
        bpy.data.objects.remove(bpy.data.objects["BED_" + kind])                   # 换成带真东西的那一件
        a = Asm("BED_" + kind, 1702)
        slope_things(a)
        flagpole(a)
        ob = a.close(coll, occ=.6)
        ob["at"], ob["count"] = json.dumps(c.at, separators=(",", ":")), len(c.at)


def momiji2(coll):
    """第二个包，坐标和 momiji 一样，页面把几包叠在一起：小摊。"""
    for i, q in enumerate(STALLS):
        stall(coll, i, *q)


def momiji3(coll):
    """第三个包：溪水、溪里的石头水草、春夏沟坡上的花草和露出来的石头树根。"""
    todo = PART or ["brook", "banks"]
    if "brook" in todo:
        water(coll)
        brook(coll)
    if "banks" in todo:
        banks(coll)


# ============================================================================ 远景剪影
FARLEAF = "{ float l = dot(base, vec3(.30, .59, .11)); base = base * wbYear.z + l * vec3(.86, 1.42, .34) * wbYear.x + l * vec3(.52, 1.02, .34) * wbYear.y + vec3(.150, .122, .100) * (.7 + l) * wbYear.w; }"


def momiji_far(coll):
    a = Asm("MOMIJI_far", 1701)
    r = a.rng
    U = [-15, -9.9, -5.0, -1.4, 0, 1.4, 5.0, 9.9, 15]
    for y0, y1, inn in ((-HY, Y0, 0), (Y0, Y1, 1), (Y1, HY, 0)):
        ys = np.linspace(y0, y1, 9 if inn else 2)
        V = [(float(px(u, y)), y, (float(bank(abs(u))) if inn and abs(u) < 4.9 else .03)) for y in ys for u in U]
        n = len(U)
        for k in range(n - 1):
            c = ["#8E5236", "#A07A58", "#8A452F", "#7A3E2E", "#7A3E2E", "#8A452F", "#A07A58", "#8E5236"][k]
            for j in range(len(ys) - 1):
                q = [V[j * n + k], V[j * n + k + 1], V[(j + 1) * n + k + 1], V[(j + 1) * n + k]]
                a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(), "farleaf", c, .04, occ=0)
    for x, y, z, f, yaw, s, h in tree_spots():
        H = {"vase": 9.2, "twin": 9.6, "reach": 8.2, "slim": 6.2}[f] * s
        o = (0 if f == "slim" else 1.9 * s)
        cx, cy = x + o * cos(yaw), y + o * sin(yaw)
        k = np.interp(h, [q[0] for q in HUES], range(len(HUES)))
        c = mix(HUES[int(k)][1], HUES[min(int(k) + 1, len(HUES) - 1)][1], k % 1)
        R_ = 3.0 * s if f == "slim" else 5.0 * s
        p = K.lathe([(R_ * .55, -.42), (R_, -.10), (R_ * .80, .22), (R_ * .30, .42)], 7, r, .10)
        p.F.append(tuple(range(6, -1, -1)))
        p.F.append(tuple(range(21, 28)))
        p.uv, p.wear = np.zeros((sum(map(len, p.F)), 2)), np.zeros(len(p.F))
        p.V[:, 2] *= H * .62
        t = np.clip(p.V[:, 2] / (H * .62) + .5, 0, 1)
        nrm = unit(p.V * [1, 1, 1.6] + [0, 0, .5])
        p.move(cx, cy, z + H * .72)
        a.paint(p, c * (.62 + .46 * t)[:, None], "farleaf", smooth=True, nrm=nrm, occ=0)
        a.put(K.tube([(x, y, z), (x + o * .45 * cos(yaw), y + o * .45 * sin(yaw), z + H * .5)], [.26 * s, .16 * s], 4, caps=False), "tone", "#7A6E60", .04, occ=0)
    for y, _, col in STALLS:
        with a.at((12.2, y, 0)):
            q = [(-1.4, -1.8, 2.2), (1.4, -1.8, 2.2), (1.4, 1.8, 2.2), (-1.4, 1.8, 2.2), (0, 0, 3.0)]
            a.put(K.Piece(q, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]).box_uv(), "tone", col, 0, occ=0)
    for b in BRIDGE:
        a.b(-5.5, 5.5, b - 1, b + 1, .05, .35, "#7F654C", "tone", skip="b")
    a.close(coll, occ=0)


# ============================================================================ 检查图
PHOTO = ((.15, -29.6, 1.85), (.55, 6.0, 5.4), 22, (1000, 1330))                            # 照片机位：站在南边的木桥上顺着沟看
VIEWS = {
    "momiji": {"photo": PHOTO, "top": ((0, -1, 92), (0, -.9, 0), 34, (1000, 1300)), "bed": ((.2, -22, -1.35), (.4, 10, 1.6), 20, (1300, 900)), "path": ((8.2, -31.0, 1.65), (8.0, 0, 2.0), 22, (1300, 900)), "west": ((-8.0, -20, 1.65), (-3.0, -2, .6), 22, (1300, 900)), "steps": ((1.9, -33.6, -1.0), (-3.0, -36.4, -1.7), 20, (1200, 900)), "head": ((.6, -33.5, -1.3), (.4, -42, -1.6), 24, (1200, 900)),
               "gate": ((-3.0, -47.4, 1.65), (-1.0, -30, 1.9), 22, (1300, 900)), "stall": ((8.3, -21.6, 1.6), (12.2, -17.6, 1.3), 24, (1300, 900)), "stall2": ((8.2, 1.4, 1.6), (12.0, 5.2, 1.3), 24, (1300, 900)), "bridge": ((1.3, 13.4, -1.4), (0, 23, -.3), 24, (1300, 900)), "tea": ((8.6, -10.6, 1.6), (11.6, -13.0, .9), 26, (1200, 900)),
               "back": ((-6, 60, 14), (0, 10, 0), 28, (1300, 850)), "air": ((34, -58, 34), (0, -2, 2), 32, (1300, 900)), "rail": ((-6.6, -8.6, 1.5), (-4.4, -5.0, .4), 28, (1200, 900)), "edge": ((22, -20, 5), (10, -8, 1.5), 28, (1300, 850))},
    "momiji_far": {"air": ((34, -58, 34), (0, -2, 2), 32, (1300, 900)), "dist": ((-160, -520, 60), (0, 0, 4), 90, (1200, 700))},
    "maple": {"side": ((2, -21, 4.5), (1, 0, 5.4), 28, (1300, 1000)), "under": ((3.4, -7.5, 1.6), (1.0, 2, 6.4), 20, (1100, 1100)), "bark": ((2.6, -2.9, 1.5), (0, 0, 1.3), 28, (1000, 1000)), "leaf": ((3.6, -4.6, 3.6), (2.6, 0, 5.4), 50, (1100, 900)), "lod": ((2, -60, 5), (1, 0, 5.4), 70, (1100, 800))},
}


def plant_maples(coll):
    """检查图：按 MARK_maple 摆上枫树（和 maples.js 一样）。"""
    tmp = K.ensure_coll("STAGE_maples")
    seen = {}
    for form in FORMS:
        wood, tips = grow(form)
        seen[form] = [q.data for q in (wood_mesh(form, wood, 0, tmp), spray_mesh(form, tips, 0, tmp))]
    for o in list(tmp.objects):
        bpy.data.objects.remove(o)
    for m in [o for o in coll.objects if o.name.startswith("MARK_maple")]:
        for me in seen[m["form"]]:
            o = bpy.data.objects.new("ST_" + m.name, me)
            o.location, o.rotation_euler, o.scale, o.color = m.location, m.rotation_euler, (m["s"],) * 3, (m["hue"], 0, 0, 1)
            tmp.objects.link(o)
    g = K.Geo()
    r = np.random.default_rng(3)
    for m in [o for o in coll.objects if o.name.startswith("MARK_folk")]:
        x, y, z = m.location
        g.add(K.lathe([(.18, 0), (.22, .6), (.19, 1.2), (.22, 1.36), (.08, 1.42)], 8).move(x, y, z), K.to_lin(["#E9E2D2", "#3F5F78", "#C98A52", "#4A4A48", "#8E3A34"][int(r.integers(5))]), 0, True)
        g.add(K.lathe([(.01, 1.40), (.11, 1.46), (.12, 1.56), (.01, 1.66)], 8).move(x, y, z), K.to_lin("#4A3A32"), 0, True)
    if g.n:
        g.to_object("STAGE_folk", tmp, [PG.mat_vcol("MAT_STAGE_Prop")])


def shots(n, coll):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    only = [q for q in os.environ.get("M16_VIEWS", "").split(",") if q]
    show = os.environ.get("M16_FORM", "")
    if n == "maple":
        W.SITES["maple"] = (0, 0, 0, lambda x, y: 0.0)
        g = K.Geo()
        g.add(K.Piece([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [(0, 1, 2, 3)]).box_uv(), K.to_lin("#8F5A3C"), 0)
        g.to_object("STAGE_Floor", bpy.context.scene.collection, [PG.mat_vcol("MAT_STAGE_Prop")])
    if n == "momiji":
        plant_maples(coll)
        W.SITES["momiji"] = (HX, -HY, HY, lambda x, y: 0.0)
        W.backdrop("momiji")
    for v, (eye, look, lens, res) in VIEWS[n].items():
        if only and v not in only:
            continue
        k = float(os.environ.get("M16_SCALE", ".8"))
        sm = int(os.environ.get("M16_SAMPLES", "10"))
        size = tuple(int(q * k) for q in res)
        if n == "maple":
            files = []
            for i, form in enumerate(FORMS):
                if show and form != show:
                    continue
                for ob in coll.objects:
                    if ob.type == "MESH":
                        ob.hide_render = not (ob["form"] == form and ob["lod"] == (1 if v == "lod" else 0))
                        ob.color = ((.30, .52, .22, .60)[i], 0, 0, 1)
                files.append(K.shoot(os.path.join(SHOT, "maple_%s_%s.png" % (v, form)), eye, look, lens, size, samples=sm))
            if len(files) > 1:
                K.montage(os.path.join(SHOT, "maple_%s.png" % v), files, 2, (size[0] * 2 // 3, size[1] * 2 // 3))
        else:
            K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, v)), eye, look, lens, size, samples=sm)


def check(coll):
    """M16_CHECK=1：沿步道、两座桥、石阶、沟底走一遍（W.verify 照页面的规矩查可站面、碰撞、头顶），再量树干离人、灯、小摊、长凳多远。"""
    c = lambda u, y: (float(px(u, y)), y)
    W.ROUTES["momiji"] = [("东岸步道", .05, [c(8.0, y) for y in range(-44, 47, 4)]), ("西岸步道", .05, [c(-8.0, y) for y in range(-46, 47, 4)]), ("南桥", .05, [c(-8, BRIDGE[0]), c(8, BRIDGE[0])]), ("北桥", .05, [c(-8, BRIDGE[1]), c(8, BRIDGE[1])]),
                             ("石阶下沟", .05, [c(-8, -40.05), c(-2.95, -40.05), c(-2.95, S_END + .8), c(-1.3, S_END + .85), c(-.9, -28), c(-.9, -10), c(-.9, 10), c(-.9, 40)]), ("小摊前", .05, [c(9.4, y) for y in (-27, -20, -16, -5, 1, 13)])]
    W.verify("momiji", coll)
    T_ = np.concatenate([stems_at(x, y, f, w, s) for x, y, z, f, w, s, h in tree_spots()])
    for o in coll.objects:
        if o.name.startswith(("MARK_folk", "MARK_seat", "COL_lamp", "COL_bench", "COL_stall", "COL_parasol", "COL_bin", "COL_post", "COL_board", "COL_map", "COL_bridge", "COL_trestle", "COL_landrail")):
            p = o.location
            h = [max(abs(v.co[k]) for v in o.data.vertices) for k in (0, 1)] if o.type == "MESH" else (.26, .26)
            dx, dy = T_[:, 0] - p[0], T_[:, 1] - p[1]
            a_ = o.rotation_euler.z
            g = np.hypot(np.maximum(np.abs(dx * cos(a_) + dy * sin(a_)) - h[0], 0), np.maximum(np.abs(-dx * sin(a_) + dy * cos(a_)) - h[1], 0)) - T_[:, 2]
            if g.min() < .06:
                i = int(g.argmin())
                print("   太近：%s 离树干 %.2f（树干在 %.1f, %.1f, 高 %.1f）" % (o.name, g.min(), *T_[i, [0, 1, 3]]), flush=True)
    d = np.abs(T_[:, 0] - px(0, T_[:, 1]))
    print("   树干离沟心 %.2f~%.2f" % (d.min(), d.max()), flush=True)
    low = []                                                                     # 树冠离步道、小摊、桥面多高
    for x, y, z, f, yaw, s, h in tree_spots():
        w, t = grow(f)
        for b, d_, l in t:
            q = (b + d_ * l) * s
            low.append((x + q[0] * cos(yaw) - q[1] * sin(yaw), y + q[0] * sin(yaw) + q[1] * cos(yaw), z + min(q[2], b[2] * s) - .15 * l, b[2] > (3.35 if f != "slim" else 2.95)))
    L_ = np.array([q[:3] for q in low if q[3]])
    walk_ = (np.abs(L_[:, 0]) > 4.6) & (np.abs(L_[:, 0]) < 10)
    print("   步道上方最低的叶子 %.2f；小摊上方最低 %.2f（棚顶 3.0）" % (L_[walk_, 2].min(), min(L_[(np.abs(L_[:, 1] - q[0]) < 1.6) & (L_[:, 0] > 10.6), 2].min(initial=99) for q in STALLS)), flush=True)


LIMIT = 170000


def main():
    names = K.argv() or ["maple", "momiji", "momiji2", "momiji3", "momiji_far"]
    K.stage(floor=None)
    use_mats()
    for n in names:
        coll = K.ensure_coll("AST_M16_" + n)
        globals()[n](coll)
        bpy.context.view_layer.update()
        for o in coll.objects:
            if o.type == "MESH":
                q = np.empty(len(o.data.vertices) * 3, np.float32)
                o.data.vertices.foreach_get("co", q)
                if not np.isfinite(q).all():
                    raise SystemExit("%s 有坏点" % o.name)
        tri = sum(K.tris_of(o) for o in coll.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_")))
        if DRAFT or PART:
            print("【%s】草稿 三角 %d" % (n, tri), flush=True)
        else:
            st = X.export(n, coll)
            print("【%s】三角 %d，bin %.2f MB" % (n, st["tris"], st["bytes"] / 1e6), flush=True)
            if st["bytes"] > 5e6:
                raise SystemExit("超了")
        if os.environ.get("M16_CHECK") and n == "momiji":
            check(coll)
        if SHOT:
            shots(n, coll)
        for ob in list(coll.objects) + [o for o in bpy.data.objects if o.name.startswith(("STAGE_", "ST_"))]:
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
