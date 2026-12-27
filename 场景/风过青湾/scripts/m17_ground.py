"""《风过青湾》M17 地面贴图：草、泥、柏油、碎石、水泥。全部用 m4_kit.Painter 一笔一笔画，四边可平铺。

    Blender -b -t 3 --factory-startup --python-exit-code 1 --python m17_ground.py -- grass dirt …（不带参数就全部重画，两三分钟）

每张不是颜色，是三层数据（JPG 的 R、G、B）：
  R 明暗  .5 是本色，往下是草根、裂缝、石头底下的暗，往上是受光的草尖、石头顶
  G 冷暖  草里是偏黄的尖和偏青的影；泥和碎石里是哪颗石头偏暖；柏油里是裂缝和补过的地方
  B 高低  两种地面交界时谁盖住谁：草尖压在泥上，石子从土里露出来
颜色由 roam/ground.js 按季节、地段去乘，所以四季、昼夜、雨雪都照旧生效。
画法参考小红书上几篇草地绘制步骤（先铺大块明暗，再用草尖咬出边界，最后提亮），笔触全部是自己生成的，没有用别人的图。
"""
import os
import subprocess
import sys

import numpy as np

S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
sys.dont_write_bytecode = True
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)

import bpy  # noqa: E402

OUT = os.path.join(os.path.dirname(S), "网页预览", "public", "assets", "m4", "tex")
WORK = os.path.join(os.path.dirname(S), "贴图_M4")
TAU = 2 * np.pi


def D(v, w=.5, h=.5):
    """三层数据拼成每笔的颜色。"""
    v = np.atleast_1d(np.asarray(v, float))
    return np.clip(np.stack([v, np.broadcast_to(w, v.shape), np.broadcast_to(h, v.shape)], 1), .01, .99)


def spread(r, span, n, gap):
    """四边相接的均匀撒点。"""
    out = np.zeros((0, 2))
    for q in r.uniform(0, span, (n * 40, 2)):
        d = np.abs(out - q)
        if len(out) == 0 or np.hypot(*np.minimum(d, span - d).T).min() > gap:
            out = np.vstack([out, q])
            if len(out) >= n:
                break
    return out


def wave(r, span, k=3, n=5):
    """四边相接的缓慢起伏，−1 到 1。"""
    f = r.integers(-k, k + 1, (n, 2))
    p = r.uniform(0, TAU, n)
    return lambda x, y: sum(np.sin(TAU * (a * x + b * y) / span + q) for (a, b), q in zip(f, p)) / n ** .5 / 1.2


def blot(r, span, octaves=(3, 6, 11, 19), fall=.72):
    """四边相接的斑块场，大块套小块，标准差约 1。取一个阈值就是一片边缘细碎的斑驳。"""
    fs = [(wave(r, span, k, 9), fall ** i) for i, k in enumerate(octaves)]
    q = r.uniform(0, span, (4000, 2)); raw = lambda x, y: sum(f(x, y) * a for f, a in fs)
    v = raw(q[:, 0], q[:, 1]); m, d = v.mean(), v.std()
    return lambda x, y: (raw(x, y) - m) / d


