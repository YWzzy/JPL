"""《风过青湾》M8 主角的两套换装：旅馆浴衣（可外披短羽织）与入浴用的湯浴み着。导出资产包 hero_yukata。

    Blender -b --factory-startup --python-exit-code 1 --python m8_yukata.py
    环境变量 M8_YUKATA_CHECK=目录 出检查图；M8_YUKATA_VIEW=名字,名字 只出其中几张；M8_YUKATA_NOPACK=1 不导出

骨架、放样、权重、上色都借 m4_hero（同一副 72 根骨头，网页把这些网格直接绑到主角现有的骨头上）。
穿新衣时隐藏 HERO_cloth / bamboo / bundle / rib / sail，保留 HERO_skin 和 HERO_hair。
HERO_skin 只有：头、耳、颈（到锁骨高 1.06）、上臂下半截到手（肩下 12 cm 起）。胸口、肩、腿、脚都没有，这里补上：
  浴衣领口里的胸口归 YUKATA_robe，小腿归 YUKATA_feet；入浴衣领口里的胸口归 BATH_robe，膝、小腿、赤脚归 BATH_limbs。
下摆的走法：腰以下按左右归大腿、膝以下归小腿，正中两腿各半，大腿一带再掺一部分裙骨 sk*。衣服里面不另做腿，所以怎么迈步都不会穿出来。
里外襟、下摆里折与外层共用方位和高度、只沿前后错开（见 robe、wrap_sheet），两腿拉开时各层平行，不会互相戳出黑边。
"""
import importlib.util
import json
import math
import os
import sys
import types

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def load_hero():
    """m4_hero 末尾直接调用 main() 会重新导出主角包，所以去掉那一行再载入。"""
    path = os.path.join(HERE, "m4_hero.py")
    src = open(path, encoding="utf-8").read()
    mod = types.ModuleType("wb_m4_hero_parts")
    mod.__file__ = path
    exec(compile(src[:src.rindex("\nmain()")], path, "exec"), mod.__dict__)
    return mod


H = load_hero()
K, X = H.K, H.X
TAU, pi, unit, sm, spl, IDX = K.TAU, math.pi, K.unit, H.sm, H.spl, H.IDX
SH, ARM, UP, FO = H.SH, H.ARM, H.UP, H.FO
OUTV, BACKV = np.array([math.cos(H.A), 0, math.sin(H.A)]), np.array([0.0, 1.0, 0.0])
C = dict(white="#F3EFE6", shade="#CFD6DF", line="#3F6FA2", obi="#D9472F", obi_dk="#A93224", obi_lt="#F3D9A6", lining="#7C8CA3",
         haori="#365480", haori_dk="#243B60", haori_lt="#4A6B98", mark="#F4EFE2", linen="#EFE6D3", linen_dk="#CDBEA2", wet="#BFAE8F", cord="#C9B68F",
         tabi="#F6F3EC", tabi_dk="#CBD0D6", geta="#D8B583", geta_dk="#A67B4C", towel="#F7F4EC", towel_dk="#D3D7DB", stripe="#5C8DBB")
YU = [[(.20, .84), (.15, .52), (.20, .24), (.27, .44), (.42, .68), (.62, .76), (.82, .64), (.86, .44), (.74, .27), (.54, .25), (.42, .36)], [(.55, .97), (.60, .62), (.56, .30), (.36, .03)]]


# ============================================================================ 贴图：白底蓝染的浴衣料
def tex_yukata():
    """一格 0.6 m：三座蓝染的富士山，山脚压着青海波，空处几只千鸟和水点。全部用一粒粒墨点连成笔画，边缘不齐，深浅像手染。"""
    def paint():
        p = K.Painter("TEX_M8_Yukata", 1024, 0.6, "#F1EDE4", seed=81)
        r = np.random.default_rng(5)
        G = ["#F4F0E8", "#F1EDE4", "#EDE9E1", "#F2EDE1", "#EEECE7"]
        BL = [K.srgb(c) for c in ("#2F5E93", "#3F72A8", "#5C8DBB", "#8DB1D0", "#BFD3E3")]
        p.strokes(90, (0.14, 0.34), (0.07, 0.18), G, ang=(1.2, 0.5), brush="wash", alpha=0.85, brk=(0.25, 0.75))
        p.strokes(420, (0.07, 0.20), (0.012, 0.030), G, ang=(1.45, 0.16), brush="dry", grain=0.04, jit=0.008)

        def put(xy, d, col, brush="dab", ang=None, L=None, brk=(.35, .65), grain=.10):
            xy = np.asarray(xy, float)
            n = len(xy)
            d = np.broadcast_to(np.asarray(d, float), (n,))
            L = d if L is None else np.broadcast_to(np.asarray(L, float), (n,))
            th = r.uniform(0, TAU, n) if ang is None else np.broadcast_to(np.asarray(ang, float), (n,)).copy()
            c = np.broadcast_to(np.asarray(col, float), (n, 3))
            p.strokes(n, (L, L), (d, d), rgb=c, xy=xy, ang=lambda x, y: th, brush=brush, brk=brk, jit=.012, grain=grain, flip=False)

        def ink(P, w, col, taper=.55):
            """一笔：沿折线排墨点，起笔收笔细，中段带一点粗细抖动。"""
            P = np.asarray(P, float)
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            m = max(6, int(L[-1] / (w * .28)))
            t = np.linspace(0, 1, m)
            q = np.stack([np.interp(t * L[-1], L, P[:, i]) for i in (0, 1)], 1)
            ww = w * (1 - taper * np.abs(2 * t - 1) ** 3) * (1 + .12 * np.sin(t * 17 + r.uniform(0, 6)))
            put(q + r.normal(0, w * .04, (m, 2)), ww, col)

        def fuji(cx, cy, W, Hh):
            """山形：先顺着山坡扫淡蓝，越近山脊越深；留白的雪顶；山脚化进白底。"""
            prof = lambda u: Hh * np.clip(1 - np.abs(u) ** .82, 0, 1) * (np.abs(u) > .11) + Hh * (1 - .11 ** .82) * (np.abs(u) <= .11) * (1 + .03 * np.sin(u * 60))
            n = 620
            u = r.uniform(-.97, .97, n)
            top = prof(u)
            d = r.beta(1.0, 1.7, n)
            y = top * (1 - d) - .0035
            keep = (y > Hh * .05) & (np.abs(u) > .10)
            u, y, d, top = u[keep], y[keep], d[keep], top[keep]
            o = np.argsort(-d)
            u, y, d, top = u[o], y[o], d[o], top[o]
            f = np.clip(d * 1.25 + (1 - top / Hh) * .30, 0, 1)
            col = np.array([K.to_lin(BL[1]) * (1 - q) + K.to_lin("#E3EAEE") * q for q in f])
            col = np.where(col <= .0031308, col * 12.92, 1.055 * col ** (1 / 2.4) - .055)
            slope = np.arctan2(-np.sign(u) * Hh * 1.2, W / 2) + np.where(u < 0, 0, 0)
            put(np.stack([cx + u * W / 2, cy + y], 1), .0062, col, "dry", slope, .026 * (.45 + .55 * np.minimum(1, np.abs(u) * 2.2)), grain=.10)
            # 雪顶：上三分之一盖回白色，下缘锯齿
            uu = np.linspace(-.40, .40, 90)
            zig = Hh * (.60 + .13 * np.abs(((uu * 6.2 + .3) % 1.0) * 2 - 1))
            for a, z0, z1 in zip(uu, zig, prof(uu)):
                if z1 > z0:
                    q = np.linspace(z0, z1 - .001, max(2, int((z1 - z0) / .003)))
                    put(np.stack([np.full(len(q), cx + a * W / 2), cy + q], 1), .0044, K.srgb("#F5F2EB"))
            u = np.linspace(-1, 1, 60)
            P = np.stack([cx + u * W / 2, cy + prof(u)], 1)
            ink(P[3:-3], .0026, BL[0], .75)
            for a in (-.20, -.06, .10, .23):                      # 雪线下的几道山脊
                ink([(cx + a * W / 2 * k, cy + Hh * h) for k, h in ((1.0, .60), (1.45, .42), (1.9, .27))], .0017, BL[1], .9)
            for k, (dx, w) in enumerate(((-.10, .15), (.16, .13), (-.30, .08))):      # 山腰横着一道霞
                put([(cx + dx * W, cy + Hh * (.18 - .07 * k))], .0085, K.srgb("#F3EFE7"), "leaf", 0.02, w * W / .18)

        def waves(cx, cy, nx, ny, R, deep=0):
            """青海波：一排排交错的同心弧，外缘缺角，像拓印没压满。"""
            for j in range(ny)[::-1]:
                for i in range(nx - (j % 2)):
                    if r.random() < .10 and j in (0, ny - 1):
                        continue
                    x, y = cx + (i - (nx - 1) / 2 + .5 * (j % 2)) * 2 * R, cy + j * R * .62
                    a = np.linspace(.06, pi - .06, 24)
                    q = [(x + R * k * c, y + R * k * s) for k in np.arange(.06, .95, .075) for c, s in zip(np.cos(a), np.sin(a))]
                    put(q, R * .16, K.srgb("#F3F0E9"))
                    for k, c, w in ((.93, BL[deep], .0025), (.64, BL[deep + 1], .0021), (.36, BL[deep + 2], .0019)):
                        ink(np.stack([x + R * k * np.cos(a), y + R * k * np.sin(a)], 1) + r.normal(0, .0003, (24, 2)), w, c, .35)

        def chidori(cx, cy, s, flip, col):
            """千鸟：滚圆的身子、小圆头、一片往后扬的翅、三道短尾，脚下两点水。"""
            f = lambda x, y: (cx + x * s * flip, cy + y * s)
            for a in np.linspace(0, 1, 18):
                put([f(-.34 + .62 * a, -.06 + .10 * a)], s * (.22 + .38 * math.sin(pi * min(1, .10 + a * .80)) ** .9), col)
            put([f(.36, .13)], s * .36, col)
            ink([f(.50, .15), f(.60, .13), f(.70, .08)], s * .085, col, .8)
            for x1, y1, w in ((-.52, .60, .20), (-.34, .66, .20), (-.16, .62, .18)):       # 翅：三片羽并在一起
                ink([f(.10, .04), f(x1 * .45, y1 * .62), f(x1, y1)], s * w, col, .75)
            for dy in (-.10, .0, .09):
                ink([f(-.36, -.06 + dy * .5), f(-.68, -.02 + dy * 1.5)], s * .080, col, .7)
            put([f(.42, .17)], s * .065, K.srgb("#F6F3EC"))

        def asagao(cx, cy, R_, a0, deep=1):
            """牵牛花：五瓣圆喇叭，瓣心一道白星，旁边一片三裂的叶、一根卷须。"""
            f = lambda q, a: (cx + q * R_ * math.cos(a), cy + q * R_ * math.sin(a))
            g = a0 + 2.5
            for da, L in ((0, 1.35), (.62, .95), (-.62, .95)):
                ink([f(.95, g), f(1.25, g + da * .4), f(1.05 + L * .72, g + da * .75)], R_ * .50, BL[3], .95)
                ink([f(1.0, g), f(1.02 + L * .60, g + da * .72)], R_ * .06, BL[1], .8)
            t = np.linspace(0, 1, 30)
            ink(np.stack([cx + R_ * (1.0 + .9 * t) * np.cos(a0 - 1.0) + R_ * .28 * t * np.cos(t * 13), cy + R_ * (1.0 + .9 * t) * np.sin(a0 - 1.0) + R_ * .28 * t * np.sin(t * 13)], 1), R_ * .075, BL[2], .6)
            for q in np.linspace(1, .06, 16):                      # 由外往里一圈圈变浅
                a = np.arange(int(70 * q) + 8) * TAU / (int(70 * q) + 8)
                rr = q * (1 + .055 * np.cos(5 * (a - a0)))
                put(np.stack([cx + R_ * rr * np.cos(a), cy + R_ * rr * np.sin(a)], 1), R_ * .20, np.asarray(BL[deep]) * min(1, .15 + q) ** .6 + (1 - min(1, .15 + q) ** .6) * K.srgb("#F4F1EA"))
            for i in range(5):
                a = a0 + i * TAU / 5 + TAU / 10
                ink([f(.08, a), f(.45, a), f(.84, a)], R_ * .15, K.srgb("#F4F1EA"), .95)
            put([(cx, cy)], R_ * .26, K.srgb("#F7F1DC"))

        fuji(.165, .085, .235, .098)
        fuji(.455, .300, .205, .088)
        fuji(.120, .465, .185, .080)
        waves(.180, .026, 5, 3, .0200)
        waves(.475, .244, 4, 3, .0185, 1)
        waves(.110, .414, 4, 2, .0190)
        waves(.445, .515, 3, 2, .0170, 1)
        for x, y, s, f, c in ((.375, .150, .042, 1, 1), (.548, .175, .034, -1, 2), (.330, .395, .036, 1, 2), (.262, .285, .042, -1, 1), (.050, .300, .034, 1, 2), (.335, .575, .038, 1, 1), (.558, .440, .034, -1, 2)):
            chidori(x, y, s, f, BL[c])
        asagao(.440, .088, .0240, .5)
        asagao(.505, .050, .0165, 2.4, 2)
        asagao(.300, .480, .0220, 1.2)
        asagao(.590, .345, .0190, 2.0, 2)
        asagao(.085, .225, .0200, -.4)
        q = np.array([(.30, .045), (.315, .060), (.292, .068), (.395, .235), (.383, .252), (.205, .405), (.220, .418), (.372, .505), (.514, .508), (.330, .200), (.170, .360), (.430, .185), (.018, .040)])
        put(q, r.uniform(.0035, .0065, len(q)), BL[2])
        p.strokes(110, (0.02, 0.06), (0.0008, 0.0013), ["#E6E4DE", "#F6F4EE", "#E2E5E7"], ang=(1.5, .12), brush="line", brk=(.2, .8))      # 布纹：盖在花样上，压住印花的死板
        return p.render()
    return K.tex("TEX_M8_Yukata", paint)


