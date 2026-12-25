"""《风过青湾》M5 富士山周边：新仓山五重塔 pagoda（附远景 pagoda_far）、塔的四周 pagoda_ground、神社小件 shrine、湖岸小件 lakeside。

    Blender -b --factory-startup --python-exit-code 1 --python m5_pagoda.py -- pagoda pagoda_ground shrine lakeside

塔的造型依据：上半截是 美术参考/富士山参考/F01_新仓山五重塔.webp，首层、台基、栅栏和四周按 Wikimedia Commons 上的现场实拍（出处见 网页预览/使用说明.md）。
约定同 m4_stonehouse（装配、方石、乱石、挂灯直接用它的）：墙面局部坐标 X 沿墙、−Y 朝外、Z 向上。
屋面坐标 (x, q)：x 沿檐口，q 从檐口往里的水平距离；檐下坐标 (x, d) 同理。四面靠 A.at(yaw=90°×k) 转出来。
shrine / lakeside 里每个物体的原点在自身落地中心（湖岸件以水面为 z=0），物体之间错开摆放；
COL_<物体名>_n、WALK_<物体名>_n、MARK_<类别>_<物体名>_n 与物体摆在一起，按名字归类即可。
M5_SHOT=<目录> 时顺带出检查图。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_stonehouse", S + "/m4_stonehouse.py")
SH = importlib.util.module_from_spec(spec)
sys.modules["m4_stonehouse"] = SH
spec.loader.exec_module(SH)
K, T, X = SH.K, SH.T, SH.X

import bpy
import numpy as np

pi, cos, sin, TAU = math.pi, math.cos, math.sin, K.TAU
PRE = "TEX_M5_Pagoda_"
SHOT = os.environ.get("M5_SHOT", "")
arr = lambda *a: np.array(a, float)

RED, RED_DEEP, WHITE = ["#CC4231", "#C43A2D", "#D04A36"], ["#AE3329", "#A63027", "#B5382C"], "#F6EFE1"
TIP = "#FBF6EA"                                                                  # 椽头白
TIMBER, TIMBER_OLD, STRAW = ["#A67B52", "#9B7049", "#B0855A"], ["#8A6B50", "#7D6049", "#957659"], ["#D9BE7E", "#CDB070", "#E2C98C"]
GRANITE = ["#CFCABD", "#C4BFB3", "#D8D2C3", "#BAB6AB", "#CBC3B1"]
BRONZE, VERDI = ["#8E8A55", "#7F7F52", "#9A915A"], ["#5F8F7C", "#6C9C86", "#557F70"]


# ============================================================================ 贴图
def tex_copper():
    """铜绿：一格 1.2 m，v 顺坡。铜板是平整的薄皮，笔触要大而软：青绿软晕叠出深浅，几道顺坡的水痕，零星褐斑。相轮、铃也用它。"""
    def paint():
        p = K.Painter(PRE + "Copper", 1024, 1.2, "#A9C0B3", seed=501)
        t = ["#AEC5B7", "#A9C0B3", "#A1B9AE", "#B1C5B3", "#A5BEB6"]
        up, mid = pi / 2, (0.38, 0.62)
        p.strokes(110, (0.3, 0.8), (0.20, 0.45), t, ang=(up, 0.6), brush="wash", alpha=0.9, brk=mid)
        p.strokes(150, (0.16, 0.50), (0.06, 0.15), t, ang=(up, 0.25), brush="flat", grain=0.03, jit=0.012, brk=mid)
        p.strokes(60, (0.3, 0.7), (0.10, 0.26), t, ang=(up, 0.4), brush="wash", alpha=0.7, brk=mid)
        p.strokes(34, (0.14, 0.46), (0.012, 0.030), ["#C0D3C4", "#BBCFC2"], ang=(up, 0.06), brush="leaf", grain=0.03, brk=(0.55, 0.8))
        p.strokes(22, (0.12, 0.40), (0.010, 0.026), ["#93AB9F", "#97AC9C"], ang=(up, 0.08), brush="leaf", grain=0.03, brk=(0.2, 0.45))
        p.strokes(16, (0.05, 0.13), (0.03, 0.08), ["#B5B59C", "#ADB097"], ang=(up, 0.5), brush="wash", alpha=0.6, brk=mid)
        return p.render()
    return K.tex(PRE + "Copper", paint)


def tex_lacquer():
    """朱漆木：一格 2 m（沿木纹）× 1 m。刷漆的长笔顺着木料走，少量细裂与褪色。底色近中性，朱红由顶点色乘。"""
    def paint():
        p = K.Painter(PRE + "Lacquer", (1024, 512), (2.0, 1.0), "#CFC3BE", seed=511)
        t = ["#D4C8C3", "#CFC3BE", "#C9BDB8", "#D1C5BE"]
        p.strokes(60, (0.7, 1.6), (0.12, 0.30), t, ang=(0, 0.03), brush="wash", alpha=0.9, brk=(0.3, 0.7))
        p.strokes(170, (0.50, 1.20), (0.040, 0.100), t, ang=(0, 0.015), brush="flat", grain=0.05, jit=0.012, brk=(0.25, 0.75))
        p.strokes(60, (0.25, 0.80), (0.010, 0.024), ["#DFD4CD", "#DACEC7"], ang=(0, 0.02), brush="leaf", brk=(0.6, 0.9))
        p.strokes(60, (0.20, 0.60), (0.004, 0.008), ["#B0A19C", "#B7A9A3"], ang=(0, 0.02), brush="line", brk=(0.1, 0.35))
        p.strokes(12, (0.03, 0.09), (0.010, 0.020), ["#E2D8CC", "#BBADA4"], ang=(0, 0.4), brush="dab", brk=(0.3, 0.7))
        return p.render()
    return K.tex(PRE + "Lacquer", paint)


def tex_white():
    """白灰与白漆：一格 3 m。塔壁是抹平的，不能像老农舍那样斑驳：大片软晕，横竖抹痕很淡。椽头、白边条也用它。"""
    def paint():
        p = K.Painter(PRE + "White", 1024, 3.0, "#E4DDCF", seed=521)
        t = ["#E9E3D6", "#E4DDCF", "#DED6C6", "#E6DECD"]
        p.strokes(90, (0.8, 2.0), (0.5, 1.1), t, ang=(0, 0.5), brush="wash", alpha=0.9, brk=(0.38, 0.62))
        p.strokes(70, (0.5, 1.3), (0.12, 0.30), t, ang=(0, 0.10), brush="flat", grain=0.02, jit=0.008, brk=(0.35, 0.65))
        p.strokes(36, (0.6, 1.5), (0.25, 0.6), t, ang=(pi / 2, 0.2), brush="wash", alpha=0.6, brk=(0.35, 0.65))
        p.strokes(14, (0.3, 0.9), (0.03, 0.08), ["#D3C9B6", "#D6CDBC"], ang=(pi / 2, 0.06), brush="wash", alpha=0.6, brk=(0.25, 0.5))
        return p.render()
    return K.tex(PRE + "White", paint)


def tex_step():
    """凿过的花岗石：一格 1.6 m。灰暖相间的软晕，同色系的短凿痕只露一点，几块青苔。"""
    def paint():
        p = K.Painter(PRE + "Step", 1024, 1.6, "#C6C2B7", seed=531)
        t = ["#CCC8BD", "#C6C2B7", "#BFBBB0", "#C9C4B6", "#C2C1B9"]
        p.strokes(80, (0.4, 1.0), (0.25, 0.55), t, ang=(0.1, 0.5), brush="wash", alpha=0.9, brk=(0.3, 0.7))
        p.strokes(18, (0.25, 0.6), (0.15, 0.35), ["#B6BA9F", "#AFB698"], ang=(0.1, 0.8), brush="wash", alpha=0.5, brk=(0.35, 0.6))
        p.strokes(220, (0.09, 0.26), (0.035, 0.085), t, ang=(0.3, 0.3), brush="dry", grain=0.04, jit=0.012, brk=(0.25, 0.75))
        p.strokes(60, (0.05, 0.16), (0.012, 0.028), ["#D0CCC1", "#CDC9BD"], ang=(0.3, 0.4), brush="leaf", brk=(0.55, 0.75))
        p.strokes(60, (0.05, 0.14), (0.010, 0.022), ["#BAB6AB", "#BCB8AC"], ang=(0.3, 0.5), brush="leaf", brk=(0.28, 0.45))
        return p.render()
    return K.tex(PRE + "Step", paint)


def mat_vcol(name):
    """只用顶点色的三段色阶：远景塔和小金属件。网页端等于白底纯色 × 顶点色。"""
    m, nt = K.B.new_mat(name)
    nt.emit(nt.haze(K.paint_light(nt, K.attr(nt, "col", "Color"), 0.5)))
    m["wb_web"] = json.dumps(dict(flat="#FFFFFF"))
    return m


class Mats(SH.Mats):
    """材质槽。键名与 m4_stonehouse 对齐，借用它的方石、挂灯时直接可用。"""

    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        cloth, stone, lime, wood = SH.tex_cloth(), T.stone(), T.plaster(), T.wood()
        for k, (c, b), span, web in (
                ("copper", tex_copper(), 1.2, {}), ("lacquer", tex_lacquer(), (2.0, 1.0), {}), ("bronze", tex_copper(), 0.9, {}), ("white", tex_white(), 3.0, {}), ("step", tex_step(), 1.6, {}),
                ("stone", stone, 1.6, {}), ("plaster", lime, 3.0, {}), ("wood", wood, (2.0, 1.0), {}), ("thatch", T.thatch(), 1.6, {}),
                ("cloth", cloth, 2.0, dict(side="double")), ("lamp", cloth, 2.0, dict(glow=1, glowColor="#FFD08A", side="double")),
                ("water", SH.tex_water(), (3.0, 1.5), {})):
            m = K.mat_paint("MAT_M5_PG_" + k.capitalize(), c, b, span)
            if web:
                m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), **web})
            self.put(k, m, K.mean_hex(c))
        self.put("iron", mat_vcol("MAT_M5_PG_Flat"), np.ones(3))
        self.put("plant", K.mat_plant(), np.ones(3))


M = None


# ============================================================================ 装配与小件
class Asm(SH.Asm):
    """在 m4_stonehouse 的装配器上加：整块按逐顶点颜色上色、烘遮蔽时带地面、按落点归位。"""

    def paint(self, p, rgb, mat, smooth=False, k=None):
        """rgb：逐顶点 sRGB 颜色 (n,3)。"""
        c = K.to_lin(np.clip(rgb, 0, 1))
        return self.add(p, "#FFFFFF", mat, smooth, k=c if k is None else c * np.asarray(k, float)[:, None])

    def put(self, name, coll, at=(0, 0, 0), yaw=0.0, occ=0.9, floor=True, others=(), strength=1.0, props=None, sharp=34, ease=None):
        ob = self.g.to_object(name, coll, M.list, sharp=sharp)
        if any(at):
            ob.data.transform(K.Matrix.Translation(-K.Vector(at)))
        K.bake_occ(ob, dist=occ, rays=40, floor=floor, others=others, strength=strength)
        me = ob.data
        v = np.empty(len(me.vertices), np.float32)
        me.attributes["occ"].data.foreach_get("value", v)
        for key, f in (("lamp", 0.3), ("cloth", 0.35), ("water", 0.4)):          # 灯纸、薄布、水面不吃缝隙遮蔽，否则发灰
            i = [q for pl in me.polygons if pl.material_index == M.idx[key] for q in pl.vertices]
            v[i] *= f
        if ease is not None:                                                     # ease(顶点坐标) → 倍率：长木板两端被压住时，免得暗角被插值拖满整块板
            P = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", P)
            v *= ease(P.reshape(-1, 3))
        me.attributes["occ"].data.foreach_set("value", v)
        ob.location, ob.rotation_euler = at, (0, 0, yaw)
        for k, q in (props or {}).items():
            ob[k] = q
        bpy.context.view_layer.update()
        print("   %-14s %6d 面" % (name, K.tris_of(ob)), flush=True)
        return ob


def pick(rng, col, jit=0.03):
    """色板或单色 → 带轻微明暗差的 sRGB。"""
    c = K.srgb(col if isinstance(col, str) else col[rng.integers(len(col))])
    return np.clip(c * rng.normal(1, jit), 0, 1)


def bar(A, rng, p0, p1, w, t, col, mat="lacquer", up=(0, 0, 1), lite=None, tip=None, tips=(0, 1), **kw):
    """一根方料：宽 w（横向）厚 t（朝 up）。lite 六面条；tip 端头颜色（白），tips 哪几头。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    R = K.frame(p1 - p0, up)

    def box(x0, x1, y, z):
        o = rng.uniform(0, 7, 2)
        V = [(x, a, b) for x in (x0, x1) for a, b in ((-y, -z), (y, -z), (y, z), (-y, z))]
        F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)]
        uv = [(V[k][0], (V[k][1] if i % 2 == 0 else V[k][2]) + 0.13 * i) for i, f in enumerate(F[:4]) for k in f] + [(V[k][1], V[k][2]) for f in F[4:] for k in f]
        return K.Piece(V, F, None, np.array(uv) + o)
    if lite or (lite is None and max(w, t) < 0.07):
        q = box(0, L, w / 2, t / 2)
    else:
        q = K.plank(rng, L, w, t, **{"segs": 1, "warp": 0.0015, "chip": 0.004, "bevel": 0.010, **kw})
    A.add(q.turn(R).move(*p0), pick(rng, col), mat)
    if tip:
        for e in tips:
            a, b = (-0.006, 0.030) if e == 0 else (L - 0.030, L + 0.006)
            A.add(box(a, b, w / 2 + 0.005, t / 2 + 0.005).turn(R).move(*p0), tip, "white")


def rrect(w, h, b=0.012):
    """倒角矩形截面，8 点。单数边是倒角。"""
    y, z = w / 2, h / 2
    b = min(b, 0.35 * w, 0.35 * h)
    return np.array([(-y + b, -z), (y - b, -z), (y, -z + b), (y, z - b), (y - b, z), (-y + b, z), (-y, z - b), (-y, -z + b)])