def grass():
    """一格 3 米。底下一层草根的暗，上面一丛丛草往外撇，丛心提亮，最后零星几根最亮的长叶。"""
    s = 3.0
    p = K.Painter("TEX_M17_Grass", 1024, s, "#544D33", seed=171)
    r = np.random.default_rng(172)
    lean, tone = wave(r, s, 2), wave(r, s, 2)
    n = 260
    p.strokes(n, (.35, .8), (.2, .45), ang=(0, 2), brush="wash", alpha=.8, rgb=lambda x, y: D(.36 + .07 * tone(x, y), .40, .12), jit=.05)
    dirn = lambda x, y: 1.15 + .55 * lean(x, y)
    n = 5200                                                                   # 草根：又短又暗，偏青
    p.strokes(n, (.08, .20), (.012, .026), ang=lambda x, y: dirn(x, y) + r.normal(0, .75, len(x)), brush="leaf", rgb=lambda x, y: D(r.uniform(.14, .34, len(x)), r.uniform(.12, .38, len(x)), r.uniform(.12, .30, len(x))), grain=.10, flip=False)
    c = spread(r, s, 210, .165)
    xy, th, L, W, col = [], [], [], [], []
    for q in c[r.permutation(len(c))]:                                         # 一丛一丛画，后画的压着先画的
        m, t, big = int(r.integers(34, 58)), float(tone(*q)), r.uniform(.8, 1.25)
        a = np.sort(r.uniform(0, 1, m))
        d = dirn(*q) + r.normal(0, 1, m) * (1.25 - .55 * a)                    # 底下的往四面撇，上面的顺着风
        l = r.uniform(.10, .23, m) * big * (.8 + .35 * a)
        root = q + r.normal(0, .035, (m, 2)) * big
        xy.append((root + np.stack([np.cos(d), np.sin(d)], 1) * l[:, None] * .45) % s)
        th.append(d)
        L.append(l)
        W.append(r.uniform(.009, .019, m) * (1.15 - .25 * a))
        v = .30 + .36 * a + .06 * t + r.normal(0, .045, m)
        col.append(D(v, np.clip(.34 + .30 * a + .10 * t + r.normal(0, .05, m), 0, 1), .28 + .46 * a))
    many(p, xy, th, L, W, col, "leaf", .12)
    xy, th, L, W, col = [], [], [], [], []
    for q in c[r.random(len(c)) < .80]:                                        # 受光的草尖：聚在丛的一侧
        m, big = int(r.integers(5, 13)), r.uniform(.8, 1.2)
        d = dirn(*q) + r.normal(0, .42, m)
        l = r.uniform(.09, .21, m) * big
        root = q + np.array([np.cos(dirn(*q)), np.sin(dirn(*q))]) * .05 + r.normal(0, .032, (m, 2))
        xy.append((root + np.stack([np.cos(d), np.sin(d)], 1) * l[:, None] * .5) % s)
        th.append(d); L.append(l); W.append(r.uniform(.007, .015, m)); col.append(D(r.uniform(.70, .90, m), r.uniform(.66, .88, m), r.uniform(.78, .93, m)))
    many(p, xy, th, L, W, col, "leaf", .08)
    p.strokes(170, (.16, .30), (.006, .011), ang=lambda x, y: dirn(x, y) + r.normal(0, .5, len(x)), brush="leaf", rgb=lambda x, y: D(r.uniform(.88, .98, len(x)), .86, .97), grain=.05, flip=False)
    return p


def many(p, xy, th, L, W, col, brush, grain):
    """逐笔给定位置、方向、长宽、颜色。"""
    xy, th, L, W, col = np.concatenate(xy), np.concatenate(th), np.concatenate(L), np.concatenate(W), np.concatenate(col)
    p.strokes(len(xy), (0, 1), (0, 1), xy=xy, ang=lambda x, y: th, brush=brush, rgb=col, grain=grain, flip=False, jit=.02)
    p.sets[-1]["L"], p.sets[-1]["W"] = L, W


def cracks(p, r, s, n, v, w, h, wide=(.005, .011), length=(.5, 1.5), step=.05, branch=.10):
    """裂缝：一小段一小段走，越走越细，半路分叉。"""
    xy, th, L, W, col = [], [], [], [], []
    todo = [(r.uniform(0, s, 2), r.uniform(0, TAU), r.uniform(*length), r.uniform(*wide)) for _ in range(n)]
    while todo:
        q, a, left, k = todo.pop()
        turn = 0.0
        while left > 0 and k > .0018:
            turn = turn * .6 + r.normal(0, .30)
            a += turn
            l = step * r.uniform(.8, 1.7)
            xy.append((q + np.array([np.cos(a), np.sin(a)]) * l / 2)[None] % s)
            th.append([a]); L.append([l * 1.35]); W.append([k]); col.append(D([v], w, h))
            q = q + np.array([np.cos(a), np.sin(a)]) * l
            left -= l
            k *= .975
            if r.random() < branch:
                todo.append((q.copy(), a + r.choice([-1, 1]) * r.uniform(.5, 1.2), left * .55, k * .7))
    many(p, xy, [np.array(t) for t in th], [np.array(t) for t in L], [np.array(t) for t in W], col, "line", .04)