def mat_skin():
    """与 HERO_skin 同名同参数；Blender 里也乘上顶点色，检查图里才是肤色。"""
    m, nt = K.B.new_mat("MAT_Hero_Skin")
    c = K.attr(nt, "col", "Color")
    nt.emit(nt.haze(nt.mix(nt.smooth(K.raw_light(nt), .42, 1.30), K.V2._shade(nt, c), c), 11000.0))
    m["wb_web"] = json.dumps(dict(flat="#FFFFFF"))
    return m


# ============================================================================ 小工具
class Part(H.Body):
    """在 m4_hero 的 Body 上加：多材质、逐面磨损、每点恰好不超过 4 根骨头。"""

    def add(self, p, col, w, nrm=None, both=False, sway=0.0, mat=0, wear=None):
        n = len(p.V)
        if wear is not None:
            p.wear = np.broadcast_to(np.asarray(wear, float), (len(p.F),)).copy()
        nrm = H.vnormals(p) if nrm is None else nrm
        c = np.broadcast_to(np.asarray(col, float), (n, 3))
        self.g.add(p, c, mat, True)
        # 第 5 大的权重整体减掉再归一：超过 4 根的地方平滑过渡，不会因为硬砍而起折
        w = np.maximum(w - np.sort(w, 1)[:, -5][:, None], 0)
        self.W.append(w / w.sum(1, keepdims=True))
        self.N.append(nrm)
        self.sway.append(np.broadcast_to(np.asarray(sway, float), (n,)))
        if both:
            q = H.mirror(p)
            q.wear = p.wear.copy()
            self.add(q, c, H.swap_lr(w), nrm * [-1, 1, 1], sway=sway, mat=mat)
        return self

    def make(self, name, coll, mats, rig, occ, dist):
        ob = self.build(name, coll, mats[0], rig, occ, dist)
        for m in mats[1:]:
            ob.data.materials.append(m)
        ob.data.polygons.foreach_set("material_index", np.concatenate(self.g.m))
        return ob


def grid(P, uv=None, out=None, loop=False):
    """(m, n, 3) 的点阵 → 一片面。out：大致朝外的方向（同形状或一个向量），法线反了就整片翻过来。"""
    P = np.asarray(P, float)
    m, n, _ = P.shape
    if uv is None:
        du, dv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0), np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)
        uv = np.stack(np.meshgrid(np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)]), -1)
    uv = np.asarray(uv, float)
    F, T = [], []
    for i in range(m - 1):
        for j in range(n if loop else n - 1):
            k = (j + 1) % n
            F.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
            wrap = uv[i, j] + (uv[i, 1] - uv[i, 0]) if k == 0 else None
            wrap2 = uv[i + 1, j] + (uv[i + 1, 1] - uv[i + 1, 0]) if k == 0 else None
            T += [uv[i, j], uv[i, k] if wrap is None else wrap, uv[i + 1, k] if wrap2 is None else wrap2, uv[i + 1, j]]
    p = K.Piece(P.reshape(-1, 3), F, None, np.array(T))
    if out is not None:
        o = np.broadcast_to(np.asarray(out, float), P.shape).reshape(-1, 3)
        if (H.vnormals(p) * o).sum() < 0:
            H.flip(p)
    return p


def tn(key, base):
    return K.tint_of(C.get(key, key), base)


mixc = H.mixc
WHITE1 = np.ones(3)


# ============================================================================ 身子：浴衣的曲面
ZB = [.112, .20, .30, .40, .50, .60, .70, .80, .86, .90, .95, 1.00, 1.045, 1.075, 1.095, 1.110, 1.125]
RX = [.136, .131, .127, .127, .130, .133, .133, .127, .117, .110, .111, .116, .119, .111, .091, .068, .055]
RF = [.110, .103, .095, .090, .090, .092, .096, .100, .095, .090, .092, .093, .088, .078, .066, .056, .050]
RB = [.110, .100, .090, .085, .087, .096, .107, .108, .099, .089, .090, .092, .091, .085, .075, .064, .058]


def folds(a, z):
    """软布褶：腰带上下是细褶，往下摆并成几道斜着走的宽褶。返回径向位移。"""
    k = sm(.84, .30, z)
    big = .0050 * k * np.sin(5 * a + .9 * np.sin(2 * a + .4) + z * 4.0) + .0026 * k * np.sin(11 * a + 1.3 + z * 6.0)
    g = np.exp(-((z - .950) / .022) ** 2) + .8 * np.exp(-((z - .850) / .022) ** 2)
    return big + .0016 * g * np.sin(23 * a + 1.5 * np.sin(3 * a))


def robe(a, z, off=0.0, fold=True, flare=0.0):
    """浴衣表面一点。a 绕身方位（0 正前，绕向她的左手边），z 高度，off 往外让多少。"""
    a, z, off = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float), np.asarray(off, float))
    r = (folds(a, z) if fold else 0) + flare * sm(.80, .44, z)
    c = np.cos(a)
    # 层与层之间的间隔（off）：迈步时前后片在两腿之间被拉斜，沿半径错开的两层会互相穿过；
    # 所以下摆一带正面、背面一律沿前后方向错开，只有体侧才沿半径，怎么拉斜里外次序都不变
    d = np.arctan2(np.sin(a), np.abs(c))
    q = d + (d * sm(.45, 1.15, np.abs(d)) - d) * sm(.80, .60, z)
    return np.stack([(spl(ZB, RX, z) + r) * np.sin(a) + off * np.sin(q), -(np.where(c > 0, spl(ZB, RF, z), spl(ZB, RB, z)) + r) * c - off * np.cos(q) * np.where(c > 0, 1, -1), z], -1)


def robe_w(V, sk=1.0, knee=(.505, .285), b_too=False, hem=.092):
    """权重：上身同罩衫；髋以下左右各归一条腿，正中各半；大腿一带掺裙骨。knee 为大腿→小腿的过渡段。
    hem：下摆处左右过渡的半宽，越往下越宽，两腿之间的布就摊开来拉，不会挤在正中一条缝里。"""
    M = np.zeros((len(V), len(H.BONES)), np.float32)
    x, z = V[:, 0], V[:, 2]
    a = np.arctan2(x, -V[:, 1]) % TAU
    up = sm(.955, 1.015, z)
    mid = sm(.850, .905, z) * (1 - up)
    sh = sm(.066, .112, np.abs(x)) * sm(.985, 1.055, z)
    M[:, IDX["chest"]], M[:, IDX["spine"]] = up * (1 - .75 * sh), mid
    low = 1 - up - mid
    leg = low * sm(.815, .630, z)
    f = .5 + .5 * np.cos(a)
    q = sk * leg * (.10 + .06 * f ** 2 + .04 * (1 - f) ** 2) * (1 if b_too else sm(.45, .57, z))
    e = sm(knee[0], knee[1], z)
    for s, k in ((1, "L"), (-1, "R")):
        g = (np.sign(x) == s) * up * sh
        M[:, IDX["clav." + k]] += g * .45
        M[:, IDX["arm." + k]] += g * .30
        hw = .048 + (hem - .048) * sm(.72, .42, z)
        half = sm(0, 1, .5 + .5 * s * x / hw)
        M[:, IDX["thigh." + k]] += (leg - q) * (1 - e) * half
        M[:, IDX["shin." + k]] += (leg - q) * e * half
    M[:, IDX["hips"]] += low - leg
    i = np.floor(a / (TAU / 8)).astype(int) % 8
    t = sm(0, 1, a / (TAU / 8) - np.floor(a / (TAU / 8)))
    dn = sm(.70, .58, z) if b_too else 0 * z
    for j, wa in ((i, 1 - t), ((i + 1) % 8, t)):
        for n, wb in (("a", 1 - dn), ("b", dn)):
            for v in range(8):
                m = j == v
                M[m, IDX["sk%d%s" % (v, n)]] += (q * wa * wb)[m]
    return M / np.maximum(M.sum(1, keepdims=True), 1e-6)