def loft(rings, caps=True, wear=0.0, closed=True, rng=None):
    """一串同点数的截面 (m, n, 3) 放样。wear 给单数边（倒角）；法线方向按体积自动摆正（开口面按给定顺序）。"""
    P = np.asarray(rings, float)
    m, n = P.shape[:2]
    e = n if closed else n - 1
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1))]
    per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(P[0], -1, 0) - P[0], axis=1))]
    o = (0, 0) if rng is None else rng.uniform(0, 7, 2)
    F, uv, w = [], [], []
    for i in range(m - 1):
        for j in range(e):
            F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
            uv.append([(arc[i], per[j]), (arc[i], per[j + 1]), (arc[i + 1], per[j + 1]), (arc[i + 1], per[j])])
            w.append(wear if j % 2 else 0.0)
    if caps and closed:
        for r, idx in ((P[0], range(n - 1, -1, -1)), (P[-1], range(n))):
            idx = list(idx)
            q = r - r.mean(0)
            a = K.unit(q[0])
            b = K.unit(np.cross(np.cross(q[0], q[n // 3]) + 1e-9, q[0]))
            F.append(tuple(i + (0 if r is P[0] or np.shares_memory(r, P[0]) and len(F) == (m - 1) * e else (m - 1) * n) for i in idx))
            uv.append([(q[i] @ a, q[i] @ b) for i in idx])
            w.append(0.3 * wear)
        V = P.reshape(-1, 3)
        vol = sum(np.dot(V[f[0]], np.cross(V[f[k]], V[f[k + 1]])) for f in F for k in range(1, len(f) - 1))
        if vol < 0:
            F, uv = [f[::-1] for f in F], [q[::-1] for q in uv]
    return K.Piece(P.reshape(-1, 3), F, w, np.array([c for q in uv for c in q]) + np.asarray(o))


def along(path, up=(0, 0, 1), sec=None):
    """沿折线摆截面：sec (n,2) 或逐点列表 [(n,2)]，局部 (横, 竖)。竖直面保持竖直（木料的端头是直切的）。"""
    P = np.asarray(path, float)
    tan = K.unit(np.gradient(P, axis=0))
    side = K.unit(np.cross(np.asarray(up, float), tan))
    out = []
    for i in range(len(P)):
        s = np.asarray(sec[i] if isinstance(sec, list) else sec, float)
        v = K.unit(np.cross(tan[i], side[i]))
        out.append(P[i] + s[:, :1] * side[i] + s[:, 1:] * v)
    return np.array(out)


def ngon(A, rng, prof, n, mat, col, at=(0, 0, 0), ph=0.0, smooth=False, rough=0.0, jit=0.03, sq=1.0):
    """棱柱状旋转体（石灯笼、覆钵、宝珠）。"""
    p = K.lathe(prof, n, rng if rough else None, rough).turn(0, 0, ph)
    p.V[:, 1] *= sq
    A.add(p.move(*at), pick(rng, col, jit), mat, smooth)


def mark(A, kind, name, coll, p, yaw=0.0, **props):
    SH.helper("MARK", "%s_%s" % (kind, name), coll, p=A.world(p), yaw=yaw + SH._yaw(A), props=props)


def solid(A, name, coll, c, size, yaw=0.0):
    SH.helper("COL", name, coll, c=A.world(c), size=size, yaw=yaw + SH._yaw(A))


def deck(A, name, coll, rows):
    """可站面：几排等长的点连成条带。"""
    V, F = SH.lathe_strip([[A.world(p) for p in r] for r in rows])
    SH.helper("WALK", name, coll, V=V, F=F)


# ============================================================================ 屋面
class Face:
    """一面坡。W 檐口半宽、D 檐口离中心的距离、T 坡顶离中心的距离；hip 四坡（两侧收成戗脊），否则两坡（两侧平行）。
    凹曲线：越往上越陡。翘角：离角越近抬得越急，往屋顶方向很快收掉，所以每一排铜板都会在角上弯起来。"""

    def __init__(self, W, D, T, ze, zt, lift, a=0.42, p=3.2, k=1.5, flare=0.10, hip=True, under=(0.40, 0.20, 0.50, 0.85)):
        self.W, self.D, self.T, self.ze, self.zt, self.lift, self.a, self.p, self.k, self.fl, self.hip, self.un = W, D, T, ze, zt, lift, a, p, k, flare, hip, under
        self.Q = D - T
        self.slope = SH.Slope(self.top, self.half, self.Q)

    def half(self, q):
        return self.W - q if self.hip else self.W

    def bend(self, x, q, reach=None):
        r = np.clip(np.abs(x) / np.maximum(self.half(q), 1e-6), 0, 1)
        return r ** self.p * np.clip(1 - q / (reach or self.Q), 0, 1) ** self.k

    def top(self, x, q, dz=0.0):
        x, q = np.broadcast_arrays(np.asarray(x, float), np.asarray(q, float))
        t, w = np.clip(q / self.Q, 0, 1), self.bend(x, q)
        return np.stack([x + np.sign(x) * self.fl * w, -(self.D - q + self.fl * w), self.ze + (self.zt - self.ze) * (self.a * t + (1 - self.a) * t * t) + self.lift * w + dz], -1)

    def under(self, x, d, dz=0.0):
        """檐下的望板面：檐口处低 un[0]，外段缓 un[1]、内段陡 un[2]，分界在 un[3]。角上的檐更厚。"""
        x, d = np.broadcast_arrays(np.asarray(x, float), np.asarray(d, float))
        th, s0, s1, dk = self.un
        w = self.bend(x, d, max(self.Q, 1.9) * 1.1)
        return np.stack([x + np.sign(x) * self.fl * w, -(self.D - d + self.fl * w), self.ze - th * (1 + 0.28 * w) + self.lift * w + s0 * np.minimum(d, dk) + s1 * np.maximum(d - dk, 0) + dz], -1)


def patina(x, s, t, seed, low="#8FC0B0", high="#B0C6A5", old="#A3A27F", rust="#D6B068", streak=1.0):
    """铜板颜色：檐口偏青、往上偏橄榄，顺坡有旧水痕，极少数黄锈。x、s 米；t 0 檐口 → 1 坡顶。返回 (n,3) sRGB。"""
    n1, n2 = K.perlin(x * 0.45 + seed, s * 0.6 + seed * 0.7, 61), K.perlin(x * 1.7 + seed, s * 0.28 + 3.1, 62)
    n3 = K.perlin(x * 0.33 + seed * 1.3, s * 0.9 + 7.7, 63)
    m = lambda a, b, k: a * (1 - k[:, None]) + b * k[:, None]
    c = m(np.broadcast_to(K.srgb(low), (len(x), 3)), K.srgb(high), np.clip(0.95 * t - 0.10 + 1.1 * n1, 0, 1))
    c = m(c, K.srgb("#C8DDCB"), np.clip(1.5 * (n2 - 0.12), 0, 0.55) * streak)       # 新淌的浅绿
    c = m(c, K.srgb(old), np.clip(1.6 * (-n2 - 0.10) + 0.25 * (t - 0.7), 0, 0.60) * streak)
    return m(c, K.srgb(rust), np.clip(3.2 * (n3 - 0.36), 0, 0.55) * np.clip(1.2 - 1.6 * t, 0, 1))


def plates(A, rng, s, color, mat="copper", expo=0.185, wid=(0.44, 0.70), th=0.018, gap=0.005, tuck=0.03, lift=0.3, jit=0.055, smooth=False):
    """逐排的鳞片板：下缘翘出一道厚边压住下一排。color(x, 弧长, t) → sRGB。s 为 m4_stonehouse 的 Slope。"""
    n = max(1, int(round(s.arc[-1] / expo)))
    ex = s.arc[-1] / n
    for j in range(n):
        s0, s1 = j * ex, min((j + 1) * ex + tuck, s.arc[-1])
        q0, q1 = s.q_at(s0), s.q_at(s1)
        h0, h1 = s.half(q0), s.half(q1)
        e = -h0 - rng.uniform(0, wid[0]) + np.r_[0, np.cumsum(rng.uniform(*wid, int(2 * h0 / wid[0]) + 4))]
        e = np.r_[-h0, e[(e > -h0 + 0.10) & (e < h0 - 0.10)], h0]
        x0, x1 = e[:-1] + gap, e[1:] - gap
        m = len(x0)
        up = th * (1 + rng.uniform(-lift, lift, m)) + rng.uniform(0, 0.4 * th, m)
        lo0, lo1 = s.f(x0, q0) + np.outer(up, (0, 0, 1)), s.f(x1, q0) + np.outer(up * rng.uniform(0.85, 1.15, m), (0, 0, 1))
        hi0, hi1 = s.f(np.clip(x0, -h1, h1), q1) + (0, 0, 0.004), s.f(np.clip(x1, -h1, h1), q1) + (0, 0, 0.004)
        dn = np.outer(up + 0.006, (0, 0, 1))
        V = np.stack([lo0, lo1, hi1, hi0, lo0 - dn, lo1 - dn], 1).reshape(-1, 3)
        F = [f for i in range(m) for f in ((6 * i, 6 * i + 1, 6 * i + 2, 6 * i + 3), (6 * i + 4, 6 * i + 5, 6 * i + 1, 6 * i))]
        o = rng.uniform(0, 6, (m, 2))
        u = np.stack([np.stack([x0, 0 * x0], 1), np.stack([x1, 0 * x0], 1), np.stack([x1, 0 * x0 + s1 - s0], 1), np.stack([x0, 0 * x0 + s1 - s0], 1), np.stack([x0, 0 * x0 - 0.03], 1), np.stack([x1, 0 * x0 - 0.03], 1)], 1) + o[:, None]
        uv = np.stack([u[:, i] for i in (0, 1, 2, 3, 4, 5, 1, 0)], 1).reshape(-1, 2)
        c = color((x0 + x1) / 2, np.full(m, s0), np.full(m, s0 / s.arc[-1])) * (rng.normal(1, jit, (m, 1)) + (rng.random((m, 1)) < 0.06) * rng.choice([-0.14, 0.10], (m, 1)))
        A.paint(K.Piece(V, F, np.tile([0.0, 0.45], m), uv), np.repeat(c, 6, 0), mat, smooth, k=np.tile([1.03, 1.03, 0.84, 0.84, 0.62, 0.62], m))


def bed(A, s, dz, col, mat="copper", nu=20, nq=6):
    """铜板底下的底板：缝里露出来的就是它。"""
    A.add(K.sheet(lambda u, v: s.f((2 * u - 1) * s.half(v * s.qmax), v * s.qmax) + (0, 0, dz), nu, nq, 2 * s.half(0), s.arc[-1]), col, mat, True)


def spread(n, k=1.6):
    """−1..1，两头密中间疏：翘角处多给几段。"""
    u = np.linspace(-1, 1, n + 1)
    return np.sign(u) * (1 - (1 - np.abs(u)) ** k)


EDGE = [(0.000, 0.022, 0.014, -0.050, "#82B2A0", "copper"), (0.014, -0.050, 0.030, -0.165, "#375349", "copper"), (0.030, -0.165, 0.085, -0.170, "#1F2E29", "copper"),
        (0.085, -0.170, 0.102, -0.285, "#273A33", "copper"), (0.102, -0.285, 0.200, -0.290, "#1C2925", "copper"), (0.200, -0.255, 0.214, -0.395, "#C43A2D", "lacquer"), (0.214, -0.395, 0.300, -0.390, "#A63027", "lacquer")]


def eaves(A, f, prof=EDGE, nu=24, thick=0.28):
    """檐口厚边：沿檐线走一圈断面。prof 每段 (d0, dz0, d1, dz1, 颜色, 材质)，d 往里、dz 往上。四坡时两端按 45° 对角接上。"""
    r = spread(nu) if f.hip else np.linspace(-1, 1, max(4, nu // 2) + 1)
    P, inn = f.top(r * f.W, 0.0), np.stack([-r if f.hip else 0 * r, 1 + 0 * r, 0 * r], 1)
    k = 1 + thick * np.abs(r) ** f.p
    n = len(r)
    for d0, z0, d1, z1, col, mat in prof:
        a, b = P + inn * d0 + np.outer(k * z0, (0, 0, 1)), P + inn * d1 + np.outer(k * z1, (0, 0, 1))
        F = [(n + i, n + i + 1, i + 1, i) for i in range(n - 1)]
        uv = np.concatenate([np.stack([P[:, 0], 0 * r], 1), np.stack([P[:, 0], 0 * r + math.hypot(d1 - d0, z1 - z0)], 1)])
        A.add(K.Piece(np.concatenate([a, b]), F, None, uv[[q for g in F for q in g]]), col, mat, True)


def comb(A, rng, f, d0, d1, w, t, step, dz, col, tip=TIP, trim=0.10):
    """一排椽子：贴着檐下斜面从 d0（外端，刷白）伸到 d1。靠角的那几根顶到角梁为止。只做看得见的面。"""
    lim = f.half(d0) - trim - 0.06 if f.hip else f.W - 0.10
    n = int(lim / step - 0.5) + 1
    xs = (np.arange(-n, n) + 0.5) * step
    xs = xs[np.abs(xs) < lim]
    V, F, uv, Vt, Ft = [], [], [], [], []
    for x in xs:
        e = min(d1, f.W - abs(x) - trim) if f.hip else d1
        if e - d0 < 0.16:
            continue
        a, b = f.under(x, d0, dz), f.under(x, e, dz)
        n0 = len(V)
        for p in (a, b):
            V += [p + (-w / 2, 0, 0), p + (-w / 2, 0, -t), p + (w / 2, 0, -t), p + (w / 2, 0, 0)]
        F += [(n0 + 1, n0, n0 + 4, n0 + 5), (n0 + 2, n0 + 1, n0 + 5, n0 + 6), (n0 + 3, n0 + 2, n0 + 6, n0 + 7)]
        o = rng.uniform(0, 7, 2)
        uv += [(o[0] + (e - d0) * i, o[1] + j * 0.09) for q in range(3) for i, j in ((0, q), (0, q + 1), (1, q + 1), (1, q))]
        s = K.unit(b - a)
        n0, g = len(Vt), 0.004
        for p in (a - s * 0.008, a + s * 0.034):
            Vt += [p + (-w / 2 - g, 0, 0), p + (-w / 2 - g, 0, -t - g), p + (w / 2 + g, 0, -t - g), p + (w / 2 + g, 0, 0)]
        Ft += [(n0, n0 + 1, n0 + 2, n0 + 3), (n0 + 1, n0, n0 + 4, n0 + 5), (n0 + 2, n0 + 1, n0 + 5, n0 + 6), (n0 + 3, n0 + 2, n0 + 6, n0 + 7)]
    c = np.repeat(np.array([pick(rng, col, 0.05) for _ in range(len(V) // 8)]), 8, 0)
    A.paint(K.Piece(V, F, None, np.array(uv)), c, "lacquer" if f.hip else "wood")
    A.add(K.Piece(Vt, Ft).box_uv(rng), tip, "white")


def soffit(A, f, d0, d1, dz, col, mat, nu=16, nd=2):
    r = spread(nu) if f.hip else np.linspace(-1, 1, nu + 1)
    U, D = np.meshgrid(r, np.linspace(d0, d1, nd + 1))
    V = f.under(U.ravel() * f.half(D.ravel()), D.ravel(), dz)
    q = nu + 1
    F = [((j + 1) * q + i, (j + 1) * q + i + 1, j * q + i + 1, j * q + i) for j in range(nd) for i in range(nu)]
    uv = np.stack([V[:, 1], V[:, 0]], 1)
    A.add(K.Piece(V, F, None, uv[[k for g in F for k in g]]), col, mat, True)


def ring_beam(A, rng, f, d, w, h, dz, col, mat="lacquer", nu=14):
    """顺着檐下弧线走的一圈横木（飞檐垫木、挑檐檩）：每面一段，角上对接。"""
    r = spread(nu)
    P = f.under(r * f.half(d), d, dz)
    s = rrect(w, h, 0.010)
    R = np.array([p + np.stack([-ri * s[:, 0], s[:, 0], s[:, 1]], 1) for p, ri in zip(P, r)])
    A.add(loft(R, wear=0.5, rng=rng), pick(rng, col), mat, True)


def hips(A, rng, f, color, w=0.085, n=9):
    """戗脊：一道压住两坡接缝的折边铜条，分段搭接。画在本面的右角（x>0）。"""
    q = np.linspace(0.0, f.Q, n + 1)
    for i in range(n):
        rows = []
        for j, qq, up in ((0, q[i], 0.036), (1, min(q[i + 1] + 0.03, f.Q), 0.026)):
            h = f.half(qq)
            m, a = f.top(h, qq), f.top(max(h - w, 0), qq)
            b = arr(-a[1], -a[0], a[2])                                             # 邻面的对称点
            rows += [a + (0, 0, 0.016), m + (0, 0, up + 0.012), b + (0, 0, 0.016)]
        V = np.array(rows + [rows[0] - arr(0, 0, 0.03), rows[1] - arr(0, 0, 0.04), rows[2] - arr(0, 0, 0.03)])
        F = [(0, 1, 4, 3), (1, 2, 5, 4), (6, 7, 1, 0), (7, 8, 2, 1)]
        F = [g if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ (arr(0, 0, 1) if k < 2 else arr(1, -1, 0)) > 0 else g[::-1] for k, g in enumerate(F)]
        p = K.Piece(V, F, [0.25, 0.25, 0.5, 0.5]).box_uv(rng)
        c = color(arr(f.half(q[i])), arr(i * 0.3), arr(i / n))[0] * 0.90 * rng.normal(1, 0.05)
        A.paint(p, np.repeat(c[None], 9, 0), "copper")


# ============================================================================ 五重塔
# 实物是富士吉田市的忠灵塔（1963 年建，高 19.5 m，内部不开放）。总高按公开数字，其余尺寸由 Wikimedia Commons 上的正面、斜侧、俯视实拍按比例量出。
# F 楼面、w 塔身宽、E 檐口半宽、ze 檐口高（每面正中）、up 翘角高度
STOREY = [dict(F=1.25, w=5.10, E=5.00, ze=4.45, up=0.58), dict(F=5.34, w=4.20, E=4.55, ze=6.79, up=0.56), dict(F=7.64, w=3.75, E=4.12, ze=9.07, up=0.54),
          dict(F=9.92, w=3.30, E=3.72, ze=11.33, up=0.52), dict(F=12.18, w=2.85, E=3.38, ze=13.60, up=0.56)]
ROOF_TOP, SPIRE_TOP, PODIUM, STAIR = 14.80, 19.50, 4.40, (1.15, 6, 0.29)          # 宝顶底、总高、台基半宽、石阶（半宽, 级数, 踏深）
RINGS = (0.64, 1.98)                                                             # 九轮：第一轮离受花底多高、首尾相距
MID, RAIL = 0.83, 0.46                                                            # 二层以上：中间横木高、平座栏杆高
DOOR, SILL, BELT, TIE = 1.53, 0.17, (1.22, 1.40), (2.32, 2.57)                     # 底层：门宽、地栿高、腰横木、头贯（都从楼面量起）
RAFT = (0.095, 0.115, 0.47)                                                      # 椽子宽、厚、间距：一排疏椽，椽间露白
TOWER_EDGE = [(0.000, 0.022, 0.014, -0.045, "#82B2A0", "copper"), (0.014, -0.045, 0.030, -0.150, "#375349", "copper"), (0.030, -0.150, 0.100, -0.155, "#1F2E29", "copper"),
              (0.100, -0.140, 0.112, -0.255, "#C43A2D", "lacquer"), (0.112, -0.255, 0.170, -0.260, "#A63027", "lacquer"), (0.170, -0.250, 0.182, -0.385, "#C43A2D", "lacquer"), (0.182, -0.385, 0.300, -0.380, "#A63027", "lacquer")]


def tower_face(i):
    s = STOREY[i]
    last = i == len(STOREY) - 1
    T = 0.62 if last else STOREY[i + 1]["w"] / 2 + 0.40
    zt = ROOF_TOP if last else STOREY[i + 1]["F"] - 0.30
    return Face(s["E"], s["E"], T, s["ze"], zt, s["up"], a=0.40 if last else 0.55, under=(0.40, 0.16, 0.16, 0.85))


def copper(seed):
    return lambda x, s, t: patina(x, s, t, seed)


def koran(A, rng, half, z, h, step=0.72, gate=None):
    """朱红栏杆一圈：地袱、平桁、架木三道横木，角上十字出头、架木梢头上挑，端头刷白。gate：正面留口的半宽。"""
    for k in range(4):
        with A.at((0, 0, z), yaw=k * pi / 2):
            e = 0.004 * (k % 2)
            spans = [(-half, half, True, True)] if not (gate and k == 0) else [(-half, -gate, True, False), (gate, half, False, True)]
            for a, b, ea, eb in spans:
                tips = [q for q, on in ((0, ea), (1, eb)) if on]
                for v, w, t, o in ((0.085, 0.085, 0.075, 0.17), (0.56 * h, 0.075, 0.050, 0.21)):
                    bar(A, rng, (a - o * ea, -half, v + e), (b + o * eb, -half, v + e), w, t, RED, lite=True, tip=TIP, tips=tips)
                xs = np.unique(np.r_[a - 0.33 * ea, a - 0.20 * ea, a - 0.06 * ea, a + 0.1, b - 0.1, b + 0.06 * eb, b + 0.20 * eb, b + 0.33 * eb])
                rise = np.where((xs < a) & ea, np.clip((a - xs) / 0.33, 0, 1), np.where((xs > b) & eb, np.clip((xs - b) / 0.33, 0, 1), 0)) ** 1.6 * 0.12
                A.add(K.tube(np.stack([xs, 0 * xs - half, h + rise + e], 1), 0.036, 6, rng), pick(rng, RED), "lacquer", True)
                n = max(1, int(round((b - a) / step)))
                for j in range(n + 1):
                    x = a + (b - a) * j / n
                    if j < n or not eb:                                                      # 角柱只由一面出，不重复
                        bar(A, rng, (x, -half, 0.0), (x, -half, h - 0.02), 0.075, 0.075, RED, up=(0, -1, 0), lite=True)
                    if j < n:
                        bar(A, rng, (x + (b - a) / n / 2, -half, 0.10), (x + (b - a) / n / 2, -half, 0.56 * h), 0.055, 0.055, RED, up=(0, -1, 0), lite=True)


GOLD, SILVER, TEAL = "#C39A48", "#B9C2C6", ["#3E7F84", "#397579", "#448A8D"]


def iron_door(A, rng, w, h, y):
    """底层正门：一对平整的朱红铁门，金色门框，银色带形合页。坐标为墙面局部系，门洞底边中点在原点。"""
    for s in (-1, 1):
        bar(A, rng, (s * w / 4, y, 0.02), (s * w / 4, y, h - 0.02), w / 2 - 0.012, 0.05, RED, up=(0, -1, 0), bevel=0.008, warp=0.0)
        bar(A, rng, (s * (w / 2 + 0.018), y - 0.020, 0), (s * (w / 2 + 0.018), y - 0.020, h + 0.03), 0.036, 0.05, GOLD, "bronze", up=(0, -1, 0), lite=True)
        for v in (0.24, 0.80):
            A.add(SH.block(rng, 0.30, 0.012, 0.075, 0.005, 0.0).move(s * (w / 2 - 0.16), y - 0.031, v * h), SILVER, "iron")
        A.add(SH.block(rng, 0.055, 0.012, 0.15, 0.005, 0.0).move(s * 0.045, y - 0.031, (0.10 if s < 0 else 0.93) * h), SILVER, "iron")
        A.add(K.lathe([(0.052, 0), (0.046, 0.012), (0.004, 0.016)], 12).turn(pi / 2, 0, 0).move(s * 0.09, y - 0.026, 0.52 * h), SILVER, "iron", True)
    bar(A, rng, (-w / 2 - 0.036, y - 0.020, h + 0.012), (w / 2 + 0.036, y - 0.020, h + 0.012), 0.036, 0.05, GOLD, "bronze", up=(0, -1, 0), lite=True)


def slat_window(A, rng, u0, u1, v0, v1, y):
    """青绿色竖棂窗（连子窗），黑框。"""
    A.add(K.Piece([(u0, y, v0), (u1, y, v0), (u1, y, v1), (u0, y, v1)], [(0, 1, 2, 3)]).box_uv(), "#1E3A3E", "lacquer")
    n = int(round((u1 - u0 - 0.10) / 0.072))
    for x in np.linspace(u0 + 0.075, u1 - 0.075, n):
        bar(A, rng, (x, y - 0.018, v0 + 0.03), (x, y - 0.018, v1 - 0.03), 0.046, 0.034, TEAL, up=(0, -1, 0), lite=True)
    for a, b in (((u0, v0 + 0.025), (u1, v0 + 0.025)), ((u0, v1 - 0.025), (u1, v1 - 0.025)), ((u0 + 0.025, v0), (u0 + 0.025, v1)), ((u1 - 0.025, v0), (u1 - 0.025, v1))):
        bar(A, rng, (a[0], y - 0.030, a[1]), (b[0], y - 0.030, b[1]), 0.05, 0.06, "#26292B", up=(0, -1, 0), lite=True)


def boat_arm(A, rng, x, y, z, sides=(-1, 1), hw=0.33, h=0.19, t=0.12):
    """柱头上的舟形肘木：顶面平、底边往上收成弧。z 为顶面高；sides 只做哪几边（角柱上只往墙里伸）。"""
    q = np.linspace(0, 1, 6)
    for s in sides:
        P = [(0, 0), (hw, 0), (hw, -0.05)] + [(hw - (hw - 0.09) * a, -0.05 - (h - 0.05) * math.sin(a * pi / 2)) for a in q[1:]] + [(0, -h)]
        n = len(P)
        V = [(x + s * a, y - d, z + b) for d in (t, 0.0) for a, b in P]
        F = SH.orient(V, [tuple(range(n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(1, n - 1)])
        A.add(K.Piece(V, F, [0.0] + [0.5] * (n - 2)).box_uv(rng), pick(rng, RED), "lacquer")


def tower_wall(A, rng, i, k):
    """一层塔身的一面。k：0 正面（朝富士山）、1 和 3 两侧、2 背面（朝观景台）。底层三开间，正面中间是门、两边棂窗；上层两侧和正面有小门，背面是素墙。"""
    s, f = STOREY[i], tower_face(i)
    w, F, first = s["w"] / 2, s["F"], i == 0
    y = -w
    roof = float(f.under(0.0, f.D - w)[2])                                          # 望板碰到墙的高度
    top = roof - RAFT[1] - 0.15                                                     # 桁（椽子底下那根横木）的底边，墙看得见的上沿
    seed = 3.7 * i + 1.9 * k
    stain = lambda u, v: (1 - 0.13 * np.exp(-np.maximum(v - F, 0) / 0.22) - 0.10 * np.clip(K.perlin(u * 1.5 + seed, v * 0.4, 71) * 1.6, 0, 1))[:, None] * np.array([[1.18, 1.05, 0.86]])        # 整面墙都在檐影里，先往暖里抬一点，不然发青
    with A.at((0, y, 0)):
        SH.panel(A, rng, -w, w, F - 0.12, roof + 0.05, WHITE, "white", step=0.34, shade=stain, wob=0.002)
    r = 0.170 if first else 0.135
    A.add(K.tube([(-w + 0.03, y + 0.03, F - 0.12), (-w + 0.03, y + 0.03, (F + top) / 2), (-w + 0.03, y + 0.03, roof)], [r, r * 1.01, r * 0.96], 16, rng), pick(rng, RED, 0.02), "lacquer", True)
    e = 0.003 * (k % 2)
    H = lambda v0, v1, out, half=w: bar(A, rng, (-half, y - out / 2 + 0.03, F + (v0 + v1) / 2 + e), (half, y - out / 2 + 0.03, F + (v0 + v1) / 2 + e), out + 0.06, v1 - v0, RED, bevel=0.012)
    up = lambda x, v0, v1, wd, out=0.05: bar(A, rng, (x, y - out / 2 + 0.02, F + v0), (x, y - out / 2 + 0.02, F + v1), wd, out + 0.04, RED, up=(0, -1, 0), bevel=0.010)
    bar(A, rng, (-w - 0.05, y - 0.03, top + 0.075 + e), (w + 0.05, y - 0.03, top + 0.075 + e), 0.20, 0.15, RED, bevel=0.012)        # 桁
    ht = top - F
    if first:
        px = DOOR / 2 + 0.036 + 0.13
        H(0, SILL, 0.10)
        H(*TIE, 0.10)
        if k == 0:
            for q in (-1, 1):
                H2 = sorted((q * (px + 0.12), q * (w - 0.10)))
                bar(A, rng, (H2[0], y - 0.01, F + sum(BELT) / 2), (H2[1], y - 0.01, F + sum(BELT) / 2), 0.10, BELT[1] - BELT[0], RED, bevel=0.012)
                slat_window(A, rng, H2[0] + 0.005, H2[1] - 0.005, F + BELT[1] - 0.02, F + TIE[0] + 0.01, y - 0.015)
            A.add(K.Piece([(-DOOR / 2, y - 0.012, F + 0.1), (DOOR / 2, y - 0.012, F + 0.1), (DOOR / 2, y - 0.012, F + TIE[0]), (-DOOR / 2, y - 0.012, F + TIE[0])], [(0, 1, 2, 3)]).box_uv(), "#5E1C18", "lacquer")
            with A.at((0, 0, F + SILL)):
                iron_door(A, rng, DOOR, TIE[0] - SILL - 0.03, y - 0.035)
        else:
            H(*BELT, 0.06)
            if k == 1:                                                              # 侧墙脚下两个通风口
                for x, ww in ((0.35, 0.13), (1.85, 0.26)):
                    A.add(SH.block(rng, ww, 0.03, 0.22, 0.006, 0.0).move(x, y - 0.014, F + SILL + 0.17), "#77736A", "iron")
        for q in (-1, 1):
            up(q * px, SILL, TIE[0], 0.26, 0.09)
            up(q * px, TIE[1], ht, 0.22)
            boat_arm(A, rng, q * px, y, top)
            boat_arm(A, rng, q * (w - 0.06), y, top, sides=(-q,), hw=0.40)
        up(0, TIE[1], ht, 0.15)
        boat_arm(A, rng, 0, y, top, hw=0.27)
        return
    H(-0.02, 0.10, 0.08)
    H(MID - 0.06, MID + 0.06, 0.08)
    if k != 2:                                                                       # 中间一扇小门，金线门框；上半截正中一根短柱
        dw = 0.29 * s["w"]
        bar(A, rng, (0, y - 0.012, F + 0.08), (0, y - 0.012, F + MID - 0.07), dw, 0.05, RED_DEEP, up=(0, -1, 0), bevel=0.008)
        for q in (-1, 1):
            up(q * (dw / 2 + 0.055), 0.08, MID - 0.05, 0.085)
            bar(A, rng, (q * (dw / 2 - 0.006), y - 0.045, F + 0.10), (q * (dw / 2 - 0.006), y - 0.045, F + MID - 0.075), 0.018, 0.02, GOLD, "bronze", up=(0, -1, 0), lite=True)
        bar(A, rng, (-dw / 2, y - 0.045, F + MID - 0.080), (dw / 2, y - 0.045, F + MID - 0.080), 0.02, 0.018, GOLD, "bronze", lite=True)
        up(0, MID, ht, 0.10)
    elif i == 4:                                                                     # 背面顶层：一格竖条通风口
        v, ww, hh = F + (MID + 0.06 + ht) / 2, 0.92, 0.17
        A.add(K.Piece([(-ww / 2, y - 0.012, v - hh / 2), (ww / 2, y - 0.012, v - hh / 2), (ww / 2, y - 0.012, v + hh / 2), (-ww / 2, y - 0.012, v + hh / 2)], [(0, 1, 2, 3)]).box_uv(), "#2C2A28", "lacquer")
        for x in np.linspace(-ww / 2, ww / 2, 14):
            bar(A, rng, (x, y - 0.020, v - hh / 2), (x, y - 0.020, v + hh / 2), 0.026, 0.022, WHITE, "white", up=(0, -1, 0), lite=True)


def corner_beam(A, rng, f, wall):
    """角梁：一根粗梁从墙角伸到檐角，随檐一路上挑，端头一大块白。画在本面右角。返回挂铃的点。"""
    O = f.D - wall
    sd = arr(1, 1, 0) / math.sqrt(2)
    P = np.array([f.under(f.half(q), q, -0.115) for q in np.linspace(O + 0.10, -0.10, 12)])
    s = rrect(0.23, 0.29, 0.014)
    A.add(loft(np.array([p + s[:, :1] * sd + s[:, 1:] * arr(0, 0, 1) for p in P]), wear=0.6, rng=rng), pick(rng, RED), "lacquer", True)
    s, t = rrect(0.242, 0.302, 0.012), K.unit(P[-1] - P[-2])
    A.add(loft([P[-1] + t * d + s[:, :1] * sd + s[:, 1:] * arr(0, 0, 1) for d in (-0.13, 0.008)], wear=0.4, rng=rng), TIP, "white")
    return f.under(f.half(0.42), 0.42, -0.115 - 0.145)


def bell(rng):
    """风铎：短身撇口，下面吊着铃舌和一片小风板。原点在挂钩处。"""
    b = Asm()
    b.add(K.tube([(0, 0, 0.02), (0, 0, -0.10)], 0.009, 5, caps=False), "#5D5A44", "bronze", True)
    b.add(K.lathe([(0.030, -0.100), (0.052, -0.112), (0.082, -0.150), (0.088, -0.230), (0.096, -0.300), (0.124, -0.345), (0.128, -0.362), (0.112, -0.362), (0.084, -0.300), (0.030, -0.140)][::-1], 14, rng, 0.01), "#8C8E58", "bronze", True)
    b.add(K.lathe([(0.091, -0.262), (0.097, -0.254), (0.091, -0.246)], 14), "#A7A468", "bronze", True)
    b.add(K.tube([(0, 0, -0.14), (0, 0, -0.47)], 0.006, 4, caps=False), "#5D5A44", "bronze", True)
    b.add(K.lathe([(0.004, -0.35), (0.026, -0.33), (0.026, -0.31), (0.004, -0.29)], 8), "#6E6B45", "bronze", True)
    b.add(SH.block(rng, 0.085, 0.008, 0.10, 0.003, 0.001).move(0, 0, -0.50), "#7FA08A", "bronze")
    return b


def spire(A, rng):
    """相轮：露盘、覆钵、受花、九轮、水烟、龙车、宝珠。"""
    z = ROOF_TOP
    for i in range(2):                                                                # 露盘底下的两层铜板坡沿
        h0, h1 = 0.84 - 0.13 * i, 0.74 - 0.13 * i
        for k in range(4):
            with A.at((0, 0, z - 0.02 + 0.055 * i), yaw=k * pi / 2):
                A.add(K.Piece([(-h0, -h0, 0), (h0, -h0, 0), (h0, -h0, 0.045), (-h0, -h0, 0.045), (h1, -h1, 0.10), (-h1, -h1, 0.10)], [(0, 1, 2, 3), (3, 2, 4, 5)], [0.4, 0.1]).box_uv(rng), ["#5E8C7C", "#6C9886"][i], "copper")
    z += 0.09
    A.add(SH.block(rng, 1.16, 1.16, 0.42, 0.012, 0.002).move(0, 0, z + 0.21), "#6F7F70", "bronze")
    A.add(SH.block(rng, 1.30, 1.30, 0.075, 0.018, 0.002).move(0, 0, z + 0.44), "#5B6A62", "bronze")
    A.add(SH.block(rng, 1.26, 1.26, 0.060, 0.014, 0.002).move(0, 0, z + 0.03), "#5B6A62", "bronze")
    for k in range(4):                                                                # 每面两格，格里是剥落的金地青绿
        with A.at(tuple(K.rot(0, 0, k * pi / 2) @ arr(0, -0.58, z + 0.235)), yaw=k * pi / 2):
            for s in (-1, 1):
                A.add(K.sheet(lambda u, v: np.stack([s * 0.285 + (u - 0.5) * 0.46, 0 * u - 0.006, (v - 0.5) * 0.27], 1), 1, 1, 0.46, 0.27), "#C3B27C", "bronze")
                a = np.linspace(0, TAU, 13)[:-1]
                A.add(K.Piece(np.stack([s * 0.285 + 0.185 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.6, 0 * a - 0.012, 0.100 * np.sin(a)], 1), [tuple(range(12))]).box_uv(rng), "#4F9488", "bronze")
            for x in (-0.545, 0.0, 0.545):
                bar(A, rng, (x, -0.012, -0.17), (x, -0.012, 0.17), 0.065, 0.036, "#56635B", "bronze", up=(0, -1, 0), lite=True)
    z += 0.475
    A.add(K.lathe([(0.46, 0), (0.455, 0.08), (0.40, 0.19), (0.29, 0.27), (0.17, 0.30), (0.10, 0.31)], 20, rng, 0.006).move(0, 0, z), "#B9AE98", "stone", True)     # 覆钵
    z += 0.28
    A.add(K.lathe([(0.17, 0), (0.24, 0.03), (0.25, 0.07), (0.21, 0.09), (0.27, 0.13), (0.33, 0.22), (0.335, 0.27), (0.10, 0.25)], 20).move(0, 0, z), "#4E8374", "bronze", True)
    for j in range(8):                                                                # 受花：八片莲瓣，瓣尖外卷
        a = j * TAU / 8 + 0.2
        t = np.linspace(0, 1, 6)
        rr = 0.27 + 0.05 * t + 0.27 * t ** 3.0
        zz = 0.14 + 0.40 * np.sin(np.clip(t, 0, 1) * pi * 0.60) - 0.05 * t ** 6
        hw = np.array([0.115, 0.120, 0.082, 0.066, 0.092, 0.040])
        for off, flip in ((0.0, False), (-0.022, True)):
            V = [(rr[n] + off - 0.030 * abs(q) * (n < 3), q * hw[n], zz[n] + off * 0.4) for n in range(6) for q in (-1, 0, 1)]
            F = [(n * 3 + q, n * 3 + q + 1, n * 3 + q + 4, n * 3 + q + 3) for n in range(5) for q in range(2)]
            A.add(K.Piece(V, [g[::-1] for g in F] if flip else F).box_uv(rng).turn(0, 0, a).move(0, 0, z), "#5C9282" if not flip else "#3F6F63", "bronze", True)
    base = z
    A.add(K.tube([(0, 0, base), (0, 0, base + 1.6), (0, 0, SPIRE_TOP - 0.42)], [0.105, 0.085, 0.050], 10, rng), "#8F8A62", "bronze", True)
    z0, z1 = base + RINGS[0], base + sum(RINGS)
    for j in range(9):                                                                # 九轮：扁箍 + 四根轮辐
        t = j / 8
        r, zc, h = 0.440 - 0.120 * t, z0 + (z1 - z0) * t, 0.105 - 0.018 * t
        col = ["#5E9080", "#6A8F7C", "#5B7F72", "#77806C"][int(rng.integers(4))]
        A.add(K.lathe([(r - 0.028, -h / 2), (r, -h / 2), (r + 0.012, 0), (r, h / 2), (r - 0.028, h / 2), (r - 0.028, -h / 2)], 22).move(0, 0, zc), pick(rng, col), "bronze", True)
        for q in range(4):
            a = q * pi / 2 + 0.3 + 0.12 * j
            u = arr(cos(a), sin(a), 0)
            bar(A, rng, u * 0.05 + (0, 0, zc), u * (r - 0.02) + (0, 0, zc), 0.045, 0.030, "#567A6C", "bronze", lite=True)
        A.add(K.lathe([(0.088, -0.05), (0.115, -0.03), (0.115, 0.03), (0.088, 0.05)], 10).move(0, 0, zc), "#6F7F62", "bronze", True)
    z = z1 + 0.16
    t = np.linspace(0, 1, 15)
    ox = 0.05 + 0.29 * np.sin(pi * t ** 0.80) ** 0.75 + 0.045 * np.sin(t * TAU * 2.5 - 0.6) * np.sin(pi * t)           # 火焰外缘：三朵焰尖
    ix = np.minimum(0.05 + 0.17 * np.sin(pi * np.clip((t - 0.10) / 0.80, 0, 1)) ** 0.8, ox - 0.03)
    oy, iy = 0.92 * t + 0.05 * np.sin(t * TAU * 2.5), 0.10 + 0.66 * t
    n = len(t)
    for q in range(4):                                                                # 水烟：四片镂空的火焰形铜板
        a = q * pi / 2 + 0.3
        for s in (-1, 1):
            V = [(x, s * 0.011, y) for x, y in zip(ox, oy)] + [(x, s * 0.011, y) for x, y in zip(ix, iy)]
            F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
            A.add(K.Piece(V, F if s < 0 else [g[::-1] for g in F]).box_uv(rng).turn(0, 0, a).move(0, 0, z), "#6FA392", "bronze")
        V = [(x, s * 0.011, y) for s in (-1, 1) for x, y in zip(ox, oy)]
        A.add(K.Piece(V, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], np.full(n - 1, 0.6)).box_uv(rng).turn(0, 0, a).move(0, 0, z), "#8DBBA6", "bronze")
    z = SPIRE_TOP - 0.66
    A.add(K.lathe([(0.02, 0), (0.10, 0.03), (0.125, 0.09), (0.10, 0.16), (0.045, 0.19), (0.045, 0.23)], 12).move(0, 0, z), "#6C9383", "bronze", True)           # 龙车
    A.add(K.lathe([(0.045, 0), (0.10, 0.02), (0.11, 0.05), (0.15, 0.10), (0.165, 0.17), (0.145, 0.24), (0.09, 0.31), (0.03, 0.38), (0.004, 0.44)], 14).move(0, 0, z + 0.22), "#8FAE8C", "bronze", True)


CONCRETE = ["#C9C5B4", "#BFBCAA", "#D0CBBB"]


def podium(A, rng, coll):
    """石台基：地覆石、束石、羽目板、葛石，正面和两侧各一道石阶（正面那道是发青的石料）。往地下多做 1.6 m，坡上也不悬空。"""
    P, top = PODIUM, STOREY[0]["F"]
    sw, n_, td = STAIR
    for k in range(4):
        flight = k != 2                                                               # 背面贴着挡土墙，没有石阶
        with A.at(yaw=k * pi / 2):
            for a, b in zip(np.linspace(-P - 0.06, P + 0.06, 8)[:-1], np.linspace(-P - 0.06, P + 0.06, 8)[1:]):
                A.add(SH.block(rng, b - a - 0.010, 0.34, 0.54, 0.020, 0.004).move((a + b) / 2, -P + 0.11, -0.13), pick(rng, GRANITE, 0.04), "step")
            edge = [-P + 0.10, -P / 2 - 0.32, -sw - 0.34, sw + 0.34, P / 2 + 0.32, P - 0.10]
            for j, x in enumerate(edge):
                A.add(SH.block(rng, 0.20, 0.22, top - 0.30, 0.012, 0.003).move(x, -P + 0.13, (top - 0.17 + 0.13) / 2), pick(rng, GRANITE, 0.03), "step")
                if j < 5:
                    A.add(K.sheet(lambda u, v, a=x, b=edge[j + 1]: np.stack([a + (b - a) * u, 0 * u - P + 0.10 + 0.006 * K.perlin(u * 3 + j, v * 2 + k, 7), 0.13 + (top - 0.30) * v], 1), 5, 3, edge[j + 1] - x, top - 0.3), pick(rng, CONCRETE, 0.04), "step")
            e = np.linspace(-P - 0.05, P + 0.05, 8)
            for a, b in zip(e[:-1], e[1:]):
                A.add(SH.block(rng, b - a - 0.008, 0.52, 0.17, 0.020, 0.003).move((a + b) / 2, -P + 0.21, top - 0.085), pick(rng, GRANITE, 0.04), "step")
            A.add(K.Piece([(-P + 0.1, -P + 0.1, -1.6), (P - 0.1, -P + 0.1, -1.6), (P - 0.1, -P + 0.1, -0.30), (-P + 0.1, -P + 0.1, -0.30)], [(0, 1, 2, 3)]).box_uv(), "#8E8A7C", "step")
            if not flight:
                continue
            rise, col = top / (n_ + 1), ["#A9C6C0", "#9FBDB8", "#B4CEC6"] if k == 0 else GRANITE
            for i in range(n_):
                y1 = -P - 0.04 - td * (n_ - 1 - i)
                A.add(SH.block(rng, 2 * sw - 0.01, td + 0.10, rise + 0.10, 0.016, 0.003).move(0, y1 - td / 2 + 0.05, rise * (i + 1) - (rise + 0.10) / 2), pick(rng, col, 0.04), "step")
            y0 = -P - 0.04 - td * n_
            for s in (-1, 1):                                                          # 垂带石：一整块斜石，顶面和台基齐平
                x, y1 = s * (sw + 0.12), -P + 0.05
                V = [(x + q * 0.11, *c) for q in (-1, 1) for c in ((y0 - 0.20, -0.5), (y1, -0.5), (y1, top + 0.004), (y1 - 0.24, top + 0.004), (y0 - 0.20, 0.14))]
                F = SH.orient(V, [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9), (0, 4, 9, 5), (4, 3, 8, 9), (3, 2, 7, 8)])
                A.add(K.Piece(V, F, [0, 0, 0.5, 0.5, 0.3]).box_uv(rng), pick(rng, col, 0.03), "step")
                solid(A, "stair_%d%d" % (k, s > 0), coll, (x, (y0 + y1) / 2, 0.15), (0.22, y1 - y0, 1.0))
            deck(A, "stair_%d" % k, coll, [[(-sw, y0, rise * 0.4), (sw, y0, rise * 0.4)], [(-sw, -P + 0.05, top), (sw, -P + 0.05, top)]])
    g = np.linspace(-P + 0.46, P - 0.46, 11)                                            # 台面方砖：塔身底下那片不铺
    w = STOREY[0]["w"] / 2 - 0.25
    for i in range(10):
        for j in range(10):
            a, b, c, d = g[i], g[i + 1], g[j], g[j + 1]
            if max(abs(a), abs(b)) < w + 0.05 and max(abs(c), abs(d)) < w + 0.05:
                continue
            V = [(a + 0.006, c + 0.006, 0), (b - 0.006, c + 0.006, 0), (b - 0.006, d - 0.006, 0), (a + 0.006, d - 0.006, 0)]
            A.add(K.Piece(np.array(V) + (0, 0, top - 0.004 + rng.uniform(-0.003, 0.003)), [(0, 1, 2, 3)]).box_uv(rng), pick(rng, ["#C8C2B2", "#BDB8AA", "#D0C9B7"], 0.04), "step")
    A.add(K.Piece([(-P + 0.4, -P + 0.4, top - 0.012), (P - 0.4, -P + 0.4, top - 0.012), (P - 0.4, P - 0.4, top - 0.012), (-P + 0.4, P - 0.4, top - 0.012)], [(0, 1, 2, 3)]).box_uv(), "#8F897B", "step")
    solid(A, "podium", coll, (0, 0, (top - 1.6) / 2), (2 * P, 2 * P, top + 1.6))
    deck(A, "podium", coll, [[(-P, -P, top), (P, -P, top)], [(-P, P, top), (P, P, top)]])


def pagoda(coll):
    rng = np.random.default_rng(1964)
    A = Asm()
    podium(A, rng, coll)
    bells = []
    for i, s in enumerate(STOREY):
        f, w, last = tower_face(i), s["w"] / 2, i == len(STOREY) - 1
        O = f.D - w
        for k in range(4):
            face_col = copper(11.3 * i + 5.1 * k + 2.0)
            with A.at(yaw=k * pi / 2):
                tower_wall(A, rng, i, k)
                bed(A, f.slope, -0.004, "#3C5248")
                plates(A, rng, f.slope, face_col)
                eaves(A, f, TOWER_EDGE)
                soffit(A, f, 0.21, O + 0.06, 0.0, "#F6EAD4", "white")
                comb(A, rng, f, 0.235, O + 0.02, *RAFT, 0.0, RED)
                hips(A, rng, f, face_col, n=12 if last else 7)
                q = corner_beam(A, rng, f, w)
                bells.append(("BELL_%d%d" % (i + 1, k + 1), A.world(q), k * pi / 2 + pi / 4))
                deck(A, "roof_%d_%d" % (i + 1, k), coll, [[f.top(r * f.half(v), v, 0.02) for r in (-1, -0.6, 0, 0.6, 1)] for v in np.linspace(0, f.Q, 4)])
        zt = float(f.top(0, O)[2]) - 0.15                                               # 盒顶藏在屋面底下，不从坡上冒出来
        solid(A, "body_%d" % (i + 1), coll, (0, 0, (s["F"] + zt) / 2), (2 * w + 0.1, 2 * w + 0.1, zt - s["F"]))
        if last:
            solid(A, "spire_0", coll, (0, 0, ROOF_TOP + 0.25), (1.3, 1.3, 0.62))
            solid(A, "spire_1", coll, (0, 0, (ROOF_TOP + 0.56 + SPIRE_TOP) / 2), (0.7, 0.7, SPIRE_TOP - ROOF_TOP - 0.56))
            continue
        # ---- 上一层的平座：底梁、白边条、楼板、栏杆，压住本层屋面的上口
        F, w2 = STOREY[i + 1]["F"], STOREY[i + 1]["w"] / 2
        B0, B1 = w2 + 0.36, w2 + 0.58
        for k in range(4):
            with A.at(yaw=k * pi / 2):
                e = 0.002 * (k % 2)
                A.add(K.Piece([(-f.T - 0.15, -f.T - 0.15, f.top(0, f.Q - 0.15)[2] + 0.030), (f.T + 0.15, -f.T - 0.15, f.top(0, f.Q - 0.15)[2] + 0.030), (B0, -B0, f.zt + 0.07), (-B0, -B0, f.zt + 0.07)], [(0, 1, 2, 3)], [0.2]).box_uv(rng), "#9DB295", "copper")   # 收口的泛水条
                bar(A, rng, (-B0, -B0 + 0.07, F - 0.215 + e), (B0, -B0 + 0.07, F - 0.215 + e), 0.14, 0.23, RED, bevel=0.012)
                m = int(round(2 * B1 / 0.46))
                for j in range(m):
                    a, b = -B1 + 2 * B1 * j / m, -B1 + 2 * B1 * (j + 1) / m
                    bar(A, rng, (a + 0.004, -B1 + 0.10, F - 0.065), (b - 0.004, -B1 + 0.10, F - 0.065), 0.20, 0.105, WHITE, "white", bevel=0.008, warp=0.0005, wear=0.4)
                q = B1 - 0.19
                A.add(K.Piece([(-q, -q, F - 0.004), (q, -q, F - 0.004), (w2 - 0.05, -w2 + 0.05, F - 0.004), (-w2 + 0.05, -w2 + 0.05, F - 0.004)], [(0, 1, 2, 3)]).box_uv(rng), "#B28A66", "wood")
                h = B1 - 0.07                                                          # 栏杆角柱：顶上一颗白宝珠
                bar(A, rng, (-h, -h, F), (-h, -h, F + RAIL + 0.09), 0.085, 0.085, RED, up=(0, -1, 0), lite=True)
                A.add(K.lathe([(0.030, 0), (0.044, 0.030), (0.034, 0.062), (0.004, 0.080)], 8).move(-h, -h, F + RAIL + 0.09), TIP, "white", True)
                deck(A, "deck_%d_%d" % (i + 2, k), coll, [[(-B1, -B1, F), (B1, -B1, F)], [(-w2, -w2, F), (w2, -w2, F)]])
        koran(A, rng, B1 - 0.07, F - 0.01, RAIL)
    spire(A, rng)
    # 避雷线：从相轮拉到背面，过每一层檐口用一只白瓷撑子架开，落进地里
    E = [(tower_face(i).D + 0.10, STOREY[i]["ze"] + 0.05) for i in range(4, -1, -1)]
    wire = [(0.03, 0.06, 17.7)] + [(0.03, y, z) for y, z in E] + [(0.03, PODIUM + 0.22, 1.1), (0.03, PODIUM + 0.22, -0.3)]
    for a, b in zip(wire[:-1], wire[1:]):
        t = np.linspace(0, 1, 7)
        A.add(K.tube([arr(*a) * (1 - u) + arr(*b) * u - (0, 0, 0.10 * 4 * u * (1 - u) * (abs(a[1] - b[1]) > 0.2)) for u in t], 0.007, 4, caps=False), "#8C9390", "iron", True)
    for y, z in E:
        A.add(K.lathe([(0.012, -0.09), (0.030, -0.05), (0.030, 0.03), (0.012, 0.06)], 7).move(0.03, y, z), TIP, "white", True)
    mark(A, "bell", "tower", coll, (3.75, -3.75, STOREY[0]["F"] + 1.3), sound="chime")
    body = A.put("Pagoda", coll, occ=1.0, ease=lambda V: np.where(V[:, 2] < STOREY[0]["F"] - 0.02, 0.42, 1.0))
    proto = None
    for name, p, yaw in bells:                                                         # 二十只风铎：同一份网格，各自挂在角梁下
        if proto is None:
            proto = bell(rng).put(name, coll, occ=0.25, floor=False)
            ob = proto
        else:
            ob = bpy.data.objects.new(name, proto.data)
            coll.objects.link(ob)
        ob.location, ob.rotation_euler = p, (0, 0, yaw)
        for k, v in dict(wind=1, swing=0.30, axis="x", sound="chime").items():
            ob[k] = v
    bpy.context.view_layer.update()
    return body


# ---------------------------------------------------------------------------- 远景塔
def pagoda_far(coll):
    """给远处用的同一座塔：同一套尺寸和曲线，只留剪影和大色块，全部顶点色。≤1500 面。"""
    rng = np.random.default_rng(7)
    A = Asm()
    r = arr(-1, -0.74, 0, 0.74, 1)
    nu = len(r) - 1
    P, top, red = PODIUM, STOREY[0]["F"], "#C43A2D"

    def quad(V, col, k=None):
        A.add(K.Piece(V, [(0, 1, 2, 3)]), col, "iron", k=k)

    def band(h, z0, z1, col, out=0.0, k=None):
        """本面一条横带：下缘半宽 h、上缘半宽 h+out。"""
        g = h + out
        quad([(-h, -h, z0), (h, -h, z0), (g, -g, z1), (-g, -g, z1)], col, k)
    for i, s in enumerate(STOREY):
        f, w, last = tower_face(i), s["w"] / 2, i == len(STOREY) - 1
        F, zs = s["F"], s["ze"] + 0.02
        mid = F + (sum(BELT) / 2 if i == 0 else MID)
        q = np.linspace(0, f.Q, 4 if last else 3)
        dw = (DOOR if i == 0 else 0.29 * s["w"]) / 2 + 0.12
        for k in range(4):
            with A.at(yaw=k * pi / 2):
                V = np.concatenate([f.top(r * f.half(v), v, 0.02) for v in q])                          # 屋面
                G = [(j * (nu + 1) + a, j * (nu + 1) + a + 1, (j + 1) * (nu + 1) + a + 1, (j + 1) * (nu + 1) + a) for j in range(len(q) - 1) for a in range(nu)]
                c = np.concatenate([patina(r * f.half(v), 0 * r + v, 0 * r + v / f.Q, 11.3 * i + 5.1 * k + 2.0, streak=0.5) for v in q])
                A.paint(K.Piece(V, G), c * 0.87, "iron", True)
                kk = 1 + 0.28 * np.abs(r) ** f.p                                                         # 深色厚边、红封檐（掺了白椽头）
                e = f.top(r * f.W, 0.0, 0.02)
                rows = [e, e + np.stack([-r * 0.09, 0 * r + 0.09, -0.30 * kk], 1), e + np.stack([-r * 0.22, 0 * r + 0.22, -0.52 * kk], 1)]
                G = [(a + nu + 1, a + nu + 2, a + 1, a) for a in range(nu)]
                A.add(K.Piece(np.concatenate(rows[:2]), G), "#3F5B50", "iron", True)
                A.add(K.Piece(np.concatenate(rows[1:]), G), "#CF6352", "iron", True)
                lo = f.under(arr(-1, 1) * f.half(0.25), 0.25, -0.08)
                quad([(-w, -w, zs), (w, -w, zs), lo[1], lo[0]], "#A5392E", arr(0.6, 0.6, 1, 1))              # 檐底（朝下，靠它投下檐影）
                quad([(-w, -w, F), (w, -w, F), (w, -w, zs), (-w, -w, zs)], WHITE, np.outer(arr(1, 1, 0.80, 0.80), arr(1.18, 1.05, 0.86)))     # 白墙、长押、门、角柱
                if i or k:
                    band(w + 0.07, mid - 0.09, mid + 0.09, red)
                if i == 0:                                                                               # 底层：地栿、头贯；正面两扇棂窗
                    band(w + 0.07, F, F + SILL, red)
                    band(w + 0.07, F + TIE[0], F + TIE[1], red)
                    for a in (-1, 1) if k == 0 else ():
                        x0, x1 = sorted((a * (dw + 0.10), a * (w - 0.12)))
                        quad([(x0, -w - 0.05, F + BELT[1]), (x1, -w - 0.05, F + BELT[1]), (x1, -w - 0.05, F + TIE[0]), (x0, -w - 0.05, F + TIE[0])], "#2F666A")
                    for a in (-1, 1) if k else ():
                        quad([(a * (dw + 0.02) - 0.13, -w - 0.06, F), (a * (dw + 0.02) + 0.13, -w - 0.06, F), (a * (dw + 0.02) + 0.13, -w - 0.06, zs), (a * (dw + 0.02) - 0.13, -w - 0.06, zs)], red)
                if k == 0 or (i and k != 2):
                    zd = F + TIE[0] if i == 0 else mid
                    quad([(-dw, -w - 0.05, F), (dw, -w - 0.05, F), (dw, -w - 0.05, zd), (-dw, -w - 0.05, zd)], "#B5372C")
                c = w + 0.11
                for a, b in ((-c, -c + 0.28), (c - 0.28, c)):
                    quad([(a, -c, F), (b, -c, F), (b, -c, zs), (a, -c, zs)], red)
                if i:                                                                                    # 平座：红底梁、白边条、两道栏杆
                    h = w + 0.51
                    band(h - 0.14, F - 0.42, F - 0.13, "#A5392E")
                    band(h + 0.07, F - 0.13, F, WHITE)
                    band(h, F, F + 0.17, red)
                    band(h, F + 0.25, F + 0.32, red)
                    band(h, F + 0.42, F + 0.51, red)
                else:
                    band(P, -1.6, top, "#C4BFB3")
                    quad([(-P, -P, top), (P, -P, top), (w, -w, top), (-w, -w, top)], "#CBC5B5")
    y0, sw = -P - STAIR[1] * STAIR[2], STAIR[0] + 0.3
    A.add(K.Piece([(-sw, y0, 0), (sw, y0, 0), (sw, -P, top), (-sw, -P, top), (-sw, -P, -0.4), (sw, -P, -0.4)], [(0, 1, 2, 3), (0, 3, 4), (1, 5, 2)]), "#C9C4B7", "iron")
    z = ROOF_TOP
    A.add(K.lathe([(0.86, 0.02), (0.86, 0.56), (0.01, 0.565)], 4).turn(0, 0, pi / 4).move(0, 0, z), "#66786C", "iron")       # 相轮
    b = z + 0.845
    A.add(K.lathe([(0.46, -0.28), (0.24, 0.05), (0.33, 0.26), (0.55, 0.50), (0.10, 0.44)], 7).move(0, 0, b), "#5C9080", "iron", True)
    n0, dz = RINGS
    for j in range(9):
        A.add(K.lathe([(0.075, -0.13), (0.455 - 0.12 * j / 8, 0.0), (0.075, 0.13)], 6).move(0, 0, b + n0 + dz * j / 8), "#6A9382", "iron", True)
    z = b + n0 + dz + 0.10
    A.add(K.lathe([(0.05, 0), (0.24, 0.24), (0.27, 0.46), (0.06, 0.92), (0.16, SPIRE_TOP - 0.28 - z), (0.005, SPIRE_TOP - z)], 5).move(0, 0, z), "#7BA491", "iron", True)
    return A.put("Pagoda_far", coll, occ=1.0, strength=0.35)                   # 面太大，遮蔽只留一点，不然整面墙被角上的暗值拖黑


# ============================================================================ 塔的四周：铁栅栏、铺地、挡土墙、观景台、山脚停车场
# 与塔同一坐标：−Y 朝富士山，z=0 是塔前平台的地面。地形格子有 6 米大，立不起竖直的墙，所以墙、台、阶都在这里建，
# m5_fuji.py 的 pagoda_site 只负责把地形压到它们底下；两边的数要一起改。
YARD = 7.4                                                                       # 栅栏半边长
DECK_H = 7.6                                                                     # 观景台比平台高多少，同 m5_fuji.py 的 DECK
TERRACE = (-10.0, 33.0, -9.2, 10.0)                                              # 平台铺地 x0 x1 y0 y1
FORE = (17.6, -15.4)                                                             # 塔前往外多挑出的一块（x1、y0），大家站在这里拍塔；石阶从它东边下山
WALL = (10.0, 13.0, 27.5)                                                        # 下层挡土墙、上层挡土墙、观景台后沿
BED = 3.45                                                                       # 两道墙之间种花木的那一层有多高
SPAN = (-27.0, 47.0)                                                             # 上层墙和观景台左右到哪
CLIMB = (14.6, 16.8, 30.4, 33.0)                                                 # 夹在两道墙中间的石阶：顶上平台 x0 x1、起步处 x、入口右边
IRON = "#2A2C30"
DARKSTONE = ["#A39F92", "#96938A", "#B0AB9C", "#8A887F", "#A8A08C"]


def iron_fence(A, rng, coll, tag, p0, p1, h=1.75, spear=True, gap=0.13, ends=(True, True), block=True):
    """黑铁栅栏一段：方立柱、上下两道扁铁、一根根竖条，spear 竖条顶上带尖。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    with A.at(tuple(p0), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        n = max(1, int(round(L / 2.0)))
        for i in range(n + 1):
            if (i == 0 and not ends[0]) or (i == n and not ends[1]):
                continue
            x = L * i / n
            bar(A, rng, (x, 0, -0.15), (x, 0, h + 0.03), 0.060, 0.060, IRON, "iron", up=(0, -1, 0), lite=True)
            A.add(K.lathe([(0.045, 0), (0.045, 0.02), (0.004, 0.05)], 4).turn(0, 0, pi / 4).move(x, 0, h + 0.03), IRON, "iron")
        for z in (0.16, h - (0.15 if spear else 0.02)):
            bar(A, rng, (0, 0, z), (L, 0, z), 0.030, 0.045, IRON, "iron", lite=True)
        m = max(2, int(round(L / gap)))
        for i in range(1, m):
            x = L * i / m
            if min(abs(x - L * j / n) for j in range(n + 1)) < 0.05:
                continue
            bar(A, rng, (x, 0, 0.10), (x, 0, h - 0.02), 0.020, 0.020, IRON, "iron", up=(0, -1, 0), lite=True)
            if spear:
                A.add(K.lathe([(0.004, -0.02), (0.021, 0.02), (0.002, 0.095)], 4).move(x, 0, h - 0.02), IRON, "iron")
        if block:
            solid(A, "Grounds_fence_%s" % tag, coll, (L / 2, 0, h / 2), (L, 0.10, h))


def slabs(A, rng, x0, x1, y0, y1, z, size, col, skip=None, gap=0.012):
    """错缝石板地面：每块一个四边形，底下垫一张深色的底，缝就露出来了。四个角都让 skip(x, y) 为真的不铺。"""
    dx, dy = size
    rows = max(1, int(round((y1 - y0) / dy)))
    ey = np.linspace(y0, y1, rows + 1)
    for j in range(rows):
        e = np.arange(x0 - dx * (0.5 * (j % 2) + 0.2 * rng.random()), x1, dx)[1:]
        e = np.r_[x0, e + rng.normal(0, 0.05 * dx, len(e)), x1]
        for a, b in zip(e[:-1], e[1:]):
            if b - a < 0.08 or (skip and all(skip(x, y) for x in (a, b) for y in ey[j:j + 2])):
                continue
            q = z + rng.uniform(-0.003, 0.003)
            A.add(K.Piece([(a + gap, ey[j] + gap, q), (b - gap, ey[j] + gap, q), (b - gap, ey[j + 1] - gap, q), (a + gap, ey[j + 1] - gap, q)], [(0, 1, 2, 3)]).box_uv(rng), pick(rng, col, 0.035), "step")


def under(A, rng, x0, x1, y0, y1, z, col, mat="step", n=(14, 6)):
    A.add(K.sheet(lambda u, v: np.stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, 0 * u + z], 1), n[0], n[1], x1 - x0, y1 - y0), col, mat)


def masonry(A, rng, x0, x1, z0, top, back=0.06, size=(0.92, 0.56)):
    """石砌挡土墙的一面，局部坐标同墙面：X 沿墙、−Y 朝外。top(x) 是上沿，可以是斜的。底下一带发绿。"""
    zt = max(float(top(x)) for x in np.linspace(x0, x1, 9))
    k = (float(top(x1 - 0.01)) - float(top(x0 + 0.01))) / (x1 - x0 - 0.02)                  # 上沿的坡度：石头按这条线裁齐
    cut = (lambda c: [((c[0], float(top(c[0]))), (-k, 1.0))]) if abs(k) > 1e-3 else None
    polys = [P for P in SH.rubble(rng, x0, x1, z0, zt, size=size, bed=2.4, cut=cut, skip=lambda u, v: v > float(top(np.clip(u, x0, x1))) + 0.45) if len(P) > 2 and np.ptp(P[:, 0]) > 0.10 and np.ptp(P[:, 1]) > 0.08]
    moss = lambda u, v: np.clip(0.34 - 0.14 * (v - z0) + 0.7 * float(K.perlin(np.array([u * 0.35]), np.array([v * 0.5]), 81)[0]), 0, 0.42)
    with A.at((0, 0, 0)):
        SH.stones(A, rng, polys, col=DARKSTONE, moss=moss, depth=0.075, bevel=0.045, gap=0.020, lean=True, rounds=0)
        xs = np.linspace(x0, x1, max(2, int((x1 - x0) / 1.5)) + 1)
        for a, b in zip(xs[:-1], xs[1:]):
            A.add(K.Piece([(a, back, z0 - 0.3), (b, back, z0 - 0.3), (b, back, float(top(b))), (a, back, float(top(a)))], [(0, 1, 2, 3)]).box_uv(rng), "#6F6C62", "stone")


def coping(A, rng, pts, w=0.42, h=0.16, size=1.1):
    """压顶石：沿折线一块接一块，跟着坡走。pts 是底面中线。"""
    for p0, p1 in zip(pts[:-1], pts[1:]):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        L = np.linalg.norm(p1 - p0)
        n = max(1, int(round(L / size)))
        R = K.frame(p1 - p0, (0, 0, 1))
        for i in range(n):
            q = SH.block(rng, L / n - 0.012, w, h, 0.022, 0.005).move(L * (i + 0.5) / n, 0, h / 2)
            A.add(K.Piece(q.V @ R.T + p0, q.F, q.wear, q.uv), pick(rng, GRANITE, 0.05), "step")


def red_lantern(A, rng, coll, tag, p, yaw=0.0):
    """参道边的朱红木灯笼：方柱、方灯室、两坡小顶。"""
    with A.at(tuple(p), yaw=yaw):
        A.add(SH.block(rng, 0.34, 0.34, 0.34, 0.02, 0.004).move(0, 0, 0.0), pick(rng, GRANITE), "step")
        bar(A, rng, (0, 0, 0.12), (0, 0, 1.52), 0.12, 0.12, RED, up=(0, -1, 0), bevel=0.012)
        A.add(SH.block(rng, 0.44, 0.44, 0.06, 0.010, 0.002).move(0, 0, 1.55), RED[0], "lacquer")
        z0, z1, w = 1.60, 2.00, 0.150
        V = [(a * w * k, b * w * k, z) for z, k in ((z0, 0.92), (z1, 1.0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        A.add(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(rng), "#FFF1CF", "lamp")
        for k in range(4):
            with A.at(yaw=k * pi / 2):
                bar(A, rng, (-w, -w, z0 - 0.02), (-w, -w, z1 + 0.02), 0.030, 0.030, RED, up=(0, -1, 0), lite=True)
                bar(A, rng, (0, -w - 0.004, z0), (0, -w - 0.004, z1), 0.014, 0.014, RED, up=(0, -1, 0), lite=True)
                for z in (z0 + 0.01, z0 + 0.20, z1 - 0.01):
                    bar(A, rng, (-w, -w - 0.004, z), (w, -w - 0.004, z), 0.016, 0.018, RED, lite=True)
        for s in (-1, 1):
            V = [(-0.34, 0, z1 + 0.21), (0.34, 0, z1 + 0.21), (0.34, s * 0.31, z1 + 0.02), (-0.34, s * 0.31, z1 + 0.02)]
            V += [(x, y, z - 0.035) for x, y, z in V]
            A.add(K.Piece(V, SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)])).box_uv(rng), "#4B5652", "copper")
        bar(A, rng, (-0.36, 0, z1 + 0.215), (0.36, 0, z1 + 0.215), 0.07, 0.05, "#3E4744", "copper", lite=True)
        solid(A, "Grounds_post_%s" % tag, coll, (0, 0, 1.0), (0.22, 0.22, 2.0))
        mark(A, "lantern", "Grounds_%s" % tag, coll, (0, 0, 1.80), r=5.0)


def boulder(A, rng, p, r):
    """庭石：两三团椭球融成一块，压扁、坑洼，顶上带点青苔。"""
    parts = [((0, 0, r[2] * 0.42), tuple(r), (rng.uniform(-.2, .2), rng.uniform(-.2, .2), 0))] + [((rng.uniform(-.4, .4) * r[0], rng.uniform(-.4, .4) * r[1], r[2] * rng.uniform(.2, .6)), tuple(np.array(r) * rng.uniform(.55, .8)), (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 3))) for _ in range(2)]
    q = blob(parts, 0.07, 420, 1)
    n = K.perlin(q.V[:, 0] * 3.1 + p[0], q.V[:, 1] * 3.1 + q.V[:, 2] * 2.3 + p[1], 83)
    q.V = q.V * (1 + 0.16 * n)[:, None]
    t = np.clip((q.V[:, 2] / r[2] - 0.7) * 1.2 + 1.2 * n, 0, 1)[:, None]
    A.paint(q.box_uv(rng).turn(0, 0, rng.uniform(0, TAU)).move(*p), K.srgb("#97958B") * (1 - 0.55 * t) + K.srgb("#8E9A66") * 0.55 * t, "stone", True)


def view_board(A, rng, p, yaw=0.0):
    """观景台栏杆边的斜面导览牌：黑框，画着对面的山。"""
    with A.at(tuple(p), yaw=yaw):
        for x in (-0.42, 0.42):
            bar(A, rng, (x, 0, 0), (x, 0, 0.86), 0.05, 0.05, IRON, "iron", up=(0, -1, 0), lite=True)
        with A.at((0, 0.02, 0.93), R=K.rot(-0.95, 0, 0)):
            A.add(SH.block(rng, 1.16, 0.045, 0.60, 0.010, 0.0), IRON, "iron")
            m = lambda pts, col, y: A.add(K.Piece([(a, y, b) for a, b in pts], [tuple(range(len(pts)))]).box_uv(), col, "iron")
            m([(-0.54, -0.26), (0.54, -0.26), (0.54, 0.26), (-0.54, 0.26)], "#9CC4DA", -0.028)
            m([(-0.54, -0.12), (-0.30, -0.06), (-0.04, 0.13), (0.04, 0.13), (0.30, -0.06), (0.54, -0.12)], "#5E86A8", -0.038)
            m([(-0.12, 0.07), (-0.07, 0.05), (-0.03, 0.08), (0.02, 0.045), (0.07, 0.075), (0.12, 0.07), (0.04, 0.13), (-0.04, 0.13)], "#FBF8F0", -0.048)
            m([(-0.54, -0.26), (0.54, -0.26), (0.54, -0.12), (0.2, -0.10), (-0.2, -0.13), (-0.54, -0.11)], "#6E9468", -0.048)
            for a in np.linspace(-0.44, 0.44, 7):
                m([(a, -0.225), (a + 0.09, -0.225), (a + 0.09, -0.205), (a, -0.205)], "#F3EFE2", -0.058)


def tower_yard(A, rng, coll):
    """塔外一圈：矮石沿、黑铁栅栏、上锁的正门，门里赛钱箱，门外供花，两边庭石。"""
    y = YARD
    for k in range(4):
        with A.at(yaw=k * pi / 2):
            coping(A, rng, [(-y - 0.16, -y, -0.06), (y + 0.16, -y, -0.06)], 0.32, 0.26, 1.5)
            if k:
                iron_fence(A, rng, coll, "yard_%d" % k, (-y, -y, 0.19), (y, -y, 0.19), 1.72, ends=(True, False))
    g = 1.75
    for s, tag in ((-1, "l"), (1, "r")):
        iron_fence(A, rng, coll, "yard_0" + tag, (s * y, -y, 0.19), (s * g, -y, 0.19), 1.72, ends=(s < 0, False))
        bar(A, rng, (s * g, -y, 0.0), (s * g, -y, 2.02), 0.12, 0.12, IRON, "iron", up=(0, -1, 0), lite=True)
        iron_fence(A, rng, coll, "gate_" + tag, (s * (g - 0.09), -y, 0.17), (s * 0.05, -y, 0.17), 1.66, ends=(True, False), block=False)
        bar(A, rng, (s * (g - 0.08), -y, 0.30), (s * 0.05, -y, 0.30), 0.045, 0.16, IRON, "iron", lite=True)
        bar(A, rng, (s * 0.055, -y, 0.17), (s * 0.055, -y, 1.95), 0.075, 0.075, IRON, "iron", up=(0, -1, 0), lite=True)
    solid(A, "Grounds_fence_gate", coll, (0, -y, 1.05), (2 * g, 0.12, 1.9))
    for q in range(3):                                                                # 锁门的铁链
        a = np.linspace(0, pi, 9)
        A.add(K.tube(np.stack([0.17 * np.cos(a), 0 * a - y - 0.055 - 0.012 * q, 1.30 + 0.05 * q - (0.10 + 0.05 * q) * np.sin(a)], 1), 0.013, 5, rng), SILVER, "iron", True)
    A.add(SH.block(rng, 0.075, 0.045, 0.095, 0.010, 0.0).move(0.01, -y - 0.085, 1.14), "#C0A15A", "bronze")
    under(A, rng, -y + 0.1, y - 0.1, -y + 0.1, y - 0.1, 0.05, "#A7A294", "step", (10, 10))   # 栅栏里面铺碎石
    for _ in range(420):
        x, z = rng.uniform(-y + 0.25, y - 0.25, 2)
        if max(abs(x), abs(z)) < PODIUM + 0.25:
            continue
        c = rng.uniform(0.022, 0.05)
        A.add(K.lathe([(c, -0.01), (c * 0.7, c * 0.5), (0.002, c * 0.65)], 5).move(x, z, 0.05), pick(rng, ["#B9B4A6", "#8F8B80", "#CBC6B8"], 0.06), "step")
    with A.at((0, -6.86, 0.05)):                                                       # 赛钱箱：朱红板、黑框，顶上一排木条
        A.add(SH.block(rng, 1.02, 0.50, 0.60, 0.012, 0.0).move(0, 0, 0.40), RED_DEEP[0], "lacquer")
        for x in (-0.51, 0.0, 0.51):
            bar(A, rng, (x, -0.262, 0.08), (x, -0.262, 0.72), 0.055, 0.03, "#26292B", up=(0, -1, 0), lite=True)
        for z in (0.10, 0.70):
            bar(A, rng, (-0.54, -0.262, z), (0.54, -0.262, z), 0.03, 0.06, "#26292B", lite=True)
        for v in np.linspace(-0.20, 0.20, 6):
            bar(A, rng, (-0.50, v, 0.725), (0.50, v, 0.725), 0.040, 0.035, "#26292B", lite=True)
    for k, (y_, z) in enumerate(((-5.4, 4.6), (5.4, 6.0))):                              # 地灯照亮的范围：前后各一处，reach 是照多远
        mark(A, "lantern", "Grounds_flood_%d" % k, coll, (0, y_, z), reach=13.0)
    for s in (-1, 1):
        for (x, z, r) in ((s * 2.55, -8.15, (0.62, 0.46, 0.46)), (s * 3.45, -8.25, (0.78, 0.52, 0.62)), (s * 3.05, -8.62, (0.40, 0.32, 0.26)), (s * 4.25, -8.35, (0.50, 0.40, 0.34))):
            boulder(A, rng, (x, z, -0.04), r)
        solid(A, "Grounds_rock_%d" % (s > 0), coll, (s * 3.3, -8.25, 0.25), (2.6, 0.8, 0.7))
        A.add(K.lathe([(0.055, 0), (0.075, 0.08), (0.060, 0.22), (0.045, 0.27), (0.058, 0.31), (0.044, 0.30)], 10).move(s * 0.62, -y - 0.42, 0.03), "#5E7F86", "bronze", True)
        with A.at((s * 6.4, -6.5, 0.05), yaw=s * 0.8):                                    # 夜里打塔的地灯
            A.add(SH.block(rng, 0.26, 0.20, 0.18, 0.015, 0.0).turn(0.6, 0, 0).move(0, 0, 0.16), IRON, "iron")
            A.add(K.Piece([(-0.10, 0.06, 0.24), (0.10, 0.06, 0.24), (0.10, -0.06, 0.29), (-0.10, -0.06, 0.29)], [(0, 1, 2, 3)]).box_uv(), "#FFF1CF", "lamp")


def terraces(A, rng, coll):
    """铺地、两层挡土墙、夹在墙里的石阶、观景台。"""
    x0, x1, y0, y1 = TERRACE
    w1, w2, y2 = WALL
    X0, X1 = SPAN
    a, b, c, d = CLIMB                                                               # 石阶从 x=c 往 −X 爬到 x=b，平台 a..b
    GREY = ["#C9C4B6", "#BDB9AC", "#D2CCBD", "#B4B0A4", "#C6BFAF"]
    out = lambda x, y: abs(x) < YARD and abs(y) < YARD
    fx, fy = FORE
    for a_, b_, c_, d_, n in ((x0, x1, y0, y1, (24, 10)), (x0, fx, fy, y0, (16, 4))):
        under(A, rng, a_, b_, c_, d_, 0.012, "#7F7B6F", n=n)
        slabs(A, rng, a_, b_, c_, d_, 0.035, (0.95, 0.46), GREY, skip=out)
        deck(A, "Grounds_terrace_%d" % n[1], coll, [[(a_, c_ - 0.25, 0.035), (b_, c_ - 0.25, 0.035)], [(a_, d_, 0.035), (b_, d_, 0.035)]])
    edge = [((x0, fy), (fx, fy)), ((fx, fy), (fx, y0)), ((fx, y0), (20.2, y0)), ((23.8, y0), (x1, y0)), ((x0, -3.0), (x0, fy))]      # 临空的几条边：石墙、压顶、栏杆
    for i, (p, q) in enumerate(edge):
        L = math.dist(p, q)
        with A.at((*p, 0), yaw=math.atan2(q[1] - p[1], q[0] - p[0])):
            masonry(A, rng, 0.0, L, -5.6 if i < 2 else -2.4, lambda x: -0.06)
            coping(A, rng, [(-0.10, 0.10, -0.09), (L + 0.10 * (i in (0, 1, 4)), 0.10, -0.09)], 0.36, 0.13, 1.3)
            iron_fence(A, rng, coll, "edge_%d" % i, (0.0, 0.10, 0.05), (L, 0.10, 0.05), 1.05, spear=False, ends=(i in (0, 3, 4), i in (0, 1, 2, 3)))
    # ---- 石阶：层高 7.6 m，44 级
    n = 44
    rise, run = DECK_H / n, (c - b) / n
    zs = lambda x: np.clip((c - x) / (c - b), 0, 1) * DECK_H                          # 石阶在 x 处的高度
    for i in range(n):
        x = c - run * i
        for q0, q1 in ((w1 + 0.30, (w1 + w2) / 2), ((w1 + w2) / 2, w2 - 0.02)):
            A.add(SH.block(rng, run + 0.06, q1 - q0 - 0.008, rise + 0.11, 0.015, 0.003).move(x - run / 2 - 0.02, (q0 + q1) / 2, rise * (i + 1) - (rise + 0.11) / 2), pick(rng, GRANITE, 0.05), "step")
    deck(A, "Grounds_climb", coll, [[(c + 0.1, w1, 0.03), (c + 0.1, w2 + 0.1, 0.03)], [(b - run, w1, DECK_H), (b - run, w2 + 0.1, DECK_H)]])
    under(A, rng, c - 0.2, d, w1 - 0.05, w2, 0.014, "#7F7B6F", n=(3, 3))
    slabs(A, rng, c, d, w1, w2, 0.036, (0.8, 0.5), GREY)
    deck(A, "Grounds_entry", coll, [[(c, w1 - 0.1, 0.035), (d, w1 - 0.1, 0.035)], [(c, w2, 0.035), (d, w2, 0.035)]])
    slabs(A, rng, a, b + 0.02, w1 + 0.05, w2 + 0.3, DECK_H + 0.03, (0.74, 0.5), GREY)
    under(A, rng, a, b, w1, w2 + 0.3, DECK_H + 0.005, "#7F7B6F", n=(2, 2))
    # ---- 下层墙：花台一段、平台一段、跟着石阶斜下来一段，入口右边再接花台
    lip = lambda x: np.where(x < a, BED, np.where(x < b, DECK_H, zs(x) + 0.22))
    with A.at((0, w1, 0)):
        masonry(A, rng, -21.0, a, -0.35, lambda x: BED)
        masonry(A, rng, a, b, -0.35, lambda x: DECK_H)
        masonry(A, rng, b, c, -0.35, lambda x: float(zs(x)) + 0.22)
        masonry(A, rng, d, 43.0, -0.35, lambda x: BED)
    coping(A, rng, [(-21.0, w1 + 0.14, BED - 0.02), (a, w1 + 0.14, BED - 0.02)])
    coping(A, rng, [(a - 0.05, w1 + 0.14, DECK_H - 0.10), (b, w1 + 0.14, DECK_H - 0.10)])
    coping(A, rng, [(b, w1 + 0.14, DECK_H + 0.08), (c, w1 + 0.14, 0.10)])
    coping(A, rng, [(d, w1 + 0.14, BED - 0.02), (43.0, w1 + 0.14, BED - 0.02)])
    # ---- 上层墙
    with A.at((0, w2, 0)):
        masonry(A, rng, X0, a, BED - 0.25, lambda x: DECK_H)
        masonry(A, rng, b, d, -0.35, lambda x: DECK_H)
        masonry(A, rng, d, X1, BED - 0.25, lambda x: DECK_H)
    for p, q in ((X0, a), (b, X1)):
        coping(A, rng, [(p, w2 + 0.14, DECK_H - 0.09), (q, w2 + 0.14, DECK_H - 0.09)])
    # ---- 花台的两个断头
    with A.at((a, w2, 0), yaw=-pi / 2):
        masonry(A, rng, 0.0, w2 - w1, BED - 0.2, lambda x: DECK_H)
    with A.at((d, w2, 0), yaw=-pi / 2):
        masonry(A, rng, 0.0, w2 - w1, -0.35, lambda x: BED)
    for p, q in ((-21.0, a), (d, 43.0)):
        under(A, rng, p, q, w1 + 0.30, w2 + 0.05, BED + 0.04, "#8D8A5C", "stone", (int((q - p) / 1.2), 3))
    # ---- 观景台面
    under(A, rng, X0, X1, w2 + 0.1, y2, DECK_H + 0.005, "#7F7B6F", n=(40, 8))
    slabs(A, rng, X0, X1, w2 + 0.3, y2, DECK_H + 0.03, (1.22, 0.62), GREY)
    deck(A, "Grounds_deck", coll, [[(X0, w2 - 0.05, DECK_H + 0.03), (X1, w2 - 0.05, DECK_H + 0.03)], [(X0, y2, DECK_H + 0.03), (X1, y2, DECK_H + 0.03)]])
    deck(A, "Grounds_landing", coll, [[(a, w1, DECK_H + 0.03), (b + 0.05, w1, DECK_H + 0.03)], [(a, w2, DECK_H + 0.03), (b + 0.05, w2, DECK_H + 0.03)]])
    # ---- 栏杆
    z = DECK_H + 0.07
    iron_fence(A, rng, coll, "deck_l", (X0, w2 + 0.14, z), (a, w2 + 0.14, z), 1.12, spear=False)
    iron_fence(A, rng, coll, "deck_r", (b, w2 + 0.14, z), (X1, w2 + 0.14, z), 1.12, spear=False)
    iron_fence(A, rng, coll, "land_f", (a, w1 + 0.14, z), (b, w1 + 0.14, z), 1.12, spear=False)
    iron_fence(A, rng, coll, "land_s", (a + 0.04, w1 + 0.14, z), (a + 0.04, w2 + 0.14, z), 1.12, spear=False, ends=(False, False))
    for y, tag in ((w1 + 0.14, "a"), (w2 - 0.16, "b")):                                # 石阶两侧的扶手
        P = [(x, y, float(zs(x)) + 0.24) for x in np.linspace(c, b, 8)]
        for h, r in ((0.86, 0.026), (0.48, 0.016)):
            A.add(K.tube([(x, y, q + h) for x, y, q in P], r, 7, rng), IRON, "iron", True)
        for x, y_, q in P:
            A.add(K.tube([(x, y_, q - 0.1), (x, y_, q + 0.86)], 0.020, 6, rng), IRON, "iron", True)
    # ---- 碰撞
    top = lambda name, p, q, r, s, h: solid(A, "Grounds_%s" % name, coll, ((p + q) / 2, (r + s) / 2, (h - 1.0) / 2), (q - p, s - r, h + 1.0))
    top("bed_l", -21.0, a, w1, w2, BED + 0.04)
    top("bed_r", d, 43.0, w1, w2, BED + 0.04)
    top("land", a, b, w1, w2, DECK_H + 0.02)
    top("back", X0, X1, w2, w2 + 0.5, DECK_H + 0.02)
    for i in range(9):                                                                  # 石阶外侧的矮墙：分九段，比脚下高一米，挡得住
        p, q = b + (c - b) * i / 9, b + (c - b) * (i + 1) / 9
        top("side_%d" % i, p, q, w1, w1 + 0.30, float(zs(p)) + 1.05)
    # ---- 灯、导览牌
    for i, (x, y, r) in enumerate(((-9.0, -14.4, 0), (4.4, -14.4, 0), (16.6, -14.4, 0), (19.2, -8.3, 0), (25.0, -8.3, 0), (31.8, 8.9, 0), (9.6, 8.9, 0), (-8.9, 8.9, 0), (-12.0, 26.6, 0), (3.0, 26.6, 0), (18.0, 26.6, 0), (33.0, 26.6, 0))):
        red_lantern(A, rng, coll, "%d" % i, (x, y, DECK_H + 0.03 if y > 20 else 0.03), r)
    for x in (2.0, 21.5):
        view_board(A, rng, (x, w2 + 0.62, DECK_H + 0.03), pi)


def carpark(coll, at=(0, -70, 0)):
    """山脚停车场：沥青地、白线车位、车轮挡、路缘石、蓝底 P 牌。原点在场地中心，车位在 +Y 一侧，车头朝 −Y。"""
    rng = np.random.default_rng(31)
    A = Asm()
    HX, HY, z = 12.5, 8.0, 0.03
    with A.at(at):
        A.add(K.sheet(lambda u, v: np.stack([-HX + 2 * HX * u, -HY + 2 * HY * v, 0 * u + z], 1), 20, 13, 2 * HX, 2 * HY), "#6E6F73", "stone")
        A.add(K.sheet(lambda u, v: np.stack([HX + 1.5 * u, -7.4 + 9.6 * v, 0 * u + z - 0.004], 1), 2, 8, 1.5, 9.6), "#6E6F73", "stone")                 # 出入口：接到旁边的支路
        line = lambda x0, x1, y0, y1: A.add(K.Piece([(x0, y0, z + 0.006), (x1, y0, z + 0.006), (x1, y1, z + 0.006), (x0, y1, z + 0.006)], [(0, 1, 2, 3)]).box_uv(rng), pick(rng, "#E9E6DA", 0.03), "white")
        for i in range(10):
            x = -HX + 1.25 + 2.5 * i
            line(x - 0.05, x + 0.05, 2.7, 7.6)
            if i < 9:
                for s in (-0.55, 0.55):
                    A.add(SH.block(rng, 0.55, 0.13, 0.13, 0.02, 0.0).move(x + 1.25 + s, 7.0, z + 0.06), "#CFCBBE", "step")
        for x0, x1 in ((3.0, 5.0), (5.2, 7.2), (7.4, 9.4)):                                # 摩托和自行车位
            line(x0 - 0.05, x0 + 0.05, -7.4, -5.2)
            line(x1 - 0.05, x1 + 0.05, -7.4, -5.2)
        for p, q in (((-HX, HY, -0.08), (HX, HY, -0.08)), ((-HX, -HY, -0.08), (-HX, HY, -0.08)), ((-HX, -HY, -0.08), (HX, -HY, -0.08)), ((HX, 2.4, -0.08), (HX, HY, -0.08))):
            coping(A, rng, [p, q], 0.16, 0.24, 1.0)
        with A.at((HX - 0.8, -HY + 0.75, 0)):
            A.add(K.tube([(0, 0, -0.2), (0, 0, 2.7)], 0.038, 8, rng), "#B9BDBF", "iron", True)
            A.add(SH.block(rng, 0.72, 0.035, 0.72, 0.012, 0.0).move(0, -0.055, 2.42), "#2E62A8", "iron")
            for a, b, c, e in ((-0.13, 2.18, -0.13, 2.68), (-0.13, 2.64, 0.08, 2.64), (-0.13, 2.41, 0.08, 2.41), (0.12, 2.44, 0.12, 2.62)):
                bar(A, rng, (a, -0.080, b), (c, -0.080, e), 0.085, 0.012, "#F6F4EC", "iron", up=(0, -1, 0), lite=True)
            solid(A, "CarPark_sign", coll, (0, 0, 1.3), (0.12, 0.12, 2.6))
    A.put("CarPark", coll, at, occ=0.5, strength=0.6)


def pagoda_ground(coll):
    rng = np.random.default_rng(1908)
    A = Asm()
    tower_yard(A, rng, coll)
    terraces(A, rng, coll)
    A.put("Grounds", coll, occ=0.7, strength=0.75)
    PL = SH.Plant()                                                                   # 门前供花
    for s in (-1, 1):
        o = arr(s * 0.62, -YARD - 0.42, 0.32)
        for i in range(9):
            t = o + arr(rng.normal(0, 0.10), rng.normal(0, 0.06), rng.uniform(0.18, 0.42))
            PL.leaves(rng, [o + (t - o) * q for q in (0.35, 0.6, 0.8)], np.tile(K.unit(t - o + (0, -0.2, 0)), (3, 1)), 0.10, K.to_lin("#6E9450"), sway=0.02)
            PL.bloom(rng, t, (t - o) + (0, -0.15, 0.05), 0.045, ["#F6EFE6", "#E9A8B8", "#D9566E", "#F3D56B"][i % 4], sway=0.02)
    PL.done("GroundsPlants", coll)
    carpark(coll)


# ============================================================================ 两坡屋顶（拜殿、手水舍）
EDGE_THIN = [(0.000, 0.020, 0.012, -0.040, "#82B2A0", "copper"), (0.012, -0.040, 0.028, -0.115, "#375349", "copper"), (0.028, -0.115, 0.110, -0.118, "#1F2E29", "copper")]


def gable(A, rng, hx, yr, zr, sides, seed, lift=0.10, thick=0.15, a=0.74, expo=0.185, wid=(0.44, 0.70), raft=(0.075, 0.09, 0.30, 0.75), wood=TIMBER, board=0.20):
    """两坡铜板顶：脊线沿 X、在 y=yr 高 zr。sides = [(yaw, 水平进深, 檐口高)]。含望板、椽子、博风板。返回两面 Face。"""
    out = []
    for i, (yaw, D, ze) in enumerate(sides):
        f = Face(hx, D, 0.0, ze, zr, lift, a=a, p=3.0, k=1.3, flare=0.0, hip=False)
        f.under = lambda x, d, dz=0.0, f=f: f.top(x, d, dz - thick)
        out.append(f)
        with A.at((0, yr, 0), yaw=yaw):
            bed(A, f.slope, -0.004, "#3C5248", nu=8, nq=10)
            plates(A, rng, f.slope, copper(seed + 7.0 * i), expo=expo, wid=wid)
            eaves(A, f, EDGE_THIN, nu=16, thick=0.0)
            q = np.linspace(0.10, D, 9)
            u = np.linspace(-hx + 0.03, hx - 0.03, 7)
            V = np.concatenate([f.under(u, v) for v in q])
            F = [((j + 1) * 7 + k, (j + 1) * 7 + k + 1, j * 7 + k + 1, j * 7 + k) for j in range(8) for k in range(6)]
            A.add(K.Piece(V, F, None, np.array([(V[k][1], V[k][0]) for g in F for k in g])), wood[1], "wood", True)
            comb(A, rng, f, 0.13, raft[3], raft[0], raft[1], raft[2], 0.0, wood)
            q = np.linspace(0, D, 10)
            for s in (-1, 1):                                                          # 山面：铜板收边 + 博风板
                e = f.top(s * hx, q)
                V = np.concatenate([e + (s * 0.004, 0, 0.024), e + (s * 0.004, 0, -0.10), e + (-s * 0.10, 0, -0.10)])
                F = [(j, j + 1, 10 + j + 1, 10 + j) for j in range(9)] + [(10 + j, 10 + j + 1, 20 + j + 1, 20 + j) for j in range(9)]
                F = [g if s < 0 else g[::-1] for g in F]
                A.add(K.Piece(V, [g[::-1] for g in F]).box_uv(rng), "#456B5E", "copper", True)
                sec = rrect(0.05, board, 0.010)
                p = f.top(s * (hx - 0.06), q[0] + (D - q[0]) * np.linspace(0.015, 1, 9), -0.10 - board / 2)
                A.add(loft([c + np.stack([sec[:, 0], 0 * sec[:, 0], sec[:, 1]], 1) for c in p], wear=0.6, rng=rng), pick(rng, wood), "wood", True)
    return out


def ridge(A, rng, hx, yr, zr, w=0.30, h=0.24, logs=0, horns=0.0):
    """箱形铜脊；logs 根坚鱼木，horns 千木长度。"""
    with A.at((0, yr, zr)):
        for z, ww, hh, c in ((-0.02, w * 1.25, 0.09, "#5E8C7C"), (0.02 + h / 2, w * 0.80, h, "#6A9A89"), (0.02 + h, w * 1.15, 0.07, "#74A593")):
            bar(A, rng, (-hx - 0.03, 0, z), (hx + 0.03, 0, z), ww, hh, c, "copper", segs=4, warp=0.002, bevel=0.016)
        for i in range(logs):
            x = (i - (logs - 1) / 2) * 1.5 * hx / max(logs - 1, 1)
            L = w * 1.15
            A.add(K.lathe([(0.004, -L), (0.075, -L), (0.095, -L * 0.6), (0.100, 0), (0.095, L * 0.6), (0.075, L), (0.004, L)], 12).turn(pi / 2, 0, 0).move(x, 0, 0.09 + h + 0.04), pick(rng, "#A9835A"), "wood", True)
        if horns:
            for s in (-1, 1):
                for t in (-1, 1):
                    x = s * (hx - 0.05) + t * 0.028
                    bar(A, rng, (x, -t * 0.13, 0.06), (x, t * horns * 0.62, 0.10 + horns * 0.80), 0.055, 0.15, TIMBER, "wood", up=(0, -t * 0.8, 0.6), tip="#B9A55C", tips=(1,))


def lattice(A, rng, u0, u1, v0, v1, y, nx, nz, col=TIMBER, paper=True, t=0.030, frame=0.07):
    """格子门窗：外框 + 细棂，后面贴纸（夜里透亮）。墙面局部系。"""
    if paper:
        A.add(K.Piece([(u0, y + 0.03, v0), (u1, y + 0.03, v0), (u1, y + 0.03, v1), (u0, y + 0.03, v1)], [(0, 1, 2, 3)]).box_uv(rng), "#FFF3D6", "lamp", k=np.tile(arr(1.20, 1.06, 0.84), (4, 1)))
    for a, b, c, d in ((u0, v0 + frame / 2, u1, v0 + frame / 2), (u0, v1 - frame / 2, u1, v1 - frame / 2), (u0 + frame / 2, v0, u0 + frame / 2, v1), (u1 - frame / 2, v0, u1 - frame / 2, v1)):
        bar(A, rng, (a, y, b), (c, y, d), frame, 0.055, col, "wood", up=(0, -1, 0), lite=False, bevel=0.007)
    for i in range(1, nx):
        x = u0 + (u1 - u0) * i / nx
        bar(A, rng, (x, y, v0), (x, y, v1), t, 0.030, col, "wood", up=(0, -1, 0), lite=True)
    for i in range(1, nz):
        z = v0 + (v1 - v0) * i / nz
        bar(A, rng, (u0, y + 0.006, z), (u1, y + 0.006, z), t, 0.030, col, "wood", up=(0, -1, 0), lite=True)


def pave(A, rng, x0, x1, y0, y1, z, h, nx, ny, mat="step", col=GRANITE, rim=True, down=0.0):
    """石板台：一块块方石铺成，顶面在 z，厚 h；down 再往地下多垫多深。"""
    ex, ey = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    for i in range(nx):
        for j in range(ny):
            A.add(SH.block(rng, ex[i + 1] - ex[i] - 0.010, ey[j + 1] - ey[j] - 0.010, h, 0.018, 0.004).move((ex[i] + ex[i + 1]) / 2, (ey[j] + ey[j + 1]) / 2, z - h / 2 + rng.uniform(-0.003, 0.003)), pick(rng, col, 0.04), mat)
    if down:
        q = 0.05
        for k, (a, b) in enumerate((((x0 + q, y0 + q), (x1 - q, y0 + q)), ((x1 - q, y0 + q), (x1 - q, y1 - q)), ((x1 - q, y1 - q), (x0 + q, y1 - q)), ((x0 + q, y1 - q), (x0 + q, y0 + q)))):
            A.add(K.Piece([(*a, z - h - down), (*b, z - h - down), (*b, z - h * 0.6), (*a, z - h * 0.6)], [(0, 1, 2, 3)]).box_uv(rng), "#8E8A7C", mat)


# ============================================================================ 神社小件
def torii(coll, at):
    """朱红明神鸟居：净宽 4.2 m、高 5 m。柱脚黑色根卷、石础；笠木两头上扬，盖黑。匾上只画一座雪山，不写字。"""
    rng = np.random.default_rng(21)
    A = Asm()
    with A.at(at):
        for s in (-1, 1):
            P = np.array([(s * (2.34 - 0.055 * z), 0, z) for z in (-0.5, 0.0, 0.55, 2.4, 4.42)])
            A.add(K.tube(P, [0.205, 0.205, 0.200, 0.188, 0.172], 18, rng, 0.004), pick(rng, RED, 0.02), "lacquer", True)
            q = P[1]
            A.add(K.lathe([(0.225, 0.0), (0.228, 0.52), (0.236, 0.56), (0.212, 0.60)], 18).turn(0, -s * 0.055, 0).move(*q), "#2F2C2C", "lacquer", True)
            A.add(K.lathe([(0.40, -0.45), (0.40, 0.06), (0.36, 0.12), (0.24, 0.15)], 18, rng, 0.008).move(q[0], 0, 0), pick(rng, GRANITE), "step", True)
            A.add(K.lathe([(0.185, -0.05), (0.235, -0.03), (0.235, 0.03), (0.19, 0.05)], 18).move(s * (2.34 - 0.055 * 4.30), 0, 4.33), pick(rng, RED), "lacquer", True)         # 台轮
            solid(A, "Torii_%d" % (s > 0), coll, (s * 2.27, 0, 2.0), (0.42, 0.42, 5.0))
        bar(A, rng, (-2.92, 0, 3.62), (2.92, 0, 3.62), 0.15, 0.25, RED, segs=4, bevel=0.016)                    # 贯
        for s in (-1, 1):                                                                                       # 楔子
            for t in (-1, 1):
                A.add(SH.block(rng, 0.10, 0.20, 0.07, 0.012, 0.004).turn(0, 0.10 * t, 0).move(s * 2.14 + t * 0.24, 0, 3.78), pick(rng, RED_DEEP), "lacquer")
        x = spread(12, 1.3)

        def lintel(hx, z, w, h, col, mat, rise=0.30, cant=0.08, over=0.0):
            R = []
            for u in x:
                s = rrect(w, h, 0.016)
                R.append(np.stack([u * hx + np.sign(u) * abs(u) ** 6 * cant * (s[:, 1] / h + 0.5), s[:, 0], z + s[:, 1] + rise * abs(u) ** 2.6], 1))
            A.add(loft(R, wear=0.7, rng=rng), pick(rng, col, 0.02), mat, True)
        lintel(2.98, 4.49, 0.27, 0.23, RED, "lacquer")                                                           # 岛木
        lintel(3.16, 4.705, 0.36, 0.20, RED, "lacquer")                                                          # 笠木
        lintel(3.24, 4.835, 0.44, 0.065, "#33302F", "lacquer", cant=0.10)                                          # 笠木盖
        bar(A, rng, (0, 0, 3.74), (0, 0, 4.40), 0.17, 0.13, RED, up=(0, -1, 0))                                   # 额束
        with A.at((0, -0.13, 4.06), R=K.rot(0.14, 0, 0)):
            A.add(SH.block(rng, 0.56, 0.05, 0.72, 0.012, 0.002), "#2B3A4C", "lacquer")
            for a, b, c, d in ((-0.29, -0.36, 0.29, -0.36), (-0.29, 0.36, 0.29, 0.36), (-0.29, -0.36, -0.29, 0.36), (0.29, -0.36, 0.29, 0.36)):
                bar(A, rng, (a, -0.02, b), (c, -0.02, d), 0.06, 0.06, "#D0AC52", "bronze", up=(0, -1, 0), lite=True)
            m = lambda pts, col, y: A.add(K.Piece([(p, y, q) for p, q in pts], [tuple(range(len(pts)))]).box_uv(), col, "white")
            m([(-0.24, -0.17), (0.24, -0.17), (0.13, -0.02), (0.05, 0.13), (-0.05, 0.13), (-0.13, -0.02)], "#7FA9C9", -0.029)
            m([(-0.13, -0.02), (-0.06, -0.05), (-0.02, 0.0), (0.03, -0.05), (0.07, -0.01), (0.13, -0.02), (0.05, 0.13), (-0.05, 0.13)], "#FBF8F0", -0.033)
            t = np.linspace(0, TAU, 15)[:-1]
            m([(0.13 + 0.055 * cos(a), 0.22 + 0.055 * sin(a)) for a in t], "#D9583F", -0.030)
        solid(A, "Torii_2", coll, (0, 0, 4.66), (6.2, 0.40, 0.62))
    A.put("Torii", coll, at)


RUN, RISE = 0.34, 0.16


def stone_steps(coll, at):
    """一段 10 级石阶：踏面宽 3.2 m，两侧矮石沿在外。首尾可接：下一段沿 +Y 3.4、+Z 1.6。"""
    rng = np.random.default_rng(22)
    A = Asm()
    with A.at(at):
        for i in range(10):
            e = np.linspace(-1.6, 1.6, 4 if i % 2 else 3)
            e[1:-1] += rng.normal(0, 0.10, len(e) - 2)
            for a, b in zip(e[:-1], e[1:]):
                A.add(SH.block(rng, b - a - 0.008, RUN + 0.07, RISE + 0.12, 0.018, 0.005).move((a + b) / 2, i * RUN + (RUN + 0.07) / 2 + rng.normal(0, 0.004), RISE * (i + 1) - (RISE + 0.12) / 2), pick(rng, GRANITE, 0.05), "step")
        for s in (-1, 1):
            for j in range(4):                                                          # 矮石沿：四块斜石接成一条
                y0, y1 = 0.85 * j + 0.004, 0.85 * (j + 1) - 0.004
                V = [(s * 1.70 + q * 0.10, y, y / RUN * RISE + z) for q in (-1, 1) for y, z in ((y0, -0.55), (y1, -0.55), (y1, 0.235), (y0, 0.235))]
                V += [(s * 1.70 + q * 0.075, y, y / RUN * RISE + 0.262) for q in (-1, 1) for y in (y0, y1)]
                F = SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 3, 8, 10, 7, 4), (1, 2, 9, 11, 6, 5), (3, 2, 9, 8), (7, 6, 11, 10), (8, 9, 11, 10)])
                A.add(K.Piece(V, F, [0, 0, 0.2, 0.2, 0.7, 0.7, 0.2]).box_uv(rng), pick(rng, GRANITE, 0.05), "step")
        deck(A, "StoneSteps_0", coll, [[(-1.8, 0, RISE / 2), (1.8, 0, RISE / 2)], [(-1.8, 10 * RUN, 10 * RISE + RISE / 2), (1.8, 10 * RUN, 10 * RISE + RISE / 2)]])
    A.put("StoneSteps", coll, at)


def step_rail(coll, at):
    """石阶扶手：原点同 StoneSteps（最低一级前沿），自己沿 X 挪到想放的一侧。首尾可接。"""
    rng = np.random.default_rng(23)
    A = Asm()
    z = lambda y: y / RUN * RISE + RISE / 2
    with A.at(at):
        for i in (1, 4, 7, 10):
            y = (i - 0.5) * RUN
            A.add(K.tube([(0, y, i * RISE - 0.05), (0, y, z(y) + 0.86)], 0.026, 8, rng), "#6F6250", "bronze", True)
            A.add(K.lathe([(0.060, 0), (0.056, 0.022), (0.030, 0.030)], 10).move(0, y, i * RISE), "#6F6250", "bronze", True)
        for h, r in ((0.86, 0.031), (0.46, 0.020)):
            A.add(K.tube([(0, y, z(y) + h) for y in np.linspace(0, 10 * RUN, 6)], r, 8, rng), "#8A7B62" if h > 0.6 else "#6F6250", "bronze", True)
    A.put("StepRail", coll, at)


def stone_lantern(coll, at):
    """石灯笼：六角，基座、竿、中台、火袋、笠、宝珠。火袋四面透光。"""
    rng = np.random.default_rng(24)
    A = Asm()
    C = ["#C6C2B4", "#BDB9AC", "#CEC9BA"]
    with A.at(at):
        s = lambda prof, n=6, smooth=False, **k: ngon(A, rng, prof, n, "step", C, smooth=smooth, **k)
        s([(0.47, -0.35), (0.47, 0.10), (0.44, 0.13), (0.01, 0.13)])
        s([(0.38, 0.10), (0.38, 0.20), (0.33, 0.27), (0.22, 0.31), (0.01, 0.31)])
        s([(0.165, 0.28), (0.150, 0.34), (0.145, 0.66), (0.170, 0.69), (0.170, 0.75), (0.145, 0.78), (0.140, 1.05), (0.165, 1.12)], 14, True, rough=0.006)
        s([(0.17, 1.08), (0.31, 1.18), (0.36, 1.23), (0.36, 1.31), (0.33, 1.34), (0.01, 1.34)])
        s([(0.235, 1.33), (0.235, 1.66), (0.01, 1.66)])
        for k in range(6):                                                               # 火袋：四面开窗，两面实心刻圆月
            with A.at((0, 0, 1.495), yaw=k * pi / 3):
                y = -0.235 * cos(pi / 6) - 0.004
                if k in (0, 1, 3, 4):
                    A.add(K.Piece([(-0.078, y, -0.105), (0.078, y, -0.105), (0.078, y, 0.105), (-0.078, y, 0.105)], [(0, 1, 2, 3)]).box_uv(rng), "#FFF0CC", "lamp")
                    for a, b, c, d in ((-0.09, -0.105, 0.09, -0.105), (-0.09, 0.105, 0.09, 0.105), (-0.085, -0.11, -0.085, 0.11), (0.085, -0.11, 0.085, 0.11), (0, -0.10, 0, 0.10), (-0.08, 0.02, 0.08, 0.02)):
                        bar(A, rng, (a, y - 0.004, b), (c, y - 0.004, d), 0.020 if a != c or abs(a) > 0.05 else 0.012, 0.020, C, "step", up=(0, -1, 0), lite=True)
                else:
                    t = np.linspace(0, TAU, 13)[:-1]
                    A.add(K.Piece(np.stack([0.060 * np.cos(t), 0 * t + y, 0.060 * np.sin(t)], 1), [tuple(range(12))]).box_uv(rng), "#7E7A6E", "step")
        n = 12                                                                           # 笠：六角带翘角，檐厚
        a = np.arange(n) * TAU / n
        co = (np.arange(n) % 2 == 0) * 1.0
        R = [(0.10, 1.70, 0), (0.49, 1.655, 0.045), (0.515, 1.72, 0.075), (0.40, 1.775, 0.045), (0.26, 1.85, 0.01), (0.13, 1.96, 0), (0.09, 2.00, 0)]
        V = [((r * (0.905 + 0.095 * c)) * cos(t), (r * (0.905 + 0.095 * c)) * sin(t), z + up * c) for r, z, up in R for t, c in zip(a, co)]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(n)]
        A.add(K.Piece(V, F, [0.5 * (i == 1) for i in range(len(R) - 1) for _ in range(n)]).box_uv(rng), "#C3C0AE", "step", k=np.repeat([0.8, 0.9, 1.0, 0.98, 0.96, 0.95, 0.95], n))
        for t in a[::2]:                                                                 # 蕨手
            p = arr(0.47 * cos(t), 0.47 * sin(t), 1.80)
            e = arr(cos(t), sin(t), 0)
            A.add(K.tube([p - e * 0.13 + (0, 0, 0.02), p + (0, 0, 0.015), p + e * 0.035 + (0, 0, 0.055), p + e * 0.005 + (0, 0, 0.09), p - e * 0.03 + (0, 0, 0.065)], [0.030, 0.034, 0.030, 0.024, 0.014], 6, rng), "#C9C5B5", "step", True)
        s([(0.10, 1.98), (0.15, 2.01), (0.15, 2.05), (0.09, 2.08), (0.105, 2.12), (0.125, 2.19), (0.095, 2.27), (0.035, 2.34), (0.004, 2.38)], 12, True)
        solid(A, "StoneLantern_0", coll, (0, 0, 0.95), (0.62, 0.62, 2.7))
        mark(A, "lantern", "StoneLantern_0", coll, (0, 0, 1.5))
    A.put("StoneLantern", coll, at, occ=0.6, strength=0.6)


def rope(A, rng, p0, p1, sag, r, n=34, strands=3, turns=9, col=STRAW, mat="thatch", fat=0.55, sides=5):
    """注连绳：几股拧在一起，中间粗两头细，中间垂下去。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = np.linspace(0, 1, n)
    c = p0 + np.outer(t, p1 - p0) - np.outer(4 * sag * t * (1 - t), (0, 0, 1))
    tan = K.unit(np.gradient(c, axis=0))
    side = K.unit(np.cross(tan, (0.0, 1.0, 0.0) if abs(tan[0][1]) < 0.9 else (1.0, 0, 0)))
    b = np.cross(tan, side)
    R = r * (1 - fat + fat * np.sin(pi * np.clip(t, 0.0, 1)) ** 0.8)
    for s in range(strands):
        a = t * turns * TAU + s * TAU / strands
        A.add(K.tube(c + (R * 0.52 * np.cos(a))[:, None] * side + (R * 0.52 * np.sin(a))[:, None] * b, R * 0.62, sides, rng), pick(rng, col[s % len(col)]), mat, True)
    return lambda u: p0 + (p1 - p0) * u - arr(0, 0, 4 * sag * u * (1 - u))


def shide(A, rng, p, s=1.0):
    """纸垂：一条折成闪电形的白纸。"""
    x, z, V, F = 0.0, 0.0, [], []
    for i in range(4):
        w, h, dx = 0.095 * s, 0.135 * s, 0.050 * s
        n = len(V)
        y = 0.010 * (i % 2)
        V += [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2 - 0.02 * s, y - 0.012, z - h), (x - w / 2 - 0.02 * s, y - 0.012, z - h)]
        F.append((n + 3, n + 2, n + 1, n))
        x, z = x + dx * (1 if i % 2 else -1) - 0.01 * s, z - h * 0.86
    A.add(K.Piece(np.array(V) + p, F).box_uv(rng), "#FDFBF4", "cloth")


def haiden(coll, at):
    """小拜殿：木构流造，前坡伸出来罩住台阶。石基 → 木廊 → 格子门；铜绿顶上有坚鱼木和千木。正面注连绳、铃绪、赛钱箱。"""
    rng = np.random.default_rng(25)
    A = Asm()
    hx, yr, zr, fl = 3.30, 0.72, 4.62, 0.62                                           # 屋顶半长、脊线 y、脊高、廊面高
    bx, y0, y1 = 2.10, -0.55, 2.00                                                      # 殿身
    with A.at(at):
        fr, bk = gable(A, rng, hx, yr, zr, [(0.0, yr + 2.98, 2.76), (pi, 2.98 - yr, 3.10)], 31.0, lift=0.13, raft=(0.080, 0.095, 0.31, 0.85))
        ridge(A, rng, hx, yr, zr, logs=5, horns=0.92)
        roof = lambda y: float(fr.top(0, y + 2.98)[2]) if y <= yr else float(bk.top(0, 2.98 - y)[2])
        pave(A, rng, -3.0, 3.0, -1.55, 2.60, 0.30, 0.26, 6, 4, down=0.75)
        pave(A, rng, -2.35, 2.35, -2.72, -1.56, 0.16, 0.24, 5, 2, down=0.6)
        for y in np.arange(-1.42 + 0.12, 2.46, 0.24):                                      # 廊板
            bar(A, rng, (-2.78, y, fl - 0.025), (2.78, y, fl - 0.025), 0.232, 0.05, TIMBER, "wood", segs=2, bevel=0.008)
        for x in np.linspace(-2.6, 2.6, 6):                                                # 廊下短柱
            for y in (-1.30, 2.32):
                bar(A, rng, (x, y, 0.28), (x, y, fl - 0.05), 0.12, 0.12, TIMBER_OLD, "wood", up=(0, -1, 0))
        for y in (-1.36, 2.38):
            bar(A, rng, (-2.74, y, fl - 0.11), (2.74, y, fl - 0.11), 0.09, 0.12, TIMBER_OLD, "wood")
        for s in (-1, 1):
            bar(A, rng, (s * 2.68, -1.40, fl - 0.11), (s * 2.68, 2.40, fl - 0.11), 0.09, 0.12, TIMBER_OLD, "wood")
        bar(A, rng, (-1.75, -1.60, 0.365), (1.75, -1.60, 0.365), 0.30, 0.055, TIMBER, "wood", segs=2)          # 上廊的一级木阶
        for x in (-1.6, 0, 1.6):
            bar(A, rng, (x, -1.60, 0.14), (x, -1.60, 0.34), 0.10, 0.22, TIMBER_OLD, "wood", up=(0, -1, 0))
        # ---- 殿身四面
        dy, my = (y1 - y0) / 2, (y0 + y1) / 2
        lo, hd = fl + 1.96, 3.30                                                           # 长押高、檐檩高
        stain = lambda u, v: (1 - 0.10 * np.exp(-np.maximum(v - fl, 0) / 0.3))[:, None] * np.array([[1.10, 1.03, 0.90]])
        for name, p, yaw, half, top in (("f", (0, y0, 0), 0.0, bx, roof(y0) - 0.14), ("b", (0, y1, 0), pi, bx, roof(y1) - 0.14), ("r", (bx, my, 0), pi / 2, dy, None), ("l", (-bx, my, 0), -pi / 2, dy, None)):
            sg = 1 if name == "r" else -1
            with A.at(p, yaw=yaw):
                fn = None if top else (lambda u, sg=sg: np.array([roof(my + sg * float(q)) - 0.13 for q in np.ravel(u)]).reshape(np.shape(u)))
                SH.panel(A, rng, -half, half, fl - 0.05, top or zr, "#F6EBD4", "white", step=0.36, top=fn, shade=stain, wob=0.002)
                for x in ([-half, -0.78, 0.78, half] if name in "fb" else [-half, 0.0, half]):
                    zt = (top or roof(my + sg * x) - 0.13) + 0.02
                    if name in "fb" or abs(x) < half:
                        bar(A, rng, (x, -0.02, fl - 0.05), (x, -0.02, zt), 0.17, 0.17, TIMBER, "wood", up=(0, -1, 0), bevel=0.016)
                for z, h in ((fl + 0.08, 0.15), (lo, 0.14), (hd, 0.15)):
                    bar(A, rng, (-half - 0.12, -0.05, z), (half + 0.12, -0.05, z), 0.12, h, TIMBER, "wood", bevel=0.012)
                if name == "f":
                    for s in (-1, 1):                                                     # 中间一对格子门，两侧格子窗
                        lattice(A, rng, *sorted((s * 0.02, s * 0.69)), fl + 0.16, lo - 0.07, -0.05, 5, 10)
                        lattice(A, rng, *sorted((s * 0.88, s * 2.00)), fl + 0.95, lo - 0.07, -0.05, 9, 6)
                        SH_boards(A, rng, *sorted((s * 0.88, s * 2.00)), fl + 0.16, fl + 0.95, 0.045)
                elif name in "lr":
                    lattice(A, rng, -1.05, -0.18, fl + 0.95, lo - 0.07, -0.05, 7, 6)
                    SH_boards(A, rng, -1.08, -0.12, fl + 0.16, fl + 0.95, 0.045)
                    bar(A, rng, (0, -0.02, lo), (0, -0.02, roof(yr) - 0.4), 0.14, 0.12, TIMBER, "wood", up=(0, -1, 0))
                    bar(A, rng, (-0.95, -0.05, 3.72), (0.95, -0.05, 3.72), 0.10, 0.14, TIMBER, "wood", tip=TIP)
                else:
                    SH_boards(A, rng, -2.00, 2.00, fl + 0.16, lo - 0.07, 0.045)
        for y, z in ((yr, zr - 0.30), (y0, hd + 0.12), (y1, hd + 0.05), (-2.25, 2.72)):                # 檩条，端头白
            zz = min(z, roof(y) - 0.15 - 0.095 - 0.07)
            bar(A, rng, (-hx + 0.14, y, zz), (hx - 0.14, y, zz), 0.13, 0.15, TIMBER, "wood", segs=3, tip=TIP)
        # ---- 向拜：两柱、虹梁、与殿身的系梁
        for s in (-1, 1):
            x = s * 1.95
            A.add(SH.block(rng, 0.34, 0.34, 0.16, 0.024, 0.004).move(x, -2.25, 0.22), pick(rng, GRANITE), "step")
            bar(A, rng, (x, -2.25, 0.28), (x, -2.25, 2.56), 0.18, 0.18, TIMBER, "wood", up=(0, -1, 0), bevel=0.022, segs=3)
            A.add(SH.block(rng, 0.30, 0.24, 0.12, 0.024, 0.003).move(x, -2.25, 2.60), pick(rng, TIMBER), "wood")
            bar(A, rng, (x, -2.30, 2.34), (x, y0, 2.62), 0.12, 0.18, TIMBER, "wood", bevel=0.016)
            solid(A, "Haiden_%d" % (3 if s > 0 else 2), coll, (x, -2.25, 1.4), (0.22, 0.22, 2.6))
            mark(A, "lantern", "Haiden_%d" % (s > 0), coll, (s * 1.45, -0.95, 2.05))
        u = np.linspace(-1, 1, 11)
        sec = rrect(0.15, 0.25, 0.018)
        A.add(loft([np.stack([0 * sec[:, 0] + q * 2.36, -2.25 + sec[:, 0], 2.42 + 0.06 * (1 - q * q) + sec[:, 1] * (1 - 0.25 * max(0, abs(q) - 0.84) / 0.16)], 1) for q in u], wear=0.7, rng=rng), pick(rng, TIMBER), "wood", True)
        for s in (-1, 1):
            A.add(SH.block(rng, 0.030, 0.165, 0.20, 0.012, 0.001).move(s * 2.375, -2.25, 2.42), TIP, "white")
        P = rope(A, rng, (-1.80, -2.42, 2.40), (1.80, -2.42, 2.40), 0.20, 0.135, n=52, turns=11, sides=6)
        for t in (0.17, 0.39, 0.61, 0.83):
            shide(A, rng, P(t) + (0.02, -0.05, -0.07), 1.05)
        for t in (0.28, 0.50, 0.72):                                                        # 〆の子：草穗
            q = P(t)
            A.add(K.lathe([(0.075, -0.40), (0.060, -0.20), (0.034, -0.05), (0.040, 0.0), (0.030, 0.04)], 9, rng, 0.05).move(q[0], q[1], q[2] - 0.09), pick(rng, STRAW), "thatch", True)
        # ---- 赛钱箱、铃与铃绪
        with A.at((0, -2.12, 0.16)):
            for s in (-1, 1):
                for a in (-0.52, 0.52):
                    bar(A, rng, (a, s * 0.21, 0), (a, s * 0.21, 0.60), 0.08, 0.08, TIMBER_OLD, "wood", up=(0, -1, 0))
                SH_boards(A, rng, -0.50, 0.50, 0.08, 0.54, s * 0.205, cols=TIMBER, w=0.23, vertical=False, both=True)
                bar(A, rng, (-0.58, s * 0.21, 0.58), (0.58, s * 0.21, 0.58), 0.09, 0.07, TIMBER_OLD, "wood")
                bar(A, rng, (s * 0.52, -0.24, 0.58), (s * 0.52, 0.24, 0.58), 0.09, 0.07, TIMBER_OLD, "wood")
                bar(A, rng, (s * 0.52, -0.21, 0.31), (s * 0.52, 0.21, 0.31), 0.03, 0.46, TIMBER, "wood")
            for y in np.linspace(-0.16, 0.16, 6):
                bar(A, rng, (-0.49, y, 0.565), (0.49, y, 0.565), 0.034, 0.05, TIMBER, "wood", up=(0, -0.5, 1), lite=True)
            A.add(K.Piece([(-0.5, -0.2, 0.50), (0.5, -0.2, 0.50), (0.5, 0.2, 0.50), (-0.5, 0.2, 0.50)], [(0, 1, 2, 3)]).box_uv(rng), "#3A2C22", "wood")
        A.add(K.lathe([(0.02, 0.30), (0.10, 0.27), (0.155, 0.16), (0.160, 0.12), (0.172, 0.11), (0.172, 0.09), (0.160, 0.08), (0.14, 0.0), (0.07, -0.05), (0.004, -0.06)][::-1], 16).move(0, -2.02, 2.06), "#D2AE55", "bronze", True)
        rope(A, rng, (0, -2.02, 2.02), (0, -2.06, 0.98), 0.0, 0.052, n=22, turns=6, col=["#F2EADB", "#C9402F", "#F2EADB"], mat="cloth", fat=0.0)
        A.add(K.lathe([(0.075, -0.22), (0.055, -0.08), (0.05, 0.0), (0.02, 0.02)], 9, rng, 0.05).move(0, -2.06, 0.98), "#C9402F", "cloth", True)
        # ---- 廊侧矮栏杆
        for s in (-1, 1):
            x = s * 2.70
            for y in (-1.34, -0.40, 0.55, 1.50, 2.36):
                bar(A, rng, (x, y, fl), (x, y, fl + 0.56), 0.075, 0.075, TIMBER, "wood", up=(0, -1, 0), lite=False)
            for z, t in ((0.10, 0.06), (0.32, 0.05), (0.54, 0.065)):
                bar(A, rng, (x, -1.50, fl + z), (x, 2.50, fl + z), 0.06, t, TIMBER, "wood", lite=False, segs=2, tip=TIP)
        # ---- 碰撞与可站面
        solid(A, "Haiden_0", coll, (0, my, (fl + 3.4) / 2), (2 * bx + 0.16, y1 - y0 + 0.16, 3.4 - fl))
        solid(A, "Haiden_1", coll, (0, 0.52, (fl - 0.8) / 2), (5.56, 3.88, fl + 0.8))
        solid(A, "Haiden_4", coll, (0, -2.12, 0.42), (1.16, 0.54, 0.76))
        deck(A, "Haiden_0", coll, [[(-2.78, -1.42, fl), (2.78, -1.42, fl)], [(-2.78, 2.46, fl), (2.78, 2.46, fl)]])
        deck(A, "Haiden_5", coll, [[(-3.0, -1.55, 0.30), (3.0, -1.55, 0.30)], [(-3.0, 2.60, 0.30), (3.0, 2.60, 0.30)]])
        deck(A, "Haiden_1", coll, [[(-2.35, -2.72, 0.16), (2.35, -2.72, 0.16)], [(-2.35, -1.80, 0.16), (2.35, -1.80, 0.16)]])
        deck(A, "Haiden_2", coll, [[(-1.75, -1.85, 0.20), (1.75, -1.85, 0.20)], [(-1.75, -1.42, fl), (1.75, -1.42, fl)]])
        for i, (f, yaw) in enumerate(((fr, 0.0), (bk, pi))):
            with A.at((0, yr, 0), yaw=yaw):
                deck(A, "Haiden_%d" % (3 + i), coll, [[f.top(x, q, 0.02) for x in (-hx, 0, hx)] for q in np.linspace(0, f.Q, 5)])
    A.put("Haiden", coll, at)


def SH_boards(A, rng, u0, u1, v0, v1, d, cols=TIMBER, w=0.17, t=0.028, vertical=True, both=False):
    """墙面局部系里的一片拼板（不倒角，看缝就够）。both：前后都看得见时用。"""
    a, b = (u0, u1) if vertical else (v0, v1)
    n = max(1, int(round((b - a) / w)))
    e = np.linspace(a, b, n + 1)
    for i in range(n):
        m, wd = (e[i] + e[i + 1]) / 2, e[i + 1] - e[i] - 0.007
        p, q = ((m, -d, v0), (m, -d, v1)) if vertical else ((u0, -d, m), (u1, -d, m))
        bar(A, rng, p, q, wd, t, cols, "wood", up=(0, -1, 0), lite=not both, **({"bevel": 0.006} if both else {}))


def temizuya(coll, at):
    """手水舍：四柱两坡顶，石水槽、竹筒流水、竹架上三把木勺。"""
    rng = np.random.default_rng(26)
    A = Asm()
    with A.at(at):
        pave(A, rng, -1.25, 1.25, -0.95, 0.95, 0.10, 0.20, 3, 2, down=0.5)
        fr, bk = gable(A, rng, 1.55, 0.0, 2.92, [(0.0, 1.22, 2.24), (pi, 1.22, 2.24)], 47.0, lift=0.08, thick=0.12, expo=0.20, wid=(0.5, 0.8), raft=(0.06, 0.07, 0.34, 0.60), board=0.15)
        ridge(A, rng, 1.55, 0.0, 2.92, w=0.20, h=0.13)
        for sx in (-1, 1):
            for sy in (-1, 1):
                bar(A, rng, (sx * 1.10, sy * 0.76, 0.08), (sx * 1.00, sy * 0.70, 2.32), 0.13, 0.13, TIMBER, "wood", up=(0, -1, 0), bevel=0.014)
                A.add(SH.block(rng, 0.26, 0.26, 0.14, 0.02, 0.004).move(sx * 1.10, sy * 0.76, 0.14), pick(rng, GRANITE), "step")
                solid(A, "Temizuya_%d" % (1 + (sx > 0) + 2 * (sy > 0)), coll, (sx * 1.05, sy * 0.73, 1.2), (0.17, 0.17, 2.3))
            bar(A, rng, (sx * 1.01, -0.95, 2.26), (sx * 1.01, 0.95, 2.26), 0.10, 0.14, TIMBER, "wood", tip=TIP)
            bar(A, rng, (sx * 1.01, 0, 2.30), (sx * 1.01, 0, 2.80), 0.10, 0.09, TIMBER, "wood", up=(0, -1, 0))
        for sy in (-1, 1):
            bar(A, rng, (-1.35, sy * 0.71, 2.33), (1.35, sy * 0.71, 2.33), 0.10, 0.12, TIMBER, "wood", tip=TIP)
            bar(A, rng, (-1.10, sy * 0.73, 1.96), (1.10, sy * 0.73, 1.96), 0.07, 0.11, TIMBER, "wood")
        # 石水槽
        L, W, H, t = 0.70, 0.36, 0.74, 0.11
        for s in (-1, 1):
            A.add(SH.block(rng, 0.24, 0.62, 0.20, 0.02, 0.005).move(s * 0.45, 0, 0.20), pick(rng, GRANITE), "step")
        o = lambda a, b, z: [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]
        V = np.array(o(L * 0.95, W * 0.93, 0.28) + o(L, W, 0.36) + o(L, W, H - 0.03) + o(L - 0.03, W - 0.03, H) + o(L - t, W - t, H - 0.01) + o(L - t - 0.03, W - t - 0.03, H - 0.30))
        V[:20] += rng.normal(0, 0.006, (20, 3))
        F = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(5) for j in range(4)] + [(20, 21, 22, 23), (3, 2, 1, 0)]
        A.add(K.Piece(V, F, [0.2] * 4 + [0] * 4 + [0.8] * 4 + [0.3] * 4 + [0] * 4 + [0, 0]).box_uv(rng), "#C4C2B4", "step")
        A.add(K.sheet(lambda u, v: np.stack([(u - 0.5) * 2 * (L - t - 0.005), (v - 0.5) * 2 * (W - t - 0.005), 0 * u + H - 0.075], 1), 4, 2, 1.2, 0.5), "#7CC3DE", "water", True)
        bam = ["#A9B45C", "#B9BE6C", "#9DA850"]
        A.add(K.tube([(0.52, 0.52, 0.05), (0.52, 0.52, 1.02)], 0.040, 8, rng), pick(rng, bam), "wood", True)
        A.add(K.tube([(0.52, 0.56, 0.96), (0.50, 0.12, 0.90)], 0.028, 8, rng), pick(rng, bam), "wood", True)
        A.add(K.tube([(0.50, 0.12, 0.90), (0.50, 0.08, 0.83), (0.50, 0.075, H - 0.08)], [0.015, 0.012, 0.018], 6, caps=False), "#D8F0F6", "water", True)
        for y in (-0.10, 0.10):                                                         # 勺架与木勺
            A.add(K.tube([(-L - 0.02, y, H + 0.03), (0.30, y, H + 0.03)], 0.016, 6, rng), pick(rng, bam), "wood", True)
        for x in (-0.50, -0.25, 0.0):
            A.add(K.tube([(x, -0.42, H + 0.075), (x + 0.01, 0.10, H + 0.062)], 0.010, 5, rng), pick(rng, ["#CBA878"]), "wood", True)
            A.add(K.lathe([(0.036, -0.04), (0.042, 0.035), (0.036, 0.035), (0.030, -0.03), (0.004, -0.03)], 10).move(x + 0.012, 0.13, H + 0.075), pick(rng, ["#D2B082"]), "wood", True)
        solid(A, "Temizuya_0", coll, (0, 0, 0.38), (2 * L, 2 * W, 0.80))
        deck(A, "Temizuya_0", coll, [[(-1.25, -0.95, 0.10), (1.25, -0.95, 0.10)], [(-1.25, 0.95, 0.10), (1.25, 0.95, 0.10)]])
        for i, (f, yaw) in enumerate(((fr, 0.0), (bk, pi))):
            with A.at(yaw=yaw):
                deck(A, "Temizuya_%d" % (1 + i), coll, [[f.top(x, q, 0.02) for x in (-1.55, 1.55)] for q in np.linspace(0, f.Q, 3)])
    A.put("Temizuya", coll, at, occ=0.7)


def deck_rail(coll, at):
    """观景台木栏杆：一段 2 m，柱子在 ±0.5，首尾相接时柱距匀称、不重叠。"""
    rng = np.random.default_rng(27)
    A = Asm()
    with A.at(at):
        for x in (-0.5, 0.5):
            bar(A, rng, (x, 0, -0.15), (x, 0, 1.06), 0.11, 0.11, TIMBER, "wood", up=(0, -1, 0), bevel=0.014)
            A.add(SH.block(rng, 0.15, 0.15, 0.035, 0.012, 0.002).move(x, 0, 1.13), pick(rng, TIMBER), "wood")
        bar(A, rng, (-1, 0, 1.085), (1, 0, 1.085), 0.13, 0.055, TIMBER, "wood", segs=2, bevel=0.012, chip=0.0)
        for z, h in ((0.80, 0.09), (0.50, 0.09), (0.20, 0.09)):
            bar(A, rng, (-1, -0.035, z), (1, -0.035, z), 0.045, h, TIMBER, "wood", segs=2, bevel=0.010, chip=0.0)
        solid(A, "DeckRail_0", coll, (0, 0, 0.55), (2.0, 0.12, 1.1))
    A.put("DeckRail", coll, at)


def bench(coll, at):
    rng = np.random.default_rng(28)
    A = Asm()
    with A.at(at):
        for y in (-0.17, 0.0, 0.17):
            bar(A, rng, (-0.85, y, 0.425), (0.85, y, 0.425), 0.155, 0.05, TIMBER, "wood", segs=2, bevel=0.012)
        for z in (0.64, 0.80):
            bar(A, rng, (-0.85, 0.27 + (z - 0.64) * 0.25, z), (0.85, 0.27 + (z - 0.64) * 0.25, z), 0.04, 0.12, TIMBER, "wood", segs=2, bevel=0.010)
        for x in (-0.62, 0.62):
            bar(A, rng, (x, -0.17, -0.10), (x, -0.17, 0.40), 0.09, 0.09, TIMBER_OLD, "wood", up=(0, -1, 0))
            bar(A, rng, (x, 0.21, -0.10), (x, 0.33, 0.88), 0.09, 0.08, TIMBER_OLD, "wood", up=(0, -1, 0))
            bar(A, rng, (x, -0.25, 0.375), (x, 0.27, 0.375), 0.08, 0.06, TIMBER_OLD, "wood")
        solid(A, "Bench_0", coll, (0, 0.05, 0.20), (1.7, 0.56, 0.50))
        mark(A, "seat", "Bench_0", coll, (0, -0.04, 0.455), n=2, high=0.45)
    A.put("Bench", coll, at)


def blob(parts, voxel=0.022, faces=2400, smooth=3):
    """几团椭球融成一体（体素重构 → 平滑 → 减面），石像和天鹅的头身用。parts = [(中心, 半径三向, 欧拉角)]。"""
    import bmesh
    bm = bmesh.new()
    for c, r, e in parts:
        m = K.Matrix.Translation(K.Vector(c)) @ K.Euler(e).to_matrix().to_4x4() @ K.Matrix.Diagonal((*r, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=m)
    me = bpy.data.meshes.new("TMP_blob")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("TMP_blob", me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("r", "REMESH")
    md.mode, md.voxel_size = "VOXEL", voxel
    md = ob.modifiers.new("s", "SMOOTH")
    md.factor, md.iterations = 0.5, smooth
    dg = bpy.context.evaluated_depsgraph_get()
    n = sum(len(p.vertices) - 2 for p in ob.evaluated_get(dg).data.polygons)
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = min(1.0, faces / n)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    V, F = np.array([v.co[:] for v in ev.data.vertices]), [tuple(p.vertices) for p in ev.data.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return K.Piece(V, F)


def limb(p0, p1, r0, r1, n=5):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return [(tuple(p0 + (p1 - p0) * t), (r0 + (r1 - r0) * t,) * 3, (0, 0, 0)) for t in np.linspace(0, 1, n)]


def komainu(coll, at):
    """一对狛犬，面朝 −Y、头略向中间，左右相距 4.4 m（中间留出 3.2 m 石阶的位置）。右边张口、左边闭口。"""
    rng = np.random.default_rng(29)
    A = Asm()
    STONE = "#C2BEB1"
    with A.at(at):
        for s in (-1, 1):
            opened = s > 0
            with A.at((s * 2.2, 0, 0)):
                for z0, z1, w, d in ((-0.45, 0.16, 0.86, 1.06), (0.16, 0.66, 0.64, 0.84), (0.66, 0.80, 0.78, 0.98)):
                    A.add(SH.block(rng, w, d, z1 - z0 - 0.006, 0.026, 0.004).move(0, 0, (z0 + z1) / 2), pick(rng, GRANITE), "step")
                solid(A, "Komainu_%d" % (s > 0), coll, (0, 0, 0.6), (0.86, 1.06, 2.1))
                with A.at((0, 0.04, 0.80), yaw=-s * 0.16):
                    e0 = (0, 0, 0)
                    b = [((0, 0.17, 0.24), (0.21, 0.25, 0.24), e0), ((0, 0.02, 0.42), (0.18, 0.18, 0.30), (0.35, 0, 0)), ((0, -0.11, 0.48), (0.165, 0.15, 0.20), e0)]
                    for q in (-1, 1):
                        b += limb((q * 0.115, -0.17, 0.44), (q * 0.125, -0.24, 0.05), 0.070, 0.056) + [((q * 0.125, -0.29, 0.045), (0.070, 0.105, 0.050), e0)]
                        b += [((q * 0.19, 0.10, 0.19), (0.095, 0.19, 0.17), (0.3, 0, 0)), ((q * 0.20, -0.06, 0.045), (0.065, 0.15, 0.050), e0)]
                    b += [((0, 0.34, 0.44), (0.10, 0.07, 0.24), (0.2, 0, 0)), ((0.075, 0.36, 0.58), (0.07, 0.06, 0.13), (0, 0.5, 0)), ((-0.075, 0.36, 0.58), (0.07, 0.06, 0.13), (0, -0.5, 0)), ((0, 0.37, 0.70), (0.055, 0.05, 0.12), e0)]
                    A.add(blob(b, 0.024, 1300).box_uv(rng), STONE, "step", True)
                    with A.at((0, -0.12, 0.80), yaw=-s * 0.22):
                        h = [((0, 0, 0), (0.165, 0.175, 0.155), e0), ((0, -0.15, -0.035), (0.125, 0.10, 0.070), e0), ((0, -0.235, 0.005), (0.055, 0.035, 0.036), e0)]
                        h += [((0, -0.115, -0.135 if opened else -0.095), (0.095, 0.10, 0.036), (0.25 if opened else 0, 0, 0))]
                        for q in (-1, 1):
                            h += [((q * 0.075, -0.145, 0.070), (0.055, 0.040, 0.030), (0, q * 0.3, 0)), ((q * 0.075, -0.20, -0.030), (0.052, 0.045, 0.040), e0), ((q * 0.150, 0.0, 0.105), (0.035, 0.055, 0.075), (0.3, q * 0.6, 0))]
                        for i in range(11):                                              # 鬃毛卷
                            t = pi * (0.02 + 0.96 * i / 10)
                            h += [((0.175 * cos(t), 0.075, 0.155 * sin(t) - 0.03), (0.055,) * 3, e0), ((0.150 * cos(t), 0.150, 0.130 * sin(t) - 0.08), (0.060,) * 3, e0)]
                        for q in (-1, 1):
                            h += [((q * 0.15, 0.05, -0.12), (0.06, 0.06, 0.07), e0), ((q * 0.10, 0.12, -0.20), (0.07, 0.07, 0.08), e0)]
                        A.add(blob(h, 0.017, 1200, 2).box_uv(rng), STONE, "step", True)
                        for q in (-1, 1):
                            A.add(K.lathe([(0.004, -0.026), (0.024, -0.012), (0.026, 0), (0.004, 0.02)], 8).turn(pi / 2, 0, 0).move(q * 0.072, -0.170, 0.030), "#6B675C", "step", True)
                        if opened:
                            A.add(SH.block(rng, 0.13, 0.05, 0.030, 0.008, 0.001).move(0, -0.170, -0.092), "#8E5148", "step")
    A.put("Komainu", coll, at, occ=0.35)


def shrine(coll):
    torii(coll, (0, 0, 0))
    stone_steps(coll, (9, 0, 0))
    step_rail(coll, (13, 0, 0))
    stone_lantern(coll, (16, 0, 0))
    haiden(coll, (0, 12, 0))
    temizuya(coll, (9, 12, 0))
    deck_rail(coll, (14, 12, 0))
    bench(coll, (18, 12, 0))
    komainu(coll, (22, 0, 0))


# ============================================================================ 湖岸小件（z=0 是水面）
def spline(x, xp, yp):
    """自然三次样条，几个控制点就能给出顺滑的船型线。"""
    x, xp, yp = np.asarray(x, float), np.asarray(xp, float), np.asarray(yp, float)
    n, h = len(xp), np.diff(xp)
    M_, r = np.eye(n), np.zeros(n)
    for i in range(1, n - 1):
        M_[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * ((yp[i + 1] - yp[i]) / h[i] - (yp[i] - yp[i - 1]) / h[i - 1])
    m = np.linalg.solve(M_, r)
    i = np.clip(np.searchsorted(xp, x) - 1, 0, n - 2)
    a, b = (xp[i + 1] - x) / h[i], (x - xp[i]) / h[i]
    return a * yp[i] + b * yp[i + 1] + ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[i + 1]) * h[i] ** 2 / 6


def jetty(coll, at):
    """木栈桥：y=0 是岸边，往 −Y 伸 14 m，桥面 z=0.55。桩子插到水下 2.4 m。头上一盏灯、两根系缆桩。"""
    rng = np.random.default_rng(41)
    A = Asm()
    with A.at(at):
        for y in np.arange(-0.10, -14.0, -0.205):
            bar(A, rng, (-1.0 + rng.normal(0, 0.012), y, 0.525 + rng.normal(0, 0.003)), (1.0 + rng.normal(0, 0.012), y, 0.525 + rng.normal(0, 0.003)), 0.192, 0.05, ["#A98C6C", "#9C8063", "#B59877", "#A08A70"], "wood", bevel=0.008, warp=0.003)
        for x in (-0.80, 0.80):
            bar(A, rng, (x, 0.0, 0.42), (x, -14.0, 0.42), 0.12, 0.16, TIMBER_OLD, "wood", segs=8)
            bar(A, rng, (x * 1.20, -0.05, 0.585), (x * 1.20, -13.95, 0.585), 0.09, 0.075, TIMBER_OLD, "wood", segs=8)
        for i, y in enumerate((-0.7, -3.9, -7.1, -10.3, -13.55)):
            for x in (-0.86, 0.86):
                tall = i == 4 or (i == 2 and x > 0)
                top = 1.12 if tall else 0.48
                A.add(K.tube([(x + rng.normal(0, 0.02), y + rng.normal(0, 0.02), -2.4), (x, y, -0.05), (x, y, top)], [0.115, 0.105, 0.095], 10, rng, 0.02), pick(rng, ["#8A715A", "#7D664F"]), "wood", True, k=np.r_[np.full(10, 0.55), np.full(10, 0.62), np.full(10, 1.0)])
                if tall:
                    A.add(K.lathe([(0.100, 0), (0.112, 0.012), (0.105, 0.035), (0.01, 0.055)], 10).move(x, y, top), pick(rng, TIMBER), "wood", True)
                    for z in (0.80, 0.835, 0.87):
                        A.add(K.lathe([(0.100, -0.018), (0.122, 0), (0.100, 0.018)], 10).move(x, y, z), pick(rng, STRAW), "thatch", True)
            bar(A, rng, (-1.0, y, 0.28), (1.0, y, 0.28), 0.10, 0.15, TIMBER_OLD, "wood")
            bar(A, rng, (-0.80, y + 0.09, -0.65), (0.80, y + 0.09, 0.22), 0.05, 0.10, TIMBER_OLD, "wood")
        bar(A, rng, (0.86, -12.3, 0.45), (0.86, -12.3, 2.30), 0.09, 0.09, TIMBER_OLD, "wood", up=(0, -1, 0))
        bar(A, rng, (0.95, -12.3, 2.20), (0.40, -12.3, 2.20), 0.06, 0.07, TIMBER_OLD, "wood")
        bar(A, rng, (0.86, -12.3, 1.92), (0.60, -12.3, 2.18), 0.04, 0.05, TIMBER_OLD, "wood")
        with A.at((0.48, -12.3, 2.16)):
            small_lantern(A, rng)
        mark(A, "lantern", "Jetty_0", coll, (0.48, -12.3, 1.90))
        deck(A, "Jetty_0", coll, [[(-1.0, -14.0, 0.55), (1.0, -14.0, 0.55)], [(-1.0, 0.0, 0.55), (1.0, 0.0, 0.55)]])
        for i, (x, y) in enumerate(((-0.86, -13.55), (0.86, -13.55), (0.86, -7.1), (0.86, -12.3))):
            solid(A, "Jetty_%d" % i, coll, (x, y, 0.8), (0.2, 0.2, 0.8 if i < 3 else 3.0))
    A.put("Jetty", coll, at, floor=False, ease=lambda V: np.where(np.abs(V[:, 2] - 0.55) < 0.014, 0.2, 1.0))


def small_lantern(A, rng, s=1.2):
    """挂灯：借石作模块的灯，但标记点由调用处自己给。"""
    tmp = bpy.data.collections.new("TMP_mark")
    SH.lantern(A, rng, tmp, "tmp", (0, 0, 0), s)
    for o in list(tmp.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(tmp)


def hull_ring(b, zb, zs, bi, zi, nu=6, full=0.62, crown=None):
    """船身一站的断面（闭合一圈）：外壳从右舷绕过龙骨到左舷，再从左舷内壁下到舱底、回右舷。"""
    t = np.linspace(0, pi, 2 * nu + 1)
    c, s = np.cos(t), np.sin(t)
    out = np.stack([b * np.sign(c) * np.abs(c) ** full, zs - (zs - zb) * s ** full], 1)
    if crown is not None:                                                          # 封起来的甲板：一道拱面
        x = np.linspace(-1, 1, 11)[1:-1]
        return np.concatenate([out, np.stack([b * x, zs + crown * (1 - x * x)], 1)])
    inn = np.array([(-b + 0.05, zs + 0.025), (-bi, zs - 0.02), (-bi * 0.94, zi + 0.04), (-bi * 0.80, zi), (0, zi), (bi * 0.80, zi), (bi * 0.94, zi + 0.04), (bi, zs - 0.02), (b - 0.05, zs + 0.025)])
    return np.concatenate([out, inn])


def swan_boat(coll, at):
    """天鹅脚踏船：原点在水线中心，朝 −Y。白身、层叠的翅膀、颈上一条蓝丝带，后面撑一顶蓝白条的小凉棚。"""
    rng = np.random.default_rng(42)
    A = Asm()
    SW, BLUE = "#FBF7EC", "#4E93C8"
    with A.at(at):
        kn = arr(-1.50, -1.42, -1.15, -0.72, -0.10, 0.50, 0.98, 1.32, 1.56, 1.64)
        y = np.r_[-1.50, -1.47, -1.40, -1.28, -1.10, -0.90, -0.74, -0.66, -0.2, 0.3, 0.86, 0.94, 1.08, 1.24, 1.40, 1.54, 1.64]
        b, zb, zs = spline(y, kn, [0.02, 0.19, 0.48, 0.70, 0.80, 0.80, 0.66, 0.42, 0.18, 0.02]), spline(y, kn, [0.22, 0.02, -0.17, -0.25, -0.27, -0.26, -0.18, 0.08, 0.50, 0.78]), spline(y, kn, [0.40, 0.44, 0.50, 0.54, 0.55, 0.58, 0.68, 0.82, 0.96, 1.00])
        R = []
        for i, q in enumerate(y):
            r = hull_ring(b[i], zb[i], zs[i], b[i] - 0.13, 0.10, crown=None if -0.70 < q < 0.90 else 0.30 * b[i])
            R.append(np.stack([r[:, 0], 0 * r[:, 0] + q, r[:, 1]], 1))
        p = loft(R, rng=rng)
        A.add(p, SW, "white", True, k=np.where(((p.V[:, 2] < 0.10) & (np.tile(np.arange(len(R[0])) < 13, len(R))))[:, None], K.to_lin("#F0A8B4") / K.to_lin(SW), 1.0))
        t = np.linspace(0, 1, 12)                                                          # 脖子：S 形
        path = np.stack([0 * t, spline(t, [0, 0.25, 0.5, 0.75, 1.0], [-0.88, -1.17, -1.15, -1.00, -1.15]), spline(t, [0, 0.25, 0.5, 0.75, 1.0], [0.40, 0.78, 1.20, 1.62, 1.96])], 1)
        A.add(K.tube(path, spline(t, [0, 0.25, 0.5, 0.8, 1.0], [0.31, 0.190, 0.135, 0.108, 0.080]), 14, up=(1.0, 0, 0)), SW, "white", True)
        with A.at((0, -1.20, 2.02)):
            A.add(blob([((0, 0, 0), (0.125, 0.17, 0.125), (0.15, 0, 0)), ((0, 0.06, -0.05), (0.12, 0.12, 0.12), (0, 0, 0)), ((0, -0.12, -0.03), (0.085, 0.10, 0.075), (0, 0, 0))], 0.02, 420).box_uv(rng), SW, "white", True)
            A.add(loft([np.stack([w * np.cos(a), 0 * a + q, z + h * np.sin(a)], 1) for q, w, h, z, a in ((-0.17, 0.066, 0.052, -0.035, AN), (-0.26, 0.056, 0.036, -0.052, AN), (-0.34, 0.048, 0.024, -0.066, AN), (-0.375, 0.022, 0.012, -0.070, AN))]), "#F29A3C", "white", True)
            A.add(K.lathe([(0.004, -0.02), (0.026, -0.008), (0.022, 0.014), (0.004, 0.024)], 8).move(0, -0.190, 0.012), "#3B3836", "lacquer", True)
            for s in (-1, 1):
                A.add(K.lathe([(0.004, 0.022), (0.016, 0.016), (0.024, 0.0), (0.004, -0.006)][::-1], 9).turn(0, s * pi / 2, 0).turn(0, 0, -s * 0.30).move(s * 0.098, -0.105, 0.028), "#2B2A2C", "lacquer", True)
                A.add(K.lathe([(0.004, 0.006), (0.008, 0.0)][::-1], 6).turn(0, s * pi / 2, 0).turn(0, 0, -s * 0.30).move(s * 0.120, -0.120, 0.040), "#FFFFFF", "white", True)
        m = path[7]                                                                          # 蓝丝带
        A.add(K.lathe([(0.118, -0.035), (0.142, -0.02), (0.142, 0.02), (0.112, 0.035)], 14).turn(0.35, 0, 0).move(*m), BLUE, "cloth", True)
        for s in (-1, 1):
            V = np.array([(0, 0, 0), (s * 0.17, -0.02, 0.075), (s * 0.20, -0.01, 0.0), (s * 0.17, -0.02, -0.075)]) + m + (0, -0.150, -0.02)
            A.add(K.Piece(V, [(0, 1, 2, 3)]).box_uv(rng), BLUE, "cloth")
            V = np.array([(-0.02 * s, 0, 0), (s * 0.05, 0, 0), (s * 0.15, -0.10, -0.23), (s * 0.06, -0.10, -0.21)]) + m + (0, -0.168, -0.03)
            A.add(K.Piece(V, [(0, 1, 2, 3)]).box_uv(rng), "#3F82B8", "cloth")
        for s in (-1, 1):                                                                   # 翅膀：五片长羽，前低后翘
            for i in range(5):
                L = 0.62 + 0.20 * i
                t = np.linspace(0, 1, 8)
                q = K.lathe(np.stack([0.004 + 0.155 * np.sin(pi * t ** 0.85) ** 0.85, t], 1), 10).size(0.20, 1.0, L)
                q.turn(-pi / 2 + 0.16 + 0.085 * i, 0, 0).turn(0, 0, -s * (0.02 + 0.025 * i)).move(s * (0.845 + 0.018 * (4 - i)), -0.62 + 0.05 * i, 0.20 + 0.115 * i)
                A.add(q.box_uv(rng), "#FFFBF0" if i % 2 else "#EEF1F0", "white", True)
        for i, a in enumerate((-0.32, 0.0, 0.32)):                                           # 尾羽
            q = K.lathe([(0.004, 0), (0.10, 0.12), (0.13, 0.34), (0.004, 0.62)], 8).size(1.0, 0.30, 1.0).turn(-0.62, 0, 0).turn(0, 0, -a).move(0.12 * np.sign(a), 1.36, 0.70)
            A.add(q.box_uv(rng), "#FFFBF0", "white", True)
        for s in (-1, 1):                                                                   # 座椅、方向盘、踏板
            A.add(SH.block(rng, 0.52, 0.46, 0.12, 0.04, 0.003).move(s * 0.31, 0.42, 0.34), BLUE, "cloth")
            A.add(SH.block(rng, 0.52, 0.10, 0.48, 0.04, 0.003).turn(-0.16, 0, 0).move(s * 0.31, 0.70, 0.62), BLUE, "cloth")
            A.add(SH.block(rng, 0.46, 0.40, 0.24, 0.03, 0.003).move(s * 0.31, 0.44, 0.17), "#EFE6D2", "white")
            for e in (-1, 1):
                A.add(SH.block(rng, 0.10, 0.15, 0.03, 0.008, 0.001).move(s * 0.31 + e * 0.09, -0.32 + e * 0.07, 0.20 + e * 0.05), "#6B6158", "iron")
        A.add(K.tube([(0, -0.50, 0.12), (0, -0.30, 0.62)], 0.022, 6), "#C9C2B2", "iron", True)
        t = np.linspace(0, TAU, 17)
        A.add(K.tube(np.stack([0.14 * np.cos(t), -0.30 + 0.056 * np.sin(t), 0.62 + 0.128 * np.sin(t)], 1), 0.014, 5, caps=False), "#E9854B", "lacquer", True)
        for sx in (-1, 1):                                                                 # 凉棚
            for yy, z0 in ((-0.62, 0.55), (0.92, 0.66)):
                A.add(K.tube([(sx * 0.66, yy, z0 - 0.05), (sx * 0.64, yy, 1.72)], 0.016, 6), "#F3EEE2", "iron", True)
        n = 10
        dome = lambda x, v: 1.72 + 0.17 * (1 - (x / 0.80) ** 2) + 0.05 * (1 - (2 * v - 1) ** 2)
        for i in range(n):
            x0, x1 = -0.80 + 1.6 * i / n, -0.80 + 1.6 * (i + 1) / n
            c = BLUE if i % 2 else "#FBF6EA"
            A.add(K.sheet(lambda u, v: np.stack([x0 + (x1 - x0) * u, -0.78 + 1.86 * v, dome(x0 + (x1 - x0) * u, v)], 1), 1, 5, 0.16, 1.8), c, "cloth", True)
            for yy, v in ((-0.78, 0), (1.08, 1)):                                              # 扇贝边
                V = [(x0, yy, dome(x0, v)), (x1, yy, dome(x1, v)), (x1, yy, dome(x1, v) - 0.07), ((x0 + x1) / 2, yy, dome((x0 + x1) / 2, v) - 0.13), (x0, yy, dome(x0, v) - 0.07)]
                A.add(K.Piece(V, [(4, 3, 2, 1, 0)]).box_uv(), c, "cloth")
        solid(A, "SwanBoat_0", coll, (0, 0.05, 0.25), (1.75, 2.9, 0.9))
        mark(A, "seat", "SwanBoat_0", coll, (0.31, 0.40, 0.41), high=0.35, n=2)
    A.put("SwanBoat", coll, at, occ=0.5, floor=False)


AN = np.linspace(0, TAU, 11)[:-1]


def row_boat(coll, at):
    """木划艇：长 3.6 m，四道搭接的船板、三条坐板、一对桨。原点在水线中心，船头朝 −Y。"""
    rng = np.random.default_rng(43)
    A = Asm()
    with A.at(at):
        kn = arr(-1.85, -1.50, -0.90, 0.0, 0.90, 1.50, 1.72)
        y = np.linspace(-1.85, 1.72, 17)
        b, zb, zs = spline(y, kn, [0.03, 0.27, 0.53, 0.64, 0.58, 0.45, 0.40]), spline(y, kn, [0.16, -0.08, -0.15, -0.17, -0.15, -0.10, -0.06]), spline(y, kn, [0.62, 0.52, 0.42, 0.37, 0.40, 0.45, 0.47])

        def skin(g, off):
            """g 0 龙骨 → 1 船舷；off 往外偏多少。"""
            a = g * pi / 2
            return np.stack([(b + off) * sin(a) ** 0.72, y, zs - (zs - zb + off) * cos(a) ** 0.85], 1)
        for s in (-1, 1):
            m = arr(s, 1, 1)
            for i in range(4):                                                             # 外板：上一道压着下一道
                g0, g1 = i / 4, (i + 1) / 4 + (0.02 if i < 3 else 0)
                a0, a1 = skin(g0, 0.018) * m, skin(g1, 0.004 if i < 3 else 0.012) * m
                n = len(y)
                V = np.concatenate([a0, a1, skin(g0, 0.0) * m])
                F = [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)] + [(2 * n + j, 2 * n + j + 1, j + 1, j) for j in range(n - 1)]
                F = [f if s > 0 else f[::-1] for f in F]
                uv = np.stack([V[:, 1], V[:, 2] * 1.2 + 0.27 * i], 1)
                A.add(K.Piece(V, F, np.r_[np.zeros(n - 1), np.full(n - 1, 0.7)], uv[[k for f in F for k in f]] + rng.uniform(0, 5, 2)), pick(rng, ["#B9895A", "#AE7E50", "#C39563"]) if i < 3 else "#4F8FA6", "wood", True)
            g = np.linspace(0, 1, 6)
            V = np.concatenate([skin(q, -0.022) * m for q in g])
            n = len(y)
            F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(5) for j in range(n - 1)]
            F = [f if s > 0 else f[::-1] for f in F]
            uv = np.stack([V[:, 1], V[:, 2] + V[:, 0]], 1)
            A.add(K.Piece(V, F, None, uv[[k for f in F for k in f]]), "#A67B52", "wood", True)
            sec = rrect(0.055, 0.045, 0.010)
            A.add(loft([p * m + np.stack([sec[:, 0], 0 * sec[:, 0], sec[:, 1]], 1) for p in skin(1.0, 0.004)], wear=0.8, rng=rng), "#C99B68", "wood", True)
        e = skin(1.0, 0.0)[-1]                                                                 # 艉板、龙骨
        g = np.linspace(0, 1, 7)
        T_ = np.concatenate([np.array([skin(q, 0.0)[-1] * (-1, 1, 1) for q in g[::-1]]), np.array([skin(q, 0.0)[-1] for q in g[1:]])])
        for d, fl in ((0.010, False), (-0.03, True)):
            f = tuple(range(len(T_)))
            A.add(K.Piece(T_ + (0, d, 0), [f if fl else f[::-1]]).box_uv(rng), "#B08254", "wood")
        bar(A, rng, (0, -1.80, 0.05), (0, -1.88, 0.68), 0.05, 0.08, TIMBER, "wood", up=(0, -1, 0))
        for yy, w in ((-0.95, 0.24), (0.0, 0.26), (0.95, 0.28)):
            hw = float(np.interp(yy, y, b)) - 0.05
            bar(A, rng, (-hw, yy, 0.21), (hw, yy, 0.21), w, 0.04, TIMBER, "wood")
        fz, g = 0.075, np.linspace(0, 1, 40)                                                     # 舱底板铺在水线以上，船里才不会露出水面
        inner = np.stack([skin(q, -0.020) for q in g])                                         # (g, 站, 3)
        hw = np.array([np.interp(fz, np.maximum.accumulate(inner[:, j, 2]), inner[:, j, 0]) for j in range(len(y))])
        m = [j for j in range(len(y)) if inner[0, j, 2] < fz]
        e = np.linspace(-1, 1, 7)
        for i in range(6):                                                                      # 六条顺船的窄板
            V = np.concatenate([np.stack([hw[m] * (q + o), y[m], 0 * y[m] + fz], 1) for q, o in ((e[i], 0.012), (e[i + 1], -0.012))])
            n = len(m)
            A.add(K.Piece(V, [(j, n + j, n + j + 1, j + 1) for j in range(n - 1)], None, np.array([(V[k][1], V[k][0]) for j in range(n - 1) for k in (j, n + j, n + j + 1, j + 1)]) + rng.uniform(0, 5, 2)), pick(rng, TIMBER, 0.05), "wood")
        V = np.concatenate([np.stack([s_ * hw[m] * 1.01, y[m], 0 * y[m] + fz - 0.008], 1) for s_ in (-1, 1)])
        A.add(K.Piece(V, [(j, len(m) + j, len(m) + j + 1, j + 1) for j in range(len(m) - 1)]).box_uv(), "#4A3A2F", "wood")
        for s in (-1, 1):                                                                     # 桨横搁在船舷上
            p, q = arr(s * 0.28, 1.25, 0.50), arr(s * 0.74, -1.05, 0.44)
            A.add(K.tube([p, p + (q - p) * 0.72], [0.020, 0.024], 7, rng), "#D3AE7C", "wood", True)
            d = K.unit(q - p)
            bar(A, rng, p + (q - p) * 0.70, q + d * 0.12, 0.13, 0.022, ["#D3AE7C"], "wood", bevel=0.006)
        solid(A, "RowBoat_0", coll, (0, 0, 0.12), (1.15, 3.3, 0.6))
        mark(A, "seat", "RowBoat_0", coll, (0, 0.0, 0.23), high=0.33)
    A.put("RowBoat", coll, at, occ=0.5, floor=False)


def shingle(seed):
    """木板瓦的颜色：暖褐，檐口和背阴处泛苔绿。"""
    def fn(x, s, t):
        n = K.perlin(x * 0.6 + seed, s * 0.7 + 2.0, 65)
        k = np.clip(0.9 * (n - 0.05) + 0.25 * (0.4 - t), 0, 0.55)[:, None]
        return np.broadcast_to(K.srgb("#93755B"), (len(x), 3)) * (1 - k) + K.srgb("#8C9360") * k
    return fn


EDGE_WOOD = [(0.000, 0.026, 0.010, -0.050, "#7E6550", "wood"), (0.010, -0.050, 0.040, -0.110, "#5E4A3B", "wood"), (0.040, -0.110, 0.120, -0.112, "#4A3A2F", "wood")]


def lake_hut(coll, at):
    """湖边小茶屋：5×4 m，木构四坡板瓦顶。前面敞开，挂蓝布短帘（只画波纹和远山）；里面一张柜台、长凳、茶具和一盏纸灯。"""
    rng = np.random.default_rng(44)
    A = Asm()
    X_, Y_, fl, hd = 2.40, 1.90, 0.40, 2.42
    W, D, ze, zt, Q = 3.10, 2.60, 2.52, 4.02, 2.45
    INDIGO = "#2F6CA6"
    with A.at(at):
        pave(A, rng, -2.62, 2.62, -2.12, 2.12, 0.14, 0.24, 6, 4, down=0.9)
        faces = []
        for k, (w, d) in enumerate(((W, D), (D, W), (W, D), (D, W))):                           # 屋面
            f = Face(w, d, d - Q, ze, zt, 0.16, a=0.72, p=3.4, k=1.4, flare=0.04)
            f.under = lambda x, q, dz=0.0, f=f: f.top(x, q, dz - 0.14)
            faces.append(f)
            with A.at(yaw=k * pi / 2):
                bed(A, f.slope, -0.004, "#4A3A2F", "wood", nu=10, nq=5)
                plates(A, rng, f.slope, shingle(3.0 * k), "wood", expo=0.20, wid=(0.16, 0.32), th=0.026, gap=0.004, jit=0.07)
                eaves(A, f, EDGE_WOOD, nu=12, thick=0.0)
                soffit(A, f, 0.10, 0.95, 0.0, "#8A6B50", "wood", nu=10, nd=2)
                xs = (np.arange(-20, 20) + 0.5) * 0.34
                for x in xs[np.abs(xs) < w - 0.30]:                                               # 椽子
                    e = min(0.92, w - abs(x) - 0.08)
                    a_, b_ = f.under(x, 0.13), f.under(x, e)
                    bar(A, rng, a_ - (0, 0, 0.04), b_ - (0, 0, 0.04), 0.065, 0.075, TIMBER, "wood", lite=True, tip=TIP, tips=(0,))
                hq = np.linspace(0, Q, 6)                                                        # 戗脊：一根压条
                sec = rrect(0.15, 0.07, 0.016)
                sd = arr(1, 1, 0) / math.sqrt(2)
                A.add(loft([f.top(f.half(q), q, 0.035) + sec[:, :1] * sd + sec[:, 1:] * arr(0, 0, 1) for q in hq], wear=0.6, rng=rng), "#7A6049", "wood", True)
                deck(A, "LakeHut_%d" % (1 + k), coll, [[f.top(r * f.half(q), q, 0.03) for r in (-1, 0, 1)] for q in np.linspace(0, Q, 3)])
        bar(A, rng, (-(W - Q) - 0.22, 0, zt + 0.06), (W - Q + 0.22, 0, zt + 0.06), 0.24, 0.16, "#6E5643", "wood", segs=2, bevel=0.024)
        for x in (-0.5, 0.0, 0.5):
            bar(A, rng, (x, -0.26, zt + 0.13), (x, 0.26, zt + 0.13), 0.08, 0.08, TIMBER_OLD, "wood")
        # ---- 骨架
        for x in (-X_, -0.55, X_):
            for y in (-Y_, Y_):
                bar(A, rng, (x, y, 0.10), (x, y, hd + 0.05), 0.14, 0.14, TIMBER, "wood", up=(0, -1, 0), bevel=0.016, segs=2)
        for s in (-1, 1):
            bar(A, rng, (-X_ - 0.32, s * Y_, hd), (X_ + 0.32, s * Y_, hd), 0.13, 0.17, TIMBER, "wood", segs=2, tip=TIP)
            bar(A, rng, (s * X_, -Y_ - 0.32, hd - 0.02), (s * X_, Y_ + 0.32, hd - 0.02), 0.13, 0.17, TIMBER, "wood", segs=2, tip=TIP)
        for y in np.arange(-Y_ - 0.16, Y_ + 0.1, 0.225):                                          # 地板，前沿伸出来当坐廊
            bar(A, rng, (-X_ - 0.04, y, fl - 0.025), (X_ + 0.04, y, fl - 0.025), 0.216, 0.05, TIMBER, "wood", segs=2, bevel=0.008)
        for x in np.linspace(-2.2, 2.2, 5):
            bar(A, rng, (x, -Y_ - 0.18, 0.12), (x, -Y_ - 0.18, fl - 0.05), 0.10, 0.10, TIMBER_OLD, "wood", up=(0, -1, 0))
        bar(A, rng, (-X_, -Y_ - 0.22, fl - 0.10), (X_, -Y_ - 0.22, fl - 0.10), 0.06, 0.10, TIMBER_OLD, "wood")
        warm = lambda u, v: np.broadcast_to(arr(1.12, 1.03, 0.88), (len(u), 3))
        # ---- 后墙与两侧：下半截木板，上半截白墙和格窗
        for name, p, yaw, half in (("b", (0, Y_, 0), pi, X_), ("r", (X_, 0, 0), pi / 2, Y_), ("l", (-X_, 0, 0), -pi / 2, Y_)):
            with A.at(p, yaw=yaw):
                a, b = -half, half
                if name == "r":
                    a = -half + 1.15                                                            # 右侧靠前敞开一截，柜台从这儿看湖
                if name == "l":
                    b = half - 1.15
                SH_boards(A, rng, a, b, fl, fl + 0.85, 0.03, cols=TIMBER_OLD, w=0.20)
                SH.panel(A, rng, a, b, fl + 0.80, hd, "#F4E8CF", "white", step=0.45, shade=warm, wob=0.002)
                with A.at((0, 0.10, 0)):                                                       # 屋里那一面
                    SH.panel(A, rng, a, b, fl, hd, "#E9D8B8", "white", step=0.6, wob=0.0, flip=True)
                bar(A, rng, (a, -0.03, fl + 0.87), (b, -0.03, fl + 0.87), 0.10, 0.08, TIMBER, "wood")
                m, h = (a + b) / 2, 0.42
                for s in ((-1, 1) if name == "b" else (0,)):
                    lattice(A, rng, m + s * 1.15 - h, m + s * 1.15 + h, fl + 0.98, fl + 1.72, -0.03, 5, 4)
                for e in (a, b):
                    bar(A, rng, (e, -0.01, fl), (e, -0.01, hd), 0.10, 0.12, TIMBER, "wood", up=(0, -1, 0))
                L = b - a
                solid(A, "LakeHut_%s" % dict(b=0, r=1, l=2)[name], coll, ((a + b) / 2, 0.02, (fl + hd) / 2), (L, 0.20, hd - fl))
        # ---- 布帘
        zc = hd - 0.17
        bar(A, rng, (-X_ + 0.07, -Y_ - 0.02, zc), (X_ - 0.07, -Y_ - 0.02, zc), 0.035, 0.035, ["#A9B45C"], "wood", lite=False, segs=2)
        spans = [(-X_ + 0.10, -0.64, 2), (-0.46, X_ - 0.10, 3)]
        for a, b, n in spans:
            for i in range(n):
                x0, x1 = a + (b - a) * i / n + 0.012, a + (b - a) * (i + 1) / n - 0.012
                g = lambda u, v: np.stack([x0 + (x1 - x0) * u, -Y_ - 0.045 - 0.030 * v * np.sin(u * 7 + i * 2.1), zc - 0.60 * v], 1)
                A.add(K.sheet(g, 6, 4, x1 - x0, 0.6, flip=True), INDIGO, "cloth", True)
                e = arr(0, -0.006, 0)
                # 波纹三道；中间那片画远山
                if (n, i) == (3, 1):
                    P = [(0.12, 0.72), (0.88, 0.72), (0.66, 0.42), (0.57, 0.26), (0.43, 0.26), (0.34, 0.42)]
                    A.add(K.Piece([g(arr(u), arr(v))[0] + e for u, v in P], [(0, 1, 2, 5), (5, 2, 3, 4)]).box_uv(), "#F7F2E4", "cloth")
                else:
                    for w in range(3):
                        u = np.linspace(0.10, 0.90, 13)
                        v = 0.50 + 0.13 * w + 0.045 * np.abs(np.sin(u * 3 * pi + w * 0.8))
                        V = np.concatenate([g(u, v) + e, g(u, v + 0.040) + e])
                        A.add(K.Piece(V, [(j + 13, j + 14, j + 1, j) for j in range(12)]).box_uv(), "#F7F2E4", "cloth")
        # ---- 柜台、长凳、茶具、纸灯
        with A.at((0.95, -0.55, fl)):
            bar(A, rng, (-1.05, 0, 0.82), (1.05, 0, 0.82), 0.42, 0.055, PALE_TOP, "wood", segs=2, bevel=0.012)
            SH_boards(A, rng, -1.0, 1.0, 0.02, 0.80, 0.15, w=0.18)
            for x in (-0.98, 0.98):
                bar(A, rng, (x, 0.0, 0), (x, 0.0, 0.80), 0.09, 0.30, TIMBER_OLD, "wood", up=(0, -1, 0))
            pot_ = lambda prof, x, y_, c, n=12: A.add(K.lathe(prof, n).move(x, y_, 0.85), c, "white", True)
            pot_([(0.06, 0), (0.105, 0.035), (0.115, 0.085), (0.09, 0.135), (0.035, 0.150), (0.03, 0.165), (0.018, 0.180), (0.004, 0.185)], -0.45, 0.02, "#4F6F62")
            A.add(K.tube([(-0.35, 0.02, 0.93), (-0.29, 0.02, 0.955), (-0.265, 0.02, 0.995)], [0.022, 0.016, 0.012], 6), "#4F6F62", "white", True)
            A.add(K.tube([(-0.45 + 0.10 * cos(a), 0.02, 0.985 + 0.10 * sin(a)) for a in np.linspace(0.25, pi - 0.25, 7)], 0.008, 5), "#8A6B50", "wood", True)
            for i, (x, c) in enumerate(((-0.08, "#E9DFC8"), (0.08, "#7FA5B8"), (0.24, "#E9DFC8"))):
                pot_([(0.026, 0), (0.040, 0.02), (0.043, 0.07), (0.037, 0.07), (0.032, 0.02), (0.004, 0.018)], x, -0.05 + 0.05 * (i % 2), c, 10)
            pot_([(0.13, 0), (0.15, 0.012), (0.14, 0.02), (0.004, 0.016)], 0.62, 0.0, "#B7683E", 14)
            for i in range(3):                                                                     # 三串团子
                x = 0.55 + 0.07 * i
                A.add(K.tube([(x, -0.12, 0.885), (x, 0.13, 0.885)], 0.005, 4), "#D9BE8A", "wood", True)
                for y_, c in ((-0.055, "#F2A9B5"), (0.0, "#FBF6EA"), (0.055, "#9DBB6A")):
                    A.add(K.lathe([(0.004, -0.030), (0.026, -0.016), (0.030, 0), (0.026, 0.016), (0.004, 0.030)], 8).move(x, y_, 0.890), c, "white", True)
        for y_ in (0.95, 1.15):
            bar(A, rng, (-2.0, y_, fl + 0.42), (1.9, y_, fl + 0.42), 0.185, 0.045, TIMBER, "wood", segs=2)
        for x in (-1.8, 0.0, 1.7):
            bar(A, rng, (x, 1.05, fl), (x, 1.05, fl + 0.40), 0.08, 0.32, TIMBER_OLD, "wood", up=(0, -1, 0))
        for x in (-1.3, 0.6):
            A.add(SH.block(rng, 0.42, 0.38, 0.05, 0.02, 0.003).move(x, 1.05, fl + 0.465), "#C9503E", "cloth")
        lx, ly, lz = -1.50, -2.22, 1.96                                                            # 檐下纸灯笼：竹骨一圈圈
        A.add(K.tube([(lx, ly, lz + 0.26), (lx, ly, lz + 0.62)], 0.007, 4, caps=False), "#4A4640", "iron")
        pr = [(0.085, -0.225)] + [(0.165 * math.sqrt(1 - (z / 0.30) ** 2) * (1 + 0.035 * (i % 2)), z) for i, z in enumerate(np.linspace(-0.21, 0.21, 13))] + [(0.085, 0.225)]
        A.add(K.lathe(pr, 14).move(lx, ly, lz), "#FFEBC4", "lamp", True)
        for z in (-0.24, 0.24):
            A.add(K.lathe([(0.004, -0.022), (0.092, -0.022), (0.092, 0.022), (0.004, 0.022)], 12).move(lx, ly, lz + z), "#3A322C", "lacquer")
        mark(A, "lantern", "LakeHut_0", coll, (lx, ly, lz))
        A.add(SH.block(rng, 1.1, 0.34, 0.16, 0.03, 0.006).move(-1.5, -2.42, 0.12), pick(rng, GRANITE), "step")      # 踏脚石
        solid(A, "LakeHut_3", coll, (0.95, -0.55, fl + 0.42), (2.1, 0.44, 0.86))
        solid(A, "LakeHut_4", coll, (0, 0, (fl - 1.0) / 2), (4.90, 4.10, fl + 1.0))
        deck(A, "LakeHut_0", coll, [[(-X_ - 0.04, -Y_ - 0.27, fl), (X_ + 0.04, -Y_ - 0.27, fl)], [(-X_ - 0.04, Y_, fl), (X_ + 0.04, Y_, fl)]])
        deck(A, "LakeHut_5", coll, [[(-2.62, -2.12, 0.14), (2.62, -2.12, 0.14)], [(-2.62, 2.12, 0.14), (2.62, 2.12, 0.14)]])
        mark(A, "seat", "LakeHut_0", coll, (-1.3, 0.98, fl + 0.49), n=2, high=0.48)
        mark(A, "seat", "LakeHut_1", coll, (0.6, 0.98, fl + 0.49), n=2, high=0.48)
    ob = A.put("LakeHut", coll, at)
    SH.set_sway(ob, lambda V: np.where((np.abs(V[:, 1] + Y_ + 0.05) < 0.05) & (V[:, 2] < zc - 0.03) & (V[:, 2] > zc - 0.63), (zc - V[:, 2]) * 0.10, 0.0))


PALE_TOP = ["#C39A6C", "#BB9164"]


def reed_clump(coll, at):
    """芦苇丛：八十来片长叶从一处散开，十来枝芦花。根部在水下 0.3 m。sway 随高度加大。"""
    rng = np.random.default_rng(45)
    P = SH.Plant()
    G = ["#7FA64A", "#93B453", "#6C9443", "#A9BC62", "#8AA94E"]

    def blade(p, h, a, lean, w, col, segs=5, curl=1.9):
        e, s = arr(cos(a), sin(a), 0), arr(-sin(a), cos(a), 0)
        t = np.linspace(0, 1, segs + 1)
        c = p + np.outer(lean * h * t ** curl, e) + np.outer(h * (t - 0.16 * lean * t ** 3), (0, 0, 1))
        wd = w * np.array([0.7, 1.0, 0.95, 0.75, 0.45, 0.0])[:segs + 1]
        V = np.concatenate([c[:-1] - wd[:-1, None] * s, c[:-1] + wd[:-1, None] * s, c[-1:]])
        F = [(i, segs + i, segs + i + 1, i + 1) for i in range(segs - 1)] + [(segs - 1, 2 * segs - 1, 2 * segs)]
        tt = np.r_[t[:-1], t[:-1], 1.0]
        P.put(V, F, K.to_lin(col) * (0.52 + 0.62 * tt)[:, None], K.unit(0.75 * e + arr(0, 0, 0.9)), np.clip(0.55 - 1.1 * tt, 0, 1), 0.20 * tt ** 1.6 * h / 1.8)
        return c
    for i in range(84):
        a, r = rng.uniform(0, TAU), 0.42 * math.sqrt(rng.random())
        p = arr(r * cos(a) * 1.3, r * sin(a), -0.30)
        blade(p, rng.uniform(1.0, 1.95), a + rng.normal(0, 0.7), rng.uniform(0.12, 0.52), rng.uniform(0.013, 0.022), G[rng.integers(len(G))])
    for i in range(11):
        a, r = rng.uniform(0, TAU), 0.34 * math.sqrt(rng.random())
        h = rng.uniform(1.95, 2.45)
        c = blade(arr(r * cos(a) * 1.3, r * sin(a), -0.30), h, a, rng.uniform(0.08, 0.20), 0.008, "#A9A85E")
        top, d = c[-1], K.unit(c[-1] - c[-2])
        for j in range(22):                                                                    # 芦花：一枝上十几片细穗，往一侧垂
            t = j / 22
            b = rng.uniform(0, TAU)
            e = K.unit(arr(cos(b), sin(b), 0) * 0.5 + arr(cos(a), sin(a), 0) * 0.55 + arr(0, 0, 0.55 - 0.5 * t))
            o = top - d * 0.34 * (1 - t) - d * 0.02
            s = K.unit(np.cross(e, (0.2, 0.3, 1.0))) * 0.017
            L = 0.18 * (1.1 - 0.5 * t)
            V = [o, o + e * L * 0.45 + s, o + e * L - (0, 0, 0.03), o + e * L * 0.45 - s]
            P.put(V, [(0, 1, 2, 3)], K.to_lin(["#E6CB98", "#DDBD8A", "#F0DBB0"][j % 3]) * np.array([[0.8], [1.0], [1.1], [0.95]]), K.unit(arr(-0.5, -0.5, 0.9)), 0.0, 0.22 * h / 1.8)
    ob = P.done("ReedClump", coll)
    ob.location = at
    print("   %-14s %6d 面" % ("ReedClump", K.tris_of(ob)), flush=True)


def stone_bank(coll, at):
    """护岸石：4 m 一段，朝 −Y 迎水，往下斜出去，压顶石略高出岸。两头平齐，沿 X 可接。"""
    rng = np.random.default_rng(46)
    A = Asm()
    top = 0.46
    with A.at(at):
        slope = lambda P, d: np.column_stack([P[:, 0], -np.broadcast_to(d, len(P)) - 0.38 * (top - P[:, 1]), P[:, 1]])
        A.add(K.Piece(slope(arr((-2, -1.2), (2, -1.2), (2, top), (-2, top)).reshape(4, 2), np.zeros(4)), [(0, 1, 2, 3)]).box_uv(), "#7E7A6C", "stone")
        SH.stones(A, rng, SH.rubble(rng, -2.0, 2.0, -1.2, top - 0.02, (0.56, 0.36), big=0.16), place=slope, warm=0.42, dark=0.10, depth=0.13, bevel=0.05, tilt=0.12, moss=lambda u, v: max(0.0, 0.75 - abs(v + 0.02) * 2.2), lean=True)
        e = np.linspace(-2, 2, 7)
        e[1:-1] += rng.normal(0, 0.10, 5)
        for a, b in zip(e[:-1], e[1:]):                                                        # 压顶石
            q = K.stone(rng, b - a + 0.01, rng.uniform(0.50, 0.62), rng.uniform(0.24, 0.32), n=3, corner=0.34, rough=0.035, cuts=1, skew=0.03)
            q.V[:, 0] = np.clip(q.V[:, 0], -(b - a) / 2, (b - a) / 2)
            A.add(q.move((a + b) / 2, 0.22 + rng.normal(0, 0.03), top - 0.02), SH.stone_hex(rng, a, 0.3, 0.45), "stone", True)
        solid(A, "StoneBank_0", coll, (0, 0.20, -0.30), (4.0, 0.62, 1.75))
        deck(A, "StoneBank_0", coll, [[(-2, -0.08, 0.57), (2, -0.08, 0.57)], [(-2, 0.52, 0.57), (2, 0.52, 0.57)]])
    A.put("StoneBank", coll, at, floor=False)


def lakeside(coll):
    jetty(coll, (0, 0, 0))
    swan_boat(coll, (5, -4, 0))
    row_boat(coll, (9, -4, 0))
    lake_hut(coll, (6, 6, 0))
    reed_clump(coll, (12.5, -3, 0))
    stone_bank(coll, (13, 3, 0))


# ============================================================================ 入口
PACKS = {"pagoda": 140000, "pagoda_far": 1500, "pagoda_ground": 150000, "shrine": 0, "lakeside": 0}


def main():
    global M
    names = K.argv() or ["pagoda", "pagoda_ground", "shrine", "lakeside"]
    if "pagoda" in names and "pagoda_far" not in names:
        names.insert(names.index("pagoda") + 1, "pagoda_far")
    K.stage(floor="grass" if SHOT else None)
    M = SH.M = Mats()
    for n in names:
        coll = K.ensure_coll("AST_M5_" + n)
        globals()[n](coll)
        st = X.export(n, coll)
        print("【%s】三角 %d%s，bin %.2f MB" % (n, st["tris"], " / %d" % PACKS[n] if PACKS[n] else "", st["bytes"] / 1e6), flush=True)
        if PACKS[n] and st["tris"] > PACKS[n]:
            raise SystemExit("面数超了")
        if SHOT:
            shots(n, coll)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


def shots(n, coll):
    """检查图：同一套光。pagoda 有一张按 F01 的机位摆。"""
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    ground = bpy.data.objects.get("STAGE_Floor")
    if ground and n == "lakeside":                                                 # 湖岸件：台子换成一片水，岸沉在水面下
        me = bpy.data.meshes.new("STAGE_Water")
        me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 2.6, 0), (-60, 2.6, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(K.mat_flat("MAT_STAGE_Water", "#5FA9CB"))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("STAGE_Water", me))
        ground.location = (0, 0, -0.01)
    only = os.environ.get("M5_VIEWS", "").split(",") if os.environ.get("M5_VIEWS") else None
    for name, eye, look, lens, res in VIEWS.get(n, []):
        if only is None or name in only:
            K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, name)), eye, look, lens, res)


VIEWS = {
    "pagoda": [("f01", (-9.6, -17.5, 10.6), (-3.6, 0, 11.4), 30, (1000, 1200)), ("full", (-17, -30, 7.5), (0, 0, 9.6), 38, (1000, 1200)), ("corner", (-8.5, -11.5, 12.6), (-3.0, -2.2, 12.2), 50, (1400, 1000)),
               ("vent", (-4.2, -13.5, 12.6), (-0.6, 0, 13.0), 60, (1300, 900)), ("eye", (-5.5, -13.5, 1.7), (0, 0, 4.6), 24, (1200, 1000)), ("base", (3.0, -10.5, 2.2), (0.4, -3.5, 2.2), 32, (1400, 900)), ("spire", (-3.5, -6.0, 17.6), (0, 0, 16.9), 40, (900, 1200)), ("under", (-5.6, -6.4, 1.6), (-2.8, -3.0, 3.6), 24, (1400, 1000))],
    "shrine": [("torii", (-3.2, -9.0, 1.7), (0, 0, 2.7), 30, (1200, 1000)), ("haiden", (-5.8, 2.6, 2.4), (0.0, 12.0, 2.1), 34, (1400, 1000)), ("haiden_side", (8.0, 20.0, 5.0), (0.0, 12.4, 2.0), 38, (1400, 1000)), ("steps", (4.6, -4.6, 2.6), (10.8, 1.2, 0.7), 34, (1400, 900)),
               ("lantern", (14.0, -2.6, 1.7), (16, 0, 1.15), 40, (900, 1100)), ("temizuya", (6.3, 8.0, 2.0), (9, 12, 1.2), 38, (1200, 1000)), ("small", (13.6, 8.0, 1.9), (16.3, 12.0, 0.5), 38, (1300, 800)), ("komainu", (21.2, -4.4, 1.6), (22.4, 0, 1.0), 34, (1400, 900)), ("koma1", (22.8, -2.0, 1.55), (24.2, 0, 1.25), 45, (1000, 1000))],
    "lakeside": [("jetty", (-6.5, -13.0, 3.2), (0.4, -7.5, 0.2), 30, (1400, 900)), ("swan", (2.6, -7.8, 1.7), (5, -4, 0.85), 40, (1200, 1000)), ("swan_back", (7.6, -1.0, 2.4), (5, -4, 0.7), 40, (1200, 1000)), ("row", (7.0, -7.0, 2.0), (9, -4, 0.2), 38, (1300, 900)),
                 ("hut", (2.4, -2.8, 2.0), (6.0, 6.0, 1.8), 34, (1400, 1000)), ("hut_back", (12.4, 13.0, 4.2), (6, 6, 1.6), 38, (1300, 900)), ("reed", (10.6, -7.5, 1.6), (12.5, -3, 0.9), 40, (1000, 1000)), ("bank", (10.8, -1.6, 1.9), (13, 3, 0.0), 38, (1300, 800))],
    "pagoda_ground": [("front", (2.0, -30.0, 3.4), (4.0, 2.0, 2.2), 26, (1600, 900)), ("park", (-16.0, -84.0, 6.0), (0, -70, 0), 28, (1600, 900)), ("gate", (2.2, -12.6, 1.6), (0, -6, 1.0), 30, (1400, 900)), ("climb", (38.0, -4.0, 6.0), (22.0, 12.0, 3.4), 28, (1600, 900)), ("deck", (30.0, 24.0, 11.2), (10.0, 12.0, 7.6), 28, (1600, 900)),
                      ("board", (3.6, 16.6, 9.2), (1.8, 13.4, 8.3), 35, (1200, 900))],
    "pagoda_far": [("full", (-17, -30, 7.5), (0, 0, 9.6), 38, (1000, 1200)), ("dist", (-70, -120, 22), (0, 0, 9.0), 50, (1200, 800))],
}

if __name__ == "__main__":
    main()