def stones(p, r, s, n, size, v=(.44, .74), warm=(.2, .9), drop=.010, h=(.62, .95), flat=.78, top=True, xy=None):
    """石子：底下一团影，石身，再点一块受光的顶面。"""
    xy = r.uniform(0, s, (n, 2)) if xy is None else xy
    n = len(xy)
    a, l = r.uniform(0, TAU, n), size[0] + (size[1] - size[0]) * r.random(n) ** 2.2
    b, vv, ww, hh = l * r.uniform(flat - .14, flat + .14, n), r.uniform(*v, n), r.uniform(*warm, n), r.uniform(*h, n)
    Q, T, L, W, C = [], [], [], [], []
    for i in np.argsort(l + r.normal(0, l.std() + 1e-6, n)):
        k = l[i] / size[1]
        Q += [xy[i] + [drop * (.6 + k), -drop * (.6 + k)], xy[i]]
        T += [a[i], a[i]]; L += [l[i] * 1.14, l[i]]; W += [b[i] * 1.16, b[i]]
        C += [[.10, .3, .25], [vv[i], ww[i], hh[i]]]
        if top:
            Q.append(xy[i] + [-l[i] * .10, l[i] * .10]); T.append(a[i] + r.normal(0, .3)); L.append(l[i] * .62); W.append(b[i] * .55); C.append([min(vv[i] + .16, .97), ww[i], hh[i]])
    many(p, [np.array(Q) % s], [np.array(T)], [np.array(L)], [np.array(W)], [np.array(C)], "dab", .06)


def dirt():
    """一格 3 米。踩实的泥：大块软晕，横七竖八的干笔，碎土粒、小石子、几道干裂、几根草屑。"""
    s = 3.0
    p = K.Painter("TEX_M17_Dirt", 1024, s, "#807A66", seed=181)
    r = np.random.default_rng(182)
    t, f = wave(r, s, 2), wave(r, s, 2)
    p.strokes(120, (.5, 1.2), (.3, .7), ang=(0, 2), brush="wash", alpha=.85, rgb=lambda x, y: D(.49 + .10 * t(x, y), .5 + .12 * f(x, y), .42 + .10 * t(x, y)))
    p.strokes(420, (.16, .46), (.05, .13), ang=lambda x, y: .4 + .8 * f(x, y) + r.normal(0, .35, len(x)), brush="dry", rgb=lambda x, y: D(.49 + .11 * t(x, y) + r.normal(0, .045, len(x)), .5 + r.normal(0, .08, len(x)), .45), grain=.10)
    p.strokes(150, (.10, .30), (.07, .20), ang=(0, 2), brush="wash", alpha=.6, rgb=lambda x, y: D(r.uniform(.30, .42, len(x)), .42, .30))   # 坑洼里潮的地方
    p.strokes(130, (.12, .34), (.08, .22), ang=(0, 2), brush="wash", alpha=.55, rgb=lambda x, y: D(r.uniform(.60, .70, len(x)), .60, .55))  # 晒干发白的地方
    p.strokes(520, (.10, .34), (.008, .026), ang=lambda x, y: .4 + .8 * f(x, y) + r.normal(0, .30, len(x)), brush="dry", rgb=lambda x, y: D(.50 + .10 * t(x, y) + r.normal(0, .055, len(x)), .55, .50), grain=.08)   # 扫帚、鞋底拖过的细痕
    cracks(p, r, s, 15, .20, .4, .12, wide=(.004, .009), length=(.25, .9), step=.035, branch=.14)
    stones(p, r, s, 1500, (.006, .020), v=(.36, .70), warm=(.35, .65), drop=.004, h=(.45, .62), top=False)                                 # 碎土粒
    stones(p, r, s, 230, (.018, .060), v=(.52, .78), warm=(.05, .40), drop=.007, h=(.70, .92))                                          # 小石子，偏灰
    p.strokes(120, (.05, .13), (.003, .006), ang=(0, 2), brush="line", rgb=lambda x, y: D(r.uniform(.72, .90, len(x)), .95, .60), grain=.05)  # 草屑
    return p