def edge(knots):
    """襟边：(a, z) 控制点 → 圆顺曲线，和「某高度处襟边在什么方位」的函数。"""
    Kn = np.array(knots, float)
    L = np.r_[0, np.cumsum(np.hypot(np.diff(Kn[:, 0]) * .1, np.diff(Kn[:, 1])))]
    c = spl(L, Kn, np.linspace(0, L[-1], 240))
    return c, lambda z: np.interp(z, c[:, 1], c[:, 0])


def wrap_sheet(rows, E, n, under=.25, top=.0085, surf=robe, usc=.118, low=.0125):
    """一整片裹身的布：从左襟边（压在外面）绕过背后，到右襟边（压在里面）。rows 为 (z, 额外外让)。返回点阵、uv、(a, z) 表。
    腰带以下里外襟重叠约 1 弧度（正中两侧各半），而且两层的竖列落在同样的方位上：权重、折面完全一样，迈步时一起动，不会张开也不会互相戳。"""
    P, T, A, Z = [], [], [], []
    turn = round((n - 1) / (1 + 1.0 / TAU))                          # 一整圈占几列，余下的列就是重叠
    for z, o in rows:
        k = float(sm(.90, .865, z))
        e0 = float(E(z))
        e1 = (TAU - max(e0, -under)) * (1 - k) + (e0 + TAU * (n - 1) / turn) * k
        a = e0 + (e1 - e0) * np.linspace(0, 1, n)
        tp = top + (low - top) * float(sm(.74, .50, z))
        lift = tp * (1 - sm(.35 + .72 * k, 1.1 + .80 * k, a - e0)) - .0015 * sm(TAU - 1.0 + k * (e0 + .45), TAU - .5 + k * (e0 + .42), a)
        a = np.r_[e0 + .16 + (TAU / turn - .16) * k, e0 - .010, a]   # 襟边往里折一道，布就有了厚度
        off = np.r_[tp - .0050, tp * .55, lift] + o
        P.append(surf(a, z, off))
        T.append(np.stack([a * usc, np.full(len(a), z)], 1))
        A.append(a)
        Z.append(np.full(len(a), z))
    return np.array(P), np.array(T), np.array(A), np.array(Z)


def lifted(p, k=.30):
    """腰以下的法线略往上抬。迈步时后腿的布面朝下，原样会映上草地的黄绿反光，在白布上像一块污渍。"""
    n = H.vnormals(p)
    out = (n * p.V * [1, 1, 0]).sum(1) > 0
    n[:, 2] += k * sm(.88, .72, p.V[:, 2]) * out
    return unit(n)


def fold_shade(a, z, k=.55):
    """褶谷里压一点冷灰。"""
    return np.clip(-folds(a, z) / .006, 0, 1) * k


def collar(E_curve, off, w, th=.0042, surf=robe, n=19, z0=None, sec=None, under=-.0055):
    """领子：从左襟（外）沿襟边上肩、绕后颈、下到右襟（里）。返回带子、逐点沿程参数、截面序号。"""
    c = E_curve if z0 is None else E_curve[E_curve[:, 1] >= z0]
    L = np.r_[0, np.cumsum(np.hypot(np.diff(c[:, 0]) * .09, np.diff(c[:, 1])))]
    t = np.linspace(0, L[-1], n)
    a, z = np.interp(t, L, c[:, 0]), np.interp(t, L, c[:, 1])
    a, z = np.r_[a, TAU - a[::-1][1:]], np.r_[z, z[::-1][1:]]
    s = np.linspace(-1, 1, len(a))
    o = off + under * sm(-.1, .6, s)
    o = np.where(s > 0, o + (-.0045 - o) * sm(1.042, 1.012, z), o) if under else o      # 右襟的领过了交叉点就压到左襟底下
    o = o + (np.minimum(o, .0012) - o) * sm(.940, .918, z) if surf is not coat else o    # 都收进腰带里
    P = surf(a, z, o, False) if surf is robe else surf(a, z, o)
    back = sm(1.3, 2.8, np.minimum(a, TAU - a))
    lift = sm(1.035, 1.095, z) * (1 - .72 * back) * .95 + .10
    N = np.stack([np.sin(a), -np.cos(a), lift], 1)
    p = H.band(P, N, w, th)
    return p, a, z


# ============================================================================ 袖
def sleeve(ts, D, F, wt, wb, n=18, droop=.030, corner=.022, seed=0.0, lin=.060, wave=.0028):
    """宽袖。截面在「背后—外侧」平面里：靠手臂处鼓，往背后（抬起小臂时就是往下）收成扁扁的袖袋。
    ts 沿手臂的位置；D 背后伸出多少，F 前面伸出多少，wt / wb 外侧、内侧半厚。最后一圈往里翻成衬里。返回 (外, 里) 两片和权重。"""
    ts = np.asarray(ts, float)
    ph = (np.arange(n) + .5) * TAU / n

    def row(t, i_t, shrink=0.0):
        c, s = np.cos(ph), np.sin(ph)
        d, f, a_, b_ = (np.interp(i_t, ts, q) - shrink for q in (D, F, wt, wb))
        b = np.where(c > 0, d * np.abs(c) ** .80, -f * np.abs(c) ** .92)
        thin = 1 - .60 * sm(.030, max(d, .05), b) * sm(.055, .10, d)
        w = np.where(s > 0, a_, -b_) * np.abs(s) ** .82 * thin
        bag = sm(.02, .12, b) * sm(.10, .28, i_t)
        w = w + wave * np.sin(b * 62 + i_t * 23 + seed) * (.25 + bag) * np.sign(s) * np.abs(s) ** .5 + .004 * bag * np.sin(i_t * 16 + seed)
        tt = t + droop * bag - corner * sm(.70 * d, 1.0 * d, b) ** 2 * sm(.16, .30, i_t) * (d > .07)
        return SH + np.outer(tt, ARM) + np.outer(b, BACKV) + np.outer(w, OUTV), tt, b
    out = [row(t, t) for t in ts]
    te = ts[-1]
    out.append(row(te + .0022, te, .0012))
    inn = [row(te + .0022, te, .0012), row(te - .001, te, .0052), row(te - lin * .5, te - lin * .5, .0062), row(te - lin, te - lin, .0080)]
    P = np.array([q[0] for q in out])
    Q = np.array([q[0] for q in inn])
    rt = lambda L: np.stack([[q[1] for q in L], [q[2] for q in L]], -1)
    ref = lambda R, L: R - np.array([SH + np.outer(q[1], ARM) for q in L])
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[len(ts) // 2], axis=0), axis=1))]
    uv = np.stack([np.tile(per, (len(P), 1)), np.repeat(-np.r_[ts, te + .002][:, None], n, 1) + .9], -1)
    a = grid(P, uv, ref(P, out), True)
    b = grid(Q, None, -ref(Q, inn), True)
    m = len(b.V)                                                   # 衬里尽头收口，里面看不穿
    b.V = np.vstack([b.V, Q[-1].mean(0)])
    fa = [(m - n + j, m - n + (j + 1) % n, m) for j in range(n)]
    nf = len(b.F)
    b2 = K.Piece(b.V, fa)
    if (H.vnormals(b2)[-1] @ ARM) < 0:
        fa = [f[::-1] for f in fa]
    b.F += fa
    b.uv = np.vstack([b.uv, np.zeros((3 * n, 2))])
    b.wear = np.zeros(len(b.F))
    ta, tb = rt(out).reshape(-1, 2), np.vstack([rt(inn).reshape(-1, 2), [te - lin, 0]])
    return a, ta, b, tb


def sleeve_w(tb):
    t, b = tb[:, 0], tb[:, 1]
    r = .046 + .030 * sm(0, .10, b)
    e = sm(UP - r, UP + r, t)
    q = 1 - sm(-.045, -.005, t)
    return H.wt(len(t), chest=.55 * q, clav__L=.45 * q + (1 - q) * (1 - sm(-.02, .045, t)), arm__L=sm(-.02, .045, t) * (1 - e), fore__L=sm(-.02, .045, t) * e)


# ============================================================================ 胸口与颈根的皮肤（HERO_skin 在这里是空的）
def bib(b, surf, mat, drop=-.0095):
    """从颈根顺着锁骨接到领口里面。颜色、材质与 HERO_skin 相同；上沿伸进颈柱里，法线在交接处取颈柱的，所以看不出接缝。"""
    n = 22
    a = np.arange(n) * TAU / n
    rows, nr = [], []
    neck = lambda z, r: np.stack([r * np.sin(a), .009 - r * np.cos(a), np.full(n, z)], 1)
    side = np.stack([np.sin(a), -np.cos(a), 0 * a], 1)
    for z, k in ((1.030, 0), (1.056, 0), (1.074, .10), (1.088, .34), (1.099, .66), (1.108, .90), (1.120, 1.0)):
        P = surf(a, np.minimum(z, 1.10), drop) * [1, 1, 0] + [0, 0, z]
        rows.append(P * (1 - k) + neck(z, .0372 - .0016 * (z > 1.11)) * k)
        nr.append(side)
    p = grid(np.array(rows), None, np.array(nr), True)
    p.uv = p.uv + [5.0, 0.0]                                       # 与 HERO_skin 一样挪开 UV，免得画上五官
    z = p.V[:, 2]
    N = H.vnormals(p)
    k = sm(1.092, 1.108, z)[:, None]
    N = unit(N * (1 - k) + np.tile(side, (len(rows), 1)) * k)
    b.add(p, H.tint("skin", K.srgb("#FFFFFF")), H.wt(len(z), chest=1 - sm(1.075, 1.11, z), neck=sm(1.075, 1.11, z)), N, mat=mat)


def nape(b, E_curve, surf, c, mat, dk="lining"):
    """领口里侧看得见的一圈衬里：从肩头绕过后颈。"""
    q = E_curve[E_curve[:, 0] > .75]
    a, z = (np.interp(np.linspace(0, 1, 11), np.linspace(0, 1, len(q)), q[:, i]) for i in (0, 1))
    a, z = np.r_[a, TAU - a[::-1][1:]], np.r_[z, z[::-1][1:]]
    P = np.array([surf(a, z + .003, -.0010), surf(a, z - .014, -.0050), surf(a, z - .040, -.0065)])
    p = grid(P, None, -np.stack([np.sin(a), -np.cos(a), 0 * a], 1))
    b.add(p, mixc(np.broadcast_to(c["white"], (len(p.V), 3)), c[dk], np.repeat([.15, .5, .9], len(a))), collar_w(p.V), mat=mat)


def lid(b, a, z, surf, col, w, mat, off=-.0062):
    """衣服里面的一层衬：从下面往上看不见空壳。a 用外面那圈布同样的方位，迈步扭斜时两层才不会互相戳。"""
    n = len(a)
    P = np.array([surf(a, z, off), surf(a, z + .022, -.050)])
    p = grid(P, None, (0, 0, -1))
    p.V = np.vstack([p.V, [0, 0, z + .030]])
    m = 2 * n
    fa = [(n + j, n + j + 1, m) for j in range(n - 1)]
    if np.cross(p.V[fa[0][1]] - p.V[fa[0][0]], p.V[m] - p.V[fa[0][0]])[2] > 0:
        fa = [f[::-1] for f in fa]
    p.F += fa
    p.uv = np.vstack([p.uv, np.zeros((3 * len(fa), 2))])
    p.wear = np.zeros(len(p.F))
    b.add(p, col, w(p.V), mat=mat)


def calm(p, it=3):
    """融出来的小件三角乱，法线在邻点间匀几遍，明暗交界就不起锯齿。"""
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in p.F for i in range(len(f))])
    N = H.vnormals(p)
    for _ in range(it):
        M = N * 1.0
        np.add.at(M, e[:, 0], N[e[:, 1]])
        np.add.at(M, e[:, 1], N[e[:, 0]])
        N = unit(M)
    return N