def asphalt():
    """一格 3 米。旧柏油：沥青底子里露出一粒粒石子，磨亮的地方石子多，几道裂缝，有的灌过胶。"""
    s = 3.0
    p = K.Painter("TEX_M17_Asphalt", 1024, s, "#7B0A73", seed=191)
    r = np.random.default_rng(192)
    t = wave(r, s, 2)
    p.strokes(110, (.5, 1.2), (.35, .8), ang=(0, 2), brush="wash", alpha=.8, rgb=lambda x, y: D(.47 + .055 * t(x, y), .06, .45 + .2 * t(x, y)))
    p.strokes(260, (.15, .5), (.03, .09), ang=(0, .5), brush="dry", rgb=lambda x, y: D(.47 + .05 * t(x, y) + r.normal(0, .03, len(x)), .06, .45), grain=.08)
    n = 15000
    p.strokes(n, (.008, .020), (.006, .015), ang=(0, 2), brush="dab", rgb=lambda x, y: D(np.where(r.random(len(x)) < .42, r.uniform(.28, .42, len(x)), r.uniform(.50, .74, len(x))), .06, r.uniform(.3, .8, len(x))), mask=lambda x, y: .62 + .38 * t(x, y), grain=.03)
    p.strokes(420, (.014, .026), (.010, .019), ang=(0, 2), brush="dab", rgb=lambda x, y: D(r.uniform(.74, .92, len(x)), .06, .9), grain=.03)
    cracks(p, r, s, 5, .30, .55, .3, wide=(.018, .028), length=(.7, 1.6), step=.07, branch=.04)                                             # 灌过胶的缝：宽、黑、平
    cracks(p, r, s, 9, .13, .97, .05, wide=(.004, .009), length=(.5, 1.5), step=.04, branch=.16)
    return p


def gravel():
    """一格 2 米。碎石子：大小三层，一颗压一颗，缝里是黑的。"""
    s = 2.0
    p = K.Painter("TEX_M17_Gravel", 1024, s, "#2E5A40", seed=201)
    r = np.random.default_rng(202)
    stones(p, r, s, 5200, (.012, .028), v=(.24, .46), drop=.004, h=(.2, .4), top=False)
    stones(p, r, s, 3400, (.022, .046), v=(.36, .66), drop=.006, h=(.45, .7))
    stones(p, r, s, 900, (.036, .078), v=(.46, .80), drop=.008, h=(.7, .95), xy=spread(r, s, 900, .040))
    return p


def concrete():
    """一格 3 米。水泥和石板的面：水渍、磨痕、小坑、细裂纹，几点地衣。"""
    s = 3.0
    p = K.Painter("TEX_M17_Concrete", 1024, s, "#863380", seed=211)
    r = np.random.default_rng(212)
    t, f = wave(r, s, 2), wave(r, s, 3)
    p.strokes(130, (.5, 1.3), (.3, .8), ang=(0, 2), brush="wash", alpha=.8, rgb=lambda x, y: D(.52 + .075 * t(x, y), .2, .5))
    p.strokes(330, (.2, .6), (.05, .13), ang=(.1, .5), brush="dry", rgb=lambda x, y: D(.52 + .07 * t(x, y) + r.normal(0, .035, len(x)), .2, .5), grain=.07)
    p.strokes(90, (.10, .3), (.06, .18), ang=(0, 2), brush="wash", alpha=.55, rgb=lambda x, y: D(r.uniform(.34, .43, len(x)), .3, .4))
    p.strokes(1500, (.006, .016), (.005, .012), ang=(0, 2), brush="dab", rgb=lambda x, y: D(np.where(r.random(len(x)) < .6, r.uniform(.30, .42, len(x)), r.uniform(.62, .74, len(x))), .2, .4), grain=.03)
    p.strokes(170, (.06, .20), (.004, .009), ang=(.2, .7), brush="dry", rgb=lambda x, y: D(r.uniform(.62, .72, len(x)), .2, .6), grain=.05)
    cracks(p, r, s, 5, .18, .2, .1, wide=(.003, .006), length=(.4, 1.1), step=.04, branch=.12)
    p.strokes(240, (.012, .040), (.010, .032), ang=(0, 2), brush="dab", rgb=lambda x, y: D(r.uniform(.40, .62, len(x)), .92, .6), mask=lambda x, y: np.clip(f(x, y) * 1.3, 0, 1), grain=.05)   # 地衣
    return p


# 景点资产包里的地面是普通颜色贴图，不走 roam/ground.js。这里把同一套笔触配上颜色，平均色对齐原来那张，换上去整体深浅不变
#   新名字: (数据图, 原来的贴图, 暗、亮、最亮三档倍率, 冷暖对颜色的影响)
SKINS = dict(
    Turf=("Grass", "TEX_M13_Waters_Grass", ((.30, .42, .85), (1.75, 1.42, 1.25), (2.35, 1.75, 2.0)), (.30, .05, -.30)),
    Earth=("Dirt", "TEX_M13_Waters_Earth", ((.40, .40, .44), (1.42, 1.42, 1.40), (1.85, 1.85, 1.75)), (.22, .04, -.36)),
    Tar=("Asphalt", "TEX_M13_Rail_Asphalt", ((.30, .31, .34), (1.48, 1.46, 1.40), (2.0, 1.95, 1.8)), (0, 0, 0)),
    Pebble=("Gravel", "TEX_M8_Bath_Gravel", ((.16, .16, .17), (1.55, 1.54, 1.50), (2.0, 2.0, 1.95)), (.26, .0, -.30)),
    Moss=("MossData", "TEX_M8_Bath_Moss", ((.22, .30, .28), (1.90, 1.62, 1.50), (2.7, 2.2, 2.2)), (.36, .06, -.30)),
    Bark=("BarkData", "TEX_M8_Bath_Bark", ((.22, .21, .22), (1.55, 1.53, 1.50), (2.0, 2.0, 2.0)), (.24, .0, -.24)),
    Trunk=("BarkData", "TEX_M4_Woods_Bark", ((.24, .23, .24), (1.50, 1.48, 1.45), (1.9, 1.9, 1.9)), (.24, .0, -.24)),
    Cliff=("Rock", "TEX_M8_Bath_Rock", ((.26, .28, .33), (1.42, 1.40, 1.34), (1.75, 1.72, 1.65)), (.16, .0, -.16)),
    Cement=("Concrete", "TEX_M13_Ways_Concrete", ((.30, .31, .34), (1.42, 1.41, 1.38), (1.6, 1.6, 1.6)), (0, 0, 0)),
)


def picture(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[..., :3]


def save(a, name, q):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.dstack([np.clip(a, 0, 1), np.ones((h, w))]).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = os.path.join(bpy.app.tempdir, name + ".png"), "PNG"
    im.save()
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(q), im.filepath_raw, "--out", os.path.join(OUT, name + ".jpg")], check=True, stdout=subprocess.DEVNULL)


def skins(names):
    lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    for k in names:
        src, old, (d, l, t), warm = SKINS[k]
        a = picture(os.path.join(WORK if src.endswith("Data") else OUT, "TEX_M17_%s.jpg" % src))
        v, w = a[..., :1], a[..., 1:2] - .5
        d, l, t = map(np.array, (d, l, t))
        m = np.where(v < .5, d + (1 - d) * v * 2, np.where(v < .78, 1 + (l - 1) * (v - .5) / .28, l + (t - l) * np.clip((v - .78) / .2, 0, 1))) * (1 + w * np.array(warm))
        mean = lin(picture(os.path.join(OUT, old + "_col.jpg"))).mean((0, 1))
        c = m / m.mean((0, 1)) * mean
        if src in ("Concrete", "Rock"):                                        # 地衣
            c += (np.array([.52, .49, .30]) - c) * np.clip((a[..., 1:2] - .74) * 5, 0, .8)
        save(srgb(np.clip(c, 0, 1)), "TEX_M17_%s_col" % k, 88)
        save(np.repeat(np.clip(.5 + (a[..., :1] - a[..., :1].mean()) * 1.2, 0, 1), 3, 2), "TEX_M17_%s_brk" % k, 80)
        print(k, "平均色", lin(srgb(np.clip(c, 0, 1))).mean((0, 1)).round(3), "原来", mean.round(3))