# ============================================================================ 浴衣
E_YU, EZ_YU = edge([(-.50, .10), (-.52, .50), (-.54, .80), (-.545, .872), (-.49, .920), (-.38, .962), (-.15, 1.008), (.07, 1.040), (.36, 1.063), (.75, 1.084), (1.20, 1.101), (1.78, 1.114), (2.45, 1.121), (pi, 1.123)])


def build_robe(b, bp, bc):
    """b 里材质 0 浴衣花布、1 素布、2 皮肤。bp、bc 为两张贴图的平均色。"""
    c = {k: tn(k, bc) for k in C}
    # 里折的两圈与外面那层取同样的高度，迈步时两层平行
    rows = [(.150, -.0078), (.1150, -.0070), (.1125, -.0020), (.1150, .0010), (.150, 0), (.20, 0), (.25, 0), (.30, 0), (.35, 0), (.40, 0), (.45, 0), (.50, 0), (.55, 0), (.60, 0), (.65, 0), (.70, 0), (.74, 0),
            (.780, 0), (.815, 0), (.8245, .0010), (.8235, .0062), (.831, .0070), (.850, .0045), (.866, .0010), (.895, -.0010), (.930, .0010), (.938, .0060), (.955, .0050), (.980, .0015), (1.005, 0), (1.028, 0), (1.046, 0), (1.064, 0), (1.080, 0), (1.094, 0), (1.106, 0), (1.115, 0), (1.121, 0)]
    P, uv, A, Z = wrap_sheet(rows, EZ_YU, 44)
    side = np.stack([np.sin(A), -np.cos(A), 0 * A], -1)
    m, n = A.shape
    p = grid(P, uv, side)
    k = fold_shade(A, Z)
    k = np.maximum(k, .5 * np.exp(-((Z - .821) / .006) ** 2))
    k[0:2] = 1.0
    k[:, 0] = 1.0
    k[4:, 1] = .9                                                  # 襟边一道压线
    col = mixc(np.ones((m * n, 3)), K.to_lin(C["shade"]) / K.to_lin(C["white"]), k.ravel())
    col[:2 * n] = K.to_lin("#9FB0C4")
    wear = np.zeros((m - 1, n - 1))
    wear[2] = .5
    wear[:, 1] = .35
    b.add(p, col, robe_w(robe(A.ravel(), Z.ravel(), 0, False)), lifted(p), wear=wear.ravel())
    lid(b, A[3, 2:], .150, robe, c["lining"], robe_w, 1, -.0082)
    # 领：素白，贴着外缘压一道细蓝线
    q, a, z = collar(E_YU, .0098, .033, z0=.862)
    sc = np.r_[np.tile(np.arange(8), len(a)), 0, 0]
    b.add(q, np.where(np.isin(sc, (5,))[:, None], c["line"], mixc(np.broadcast_to(c["white"], (len(sc), 3)), c["shade"], np.isin(sc, (0, 6, 7)) * .55)), collar_w(q.V), mat=1, wear=.15)
    bib(b, robe, 2)
    nape(b, E_YU, robe, c, 1)
    # 袖
    ts = np.array([-.040, -.026, -.008, .018, .048, .080, .112, .144, .172, .200, .230, .262, .294, .318, .332])
    D = np.interp(ts, [-.040, 0, .06, .11, .15, .19, .24, .30, .332], [.034, .054, .062, .070, .092, .118, .134, .140, .140])
    F = np.interp(ts, [-.040, 0, .06, .15, .332], [.030, .049, .052, .051, .052])
    wt = np.interp(ts, [-.040, -.026, 0, .04, .09, .332], [.003, .010, .021, .034, .042, .046])
    wb = np.interp(ts, [-.040, 0, .06, .14, .332], [.026, .054, .053, .046, .044])
    p, ta, q, tb = sleeve(ts, D, F, wt, wb)
    dk = np.clip(-np.sin(ta[:, 1] * 62 + ta[:, 0] * 23), 0, 1) * .40 * sm(.02, .10, ta[:, 1]) + .30 * sm(.03, -.05, ta[:, 0])
    b.add(p, mixc(np.ones((len(dk), 3)), K.to_lin(C["shade"]) / K.to_lin(C["white"]), dk), sleeve_w(ta), both=True, wear=np.repeat(np.r_[np.zeros(len(ts) - 2), .4, .5], 18))
    b.add(q, mixc(np.broadcast_to(c["white"], (len(tb), 3)), c["lining"], np.r_[np.repeat([.0, .35, .9, 1.0], 18), 1]), sleeve_w(tb), both=True, mat=1)
    build_obi(b, c)


def collar_w(V):
    w = robe_w(V)
    k = sm(1.085, 1.130, V[:, 2])[:, None] * .22
    n = np.zeros_like(w)
    n[:, IDX["neck"]] = 1
    return w * (1 - k) + n * k


def build_obi(b, c):
    """朱红细腰带：两道横褶、一条米色织纹；背后打蝴蝶结，结沿着腰背的弧度贴住，羽织才盖得下。"""
    n = 40
    a = np.arange(n) * TAU / n
    rows = [(.8700, .0010), (.8705, .0088), (.8760, .0112), (.8830, .0108), (.8885, .0088), (.8915, .0112), (.8945, .0116), (.8955, .0116), (.9000, .0116), (.9010, .0116), (.9080, .0104), (.9130, .0112), (.9190, .0104), (.9215, .0082), (.9218, .0010)]
    tilt = lambda z: z - .004 * np.cos(a) + .0012 * np.sin(3 * a)
    wob = .0010 * np.sin(4 * a + 1)
    P = np.array([robe(a, tilt(z), o + .002 + wob * (o > .005), False) for z, o in rows])
    p = grid(P, None, np.stack([np.sin(a), -np.cos(a), 0 * a], 1), True)
    k = np.repeat([.8, .25, 0, .1, .7, .1, 0, 0, 0, 0, .1, .45, 0, .2, .8], n)
    col = mixc(np.broadcast_to(c["obi"], (len(k), 3)), c["obi_dk"], k)
    col = np.where(np.repeat([r in (7, 8) for r in range(len(rows))], n)[:, None], c["obi_lt"], col)
    b.add(p, col, robe_w(robe(np.tile(a, len(rows)), np.repeat([r[0] for r in rows], n), 0, False)), mat=1, wear=np.repeat([.2, .4, .1, 0, 0, .1, 0, 0, 0, 0, 0, .1, .3, .2], n))
    zc = .899
    knot = robe_w(np.array([[0, .10, zc]]))
    rigid = lambda V: np.repeat(knot, len(V), 0)
    on = lambda ang, z, off: robe(pi - np.asarray(ang), z, off, False)
    for s, dz, big in ((1, 0, 1.0), (-1, -.004, .94)):
        t = np.linspace(.04, .96, 15) * TAU
        u = (1 - np.cos(t)) / 2                                    # 0 结处 → 1 圈尾
        ang = s * (.05 + .86 * big * u)
        z = zc + dz + .010 * np.sin(u * pi) - .024 * u ** 2.2 + .0035 * np.sin(t)
        off = .0225 + .0125 * np.sin(t) * (.55 + .45 * u) + .004 * u
        P = on(ang, z, off)
        ctr = on(ang, z, np.full(len(t), .0225 + .002))
        N = (P - ctr) + .0015 * np.stack([np.sin(ang) * u, -np.cos(ang) * 0, 0 * u], 1)
        T = unit(np.gradient(P, axis=0))
        N = unit(np.cross(T, np.tile([0, 0, 1.0], (len(P), 1))))
        N = N if (N * (P - ctr)).sum() > 0 else -N
        w = (.020 + .024 * np.sin(np.clip(u, 0, 1) * pi / 2) ** .8) * big
        q = H.band(P, N, w, .0021)
        sc, uu = np.r_[np.tile(np.arange(8), len(t)), 7, 7], np.r_[np.repeat(u, 8), 0, 0]
        k = np.clip(.75 * (sc == 7) + .55 * (1 - uu) ** 2 + .35 * np.isin(sc, (0, 6)), 0, 1)
        col = mixc(np.broadcast_to(c["obi"], (len(sc), 3)), c["obi_dk"], k)
        b.add(q, col, rigid(q.V), mat=1, wear=.2)
        # 垂下的两条带尾
        d = np.array([0, .16, .32, .48, .62, .775, .785, .87, .88, 1.0])   # 两两挨着的圈：带尾那道米色织纹的边才利落
        L = .150 if s > 0 else .128
        z = zc - .008 - L * d
        P = on(s * (.06 + .24 * d - .05 * np.sin(d * 5)), z, .0165 + .004 * np.sin(d * 7 + s) + .002 * (z < .80))
        N = P * [1, 1, 0]
        w = np.interp(d, [0, .15, 1], [.016, .028, .036])
        q = H.band(P, N, w, .0019)
        end = slice(9 * 8, 10 * 8)
        q.V[end, 2] += s * (q.V[end, 0] - P[-1, 0]) * .55           # 斜剪的带尾
        dd, sc = np.r_[np.repeat(d, 8), 0, 1], np.r_[np.tile(np.arange(8), 10), 7, 7]
        col = mixc(np.broadcast_to(c["obi"], (len(dd), 3)), c["obi_dk"], np.clip(.8 * (1 - dd) ** 4 + .6 * (sc == 7) + .3 * np.isin(sc, (0, 6)), 0, 1))
        col = np.where(((dd > .78) & (dd < .875) & (sc != 7))[:, None], c["obi_lt"], col)
        b.add(q, col, robe_w(robe(np.arctan2(q.V[:, 0], -q.V[:, 1]), q.V[:, 2], 0, False)), mat=1, sway=.003 * dd ** 1.5, wear=.15)
    q = H.ellipsoid(on(0.0, zc - .001, .0290), (.0155, .0120, .0205), 12, 8)
    zq = (q.V[:, 2] - zc) / .02
    b.add(q, mixc(np.broadcast_to(c["obi"], (len(zq), 3)), c["obi_dk"], .5 * np.abs(zq) ** 2 + .3 * np.clip(np.sin(q.V[:, 0] * 520), 0, 1)), rigid(q.V), mat=1, wear=.2)