def sand():
    """一格 3 米。沙滩：底子是一片干净的暖沙，风吹的细浪纹一道接一道、会分叉会断；零星碎贝壳、小石子、海草屑。"""
    s = 3.0
    p = K.Painter("TEX_M17_Sand", 1024, s, "#887A80", seed=221)
    r = np.random.default_rng(222)
    t, g, h = blot(r, s, (2, 4)), wave(r, s, 1, 3), wave(r, s, 3, 7)
    p.strokes(130, (.5, 1.2), (.3, .7), ang=(0, 2), brush="wash", alpha=.8, rgb=lambda x, y: D(.53 + .045 * t(x, y), .5, .5))
    ph = lambda x, y: y * 22 / s + .75 * g(x, y) + .34 * h(x, y)                # 浪纹的相位：竖向 22 道，左右弯
    e = .004
    dirn = lambda x, y: np.arctan2(-(ph(x + e, y) - ph(x - e, y)), ph(x, y + e) - ph(x, y - e))
    lvl = lambda x, y: np.clip(.55 + .42 * t(x, y), .05, 1)                    # 有的地方被吹平
    n = 30000
    x, y = r.uniform(0, s, n), r.uniform(0, s, n)
    c = np.cos(TAU * ph(x, y)) * lvl(x, y)
    keep = np.abs(c) > .16
    x, y, c = x[keep], y[keep], c[keep]
    o = np.argsort(c + r.normal(0, .12, len(c)))
    x, y, c = x[o], y[o], c[o]
    many(p, [np.stack([x, y], 1)], [dirn(x, y) + r.normal(0, .05, len(x))], [r.uniform(.05, .11, len(x))], [r.uniform(.010, .020, len(x))], [D(.535 + .155 * c + r.normal(0, .014, len(x)), .5, .5 + .3 * c)], "leaf", .03)
    p.strokes(9000, (.004, .010), (.004, .008), ang=(0, 2), brush="dab", rgb=lambda x, y: D(np.where(r.random(len(x)) < .5, r.uniform(.36, .47, len(x)), r.uniform(.60, .78, len(x))), r.uniform(.4, .6, len(x)), .5), grain=.02)
    stones(p, r, s, 46, (.012, .032), v=(.46, .70), warm=(.15, .35), drop=.005, h=(.8, .95))
    stones(p, r, s, 34, (.014, .034), v=(.80, .95), warm=(.50, .66), drop=.004, h=(.9, .97), flat=.62)                                   # 碎贝壳
    p.strokes(40, (.04, .13), (.003, .007), ang=(0, 2), brush="line", rgb=lambda x, y: D(r.uniform(.16, .32, len(x)), .90, .6), grain=.05)  # 海草屑、小枝
    return p


def litter():
    """一格 2.4 米。林子底下：黑土上一层层落叶，几根枯枝，一团团青苔。g 低是苔，高是黄叶。"""
    s = 2.4
    p = K.Painter("TEX_M17_Litter", 1024, s, "#4A7040", seed=231)
    r = np.random.default_rng(232)
    t = wave(r, s, 2)
    p.strokes(110, (.3, .8), (.2, .5), ang=(0, 2), brush="wash", alpha=.8, rgb=lambda x, y: D(.30 + .05 * t(x, y), .45, .15))
    for n, lo, hi, h in ((1900, .20, .42, .25), (1500, .34, .62, .50), (620, .50, .84, .75)):                                               # 底下的烂叶、中间的枯叶、面上刚落的
        xy, a, l = r.uniform(0, s, (n, 2)), r.uniform(0, TAU, n), r.uniform(.045, .105, n)
        v, w = r.uniform(lo, hi, n), np.clip(r.normal(.70, .13, n), .42, .97)
        o = r.permutation(np.repeat(np.arange(n), 1))
        Q = np.stack([xy + [.006, -.006], xy, xy], 1).reshape(-1, 2)
        T = np.repeat(a, 3); L = np.stack([l * 1.08, l, l * .86], 1).ravel(); W = np.stack([l * .56, l * .48, l * .035], 1).ravel()
        C = np.stack([D(np.full(n, .12), .45, .15), D(v, w, h), D(np.clip(v - .14, .05, 1), w, h)], 1).reshape(-1, 3)                        # 影、叶、叶脉
        many(p, [Q % s], [T], [L], [W], [C], "leaf", .10)
    p.strokes(70, (.14, .50), (.006, .016), ang=(0, 2), brush="flat", rgb=lambda x, y: D(r.uniform(.24, .50, len(x)), .45, .85), grain=.10)
    for q in spread(r, s, 26, .30):                                                                                                       # 青苔一团团
        m, R = int(r.integers(60, 150)), r.uniform(.07, .19)
        d, e = r.uniform(0, TAU, m), R * np.sqrt(r.random(m))
        o = np.stack([np.cos(d), np.sin(d)], 1) * e[:, None]
        v = .34 + .30 * (o @ np.array([-.6, .8])) / R + r.normal(0, .08, m)
        many(p, [(q + o) % s], [r.uniform(0, TAU, m)], [r.uniform(.016, .034, m)], [r.uniform(.012, .024, m)], [D(np.clip(v, .14, .86), r.uniform(.04, .18, m), .9)], "dab", .06)
    return p


def rock():
    """一格 3 米。岩面：底子干净，靠一片片边缘利落的斑驳咬出凹凸——先铺几大块深浅，再点暗斑、斑心压黑，最后提亮；几道裂缝。"""
    s = 3.0
    p = K.Painter("TEX_M17_Rock", 1024, s, "#8E7A88", seed=241)
    r = np.random.default_rng(242)
    a, b, c, w = blot(r, s, (2, 4, 9, 17)), blot(r, s, (3, 7, 15)), blot(r, s, (2, 3)), blot(r, s, (2, 4))
    warm = lambda x, y: np.clip(.5 + .16 * w(x, y), .1, .85)
    p.strokes(110, (.5, 1.2), (.3, .7), ang=(.7, .5), brush="wash", alpha=.85, rgb=lambda x, y: D(.55 + .060 * c(x, y), warm(x, y), .55))
    p.strokes(620, (.10, .34), (.03, .08), ang=(.7, .28), brush="dry", rgb=lambda x, y: D(.55 + .065 * c(x, y) + r.normal(0, .025, len(x)), warm(x, y), .55), grain=.08)
    spot = lambda f, lo, hi: (lambda x, y: np.clip((f(x, y) - lo) / (hi - lo), 0, 1))
    p.strokes(9000, (.030, .085), (.018, .046), ang=(.75, .55), brush="dab", mask=spot(a, .30, .42), rgb=lambda x, y: D(.40 + r.normal(0, .02, len(x)), warm(x, y) - .12, .38), grain=.05)
    p.strokes(7000, (.022, .060), (.013, .032), ang=(.75, .55), brush="dab", mask=spot(a, .95, 1.10), rgb=lambda x, y: D(.24 + r.normal(0, .025, len(x)), warm(x, y) - .18, .15), grain=.05)
    p.strokes(5200, (.026, .080), (.015, .040), ang=(.75, .50), brush="dab", mask=lambda x, y: spot(b, .75, .88)(x, y) * (a(x, y) < .35), rgb=lambda x, y: D(.69 + r.normal(0, .02, len(x)), warm(x, y) + .10, .78), grain=.05)
    p.strokes(3000, (.016, .050), (.009, .024), ang=(.75, .50), brush="dab", mask=lambda x, y: spot(b, 1.45, 1.6)(x, y) * (a(x, y) < .3), rgb=lambda x, y: D(.84 + r.normal(0, .025, len(x)), warm(x, y) + .12, .9), grain=.04)
    cracks(p, r, s, 9, .12, .40, .05, wide=(.008, .018), length=(.5, 1.5), step=.06, branch=.13)
    p.strokes(160, (.05, .22), (.004, .010), ang=(.75, .4), brush="line", rgb=lambda x, y: D(r.uniform(.70, .84, len(x)), .6, .7), grain=.05)
    p.strokes(260, (.010, .034), (.008, .026), ang=(0, 2), brush="dab", rgb=lambda x, y: D(r.uniform(.60, .80, len(x)), .92, .8), mask=spot(w, .5, 1.2), grain=.04)
    return p


def moss():
    """一格 1.5 米。青苔：一个个鼓起来的小绒团，迎光一侧点亮，团和团之间压黑。"""
    s = 1.5
    p = K.Painter("TEX_M17_MossData", 1024, s, "#3C6A30", seed=251)
    r = np.random.default_rng(252)
    c = np.vstack([spread(r, s, 330, .062), spread(r, s, 150, .09)])
    Q, L, W, C = [], [], [], []
    for q in c[r.permutation(len(c))]:
        m, R, g, k = int(r.integers(46, 90)), r.uniform(.045, .085), r.uniform(.25, .75), r.uniform(-.05, .07)
        d, e = r.uniform(0, TAU, m), R * np.sqrt(r.random(m))
        o = np.stack([np.cos(d), np.sin(d)], 1) * e[:, None]
        lit = (o @ np.array([-.55, .83])) / R
        j = np.argsort(lit + r.normal(0, .25, m))
        Q.append((q + o)[j] % s); L.append(r.uniform(.008, .019, m)); W.append(r.uniform(.006, .013, m))
        C.append(D(np.clip(.43 + k + .26 * lit[j] - .10 * (e[j] / R) ** 3 + r.normal(0, .06, m), .10, .93), g + .15 * lit[j], .5 + .3 * lit[j]))
    many(p, Q, [r.uniform(0, TAU, len(np.concatenate(L)))], L, W, C, "dab", .05)
    return p