# ============================================================================ 羽织（半纏）
E_HA, EZ_HA = edge([(.300, .690), (.285, .80), (.300, .90), (.36, .97), (.50, 1.022), (.76, 1.056), (1.12, 1.082), (1.55, 1.101), (2.15, 1.113), (pi, 1.117)])


def coat(a, z, off=0.0):
    """羽织的曲面：离浴衣一指宽；后腰顺着蝴蝶结鼓起来，再直直垂下去。"""
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
    d = np.abs((a % TAU) - pi)
    bow = np.where(z > .893, np.exp(-((z - .893) / .052) ** 2), 1 - .28 * sm(.893, .72, z)) * (1 - sm(.80, 1.30, d))
    base = .0115 + .010 * sm(1.08, .93, z) + .004 * sm(.80, .70, z)
    k = sm(1.0, .75, z)
    f = .0030 * k * np.sin(9 * a + 1.2 * np.sin(2 * a) + z * 5) + .0014 * k * np.sin(17 * a + 2)
    return robe(a, z, base + .0345 * bow + f + off, False)


def build_haori(b, bc):
    c = {k: tn(k, bc) for k in C}
    rows = [(.760, -.0045), (.706, -.0045), (.6975, -.0015), (.7000, .0010), (.725, 0), (.760, 0), (.800, 0), (.840, 0), (.875, 0), (.910, 0), (.945, 0), (.980, 0), (1.010, 0), (1.035, 0), (1.055, 0), (1.074, 0), (1.090, 0), (1.103, 0), (1.112, 0), (1.1165, 0)]
    P, uv, A, Z = [], [], [], []
    n = 32
    for z, o in rows:
        e = float(EZ_HA(z))
        a = np.linspace(e, TAU - e, n)
        a = np.r_[e + .10, e - .012, a, TAU - e + .012, TAU - e - .10]
        off = np.r_[-.0045, -.0015, np.zeros(n), -.0015, -.0045] + o
        P.append(coat(a, z, off))
        A.append(a)
        Z.append(np.full(n + 4, z))
    P, A, Z = np.array(P), np.array(A), np.array(Z)
    p = grid(P, np.stack([A * .125, Z], -1), np.stack([np.sin(A), -np.cos(A), 0 * A], -1))
    f = np.sin(9 * A + 1.2 * np.sin(2 * A) + Z * 5) * sm(1.0, .75, Z)
    col = mixc(np.broadcast_to(c["haori"], (A.size, 3)), c["haori_dk"], np.clip(-f, 0, 1).ravel() * .6)
    col = mixc(col, c["haori_lt"], np.clip(f, 0, 1).ravel() * .35)
    ln = np.zeros(A.shape)
    ln[:2] = 1
    ln[:, 0] = ln[:, -1] = 1
    col = mixc(col, tn("#8FA3B8", bc), ln.ravel())
    wear = np.zeros((len(rows) - 1, n + 3))
    wear[2] = .7
    wear[3] = .25
    under = robe(A.ravel(), Z.ravel(), 0, False)
    b.add(p, col, robe_w(under), wear=wear.ravel())
    # 下摆两道白线
    for z, w in ((.7225, .0042), (.7325, .0018)):
        a = np.linspace(float(EZ_HA(z)) + .13, TAU - float(EZ_HA(z)) - .13, 40)
        q = grid(np.array([coat(a, z - w / 2, .0024), coat(a, z + w / 2, .0024)]), None, np.stack([np.sin(a), -np.cos(a), 0 * a], 1))
        b.add(q, c["mark"], robe_w(robe(np.tile(a, 2), np.full(80, z), 0, False)))
    # 领：比身子深半档，中间一道缝
    q, a, z = collar(E_HA, .0062, .030, .0040, coat, 18, under=0.0)
    sc = np.r_[np.tile(np.arange(8), len(a)), 0, 0]
    av, zv = np.arctan2(q.V[:, 0], -q.V[:, 1]), q.V[:, 2]
    b.add(q, mixc(mixc(np.broadcast_to(tn("#2C456C", bc), (len(sc), 3)), c["haori_dk"], np.isin(sc, (0, 6, 7)) * .7), c["haori_lt"], (sc == 3) * .8), collar_w(robe(av, zv, 0, False)), wear=.45)
    # 袖：比浴衣的袖大一圈、短一截，底下露出一道花布
    ts = np.array([-.040, -.026, -.008, .018, .048, .080, .112, .144, .172, .200, .230, .262])
    D = np.interp(ts, [-.040, 0, .06, .11, .15, .19, .24, .30], [.041, .063, .071, .080, .102, .128, .145, .151])
    F = np.interp(ts, [-.040, 0, .06, .15, .30], [.036, .057, .060, .060, .062])
    wt = np.interp(ts, [-.040, -.026, 0, .04, .09, .30], [.012, .019, .031, .044, .052, .057])
    wb = np.interp(ts, [-.040, 0, .06, .30], [.032, .063, .062, .055])
    p, ta, q, tb = sleeve(ts, D, F, wt, wb, 18, .030, .022, 0.0, .050)
    dk = np.clip(-np.sin(ta[:, 1] * 62 + ta[:, 0] * 23), 0, 1) * .5 * sm(.02, .10, ta[:, 1]) + .35 * sm(.03, -.05, ta[:, 0])
    b.add(p, mixc(np.broadcast_to(c["haori"], (len(dk), 3)), c["haori_dk"], dk), sleeve_w(ta), both=True, wear=np.repeat(np.r_[np.zeros(len(ts) - 2), .5, .7], 18))
    b.add(q, mixc(np.broadcast_to(c["haori"], (len(tb), 3)), tn("#6F859E", bc), np.r_[np.repeat([0, .7, 1, 1], 18), 1]), sleeve_w(tb), both=True)
    # 胸前小「ゆ」两枚，背后一枚圆紋
    yu(b, coat, .66, .985, .036, c["mark"], .0040)
    yu(b, coat, -.66, .985, .036, c["mark"], .0040)
    yu(b, coat, pi, 1.003, .062, c["mark"], .0072)
    t = np.linspace(0, TAU, 33)
    ring = lambda r: coat(pi - r * np.cos(t) / .137, 1.003 + r * np.sin(t), .0028)
    q = grid(np.array([ring(.0440), ring(.0475)]), None, (0, 1, 0))
    b.add(q, c["mark"], robe_w(q.V))
    # 羽织紐：两股细绳在胸前打个小结，坠两粒绒球
    z = .955
    e = float(EZ_HA(z))
    L_, R_ = coat(e + .05, z, .009), coat(-e - .05, z, .009)
    m = np.array([0, min(L_[1], R_[1]) - .010, z - .020])
    for A_ in (L_, R_):
        t = np.linspace(0, 1, 7)[:, None]
        r = H.sweep(A_ * (1 - t) + m * t + np.array([0, -.004, -.006]) * np.sin(t * pi), np.full(7, .0024), 5)
        b.add(r, c["mark"], robe_w(r.V))
    b.add(H.ellipsoid(m, (.0065, .0055, .0060), 8, 5), c["mark"], robe_w(np.repeat(m[None], 34, 0))[:len(H.ellipsoid(m, (.0065, .0055, .0060), 8, 5).V)])
    for s in (1, -1):
        g = m + [s * .010, -.001, -.034 - .004 * s]
        r = H.sweep([m, (m + g) / 2 + [s * .002, 0, 0], g], np.full(3, .0021), 5)
        b.add(r, c["mark"], robe_w(np.repeat(m[None], len(r.V), 0)), sway=.002)
        r = H.ellipsoid(g - [0, 0, .006], (.0085, .0080, .0085), 9, 6)
        b.add(r, mixc(np.broadcast_to(c["mark"], (len(r.V), 3)), c["shade"], sm(g[2], g[2] - .016, r.V[:, 2]) * .7), robe_w(np.repeat(m[None], len(r.V), 0)), sway=.003)


def yu(b, surf, a0, z0, size, col, w):
    """贴着衣面的「ゆ」字：两笔扁带，起收笔略尖。"""
    ca = abs(math.cos(a0))
    for st in YU:
        P = np.array(st)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        t = np.linspace(0, 1, 4 * len(P) - 6)
        q = spl(L, P, t * L[-1]) - [.5, .5]
        T = unit(np.gradient(q, axis=0))
        n = np.stack([-T[:, 1], T[:, 0]], 1) * (w / size * .5 * (.62 + .38 * np.sin(np.clip(t * 1.25 + .12, 0, 1) * pi)))[:, None]
        # 从外面看字要正：胸前 a 往她左手边增大，对看的人是往右
        pt = lambda xy: surf(a0 + xy[:, 0] * size / (.137 if ca > .9 else .124), z0 + xy[:, 1] * size, .0026)
        face = unit(np.array([math.sin(a0), -math.cos(a0), 0]))
        g = grid(np.array([pt(q + n), pt(q - n)]), None, face)
        ok = [i for i, f in enumerate(g.F) if min(np.cross(g.V[f[j]] - g.V[f[j - 1]], g.V[f[(j + 1) % 4]] - g.V[f[j]]) @ face for j in range(4)) > 0]
        g.uv, g.F, g.wear = np.concatenate([g.uv[4 * i:4 * i + 4] for i in ok]), [g.F[i] for i in ok], np.zeros(len(ok))
        b.add(g, col, robe_w(robe(np.arctan2(g.V[:, 0], -g.V[:, 1]), g.V[:, 2], 0, False)))