def bark():
    """一格 1.2 米，横向是树干往上的方向。老树皮：长条的皮脊弯弯曲曲往上走、时分时合，脊和脊之间是黑沟，脊面横着裂开。"""
    s = 1.2
    p = K.Painter("TEX_M17_BarkData", 1024, s, "#6E7A60", seed=261)
    r = np.random.default_rng(262)
    g, t = wave(r, s, 1, 3), blot(r, s, (2, 5, 9))
    m = 26                                                                      # 顺着树干拉长的起伏：皮脊有宽有窄，时分时合，不是一排平行线
    fa, fb, fp = r.integers(-3, 4, m), r.integers(3, 10, m) * r.choice([-1, 1], m), r.uniform(0, TAU, m)
    h = lambda x, y: sum(np.sin(TAU * (a * x + b * y) / s + q) / abs(b) ** .7 for a, b, q in zip(fa, fb, fp)) / 1.35
    ph = lambda x, y: y * 12 / s + .30 * g(x, y) + .40 * h(x, y)
    e = .003
    dirn = lambda x, y: np.clip(np.arctan2(-(ph(x + e, y) - ph(x - e, y)), ph(x, y + e) - ph(x, y - e)), -.55, .55)
    p.strokes(420, (.10, .30), (.02, .05), ang=lambda x, y: dirn(x, y), brush="dry", rgb=lambda x, y: D(.44 + .05 * t(x, y), np.clip(.5 + .12 * t(x, y), .1, .9), .5), grain=.10)
    n = 26000
    x, y = r.uniform(0, s, n), r.uniform(0, s, n)
    f = (ph(x, y) + .10 * t(x, y)) % 1                                          # 0 是沟底，往上是受光的脊顶，再往上翻到背光
    v = np.interp(f, [0, .10, .17, .30, .50, .72, .90, 1], [.07, .10, .38, .50, .62, .54, .34, .07]) + .035 * t(x, y) + r.normal(0, .03, n)
    o = np.argsort(np.abs(f - .5) * -1 + r.normal(0, .06, n))                   # 先画沟，后画脊
    x, y, v = x[o], y[o], v[o]
    many(p, [np.stack([x, y], 1)], [dirn(x, y) + r.normal(0, .07, n)], [r.uniform(.030, .095, n)], [r.uniform(.006, .015, n)], [D(v, np.clip(.5 + .13 * t(x, y) + r.normal(0, .05, n), .05, .95), v)], "leaf", .08)
    ridge = lambda x, y: ((((ph(x, y) + .10 * t(x, y)) % 1) > .25) & (((ph(x, y) + .10 * t(x, y)) % 1) < .80)).astype(float)
    p.strokes(420, (.004, .009), (.014, .036), ang=lambda x, y: dirn(x, y) + r.normal(0, .25, len(x)), brush="leaf", mask=ridge, rgb=lambda x, y: D(r.uniform(.18, .32, len(x)), .5, .2), grain=.04)   # 横裂
    p.strokes(520, (.04, .11), (.003, .007), ang=lambda x, y: dirn(x, y), brush="leaf", mask=ridge, rgb=lambda x, y: D(r.uniform(.70, .86, len(x)), .55, .9), grain=.04)
    return p


ALL = dict(grass=grass, dirt=dirt, asphalt=asphalt, gravel=gravel, concrete=concrete, sand=sand, litter=litter, rock=rock, moss=moss, bark=bark)
DATA = dict(moss="TEX_M17_MossData", bark="TEX_M17_BarkData")   # 只给景点包配色用，不进网页


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(ALL) + [k.lower() for k in SKINS]
    dest = os.environ.get("M17_OUT", OUT)
    os.makedirs(dest, exist_ok=True)
    todo = [k for k in SKINS if k.lower() in args]
    for k in [a for a in args if a in ALL]:
        im = ALL[k]().render(samples=16, want_brk=False)
        src, out = bpy.path.abspath(im.filepath_raw), os.path.join(WORK if k in DATA and dest == OUT else dest, DATA.get(k, "TEX_M17_" + k.capitalize()) + ".jpg")
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "88", src, "--out", out], check=True, stdout=subprocess.DEVNULL)
        a = np.array(im.pixels[:]).reshape(1024, 1024, 4)[..., :3]
        print(k, "均值", a.mean((0, 1)).round(3), "起伏", a.std((0, 1)).round(3), os.path.getsize(out) // 1024, "KB")
    skins(todo)


main()