# ============================================================================ 足袋与木屐
def build_feet(b, bc, bw):
    """材质 0 素布、1 木、2 皮肤。木屐整只跟 toe 骨：蹬地时木屐平贴地面、脚跟先抬离屐面，和真的走法一样，屐齿也不会戳进地里。"""
    c = {k: tn(k, bc) for k in C}
    w_ = {k: tn(k, bw) for k in ("geta", "geta_dk")}
    x0, T0 = .056, .031
    white = K.srgb("#FFFFFF")
    # 小腿：只露下摆底下那一截
    z = np.array([.166, .150, .132, .115, .098])
    q = H.sweep(np.stack([0 * z + x0 - .001, np.array([.003, .003, .003, .004, .005]), z], 1), [.0245, .0270, .0282, .0285, .0285], 14, cap=(True, False))
    q.uv = q.uv + [5.0, 0]
    zz = q.V[:, 2]
    f = sm(.155, .085, zz)
    b.add(q, H.tint("skin", white), H.wt(len(zz), shin__L=1 - f, foot__L=f), both=True, mat=2)

    def w(y, z):
        f = sm(.155, .085, z)
        t = f * sm(-.050, -.088, y)
        return H.wt(len(y), shin__L=1 - f, foot__L=f - t, toe__L=t)
    E = H.ellipsoid
    up = H.fuse([H.sweep([(x0, .005, z) for z in (.121, .105, .085, .060)], [.0318, .0318, .0312, .0300], 16),
                 E((x0, .018, .060), (.0290, .0330, .0300)), E((x0 + .001, -.022, .061), (.0290, .0520, .0300)), E((x0 + .003, -.058, .049), (.0335, .0400, .0215)),
                 E((x0 - .0165, -.092, .0445), (.0130, .0270, .0140)), E((x0 + .0135, -.086, .0435), (.0200, .0270, .0135))], .0046, 4, .088)
    up.V[:, 2] = np.maximum(up.V[:, 2], T0 + .0005)
    y, z = up.V[:, 1], up.V[:, 2]
    k = np.clip(.65 * sm(.046, .032, z) + .8 * np.exp(-((up.V[:, 0] - (x0 - .0030)) / .0024) ** 2) * sm(-.068, -.085, y) + .5 * np.exp(-((z - .114) / .003) ** 2), 0, 1)
    b.add(up, mixc(np.broadcast_to(c["tabi"], (len(y), 3)), c["tabi_dk"], k), w(y, z), calm(up, 2), both=True)
    q = H.sweep([(x0, .005, z) for z in (.1165, .1215, .1225, .1185)], [.0322, .0332, .0318, .0290], 16, cap=(False, False))       # 袜口
    b.add(q, mixc(np.broadcast_to(c["tabi"], (len(q.V), 3)), c["tabi_dk"], np.repeat([.6, 0, .1, .9], 16)), w(q.V[:, 1], q.V[:, 2]), both=True)
    for zz in (.070, .088):                                   # 足袋内侧的小扣
        g = E((x0 - .0300, .012, zz), (.0022, .0040, .0032), 6, 4)
        b.add(g, c["obi_lt"], w(g.V[:, 1], g.V[:, 2]), both=True)
    # 木屐：圆角屐面，中段收腰；前后两道齿
    n = 24
    a = (np.arange(n) + .5) * TAU / n
    sup = lambda v, e: np.sign(v) * np.abs(v) ** e
    yy = -.034 - .095 * sup(np.cos(a), .72)
    hw = spl([-.130, -.115, -.080, -.040, 0, .035, .062], [.0345, .0385, .0395, .0370, .0350, .0355, .0325], yy)
    pl = np.stack([x0 + .001 + hw * sup(np.sin(a), .55), yy], 1)
    ctr = np.array([x0 + .001, -.034])
    q = H.rings(np.array([np.column_stack([ctr + (pl - ctr) * k_, np.full(n, z_)]) for z_, k_ in ((.0165, .965), (.0190, .995), (.0275, 1.0), (.0310, .972))]), cap=(True, True))
    uv = []
    for f_ in q.F:                                                 # 木纹顺着脚的方向
        v = q.V[list(f_)]
        flat = abs(np.cross(v[1] - v[0], v[2] - v[0])[2]) > .5 * np.linalg.norm(np.cross(v[1] - v[0], v[2] - v[0]))
        uv.append(np.stack([v[:, 1] + .3, v[:, 0] if flat else v[:, 2] + .07], 1))
    q.uv = np.concatenate(uv)
    toe = lambda V: H.wt(len(V), toe__L=1.0)
    top = q.V[:, 2] > .030
    kk = np.r_[np.repeat([.9, .35, .15, .0], n), 0, 0] + top * .35 * (np.exp(-((q.V[:, 0] - x0) / .03) ** 2 - ((q.V[:, 1] + .03) / .07) ** 2))
    b.add(q, mixc(np.broadcast_to(w_["geta"], (len(kk), 3)), w_["geta_dk"], kk), toe(q.V), both=True, mat=1, wear=np.r_[np.repeat([.2, .1, .8], n), np.full(len(q.F) - 3 * n, .15)])
    for y_, d in ((-.080, .0100), (.022, .0100)):
        P = [np.array([(x0 + .001 + sx * hw_, y_ + sy * d_, z_) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]) for z_, hw_, d_ in ((0, .0345, d * 1.12), (.0025, .0352, d * 1.18), (.0170, .0335, d))]
        g = H.rings(np.array(P), cap=(True, True)).box_uv(along=None)
        g.uv = g.uv[:, ::-1] * [1, 1]
        b.add(g, mixc(np.broadcast_to(w_["geta"], (len(g.V), 3)), w_["geta_dk"], np.r_[np.repeat([1.0, .7, .5], 4), 1, .5]), toe(g.V), H_flat(g), both=True, mat=1, wear=.5)
    # 鼻緒：趾缝里一根竖绳，左右各一条软带压过脚背
    pin = np.array([x0 - .0030, -.080, .0600])
    g = H.sweep([pin + [0, -.006, -.030], pin + [0, -.004, -.012], pin], [.0032, .0034, .0040], 6)
    b.add(g, c["obi_dk"], toe(g.V), both=True)
    for ex in (x0 + .0365, x0 - .0325):
        t = np.linspace(0, 1, 8)[:, None]
        e = np.array([ex, -.012, .0310])
        s = np.sign(ex - x0)
        P = pin * (1 - t) + e * t + np.array([s * .0085, .000, .0170]) * np.sin(np.minimum(t * 1.05, 1) * pi) ** .85
        P[0] = pin
        N = P - np.array([x0, 0, .040]) * [1, 0, 1] - P * [0, 1, 0]
        g = H.band(P, N, np.interp(t[:, 0], [0, .3, 1], [.0075, .0110, .0085]), .0034)
        v = g.V
        fw = .92 * sm(-.082, -.050, v[:, 1]) * sm(.034, .056, v[:, 2])
        b.add(g, mixc(np.broadcast_to(c["obi"], (len(v), 3)), c["obi_dk"], np.r_[np.tile([.6, .2, 0, 0, 0, .2, .6, 1], 8), 0, 0]), H.wt(len(v), toe__L=1 - fw, foot__L=fw), both=True)


def H_flat(p):
    """棱角分明的小木块：法线按面的朝向摊到顶点，底面另说。"""
    c = p.V.mean(0)
    return unit((p.V - c) * [1.0, 3.0, .6])


# ============================================================================ 入浴衣
E_BA, EZ_BA = edge([(-.60, .40), (-.58, .70), (-.545, .872), (-.49, .915), (-.36, .960), (-.10, 1.010), (.10, 1.044), (.38, 1.066), (.77, 1.086), (1.22, 1.102), (1.80, 1.114), (2.45, 1.120), (pi, 1.122)])


def bath_s(a, z, off=0.0, fold=True):
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
    pinch = -.0055 * np.exp(-((z - .893) / .020) ** 2)
    f = .0030 * sm(.86, .55, z) * np.sin(13 * a + 1.1 * np.sin(3 * a) + z * 5) + .0022 * (np.exp(-((z - .925) / .022) ** 2) + np.exp(-((z - .858) / .026) ** 2)) * np.sin(25 * a + np.sin(4 * a))
    return robe(a, z, np.asarray(off, float) + pinch + (f if fold is not False else 0) - .002, fold is not False, .012)


def build_bath(b, bc):
    """材质 0 素布、1 皮肤。"""
    c = {k: tn(k, bc) for k in C}
    rows = [(.495, -.0066), (.4275, -.0062), (.4105, -.0018), (.4130, .0012), (.426, .0016), (.4275, .0002), (.462, 0), (.495, 0), (.530, 0), (.565, 0), (.600, 0), (.640, 0), (.680, 0), (.720, 0), (.760, 0), (.800, 0), (.835, 0), (.862, 0), (.880, 0), (.893, 0), (.906, 0), (.924, 0), (.945, 0), (.970, 0),
            (.995, 0), (1.018, 0), (1.038, 0), (1.056, 0), (1.073, 0), (1.088, 0), (1.101, 0), (1.111, 0), (1.119, 0)]
    P, uv, A, Z = wrap_sheet(rows, EZ_BA, 38, .25, .0055, bath_s, low=.0085)
    m, n = A.shape
    p = grid(P, uv, np.stack([np.sin(A), -np.cos(A), 0 * A], -1))
    f = np.sin(13 * A + 1.1 * np.sin(3 * A) + Z * 5) * sm(.86, .55, Z)
    g = np.sin(25 * A + np.sin(4 * A)) * (np.exp(-((Z - .925) / .022) ** 2) + np.exp(-((Z - .858) / .026) ** 2))
    k = np.clip(np.clip(-f, 0, 1) * .45 + np.clip(-g, 0, 1) * .5, 0, 1)
    k[:2] = 1
    k[:, 0] = 1
    col = mixc(np.broadcast_to(c["linen"], (m * n, 3)), c["linen_dk"], k.ravel())
    wet = sm(.545, .475, Z + .026 * np.sin(3 * A + .6) + .012 * np.sin(8 * A + 2) + .006 * np.sin(19 * A))         # 沾湿的下摆：参差的水线，线上还有一道略深的水痕
    tide = np.exp(-((wet - .30) / .16) ** 2) * .25
    col = mixc(col, c["wet"], np.clip(wet * .85 + tide, 0, 1).ravel())
    wear = np.zeros((m - 1, n - 1))
    wear[2:4] = .4
    W = lambda V: robe_w(V, .35, (.410, .330), True, .050)
    b.add(p, col, W(robe(A.ravel(), Z.ravel(), 0, False)), lifted(p), wear=wear.ravel())
    lid(b, A[6, 2:], .462, bath_s, c["linen_dk"], W, 0, -.0072)
    q, a, z = collar(E_BA, .0070, .025, .0034, bath_s, 18, .868, under=-.0045)
    sc = np.r_[np.tile(np.arange(8), len(a)), 0, 0]
    b.add(q, mixc(np.broadcast_to(tn("#F4ECDB", bc), (len(sc), 3)), c["linen_dk"], np.isin(sc, (0, 6, 7)) * .6 + (sc == 2) * .25), collar_w(q.V), wear=.15)
    bib(b, bath_s, 1)
    nape(b, E_BA, bath_s, c, 0, "linen_dk")
    # 短袖：盖过 HERO_skin 上臂的断口，袖口在肘上
    ts = np.array([-.040, -.026, -.008, .018, .046, .076, .106, .134, .158, .170])
    D = np.interp(ts, [-.040, 0, .06, .17], [.033, .050, .053, .064])
    F = np.interp(ts, [-.040, 0, .06, .17], [.029, .046, .048, .054])
    wt = np.interp(ts, [-.040, -.026, 0, .04, .09, .17], [.002, .009, .020, .033, .042, .049])
    wb = np.interp(ts, [-.040, 0, .06, .17], [.026, .050, .050, .047])
    p, ta, q, tb = sleeve(ts, D, F, wt, wb, 18, 0, 0, .5, .040, .0016)
    ph = np.tile((np.arange(18) + .5) * TAU / 18, len(ts) + 1)
    dk = np.clip(np.sin(ph * 4 + 1), 0, 1) * .35 * sm(.04, .16, ta[:, 0]) + .35 * sm(.03, -.05, ta[:, 0])
    b.add(p, mixc(np.broadcast_to(c["linen"], (len(dk), 3)), c["linen_dk"], dk), sleeve_w(ta), both=True, wear=np.repeat(np.r_[np.zeros(len(ts) - 1), .5], 18))
    b.add(q, mixc(np.broadcast_to(c["linen"], (len(tb), 3)), c["linen_dk"], np.r_[np.repeat([.1, .6, 1, 1], 18), 1]), sleeve_w(tb), both=True)
    # 细带：两圈软绳，结打在她的左腰前
    a = np.linspace(0, TAU, 37)
    for z, o in ((.8875, .0045), (.8985, .0050)):
        P = robe(a, z + .003 * np.sin(a + z * 90), o - .004, False)
        r = H.sweep(P, np.full(37, .0052), 6, up=(0, 0, 1), cap=(False, False))
        b.add(r, mixc(np.broadcast_to(c["cord"], (len(r.V), 3)), c["wet"], np.repeat(.5 + .5 * np.sin(np.arange(37) * 2.2), 6) * .5), robe_w(r.V), wear=.2)
    k0 = robe(.55, .892, .011, False)
    kw = robe_w(k0[None])
    rg = lambda V: np.repeat(kw, len(V), 0)
    r = H.ellipsoid(k0, (.0095, .0080, .0095), 10, 6)
    b.add(r, c["cord"], rg(r.V))
    ex = np.array([math.cos(.55), math.sin(.55), 0])
    nn = np.array([math.sin(.55), -math.cos(.55), 0])
    for s in (1, -1):
        t = np.linspace(.03, .97, 12) * TAU
        u = (1 - np.cos(t)) / 2
        P = k0 + np.outer(s * .038 * u, ex) + np.outer(.006 * np.sin(t) + .004 * u, nn) + np.outer(-.015 * u ** 1.8 - .010 * np.sin(t), (0, 0, 1))
        r = H.sweep(P, np.full(12, .0034), 6)
        b.add(r, c["cord"], rg(r.V))
        t = np.linspace(0, 1, 7)
        P = robe(.55 + s * (.05 + .13 * t), .888 - (.090 + .012 * s) * t, .010 + .002 * np.sin(t * 6), False)
        r = H.sweep(P, .0034 * np.r_[np.ones(5), 1.25, 1.1], 6)
        b.add(r, mixc(np.broadcast_to(c["cord"], (len(r.V), 3)), c["wet"], np.r_[np.repeat(t, 6), 0, 1] * .5), robe_w(robe(np.arctan2(r.V[:, 0], -r.V[:, 1]), r.V[:, 2], 0, False)), sway=.003 * np.r_[np.repeat(t, 6), 0, 1])


def build_limbs(b):
    """膝上一截到脚趾的皮肤，与 HERO_skin 同一材质、同一底色；膝、踝、脚趾、脚跟泛一点红。小臂 HERO_skin 已有，不重复做。"""
    white = K.srgb("#FFFFFF")
    sk, bl = H.tint("skin", white), H.tint("#F3B596", white)
    z = np.array([.580, .515, .465, .436, .414, .397, .380, .355, .315, .270, .220, .172, .135, .108, .086])
    r = np.array([.0370, .0400, .0415, .0418, .0411, .0405, .0398, .0389, .0396, .0384, .0346, .0308, .0288, .0282, .0262])
    y = np.array([0, -.0005, -.002, -.0042, -.0058, -.0062, -.0050, -.0008, .0042, .0058, .0046, .0035, .0038, .0050, .0060])
    p = H.sweep(np.stack([0 * z + .054, y, z], 1), r, 14, cap=(True, False))
    zz, yy = p.V[:, 2], p.V[:, 1]
    p.uv = p.uv + [5.0, 0]
    axis = lambda zq: np.stack([0 * zq + .054, np.interp(zq, z[::-1], y[::-1]), zq], 1)
    e, h = sm(.440, .350, zz), sm(.112, .080, zz)
    k = .55 * np.exp(-((zz - .398) / .022) ** 2) * sm(.01, -.035, yy) + .22 * np.exp(-((zz - .372) / .014) ** 2) * sm(0, .03, yy)
    n0 = H.vnormals(p)
    rad = unit((p.V - axis(zz)) * [1, 1, 0])
    m = sm(.140, .115, zz)[:, None]
    b.add(p, mixc(np.broadcast_to(sk, (len(zz), 3)), bl, k), H.wt(len(zz), thigh__L=1 - e, shin__L=e * (1 - h), foot__L=h), unit(n0 * (1 - m) + rad * m), both=True)
    E, x0 = H.ellipsoid, .054
    toes = [E((x0 - .0185, -.0960, .0130), (.0120, .0200, .0125), 12, 8), E((x0 - .0020, -.1010, .0110), (.0080, .0165, .0100), 10, 6), E((x0 + .0095, -.0965, .0105), (.0076, .0155, .0095), 10, 6), E((x0 + .0200, -.0890, .0100), (.0072, .0145, .0090), 10, 6), E((x0 + .0295, -.0790, .0095), (.0068, .0130, .0085), 10, 6)]
    f = H.fuse([H.sweep([(x0, np.interp(q, z[::-1], y[::-1]), q) for q in (.126, .108, .088, .060)], [.0235, .0272, .0288, .0280], 18), E((x0, .0190, .0290), (.0262, .0310, .0290)), E((x0, .0130, .0560), (.0258, .0300, .0360)), E((x0, -.0080, .0430), (.0265, .0460, .0370)), E((x0 + .0020, -.0340, .0300), (.0285, .0480, .0270)),
                E((x0 + .0030, -.0640, .0190), (.0335, .0310, .0185))] + toes, .0033, 3, .082, .45)
    top = [i for i, v in enumerate(f.V) if v[2] > .1215]
    keep = [i for i, g in enumerate(f.F) if not set(g) <= set(top)]
    at_ = np.r_[0, np.cumsum([len(g) for g in f.F])]
    f.uv = np.concatenate([f.uv[at_[i]:at_[i + 1]] for i in keep])
    f.F, f.wear = [f.F[i] for i in keep], np.zeros(len(keep))
    f.V[:, 2] = np.maximum(f.V[:, 2], 0.0)
    f.V[:, 2] -= f.V[:, 2].min() * sm(.012, 0, f.V[:, 2])            # 脚底最低点落在 0，与靴底、屐齿同高
    V = f.V
    f.uv = f.uv + [5.0, 0]
    y_, z_ = V[:, 1], V[:, 2]
    n0 = calm(f, 4)
    m = sm(.085, .105, z_)[:, None]
    N = unit(n0 * (1 - m) + unit((V - axis(z_)) * [1, 1, 0]) * m)
    k = np.clip(.65 * sm(-.092, -.112, y_) + .40 * sm(.030, .048, y_) * sm(.05, .02, z_) + .45 * sm(.008, 0, z_), 0, 1)
    s = sm(.155, .085, z_)
    t = s * sm(-.050, -.088, y_)
    b.add(f, mixc(np.broadcast_to(sk, (len(V), 3)), bl, k), H.wt(len(V), shin__L=1 - s, foot__L=s - t, toe__L=t), N, both=True)


def build_towel(b, bc, hair):
    """叠成小方块的毛巾：三层，前沿是折边，顺着头顶的弧度塌下去一点。底面按头发的真实高度垫起来。"""
    c = {k: tn(k, bc) for k in C}
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get()
    cx, cy, hx, hy = .002, -.034, .056, .041

    def top(x, y):
        ok, p, *_ = hair.ray_cast(Vector((float(x), float(y), 1.7)), Vector((0, 0, -1)), distance=1.0, depsgraph=dg)
        return p.z if ok else 1.40
    gx, gy = np.meshgrid(np.linspace(-1.05, 1.05, 23), np.linspace(-1.05, 1.05, 19))
    G = np.array([top(cx + u * hx, cy + v * hy) for u, v in zip(gx.ravel(), gy.ravel())])
    A = np.stack([np.ones(G.size), gx.ravel(), gy.ravel(), gx.ravel() ** 2, gy.ravel() ** 2], 1)     # 头顶拟合成一块圆顺的弧面，再抬到刚好不碰头发
    k = np.linalg.lstsq(A, G, rcond=None)[0]
    k[0] += (G - A @ k).max() + .0006
    base = lambda u, v: k[0] + k[1] * u + k[2] * v + k[3] * u * u + k[4] * v * v
    n = 16
    a = (np.arange(n) + .5) * TAU / n
    sup = lambda q, e: np.sign(q) * np.abs(q) ** e
    up = unit(np.array([-k[1] / hx, -k[2] / hy, 1.0]))
    for i, (z0, th, k_, du, dv) in enumerate(((0.0, .0084, 1.00, 0, 0), (.0086, .0080, .965, .02, -.03), (.0168, .0088, .985, -.02, .015))):
        u, v = sup(np.cos(a), .36) * k_, sup(np.sin(a), .36) * k_
        prof = ((.96, .02), (1.0, .28), (1.0, .72), (.955, 1.0)) + (((.60, 1.10),) if i == 2 else ())
        R = [np.stack([cx + (u * q + du) * hx, cy + (v * q + dv) * hy, base(u * q + du, v * q + dv) + z0 + th * h + .0007 * np.sin(5 * a + i * 2) * (q > .9)], 1) for q, h in prof]
        p = H.rings(np.array(R), cap=(False, i == 2))
        c0 = p.V.mean(0)
        if (H.vnormals(p) * (p.V - c0)).sum() < 0:
            H.flip(p)
        if i == 2:
            p.V[-1, 2] = base(du, dv) + z0 + th * 1.12
        kk = np.repeat([1.0, .55, .15, 0, 0][:len(prof)], n)
        flat = np.repeat([0, 0, 0, .75, 1.0][:len(prof)], n)
        if i == 2:
            kk, flat = np.r_[kk, 0], np.r_[flat, 1]
        N = unit(H.vnormals(p) * (1 - flat[:, None]) + up * flat[:, None])
        b.add(p, mixc(np.broadcast_to(c["towel"], (len(kk), 3)), c["towel_dk"], kk), H.wt(len(p.V), head=1.0), N, wear=.15)
    for x, w in ((-.62, .075), (-.44, .030)):                       # 两道蓝条
        v = np.linspace(-.93, .93, 5)
        rise = .0168 + .0088 * np.interp(np.abs(v), [0, .6, .93], [1.12, 1.10, 1.02]) + .0009
        P = np.array([np.stack([cx + (0 * v + q - .02) * hx, cy + (v + .015) * hy, base(0 * v + q - .02, v + .015) + rise], 1) for q in (x - w, x + w)])
        p = grid(P, None, (0, 0, 1))
        b.add(p, c["stripe"], H.wt(len(p.V), head=1.0), np.tile(up, (len(p.V), 1)))


# ============================================================================ 组装与检查
def main():
    K.stage(floor=None)
    H.make_bones()
    IDX.update({q[0]: i for i, q in enumerate(H.BONES)})
    coll, ref = K.ensure_coll("AST_HeroYukata"), K.ensure_coll("REF_Hero")
    (yc, yb), (cc, cb), (wc, wb) = tex_yukata(), H.tex_cloth(), H.T.wood()
    m_y, m_c = K.mat_paint("MAT_M8_Yukata", yc, yb, .6), K.mat_paint("MAT_M8_YukataCloth", cc, cb, .6)
    m_w, m_s = K.mat_paint("MAT_M8_YukataWood", wc, wb, (.5, .25)), mat_skin()
    rig = H.rig_object(coll)
    bc, bw = K.mean_hex(cc), K.mean_hex(wc)
    skin, hair = H.Body(), H.Body()
    H.build_skin(skin)
    hc, hb = H.tex_hair()
    H.build_hair(hair, K.mean_hex(hc))
    o_skin = skin.build("HERO_skin", ref, m_s, rig, .55, .10)
    o_hair = hair.build("HERO_hair", ref, K.mat_paint("MAT_Hero_Hair", hc, hb, (.40, .20)), rig, .60, .05)
    parts = {k: Part() for k in ("YUKATA_robe", "YUKATA_haori", "YUKATA_feet", "BATH_robe", "BATH_limbs", "BATH_towel")}
    build_robe(parts["YUKATA_robe"], None, bc)
    build_haori(parts["YUKATA_haori"], bc)
    build_feet(parts["YUKATA_feet"], bc, bw)
    build_bath(parts["BATH_robe"], bc)
    build_limbs(parts["BATH_limbs"])
    build_towel(parts["BATH_towel"], bc, o_hair)
    mats = dict(YUKATA_robe=[m_y, m_c, m_s], YUKATA_haori=[m_c], YUKATA_feet=[m_c, m_w, m_s], BATH_robe=[m_c, m_s], BATH_limbs=[m_s], BATH_towel=[m_c])
    ob = {k: p.make(k, coll, mats[k], rig, *dict(YUKATA_haori=(.8, .10), YUKATA_feet=(.7, .06), BATH_limbs=(.55, .10), BATH_towel=(.6, .04)).get(k, (.75, .14))) for k, p in parts.items()}
    near = dict(YUKATA_robe=[o_skin, o_hair, ob["YUKATA_feet"]], YUKATA_haori=[o_skin, o_hair, ob["YUKATA_robe"]], YUKATA_feet=[ob["YUKATA_robe"]], BATH_robe=[o_skin, o_hair, ob["BATH_limbs"]], BATH_limbs=[ob["BATH_robe"]], BATH_towel=[o_hair])
    every = list(ob.values()) + [o_skin, o_hair]
    for o in every:
        o.modifiers[0].show_viewport = False
    for k, o in ob.items():
        print("  %-13s 三角面 %5d  遮蔽 %.3f" % (k, K.tris_of(o), K.bake_occ(o, o["dist"], 40, False, near[k], o["occ"])))
    for o in (o_skin, o_hair):
        K.bake_occ(o, o["dist"], 24, False, [q for q in (o_skin, o_hair) if q is not o], o["occ"])
    if not os.environ.get("M8_YUKATA_NOPACK"):
        for o in every:
            o.modifiers[0].show_viewport = True
        X.export("hero_yukata", coll)
        same_rig()
        for o in every:
            o.modifiers[0].show_viewport = False
    out = os.environ.get("M8_YUKATA_CHECK")
    if out:
        check(out, ob, o_skin, o_hair, ref, m_c, rig, bc)


def same_rig():
    a, b = (json.load(open(os.path.join(X.OUT, n + ".json"), encoding="utf-8"))["skins"]["RIG_Hero"]["bones"] for n in ("hero", "hero_yukata"))
    bad = [p["name"] for p, q in zip(a, b) if p["name"] != q["name"] or p["parent"] != q["parent"] or np.abs(np.array(p["rest"]) - np.array(q["rest"])).max() > 1e-5]
    if len(a) != len(b) or bad:
        raise ValueError("骨架与 hero 包不一致：%d / %d %s" % (len(a), len(b), bad[:5]))
    print("骨架与 hero 包一致：%d 根" % len(a))


def deform(ob, M):
    """按骨头矩阵把蒙皮算成静止网格（四骨、归一，与网页一致），连法线一起。返回新物体。"""
    me = ob.data.copy()
    n = len(me.vertices)
    V, N = np.empty(n * 3, np.float32), np.empty(len(me.loops) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    me.corner_normals.foreach_get("vector", N)
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    W = np.zeros((n, len(H.BONES)))
    g = [IDX[x.name] for x in ob.vertex_groups]
    for v in ob.data.vertices:
        for q in v.groups:
            W[v.index, g[q.group]] = q.weight
    cut = np.sort(W, 1)[:, -4][:, None]
    W = np.where(W >= np.maximum(cut, 1e-6), W, 0)
    W /= W.sum(1, keepdims=True)
    B = np.einsum("vb,bij->vij", W, M)
    P = np.einsum("vij,vj->vi", B[:, :3, :3], V.reshape(-1, 3)) + B[:, :3, 3]
    Q = unit(np.einsum("lij,lj->li", B[li][:, :3, :3], N.reshape(-1, 3)))
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.update()
    me.normals_split_custom_set(Q.tolist())
    o = bpy.data.objects.new("CHK_" + ob.name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def check(out, ob, o_skin, o_hair, ref, m_c, rig, bc):
    """检查图。姿势取自网页里主角真实的动作（poses.json，由测试页导出）；没有这个文件时只出静止姿势。"""
    os.makedirs(out, exist_ok=True)
    f = os.path.join(out, "poses.json")
    poses = json.load(open(f)) if os.path.exists(f) else {}
    rest = np.array([np.r_[np.c_[np.eye(3), b[2]], [[0, 0, 0, 1]]] for b in H.BONES])
    for i, b in enumerate(rig.data.bones):
        rest[IDX[b.name]] = np.array(b.matrix_local)
    inv = np.linalg.inv(rest)
    mats = {"rest": np.tile(np.eye(4), (len(rest), 1, 1))}
    for k, p in poses.items():
        mats[k] = np.array([np.array(p[b[0]]).reshape(4, 4).T for b in H.BONES]) @ inv
    for o in list(ob.values()) + [o_skin, o_hair]:
        o.hide_render = True
    floor = bpy.data.meshes.new("CHK_floor")
    floor.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
    floor.materials.append(K.mat_flat("MAT_CHK_Floor", "#8FA67C"))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("CHK_floor", floor))
    sets = dict(yukata=["YUKATA_robe", "YUKATA_feet"], haori=["YUKATA_robe", "YUKATA_feet", "YUKATA_haori"], bath=["BATH_robe", "BATH_limbs", "BATH_towel"])
    body = [o_skin, o_hair]
    want = os.environ.get("M8_YUKATA_VIEW", "").split(",") if os.environ.get("M8_YUKATA_VIEW") else None
    ln = float(os.environ.get("M8_YUKATA_LENS", 60))

    def put(names, pose, dx=0.0, extra=()):
        r = [deform(o, mats[pose]) for o in [ob[n] for n in names] + body + list(extra)]
        for o in r:
            o.location.x = dx
        return r

    def clear(L):
        for o in L:
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)

    def views(tag, L, z=.74, d=3.6, angs=(20, 100, 200), res=(560, 860), y=0.0):
        files = []
        for i, a in enumerate(angs):
            q = math.radians(a)
            files.append(K.shoot(os.path.join(out, "tmp_%s_%d.png" % (tag, i)), (d * math.sin(q), y - d * math.cos(q), z + .30), (0, y, z), ln, res, 16))
        K.montage(os.path.join(out, tag + ".png"), files, len(files), res)
        for q in files:
            os.remove(q)
    use = lambda t: want is None or t in want or t.split("_")[0] in want
    for s, names in sets.items():
        for pose in ("rest", "idle", "walk0", "walk2", "run1", "run4", "sit", "wave", "cheer", "push", "pick"):
            tag = s + "_" + pose
            if pose in mats and (use(tag) or (want and pose in want)):
                L = put(names, pose)
                views(tag, L, .62 if pose in ("sit", "pick") else .74)
                clear(L)
        if use(s + "_near"):
            L = put(names, "idle" if "idle" in mats else "rest")
            files = [K.shoot(os.path.join(out, "tmp_n%d.png" % i), e, l, 60, (800, 640), 16) for i, (e, l) in enumerate((((.35, -1.05, 1.18), (0, 0, 1.06)), ((-.45, 1.10, 1.12), (0, .05, .94)), ((.55, -.85, .42), (.0, 0, .16)), ((1.15, .15, .95), (.05, 0, .84))))]
            K.montage(os.path.join(out, s + "_near.png"), files, 2, (800, 640))
            for q in files:
                os.remove(q)
            clear(L)
    if use("compare"):
        cloth = H.Body()
        H.build_cloth(cloth, bc)
        o_cloth = cloth.build("HERO_cloth", ref, m_c, rig, .75, .14)
        o_cloth.modifiers[0].show_viewport = False
        K.bake_occ(o_cloth, .14, 24, False, body, .75)
        o_cloth.hide_render = True
        p = "idle" if "idle" in mats else "rest"
        L = put([], p, -1.35, [o_cloth]) + put(sets["yukata"], p, -.45) + put(sets["haori"], p, .45) + put(sets["bath"], p, 1.35)
        a = K.shoot(os.path.join(out, "tmp_a.png"), (0, -5.6, 1.25), (0, 0, .74), 62, (1700, 860), 24)
        q = K.shoot(os.path.join(out, "tmp_b.png"), (0, 5.6, 1.25), (0, 0, .74), 62, (1700, 860), 24)
        K.montage(os.path.join(out, "compare.png"), [a, q], 1, (1700, 860))
        os.remove(a), os.remove(q)
        clear(L)


if __name__ == "__main__":
    main()
