"""《风过青湾》M6 水里的东西：鱼、珊瑚、水草 sealife；冲浪和浮潜用具 surf。

    Blender -b --factory-startup --python-exit-code 1 --python m6_sealife.py -- sealife surf
M6_SHOT=<目录> 顺手出检查图；M6_ONLY=Carp,Trout 只建这几件（不导出）；M4_REPAINT=<贴图名> 重画贴图。

约定：Z 朝上、米，正面和鱼头朝 -Y。sealife 每件只有一种材质 MAT_M6_Life（近中性笔触 × 顶点色），页面按物体名取出来做实例。
花纹全在顶点色里：Skin 先按面取色块、再按点取渐变，色块交界处的顶点各留一份颜色，边缘才利落；形状不顺着网格的花纹用 cut 沿等值线切开。
鱼：原点在身体中心，t 从吻端 0 到尾柄 1，h 从背 0 到腹 1，左右对称。珊瑚、水草、礁石：原点在底部，往下埋一截。
sway = 该点摆动量（米）。Turtle 的前肢单独成件，属性 of="Turtle"，原点在肩。Mask 的原点是主角 head 骨，FinL / FinR 是 foot.L / foot.R 骨。
"""
import importlib.util
import json
import math
import os
import sys
import zlib
from types import SimpleNamespace as NS

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, PG, X = K.load("m5_town"), K.load("m5_pagoda"), K.load("m4_export")

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit, hexc, spline = math.pi, math.cos, math.sin, K.TAU, T.A3, K.unit, K.srgb, PG.spline
SHOT, ONLY = os.environ.get("M6_SHOT", ""), [q for q in os.environ.get("M6_ONLY", "").split(",") if q]


# ============================================================================ 贴图与材质
def tex_life():
    """水里全部生物共用：一格 1 m，近中性的软笔触，很淡，颜色交给顶点色。"""
    def paint():
        p, t = K.Painter("TEX_M6_Life", 512, 1.0, "#E9E5DC", seed=601), ["#EDE9E0", "#E9E5DC", "#E2DED5", "#EAE4D9", "#E3E3DE"]
        p.strokes(70, (.30, .80), (.12, .30), t, ang=(0, .25), brush="wash", alpha=.9, brk=(.35, .65))
        p.strokes(170, (.15, .50), (.030, .080), t, ang=(0, .12), brush="flat", grain=.03, jit=.010, brk=(.30, .70))
        p.strokes(36, (.10, .34), (.008, .020), ["#F2EEE6", "#F0EDE6"], ang=(0, .10), brush="leaf", brk=(.6, .8))
        p.strokes(30, (.08, .28), (.006, .016), ["#D5D1C8", "#D8D3C8"], ang=(0, .12), brush="leaf", brk=(.2, .4))
        return p.render()
    return K.tex("TEX_M6_Life", paint)


def mats():
    M = T.M = T.Mats()
    c, b = tex_life()
    M.put("life", K.mat_paint("MAT_M6_Life", c, b, 1.0), K.mean_hex(c))


# ============================================================================ 一张皮：切花纹、取色块
def mix(a, b, t):
    t = np.clip(np.asarray(t, float), 0, 1)[..., None]
    return hexc(a) * (1 - t) + hexc(b) * t


def pick(cond, a, b):
    return np.where(np.asarray(cond)[..., None], hexc(a), hexc(b))


def flat(col):
    return lambda c, m: np.broadcast_to(hexc(col), (len(c.x), 3))


class Skin:
    """顶点表 D 的列：位置 3、法线 3、其余逐点参数。切面、内缩时所有列一起插值。"""

    def __init__(self, p, nrm=None, **q):
        V, self.F = np.asarray(p.V, float), [tuple(f) for f in p.F]
        self.tag, self.k = np.zeros(len(self.F)), dict(x=0, y=1, z=2, nz=5)
        self.auto = nrm is None
        if nrm is None:
            nrm = np.zeros_like(V)
            for f in self.F:
                g = V[list(f)]
                nrm[list(f)] += np.cross(g, np.roll(g, -1, 0)).sum(0) * (1e-3 if len(f) > 4 else 1)      # 封口面不拉偏边上的法线
        self.D = np.column_stack([V, unit(nrm)])
        for n, v in q.items():
            self.put(n, v)

    def put(self, n, v):
        """新增一列；v 是数组或 fn(参数) → 数组。"""
        v = v(self.at()) if callable(v) else v
        self.k[n] = self.D.shape[1]
        self.D = np.column_stack([self.D, np.broadcast_to(np.asarray(v, float), (len(self.D),))])
        return self

    def at(self, D=None, **more):
        D = self.D if D is None else D
        return NS(**{n: D[:, j] for n, j in self.k.items()}, **more)

    def mean(self):
        return self.at(np.array([self.D[list(f)].mean(0) for f in self.F]), tag=self.tag)

    def cut(self, n, *levels, snap=0.12):
        """沿 n = level 的等值线把面切开。离顶点太近的交点并到顶点上，不留细碎的三角。"""
        j = self.k[n]
        for lv in levels:
            d = self.D[:, j] - lv
            s = np.sign(d)
            for f in self.F:
                for a, b in zip(f, f[1:] + f[:1]):
                    if d[a] * d[b] < 0:
                        t = d[a] / (d[a] - d[b])
                        s[a if t < snap else b] *= 0 if t < snap or t > 1 - snap else 1
            self.D[s == 0, j] = lv
            F, tag, new, mid = [], [], [], {}
            for f0, g in zip(self.F, self.tag):
                q = [s[a] for a in f0 if s[a]]
                many = sum(x * y < 0 for x, y in zip(q, q[1:] + q[:1])) > 2
                for f in ([(f0[0], f0[i], f0[i + 1]) for i in range(1, len(f0) - 1)] if many else [f0]):
                    up, lo = [], []
                    for a, b in zip(f, f[1:] + f[:1]):
                        up += [a] if s[a] >= 0 else []
                        lo += [a] if s[a] <= 0 else []
                        if s[a] * s[b] < 0:
                            e = (min(a, b), max(a, b))
                            if e not in mid:
                                t = d[e[0]] / (d[e[0]] - d[e[1]])
                                mid[e] = len(self.D) + len(new)
                                new.append(self.D[e[0]] * (1 - t) + self.D[e[1]] * t)
                            up.append(mid[e])
                            lo.append(mid[e])
                    hit = [q for q, w in ((up, 1), (lo, -1)) if len(q) > 2 and any(s[i] == w for i in q if i < len(s))] or [list(f)]
                    F += [tuple(q) for q in hit]
                    tag += [g] * len(hit)
            self.F, self.tag = F, np.array(tag)
            self.D = np.vstack([self.D] + new) if new else self.D
        return self

    def inset(self, sel, k=0.8, lift=0.0, tag=1):
        """选中的面各缩进一圈，里面的面记 tag：龟甲、鳞片这类一格一格带缝的花纹。"""
        on = sel(self.mean())
        F, tg, new, n = [], [], [], len(self.D)
        for f, g, o in zip(self.F, self.tag, on):
            if not o:
                F.append(f)
                tg.append(g)
                continue
            q = self.D[list(f)]
            q = q.mean(0) + (q - q.mean(0)) * k
            q[:, :3] += lift * unit(q[:, 3:6])
            i = list(range(n, n + len(f)))
            n += len(f)
            new.append(q)
            r = len(f)
            F += [(f[a], f[(a + 1) % r], i[(a + 1) % r], i[a]) for a in range(r)] + [tuple(i)]
            tg += [g] * r + [tag]
        self.F, self.tag, self.D = F, np.array(tg), np.vstack([self.D] + new)
        return self

    def paint(self, fn):
        """fn(c, m) → 逐角 sRGB：c 是角点参数（画渐变），m 是该角所在面的平均参数（定色块）。"""
        n = np.array([len(f) for f in self.F])
        i, fi = np.array([a for f in self.F for a in f]), np.repeat(np.arange(len(n)), n)
        m = self.mean()
        rgb = np.clip(fn(self.at(self.D[i]), NS(**{q: v[fi] for q, v in vars(m).items()})), 0, 1)
        nr = self.D[i, 3:6]
        if self.auto:                                                         # 薄边、封口：平均出来的法线背着这一面，就用面自己的
            g = unit(np.array([np.cross(self.D[list(f), :3], np.roll(self.D[list(f), :3], -1, 0)).sum(0) for f in self.F]))[fi]
            nr = np.where((nr * g).sum(1, keepdims=True) < .2, g, nr)
        key = np.column_stack([i, np.round(rgb * 1023).astype(int), np.round(nr * 99).astype(int)])
        _, sel, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        at = np.r_[0, np.cumsum(n)]
        inv = inv.ravel()
        q = self.D[i[sel]]
        return K.Piece(q[:, :3], [tuple(inv[a:b]) for a, b in zip(at[:-1], at[1:])]), rgb[sel], nr[sel], q[:, self.k["sway"]] if "sway" in self.k else 0.0


class Asm(T.Asm):
    """在 m5_town 的装配器上加：整张皮上色、无缝 UV、遮蔽按位置取平均（色块交界的重合点深浅一致）。"""

    def __init__(self, name, uv=1.0):
        super().__init__(name, zlib.crc32(name.encode()) % 9973)
        self.uvk = uv                                                          # 贴图放大多少倍：13 厘米的小鱼也要看得到笔触

    def skin(self, s, fn, mat="life", occ=0.8, smooth=True, box=False):
        p, rgb, n, sw = s.paint(fn)
        V = p.V * self.uvk
        uv = np.stack([V[:, 1] + .37 * V[:, 0], V[:, 2] + .61 * V[:, 0]], 1) + self.rng.uniform(0, 1, 2)
        p.uv = p.box_uv(self.rng).uv * self.uvk if box else uv[[i for f in p.F for i in f]]
        return self.put(p, mat, "#FFFFFF", 0, k=K.to_lin(rgb), smooth=smooth, nrm=n if smooth else None, sway=sw, occ=occ)

    def out(self, coll, at=(0, 0, 0), occ=0.0, floor=False, **props):
        ob = self.done(coll, at, None, occ=0)
        me = ob.data
        if occ:
            K.bake_occ(ob, dist=occ, rays=40, floor=floor)
            v, P = np.empty(len(me.vertices), np.float32), np.empty(len(me.vertices) * 3, np.float32)
            me.attributes["occ"].data.foreach_get("value", v)
            me.vertices.foreach_get("co", P)
            _, inv = np.unique(np.round(P.reshape(-1, 3), 5), axis=0, return_inverse=True)
            inv = inv.ravel()
            v = (np.bincount(inv, v) / np.bincount(inv))[inv] * np.concatenate(self.og)
            me.attributes["occ"].data.foreach_set("value", v.astype(np.float32))
        for k, q in props.items():
            ob[k] = q
        d = np.array(ob.dimensions)
        print("   %-11s %5d 面  %.2f × %.2f × %.2f m" % (self.name, K.tris_of(ob), *d), flush=True)
        return ob

    # ------------------------------------------------------------------------ 薄片与小件
    def fin(self, root, tip, fn, rows=(0, 1), thick=0.0, bend=None, **q):
        """一片鳍：root、tip 各 n 点，u 为第几根鳍条、v 从根到梢。两面各一张，靠根处略厚。"""
        root, tip = np.asarray(root, float), np.asarray(tip, float)
        n, r = len(root), len(rows)
        nn = unit(np.cross(tip.mean(0) - root.mean(0), root[-1] - root[0]))
        P = np.array([root + (tip - root) * v + (0 if bend is None else np.outer(np.broadcast_to(bend, (n,)), nn) * v * v) for v in rows])
        V, F, N, u, v = [], [], [], [], []
        for sd in (1, -1):
            o = len(V) * n * r
            V.append(P + sd * nn * thick * (1 - np.asarray(rows))[:, None, None])
            F += [f if sd > 0 else f[::-1] for i in range(r - 1) for j in range(n - 1) for f in [tuple(o + i * n + j + d for d in (0, n, n + 1, 1))]]
            N.append(np.tile(nn * sd, (n * r, 1)))
            u.append(np.tile(np.arange(n), r))
            v.append(np.repeat(rows, n))
        V = np.concatenate([q_.reshape(-1, 3) for q_ in V])
        a, b, c = V[list(F[0])][:3]
        if np.dot(np.cross(b - a, c - a), nn) < 0:
            F = [f[::-1] for f in F]
        return self.skin(Skin(K.Piece(V, F), np.concatenate(N), u=np.concatenate(u), v=np.concatenate(v), **q), fn)

    def ball_eye(self, p, n, r, iris="#F2D24B", pupil="#20242B", sides=8, rim=None, spark=True):
        """眼睛：一圈虹膜、一块瞳仁、一点高光，略微鼓出来。"""
        R = K.frame(n)
        t = np.arange(sides) * TAU / sides + pi / sides
        ring = lambda q, h: np.stack([np.full(sides, h * r), q * r * np.cos(t), q * r * np.sin(t)], 1)
        V = np.concatenate([ring(1.0, -.12), ring(.62, .30)]) @ R.T + p
        F = [(j, (j + 1) % sides, sides + (j + 1) % sides, sides + j) for j in range(sides)] + [tuple(range(sides, 2 * sides))]
        N = np.concatenate([ring(1.0, .5), ring(.3, 1.0)]) @ R.T
        self.skin(Skin(K.Piece(V, F), N, i=np.repeat([0, 1], sides)), lambda c, m: pick(m.i > .9, pupil, mix(rim or iris, iris, c.i)), occ=.2)
        if spark:
            up = A3(0, 0, 1) - n * n[2]
            fw = A3(0, -1, 0) - n * -n[1]
            c = p + n * r * .36 + (unit(up) * .26 + unit(fw) * .20) * r
            q = [c + (unit(fw) * a + unit(up) * b) * r * .21 for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))]
            f = (0, 1, 2, 3) if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) > 0 else (3, 2, 1, 0)
            self.skin(Skin(K.Piece(q, [f]), np.tile(n, (4, 1))), flat("#FFFFFF"), occ=0)


def finc(root, tip, edge=None, ev=0.75, ray=0.06):
    """鳍的颜色：根到梢渐变，鳍条一格深一格浅，可带一道利落的边。"""
    def fn(c, m):
        q = mix(root, tip, c.v) * (1 + ray * (np.floor(m.u) % 2 * 2 - 1))[:, None]
        return q if edge is None else pick(m.v > ev, edge, q)
    return fn


# ============================================================================ 鱼
class Fish(Asm):
    """top / bot / wid：[(t, 值)]，背线、腹线、半宽，单位都是全长。end 是身体占全长多少，其余是尾鳍。"""

    def __init__(self, name, L, end, top, bot, wid, sq=0.80):
        super().__init__(name, 0.75 / L)
        self.size, self.end, self.pf, self.sq = L, end, [np.array(q, float).T for q in (top, bot, wid)], sq

    def on(self, t, h, s=1.0, off=0.0):
        """身体表面上的点；off 沿法线往外多少米。"""
        t, h, s = np.broadcast_arrays(np.asarray(t, float), np.asarray(h, float), np.asarray(s, float))
        zt, zb, w = (spline(np.clip(t, 0, 1), *q) for q in self.pf)
        zt, w = np.maximum(zt, zb + .004), np.maximum(w, .004)
        c, zm = np.cos(pi * h), (zt + zb) / 2
        P = np.stack([s * w * np.abs(np.sin(pi * h)) ** self.sq, -.5 + self.end * t, zm + (zt - zm) * c], -1) * self.size
        return P + self.nrm(t, h, s) * off if np.any(off) else P

    def nrm(self, t, h, s=1.0):
        e = 0.01
        a = self.on(np.minimum(t + e, 1), h, s) - self.on(np.maximum(np.asarray(t) - e, 0), h, s)
        b = self.on(t, np.minimum(np.asarray(h) + e, 1), s) - self.on(t, np.maximum(np.asarray(h) - e, 0), s)
        n = np.cross(a, b)
        c = self.on(t, h, s) - A3(0, 0, 0)
        c[..., 1] = 0
        return unit(n * np.where((n * c).sum(-1, keepdims=True) < 0, -1, 1))

    def body(self, ts, hs, fn, bow=None, prep=None, dh=None):
        """ts 各圈位置、hs 从背到腹的分格。bow(t, h) 让这一圈前后弯，色带才是弧形；dh(圈号, h) 上下错动，横带的边成锯齿。"""
        ts, hs = np.asarray(ts, float), np.asarray(hs, float)
        h, s = np.r_[hs, hs[-2:0:-1]], np.r_[np.ones(len(hs)), -np.ones(len(hs) - 2)]
        s[[0, len(hs) - 1]] = 0
        tt, hh = np.repeat(ts, len(h)), np.tile(h, len(ts))
        ss = np.tile(np.where(s == 0, 1, s), len(ts))
        ii = np.repeat(np.arange(len(ts)), len(h))
        P = self.on(tt + (0 if bow is None else bow(tt, hh)), hh + (0 if dh is None else dh(ii, hh)), ss)
        P[tt > .999, 1] += .035 * self.size * np.sin(pi * hh[tt > .999]) ** .7                  # 尾柄末端圆出去一点，盖住尾鳍根
        sk = Skin(PG.loft(P.reshape(len(ts), len(h), 3)), t=tt, h=hh, i=ii)
        if prep:
            prep(sk)
        return self.skin(sk, fn)

    def eye(self, t, h, r, iris="#F2D24B", rim=None, sides=8, spark=True, **kw):
        for s in (1, -1):
            n = unit(self.nrm(t, h, s) * .5 + A3(s, 0, 0) * .5)
            self.ball_eye(self.on(t, h, s), n, r * self.size, iris, sides=sides, rim=rim, spark=spark, **kw)

    def line(self, pts, w, col, off=0.004):
        """贴着身体的一道细笔：鳃盖、嘴、唇。"""
        pts = np.asarray(pts, float)
        for s in (1, -1):
            P, n = self.on(pts[:, 0], pts[:, 1], s, off * self.size), self.nrm(pts[:, 0], pts[:, 1], s)
            sd = unit(np.cross(n, np.gradient(P, axis=0))) * (w * self.size / 2 * np.sin(np.linspace(.25, pi - .25, len(P))))[:, None]
            k = len(P)
            F = [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)]
            V = np.concatenate([P - sd, P + sd])
            if np.dot(np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]]), n[0]) < 0:
                F = [f[::-1] for f in F]
            self.skin(Skin(K.Piece(V, F), np.concatenate([n, n])), flat(col))

    def dots(self, pts, col, n=5, off=0.002, sides=(1, -1), ph=None, tall=1.0):
        """斑点：[(t, h, 半径/全长)]。ph 固定朝向，tall 上下拉长：三角、菱形就成了鳞片的笔触。"""
        a = np.arange(n) * TAU / n
        for s in sides:
            V, F, N = [], [], []
            for t, h, r in pts:
                hz = np.linalg.norm(self.on(t, h + .05, s) - self.on(t, h - .05, s)) / .1 / self.size
                g = a + (t * 40 if ph is None else ph)
                q = np.stack([t + r / self.end * np.cos(g), h + r / hz * tall * np.sin(g)], 1)
                P, m = self.on(q[:, 0], q[:, 1], s, off * self.size), self.nrm(t, h, s)
                f = [len(V) * n + i for i in range(n)]
                F.append(tuple(f if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), m) > 0 else f[::-1]))
                V.append(P)
                N.append(np.tile(m, (n, 1)))
            self.skin(Skin(K.Piece(np.concatenate(V), F), np.concatenate(N)), flat(col))

    def crest(self, t0, t1, prof, fn, n=7, down=False, rows=(0, 1), spike=0.0):
        """背鳍（down 为臀鳍）：prof = [(0..1, 高, 往后斜)]，spike 让单数鳍条矮一截，成锯齿。"""
        u, pr = np.linspace(0, 1, n), np.array(prof, float).T
        sg = -1 if down else 1
        root = self.on(t0 + (t1 - t0) * u, 1.0 if down else 0.0)
        root[:, 0] = 0
        h = spline(u, pr[0], pr[1]) * (1 - spike * (np.arange(n) % 2))
        tip = root + np.stack([0 * u, spline(u, pr[0], pr[2]), sg * h], 1) * self.size
        root[:, 2] -= sg * .012 * self.size
        return self.fin(root, tip, fn, rows, .006 * self.size)

    def tail(self, prof, fn, n=7, rows=(0, 1), bend=None):
        """尾鳍：prof = [(0..1 从上到下, y 伸出, z)]，单位全长。"""
        u, pr = np.linspace(0, 1, n), np.array(prof, float).T
        a, b = self.on(1.0, 0.0), self.on(1.0, 1.0)
        root = a + (b - a) * u[:, None] - (0, .02 * self.size, 0)
        root[:, 0] = 0
        y0 = -.5 + self.end
        tip = np.stack([0 * u, y0 + spline(u, pr[0], pr[1]), spline(u, pr[0], pr[2])], 1) * self.size
        return self.fin(root, tip, fn, rows, .006 * self.size)

    def pair(self, t, h, w, prof, fn, out=0.6, n=4, rows=(0, 1), slant=0.5):
        """胸鳍、腹鳍：根部一小段长 w，鳍条按 prof = [(0..1, 角度, 长)] 散开；角度 0 朝后、往下为正。"""
        u, pr = np.linspace(0, 1, n), np.array(prof, float).T
        a, l = spline(u, pr[0], pr[1]), spline(u, pr[0], pr[2]) * self.size
        for s in (1, -1):
            c = self.on(t, h, s, -.004 * self.size)
            root = c + np.outer((u - .5) * w * self.size, unit(A3(0, -slant, -1 + slant * .5)) * [1, -1, 1])
            tip = root + unit(np.stack([np.full(n, s * out), np.cos(a), -np.sin(a)], 1)) * l[:, None]
            self.fin(root, tip, fn, rows, .004 * self.size)


FULL = (0, .13, .27, .41, .57, .73, .88, 1)


def SCALES(t0, t1, n, hs, r=.0135):
    """一排排错开的鳞片笔触。"""
    d = (t1 - t0) / n
    return [(t0 + d * (i + .5 * (k % 2)), h, r * (1 - .35 * i / n)) for k, h in enumerate(hs) for i in range(n)]


def Carp(coll, at):
    """鲤：身子近白，锦鲤、青鲤由页面乘色。"""
    f = Fish("Carp", .70, .79, [(0, .004), (.10, .072), (.28, .138), (.45, .150), (.70, .100), (1, .046)], [(0, -.026), (.10, -.070), (.32, -.122), (.58, -.112), (.84, -.058), (1, -.042)],
             [(0, .022), (.10, .060), (.32, .088), (.60, .070), (.85, .030), (1, .015)])

    def col(c, m):
        q = mix("#FFFDF7", "#F1ECE1", c.h / .5)
        q = pick(m.h < .20, mix("#BDB5A6", "#CBC3B4", c.h / .2), pick(m.h < .34, "#DCD5C7", q))
        return pick(m.h > .8, "#FFFFFF", q)
    f.body((0, .035, .09, .17, .26, .36, .47, .58, .69, .80, .90, 1), FULL, col)
    f.dots(SCALES(.29, .90, 7, (.24, .36, .48, .60)), "#D3CBBC", 3, ph=0, tall=1.5)
    f.crest(.34, .80, [(0, .055, .035), (.14, .105, .075), (.45, .068, .070), (1, .050, .075)], finc("#CFC8BA", "#F4F0E6"), 8)
    f.crest(.80, .92, [(0, .050, .030), (.4, .070, .065), (1, .035, .070)], finc("#DDD6C8", "#FBF8F0"), 4, True)
    f.tail([(0, .200, .125), (.22, .185, .085), (.5, .110, 0), (.78, .185, -.085), (1, .205, -.125)], finc("#D2CBBD", "#F6F2E8"), 8, (0, .5, 1))
    f.pair(.235, .74, .045, [(0, .25, .145), (.5, .62, .150), (1, 1.05, .095)], finc("#E2DCCF", "#FFFDF6"), .75)
    f.pair(.50, .90, .035, [(0, .35, .095), (1, .95, .075)], finc("#E2DCCF", "#FFFDF6"), .45, 3)
    f.eye(.105, .37, .0165, "#D9B24A", "#8C7A55")
    f.line([(.205, .22), (.232, .36), (.236, .52), (.215, .68), (.180, .80)], .011, "#A59C8C")
    f.line([(.004, .55), (.035, .66), (.065, .69)], .010, "#B08A78")
    for s in (1, -1):
        for t, h, l in ((.030, .58, .045), (.062, .66, .060)):
            p = f.on(t, h, s)
            f.skin(Skin(K.tube([p, p + A3(s * .5, .1, -.7) * l * f.size, p + A3(s * .8, .5, -1.0) * l * f.size], [.0045 * f.size, .003 * f.size, .001 * f.size], 3, caps=False)), flat("#CDBFA9"))
    f.out(coll, at)


def Trout(coll, at):
    f = Fish("Trout", .38, .83, [(0, .006), (.08, .050), (.25, .092), (.45, .104), (.70, .078), (1, .042)], [(0, -.016), (.09, -.046), (.38, -.100), (.70, -.074), (1, -.038)], [(0, .014), (.12, .046), (.38, .060), (.70, .044), (1, .014)])

    def col(c, m):
        q = pick(m.h < .19, "#5F7350", pick(m.h < .37, mix("#6E8560", "#9DB08C", (c.h - .19) / .18), pick(m.h < .45, "#D3DCD4", pick(m.h < .56, "#E88E8C", pick(m.h < .80, "#DDE4DF", "#F7F5EC")))))
        return q
    f.body((0, .04, .11, .20, .31, .43, .56, .69, .82, .92, 1), (0, .18, .36, .44, .57, .78, 1), col)
    r = f.rng
    f.dots([(t + r.uniform(-.015, .015), h + r.uniform(-.02, .02), r.uniform(.0060, .0095)) for t, h in ((.20, .20), (.27, .14), (.30, .28), (.36, .18), (.40, .33), (.45, .13), (.47, .25), (.53, .16), (.57, .32), (.61, .13), (.64, .23), (.70, .33), (.72, .14), (.78, .25), (.83, .14), (.86, .32), (.92, .20), (.14, .16))], "#33402F", 5)
    f.crest(.42, .60, [(0, .080, .020), (.35, .100, .060), (1, .045, .070)], finc("#7F9068", "#B9C3A0", ray=.13), 6)
    f.crest(.82, .87, [(0, .030, .030), (1, .012, .045)], finc("#7F9068", "#D98D6E"), 3)
    f.crest(.74, .86, [(0, .070, .030), (.4, .078, .060), (1, .035, .060)], finc("#E7B9A6", "#F6E3D4"), 4, True)
    f.tail([(0, .165, .105), (.25, .150, .060), (.5, .118, 0), (.75, .150, -.060), (1, .165, -.105)], finc("#7F9068", "#C3C9A8", ray=.10), 7)
    f.pair(.225, .74, .03, [(0, .2, .110), (1, .85, .070)], finc("#D9B79C", "#F4DFCB"), .6, 3)
    f.pair(.56, .90, .03, [(0, .3, .080), (1, .9, .055)], finc("#E7B9A6", "#F6E3D4"), .4, 3)
    f.eye(.095, .36, .0165, "#E8CE72", "#8C8A5A")
    f.line([(.185, .20), (.210, .36), (.210, .54), (.185, .72)], .010, "#7D8B78")
    f.line([(.004, .55), (.05, .60), (.105, .62)], .009, "#6E5A52")
    f.out(coll, at)


def Bass(coll, at):
    f = Fish("Bass", .42, .81, [(0, .010), (.10, .070), (.28, .128), (.48, .140), (.75, .092), (1, .050)], [(0, -.038), (.08, -.076), (.28, -.122), (.55, -.122), (.80, -.070), (1, -.046)], [(0, .026), (.10, .062), (.30, .086), (.58, .072), (.84, .034), (1, .016)])

    def col(c, m):
        q = pick(m.h < .22, "#4E6E3A", pick(m.h < .52, mix("#668A45", "#A7BA6C", (c.h - .22) / .2), pick(m.h < .75, mix("#D5DBA4", "#EEEBCB", (c.h - .5) / .25), "#FBF6E6")))
        return pick((m.h > .40) & (m.h < .52) & (m.t > .13), "#33452F", q)
    f.body((0, .04, .10, .16, .23, .30, .37, .44, .51, .58, .65, .72, .80, .90, 1), (0, .13, .27, .40, .52, .73, 1), col, dh=lambda i, h: np.where((h == .40) | (h == .52), (.026 * np.sign(h - .46)) * (i % 2 * 2 - 1) - .012, 0) * (i > 2))
    f.crest(.33, .56, [(0, .035, .030), (.35, .085, .045), (1, .040, .045)], finc("#5D7A40", "#93A864"), 7, spike=.32)
    f.crest(.57, .82, [(0, .070, .025), (.35, .098, .050), (1, .045, .065)], finc("#5D7A40", "#A5B673", ray=.10), 6)
    f.crest(.66, .83, [(0, .055, .030), (.45, .082, .060), (1, .035, .065)], finc("#8A9C5C", "#CBCF96", ray=.08), 5, True)
    f.tail([(0, .175, .105), (.25, .180, .058), (.5, .150, 0), (.75, .180, -.058), (1, .175, -.105)], finc("#5D7A40", "#A5B673", ray=.09), 7)
    f.pair(.29, .66, .045, [(0, .1, .120), (.5, .45, .125), (1, .95, .080)], finc("#A9B56E", "#DDDDAE"), .7)
    f.pair(.34, .90, .035, [(0, .3, .095), (1, .9, .065)], finc("#C9CB92", "#F0EDCB"), .4, 3)
    f.eye(.125, .33, .0180, "#E2A93C", "#7E5A26")
    f.line([(.235, .18), (.268, .34), (.272, .52), (.245, .70)], .012, "#3E5631")
    f.line([(.002, .52), (.07, .60), (.145, .64), (.185, .62)], .014, "#6B4A40")
    f.out(coll, at)


def Smelt(coll, at):
    f = Fish("Smelt", .13, .84, [(0, .004), (.12, .046), (.42, .074), (1, .026)], [(0, -.012), (.12, -.044), (.45, -.076), (1, -.024)], [(0, .012), (.15, .036), (.45, .044), (1, .010)])
    f.body((0, .07, .19, .36, .55, .74, .89, 1), (0, .25, .42, .58, 1), lambda c, m: pick(m.h < .25, "#8FA07E", pick(m.h < .42, "#C6D0BE", pick(m.h < .58, "#F4F8F6", mix("#DCE4E4", "#FBFBF6", (c.h - .58) / .42)))))
    f.crest(.44, .58, [(0, .075, .030), (1, .030, .060)], finc("#D5DACB", "#F1F2EA"), 3)
    f.crest(.84, .89, [(0, .020, .035), (1, .010, .045)], finc("#D5DACB", "#F1F2EA"), 2)
    f.crest(.66, .84, [(0, .055, .030), (1, .020, .045)], finc("#E1E5DD", "#F7F7F2"), 3, True)
    f.tail([(0, .160, .085), (.5, .075, 0), (1, .160, -.085)], finc("#D5DACB", "#F1F2EA"), 5)
    f.pair(.24, .78, .03, [(0, .25, .085), (1, .75, .050)], finc("#E1E5DD", "#F7F7F2"), .5, 2)
    f.eye(.105, .42, .0220, "#F3F1E0", "#9FA79A", sides=6, spark=False)
    f.out(coll, at)


def Damsel(coll, at):
    f = Fish("Damsel", .14, .75, [(0, .000), (.10, .085), (.30, .165), (.52, .178), (.80, .105), (1, .056)], [(0, -.035), (.10, -.092), (.32, -.165), (.55, -.168), (.80, -.100), (1, -.052)], [(0, .022), (.12, .062), (.35, .084), (.65, .062), (1, .014)])

    def prep(s):
        s.put("b", lambda q: q.t + .62 * q.h).cut("b", 1.12)

    def col(c, m):
        q = pick(m.h < .22, "#1B5FC4", mix("#2174DA", "#4FA3EE", (c.h - .2) / .7))
        return pick(m.b > 1.12, mix("#FFC928", "#FFDC5A", c.h), q)
    f.body((0, .05, .12, .21, .32, .43, .55, .67, .79, .90, 1), (0, .16, .32, .48, .64, .82, 1), col, prep=prep)
    f.dots([q for q in SCALES(.35, .88, 5, (.24, .38, .52), .020) if q[0] + .62 * q[1] < 1.05], "#5FB4F2", 3, ph=0, tall=1.5)
    f.crest(.24, .86, [(0, .040, .030), (.3, .082, .045), (.78, .105, .100), (1, .040, .090)], finc("#1B5FC4", "#3F93EA", "#8FD0F6", .7), 9, rows=(0, .82, 1))
    f.crest(.56, .88, [(0, .060, .030), (.5, .115, .080), (1, .040, .085)], finc("#F6C22C", "#FFDF66"), 6, True)
    f.tail([(0, .235, .130), (.25, .215, .072), (.5, .165, 0), (.75, .215, -.072), (1, .235, -.130)], finc("#F8BE22", "#FFDD5C"), 7)
    f.pair(.31, .60, .06, [(0, .0, .150), (.5, .45, .160), (1, 1.0, .100)], finc("#4C9CE8", "#A9D8F4"), .7)
    f.pair(.38, .92, .04, [(0, .4, .150), (1, .95, .090)], finc("#3B8BE2", "#FFDC5A"), .35, 3)
    f.eye(.135, .36, .0290, "#BFE4F7", "#1B4E9E")
    f.line([(.250, .18), (.285, .36), (.285, .56), (.250, .74)], .016, "#174FA6")
    f.line([(.004, .58), (.045, .64)], .014, "#123E86")
    f.out(coll, at)


def Clown(coll, at):
    f = Fish("Clown", .13, .77, [(0, .010), (.10, .100), (.30, .165), (.52, .168), (.80, .098), (1, .066)], [(0, -.040), (.10, -.100), (.32, -.158), (.55, -.160), (.80, -.098), (1, -.062)], [(0, .032), (.12, .076), (.35, .096), (.65, .070), (1, .018)])
    B = ((.265, .365), (.555, .665), (.905, .965))
    e = .024

    def bow(t, h):
        k = np.sin(pi * h)
        return k * (.035 * np.exp(-((t - .31) / .10) ** 2) - .060 * np.exp(-((t - .60) / .12) ** 2))

    def col(c, m):
        q = mix("#EE6A1E", "#FB9A3C", c.h * 1.1)
        for a, b in B:
            q = pick((m.t > a - e) & (m.t < b + e), pick((m.t > a) & (m.t < b), "#FFFBF0", "#2A2227"), q)
        return q
    f.body((0, .05, .13, .19, .241, .265, .365, .389, .46, .531, .555, .665, .689, .79, .881, .905, .965, 1), (0, .18, .36, .52, .70, 1), col, bow)
    fc = finc("#EE6A1E", "#FB9A3C", "#2A2227", .7)
    f.crest(.24, .86, [(0, .040, .030), (.28, .085, .045), (.52, .060, .060), (.78, .110, .100), (1, .050, .095)], fc, 9, rows=(0, .80, 1))
    f.crest(.60, .86, [(0, .050, .035), (.55, .105, .085), (1, .050, .095)], fc, 5, True, (0, .80, 1))
    f.tail([(0, .165, .098), (.25, .215, .062), (.5, .225, 0), (.75, .215, -.062), (1, .165, -.098)], fc, 7, (0, .82, 1))
    f.pair(.42, .60, .07, [(0, -.25, .165), (.35, .20, .185), (.7, .62, .175), (1, 1.05, .130)], fc, .75, 5, (0, .80, 1))
    f.pair(.36, .93, .05, [(0, .35, .150), (1, .95, .110)], fc, .35, 3, (0, .80, 1))
    f.eye(.150, .34, .0290, "#F6A040", "#7A3414")
    f.line([(.006, .56), (.05, .64), (.09, .65)], .016, "#8A3413")
    f.out(coll, at)


def Butterfly(coll, at):
    f = Fish("Butterfly", .22, .80, [(0, -.018), (.08, .012), (.20, .110), (.38, .232), (.58, .262), (.80, .165), (.93, .068), (1, .052)], [(0, -.044), (.08, -.066), (.20, -.130), (.40, -.226), (.60, -.246), (.80, -.158), (.93, -.066), (1, -.050)],
             [(0, .012), (.10, .032), (.28, .056), (.55, .058), (.82, .032), (1, .013)])

    def prep(s):
        s.put("b", lambda q: q.t - .30 * (q.h - .5)).cut("b", .46)

    def col(c, m):
        q = pick(m.b > .46, mix("#FFC72E", "#FFDC62", c.h), mix("#FFF7E4", "#FFFFFF", c.h))
        q = pick((m.t > .135) & (m.t < .215), "#262329", q)
        return pick((m.t > .915) & (m.t < .955), "#262329", pick(m.t > .955, "#FFF3D2", q))
    f.body((0, .04, .085, .135, .215, .29, .38, .48, .59, .70, .81, .915, .955, 1), (0, .16, .34, .50, .66, .84, 1), col, lambda t, h: .05 * np.sin(pi * h) * np.exp(-((t - .17) / .07) ** 2) * -1, prep)
    f.crest(.27, .92, [(0, .045, .010), (.3, .080, .045), (.75, .100, .085), (1, .020, .055)], finc("#FFC72E", "#FFD95C", "#262329", .7), 10, rows=(0, .80, 1))
    f.crest(.56, .92, [(0, .040, .010), (.5, .095, .070), (1, .020, .055)], finc("#FFC72E", "#FFD95C", "#262329", .7), 7, True, (0, .80, 1))
    f.tail([(0, .170, .098), (.3, .185, .050), (.5, .185, 0), (.7, .185, -.050), (1, .170, -.098)], finc("#FFD95C", "#FFF3D2", "#262329", .55), 6)
    f.pair(.36, .60, .05, [(0, .0, .125), (.5, .45, .130), (1, 1.0, .080)], finc("#FFE9AE", "#FFF9E6"), .7)
    f.pair(.38, .94, .04, [(0, .5, .120), (1, 1.0, .080)], finc("#FFF3D2", "#FFFFFF"), .25, 3)
    f.eye(.172, .40, .0195, "#F8E7B0", "#55505A")
    for k in range(5):
        x = .35 + k * .095
        f.line([(x, .20 + .02 * k), (x + .055, .40), (x + .035, .58), (x - .03, .76 - .02 * k)], .0085, "#C98A2A" if k > 1 else "#B9A98C")
    f.out(coll, at)


def Bream(coll, at):
    f = Fish("Bream", .55, .79, [(0, -.010), (.08, .082), (.20, .164), (.36, .192), (.62, .145), (.86, .066), (1, .042)], [(0, -.046), (.08, -.090), (.28, -.146), (.55, -.138), (.80, -.076), (1, -.040)], [(0, .022), (.10, .060), (.30, .086), (.60, .064), (.86, .026), (1, .014)])

    def col(c, m):
        return pick(m.h < .20, "#C93F3C", pick(m.h < .60, mix("#DC5650", "#F2998A", (c.h - .2) / .4), mix("#F7C4B5", "#FFF1E6", (c.h - .6) / .3)))
    f.body((0, .035, .09, .16, .25, .35, .46, .57, .68, .79, .90, 1), FULL, col)
    r = f.rng
    f.dots([(t + r.uniform(-.012, .012), h + r.uniform(-.015, .015), r.uniform(.0060, .0085)) for t, h in ((.29, .16), (.31, .30), (.37, .22), (.40, .38), (.44, .14), (.47, .30), (.53, .22), (.55, .40), (.60, .15), (.63, .31), (.69, .22), (.72, .38), (.78, .17), (.81, .32))], "#55C3E8", 5)
    f.dots([(.150, .265, .017)], "#6FB7DC", 6)
    f.crest(.24, .84, [(0, .060, .015), (.18, .098, .040), (.6, .075, .050), (1, .040, .065)], finc("#D34C48", "#F2A08F"), 11, spike=.30)
    f.crest(.62, .83, [(0, .055, .020), (.3, .070, .045), (1, .035, .060)], finc("#E98476", "#FAD3C6"), 5, True, spike=.2)
    f.tail([(0, .210, .155), (.24, .150, .086), (.5, .095, 0), (.76, .150, -.086), (1, .210, -.155)], finc("#D34C48", "#EE8478", "#A92F33", .8), 8, (0, .90, 1))
    f.pair(.275, .66, .04, [(0, .22, .220), (.45, .50, .160), (1, .95, .070)], finc("#EE9084", "#FBD6CB"), .55)
    f.pair(.33, .92, .035, [(0, .35, .125), (1, .9, .075)], finc("#EE9084", "#FBD6CB"), .35, 3)
    f.eye(.148, .345, .0215, "#F3CF5A", "#9C3A34")
    f.line([(.235, .20), (.268, .36), (.268, .54), (.232, .74)], .012, "#A8322F")
    f.line([(.004, .56), (.04, .66), (.085, .68)], .012, "#8E3A35")
    f.out(coll, at)


def Mackerel(coll, at):
    f = Fish("Mackerel", .34, .84, [(0, .002), (.12, .052), (.40, .086), (.72, .054), (1, .013)], [(0, -.010), (.12, -.052), (.42, -.088), (.72, -.052), (1, -.013)], [(0, .010), (.14, .042), (.42, .060), (.74, .036), (1, .010)])
    f.body((0, .055, .145, .235, .31, .385, .46, .535, .61, .685, .76, .86, 1), (0, .20, .42, .60, 1), lambda c, m: pick(m.h < .42, pick((np.floor(m.i) % 2 == 1) & (m.i > 2) & (m.i < 11.6), "#1F4E5E", pick(m.h < .2, "#3E8E8C", "#5FAFA4")), pick(m.h < .6, "#D6E6E2", mix("#EEF3EE", "#FFFFFF", c.h))),
           lambda t, h: np.where((t > .2) & (t < .8), .040 * np.interp(h, (0, .2, .42, .6), (0, 1.0, -.6, 0)), 0))
    f.crest(.30, .42, [(0, .085, .025), (1, .015, .055)], finc("#4C8A8A", "#A9CCC4"), 3)
    f.crest(.60, .72, [(0, .050, .025), (1, .015, .045)], finc("#4C8A8A", "#A9CCC4"), 3)
    f.crest(.62, .74, [(0, .045, .025), (1, .015, .045)], finc("#C8D8D2", "#EDF2EC"), 3, True)
    f.tail([(0, .158, .115), (.5, .040, 0), (1, .158, -.115)], finc("#3E7F84", "#8FBDB6"), 5)
    f.pair(.255, .56, .025, [(0, .2, .095), (1, .7, .055)], finc("#8FB5AE", "#D5E3DC"), .5, 2)
    f.eye(.105, .42, .0185, "#F6F2DC", "#6E9A98", sides=6, spark=False)
    f.out(coll, at)


def Parrot(coll, at):
    f = Fish("Parrot", .50, .80, [(0, .022), (.05, .080), (.18, .148), (.42, .172), (.70, .130), (.90, .070), (1, .062)], [(0, -.048), (.05, -.082), (.22, -.138), (.50, -.152), (.75, -.106), (1, -.058)], [(0, .034), (.08, .068), (.28, .090), (.60, .076), (.86, .032), (1, .018)])

    def col(c, m):
        q = pick(m.h < .20, "#1F8F86", mix("#2BA897", "#7FD8B4", (c.h - .2) / .7))
        return pick(m.t < .030, "#F4F1DC", pick(m.t < .065, "#F39AA0", pick(m.h > .86, "#F7B7AE", q)))
    f.body((0, .030, .065, .14, .26, .38, .50, .62, .73, .84, 1), (0, .16, .30, .46, .62, .84, 1), col)
    f.dots(SCALES(.31, .92, 7, (.20, .32, .44, .56, .68), .0150), "#F39AA0", 4, ph=0, tall=1.9)
    ff = finc("#F0808C", "#F9A9A6", "#37B7B4", .8)
    f.crest(.25, .88, [(0, .045, .020), (.2, .070, .035), (.7, .066, .050), (1, .040, .060)], ff, 8, rows=(0, .78, 1))
    f.crest(.62, .88, [(0, .045, .020), (.5, .062, .045), (1, .035, .055)], ff, 5, True)
    f.tail([(0, .205, .125), (.22, .160, .078), (.5, .148, 0), (.78, .160, -.078), (1, .205, -.125)], finc("#2BA897", "#5FCBB4", "#F0808C", .8), 7, (0, .84, 1))
    f.pair(.29, .60, .05, [(0, -.1, .150), (.5, .35, .155), (1, .95, .090)], finc("#F0808C", "#FBC9B8"), .7)
    f.pair(.32, .93, .04, [(0, .35, .115), (1, .9, .070)], finc("#F0808C", "#FBC9B8"), .3, 3)
    f.eye(.130, .30, .0185, "#F7D66A", "#D8596C")
    f.line([(.075, .24), (.125, .47), (.200, .46)], .015, "#F39AA0")
    f.line([(.003, .52), (.022, .60), (.052, .62)], .010, "#7A5148")
    f.line([(.205, .16), (.240, .34), (.236, .56), (.195, .78)], .012, "#16756F")
    f.out(coll, at)


# ============================================================================ 大的：鳐、海龟、水母
def tubeskin(path, r, n, **q):
    """圆管：参数 l 沿长 0–1。"""
    path = np.asarray(path, float)
    return Skin(K.tube(path, r, n, **q), l=np.repeat(np.linspace(0, 1, len(path)), n))


def Ray(coll, at):
    a, W = Asm("Ray", .9), .80
    lead = lambda s: -.36 + .40 * np.abs(s) ** 1.45 - .075 * np.exp(-(s / .15) ** 4)
    trail = lambda s: .31 - .285 * np.abs(s) ** .75 + .045 * np.abs(s) ** 6
    thick = lambda s, v: .118 * (1 - np.abs(s) ** .85) ** 1.15 * np.sin(pi * np.clip(v, 0, 1) ** .62) ** .8 + .006 * np.sin(pi * v)

    def surf(s, v, up=1):
        y0, y1 = lead(s), trail(s)
        return np.stack([s * W, y0 + (y1 - y0) * v, up * thick(s, v) * (.72 if up > 0 else .30)], -1)
    s = np.sign(np.linspace(-1, 1, 23)) * np.abs(np.linspace(-1, 1, 23)) ** .92
    v = np.array([0, .07, .2, .38, .58, .8, 1])
    R = np.array([np.concatenate([surf(np.full(7, q), v), surf(np.full(5, q), v[5:0:-1], -1)]) for q in s])
    k = len(R[0])
    sk = Skin(PG.loft(R), s=np.repeat(np.abs(s), k), v=np.tile(np.r_[v, v[5:0:-1]], len(s)), b=np.tile(np.r_[np.zeros(7), np.ones(5)], len(s)))
    a.skin(sk, lambda c, m: pick(m.b > .3, mix("#F7F4EA", "#D9E0DF", c.s ** 3), mix(mix("#2C4763", "#4A6F8C", c.s * 1.2), "#6C93A8", np.clip((c.v - .75) * 2.2, 0, 1) * .8 + np.clip(.10 - c.v, 0, 1) * 5)))
    r, V, F, N = a.rng, [], [], []
    for q in range(40):                                                       # 背上一把浅色斑点
        S_, v_ = r.uniform(-.72, .72), r.uniform(.30, .86)
        if any(np.hypot((S_ - x) * W, (v_ - y) * .5) < .075 for x, y in N):
            continue
        N.append((S_, v_))
    for S_, v_ in N:
        t, d = np.arange(6) * TAU / 6, .018 * (1.15 - abs(S_) * .5)
        P = surf(S_ + d * np.cos(t) / W, v_ + d * np.sin(t) / (trail(S_) - lead(S_))) + (0, 0, .003)
        F.append(tuple(len(V) + i for i in range(6)))
        V += P.tolist()
    a.skin(Skin(K.Piece(V, F), np.tile([0, 0, 1.0], (len(V), 1))), flat("#C9DCE2"))
    y = np.linspace(.26, 1.28, 8)
    a.skin(tubeskin(np.stack([0 * y, y, .012 + .02 * np.sin((y - .26) * 3)], 1), np.interp(y, (.26, .42, 1.28), (.034, .019, .004)), 6), lambda c, m: mix("#2C4763", "#48657D", c.l))
    a.fin([(0, .28, .02), (0, .33, .02), (0, .38, .02)], [(0, .36, .085), (0, .42, .090), (0, .43, .055)], finc("#2C4763", "#6C93A8"), thick=.005)
    for q in (-1, 1):
        a.fin([(q * .035, .24, .008), (q * .075, .22, .008), (q * .12, .19, .008)], [(q * .050, .40, .0), (q * .115, .38, .0), (q * .165, .29, .0)], finc("#35546F", "#6C93A8"), thick=.006)
        p = surf(q * .165, .13)
        a.skin(Skin(PG.loft([(p + A3(0, 0, -.012) + np.stack([w * np.cos(t), 1.5 * w * np.sin(t), 0 * t + z], 1)) for t in [np.arange(8) * TAU / 8] for w, z in ((.044, 0), (.034, .026), (.012, .036))])), flat("#35546F"))
        a.ball_eye(p + A3(q * .030, -.012, .012), unit(A3(q, -.35, .30)), .0175, "#E9D9A0", spark=True)
        for i in range(5):                                                    # 腹面鳃裂
            x, y_ = q * (.075 + .004 * i), -.13 + .038 * i
            P = [(x - .022, y_ - .003, 0), (x + .022, y_ - .003, 0), (x + .022, y_ + .003, 0), (x - .022, y_ + .003, 0)]
            z = surf(np.array([p_[0] / W for p_ in P]), np.array([(p_[1] - lead(p_[0] / W)) / (trail(p_[0] / W) - lead(p_[0] / W)) for p_ in P]), -1)[:, 2] - .004
            a.skin(Skin(K.Piece([(p_[0], p_[1], w) for p_, w in zip(P, z)], [(3, 2, 1, 0)])), flat("#B9B6AE"))
    t = np.linspace(-1, 1, 7)
    P = surf(t * .075 / W, .20 - .03 * t * t, -1) - (0, 0, .004)
    a.skin(Skin(K.Piece(np.concatenate([P - (0, .006, 0), P + (0, .006, 0)]), [(7 + i, 8 + i, i + 1, i) for i in range(6)])), flat("#8C7F7C"))
    a.out(coll, at)


def flipper(a, path, wid, thick, up, col, seam, under, rows=9, tag=lambda m: (m.b < .3) & (m.l < .97)):
    """桨状肢：扁截面沿曲线放样，背面一格一格的鳞片。path 从肩到尖，up 是背面朝向。"""
    path = np.asarray(path, float)
    tan = unit(np.gradient(path, axis=0))
    side = unit(np.cross(tan, up))
    nn = np.cross(side, tan)
    e = np.array([(-1, 0, .5), (-.55, .85, 0), (.1, 1, 0), (.7, .6, 0), (1, 0, .5), (.1, -.7, 1)])
    R = [p + np.outer(e[:, 0] * w, s_) + np.outer(e[:, 1] * h, n_) for p, w, h, s_, n_ in zip(path, wid, thick, side, nn)]
    n = len(path)
    sk = Skin(PG.loft(R), l=np.repeat(np.linspace(0, 1, n), 6), b=np.tile(e[:, 2], n), e=np.tile(e[:, 0], n)).inset(tag, .78)
    return a.skin(sk, lambda c, m: pick(m.b >= .3, under, pick(m.tag == 1, col, seam)))


SHOULDER = A3(.245, -.300, -.010)


def Turtle(coll, at):
    a, H = Asm("Turtle"), .225
    SEAM, OLIVE, LIME = "#EAD9A0", "#6E7F47", "#F2E6B8"
    ph = np.arange(24) * TAU / 24
    out = lambda k, f: np.stack([np.sin(f) * k * .385 * (1 - .10 * np.cos(f) - .06 * np.cos(2 * f)), -np.cos(f) * k * .485 + .02 * k * np.sin(f) ** 2], -1)

    def dome(q):
        q = np.atleast_2d(np.asarray(q, float))
        f = np.arctan2(q[:, 0], -q[:, 1])
        r = np.linalg.norm(q, axis=1) / np.linalg.norm(out(1.0, f), axis=1)
        return np.column_stack([q, H * np.clip(1 - np.clip(r, 0, 1) ** 2.3, 0, 1) ** .85])
    ring = out(.83, ph)
    y = [ring[1][1], -.225, -.060, .105, .250, ring[11][1]]
    B = [[(-1 if s else 1) * w for w in (abs(ring[1][0]), .070, .078, .074, .055, abs(ring[11][0]))] for s in (0, 1)]
    Mx, My = (.105, .135, .138, .118, .085), [(y[i] + y[i + 1]) / 2 for i in range(5)]
    b, m = lambda i, s: (B[s][i], y[i]), lambda i, s: ((-1 if s else 1) * Mx[i], My[i])
    P = [[tuple(ring[0])] + [b(0, 0), m(0, 0), b(1, 0), b(1, 1), m(0, 1), b(0, 1)]]
    P += [[b(i, 1), b(i, 0), m(i, 0), b(i + 1, 0), b(i + 1, 1), m(i, 1)] for i in range(1, 4)]
    P += [[b(4, 1), b(4, 0), m(4, 0), b(5, 0), tuple(ring[12]), b(5, 1), m(4, 1)]]
    for s in (0, 1):
        g = lambda j: tuple(ring[(24 - j) % 24 if s else j])
        P += [[g(1), g(2), g(3), g(4), m(1, s), b(1, s), m(0, s)], [g(4), g(5), g(6), m(2, s), b(2, s), m(1, s)], [g(6), g(7), g(8), m(3, s), b(3, s), m(2, s)], [g(8), g(9), g(10), g(11), m(4, s), b(4, s), m(3, s)]]
    V, F, idx = [], [], {}
    for q in P:                                                                # 五块椎盾、八块肋盾
        q = np.array(q)
        c = q.mean(0)
        o = np.argsort(np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]))
        F.append(tuple(idx.setdefault(tuple(np.round(q[i], 5)), len(idx)) for i in o))
    V = dome(np.array(list(idx)))
    sk = Skin(K.Piece(V, F), g=0.0)
    sk.inset(lambda m: m.x < 9, .87, .004)
    F, tg, new = [], [], []
    for f, t in zip(sk.F, sk.tag):                                             # 每块盾片中间加一点，鼓起来；相邻的三角深浅交替，像放射的纹
        if t:
            q = sk.D[list(f)].mean(0)
            q[:3] = dome(q[:2])[0] + (0, 0, .010)
            q[3:6], q[sk.k["g"]] = unit(q[3:6]), 1
            new.append(q)
            c = len(sk.D) + len(new) - 1
            F += [(f[i], f[(i + 1) % len(f)], c) for i in range(len(f))]
            tg += [1 + .5 * (i % 2) for i in range(len(f))]
        else:
            F.append(f)
            tg.append(t)
    sk.F, sk.tag, sk.D = F, np.array(tg), np.vstack([sk.D] + new)
    a.skin(sk, lambda c, m: pick(m.tag == 0, SEAM, mix("#A9743A", "#5E4326", c.g) * np.where(m.tag > 1.2, 1.10, .96)[:, None]))
    q0, q1 = dome(ring), np.column_stack([out(1.04, ph), np.full(24, -.012)])   # 缘盾
    q0[:, 2] += .001
    sk = Skin(K.Piece(np.concatenate([q0, q1]), [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i)[::-1] for i in range(24)]))
    if sk.D[:, 5].mean() < 0:
        sk.F, sk.D[:, 3:6] = [f[::-1] for f in sk.F], -sk.D[:, 3:6]
    sk.inset(lambda m: m.x < 9, .80, .002)
    a.skin(sk, lambda c, m: pick(m.tag == 0, SEAM, "#7C5730"))
    lo = [np.column_stack([out(k, ph), np.full(24, z)]) for k, z in ((1.04, -.012), (.98, -.040), (.74, -.085), (.40, -.098))]   # 腹甲
    p = PG.loft([r for r in lo])
    sk = Skin(p, i=np.repeat(range(4), 24))
    sk.F, sk.tag = sk.F[:-2] + [sk.F[-1]], sk.tag[:-1]
    if sk.D[sk.k["i"] and -1, 5] > 0:
        sk.F, sk.D[:, 3:6] = [f[::-1] for f in sk.F], -sk.D[:, 3:6]
    a.skin(sk, lambda c, m: pick(m.i < 1, "#C9B06E", mix("#EBDCA6", "#F8EFCB", c.i / 3)))
    yy = np.array([-.36, -.44, -.505, -.560, -.610, -.655, -.690, -.708])                                                      # 头颈
    w, h, z = np.array([.075, .062, .058, .068, .073, .064, .040, .012]), np.array([.060, .054, .054, .064, .068, .056, .034, .010]), np.array([.0, .012, .026, .036, .040, .034, .024, .018])
    t = np.arange(10) * TAU / 10 + pi / 10
    R = [np.stack([w_ * np.cos(t), 0 * t + y_, z_ + h_ * np.sin(t)], 1) for y_, w_, h_, z_ in zip(yy, w, h, z)]
    sk = Skin(PG.loft(R), l=np.repeat(range(8), 10), u=np.tile(np.sin(t), 8))
    sk.inset(lambda m: (m.l > 2.4) & (m.l < 6) & (m.u > .25), .78)
    a.skin(sk, lambda c, m: pick(m.u < -.45, "#F3E8C0", pick((m.l > 2.4) & (m.u > .25), pick(m.tag == 1, "#6E5A34", SEAM), pick(m.l > 6, "#D9C07E", mix(OLIVE, "#A8AC6A", (.4 - c.u) / 1.0)))))
    for s in (-1, 1):
        a.ball_eye(A3(s * .062, -.632, .050), unit(A3(s, -.45, .22)), .0200, "#3E3A30", rim="#E9DDAE")
        yq, u = np.array([-.700, -.675, -.645, -.612]), np.array([-.10, -.30, -.42, -.42])
        P = np.stack([s * np.interp(-yq, -yy, w) * np.sqrt(1 - u * u) * .97, yq, np.interp(-yq, -yy, z) + np.interp(-yq, -yy, h) * u], 1)
        a.skin(Skin(K.tube(P, (.0030, .0040, .0040, .001), 4, caps=False)), flat("#6B5836"))
        f = flipper(a, [(s * .190, .285, -.020), (s * .255, .350, -.026), (s * .305, .425, -.032), (s * .325, .500, -.036), (s * .318, .550, -.038)], (.045, .060, .066, .048, .014), (.022, .018, .013, .008, .004), (0, 0, 1), OLIVE, LIME, "#E9DDAE")
    a.skin(tubeskin([(0, .46, -.02), (0, .53, -.03), (0, .575, -.036)], (.034, .018, .004), 6), flat("#8E9458"))
    a.out(coll, at, occ=.22)
    for s, n in ((1, "Turtle_FinL"), (-1, "Turtle_FinR")):
        a, m = Asm(n), A3(s, 1, 1)
        P = np.array([(-.045, .010, 0), (.05, -.022, 0), (.15, -.045, .0), (.25, -.030, .0), (.34, .030, -.002), (.41, .115, -.006), (.455, .205, -.010), (.470, .275, -.012)]) * m
        flipper(a, P, (.052, .064, .074, .078, .072, .058, .036, .008), (.030, .028, .022, .017, .013, .010, .006, .003), (0, 0, 1), OLIVE, LIME, "#E9DDAE")
        a.out(coll, A3(*at) + SHOULDER * m, of="Turtle", side=s)


def ribbon(a, P, side, w, fn, cols=(-1, 1), sway=None, up=0.45, ruffle=None, mat="life"):
    """沿 P 的一条软带，两面都有面。cols 横向分格（-1..1）；ruffle(l, e) 边缘起伏（米）；up 把法线往上抬，受光柔和。"""
    P, k = np.asarray(P, float), len(cols)
    n = len(P)
    side = unit(np.broadcast_to(np.asarray(side, float), (n, 3)))
    nn = unit(np.cross(unit(np.gradient(P, axis=0)), side))
    l, e, w = np.linspace(0, 1, n), np.asarray(cols, float), np.broadcast_to(np.asarray(w, float), (n,))
    V = P[:, None] + side[:, None] * (w[:, None] * e)[..., None]
    if ruffle:
        V = V + nn[:, None] * ruffle(l[:, None], e[None])[..., None]
    V, L, E = V.reshape(-1, 3), np.repeat(l, k), np.tile(e, n)
    sw = 0 * L if sway is None else np.asarray(sway(V) if callable(sway) else sway, float)
    F = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(n - 1) for j in range(k - 1)]
    a0, b0, c0 = V[list(F[0])][:3]
    if np.dot(np.cross(b0 - a0, c0 - a0), nn[0]) < 0:
        F = [f[::-1] for f in F]
    m = len(V)
    base = np.repeat(nn, k, 0)
    N = np.concatenate([unit(base * s + A3(0, 0, up)) for s in (1, -1)])
    return a.skin(Skin(K.Piece(np.concatenate([V, V]), F + [tuple(i + m for i in f[::-1]) for f in F]), N, l=np.tile(L, 2), e=np.tile(E, 2), sway=np.tile(np.broadcast_to(sw, (m,)), 2)), fn, mat, occ=.5)


def Jelly(coll, at):
    """海月水母：伞顶四瓣粉色花纹，伞缘一圈细须，四条褶边口腕。伞口在 z=0。"""
    a, r = Asm("Jelly", 2.0), None
    r = a.rng
    n = 15
    prof = [(.012, .128), (.075, .118), (.130, .083), (.163, .035), (.175, .0), (.160, -.012), (.120, .012), (.060, .050)][::-1]
    p = K.lathe(prof, n)
    V, i = p.V, np.repeat(range(8), n)
    j = np.tile(np.arange(n), 8)
    V[:, :2] *= (1 - .045 * (j % 2) * (np.abs(i - 3) < 1.5))[:, None]
    p.F += [tuple(7 * n + q for q in range(n)), tuple(range(n - 1, -1, -1))]
    sk = Skin(p, i=i, j=j)
    a.skin(sk, lambda c, m: pick(m.i < 3, "#E7AFC4", pick(m.i < 4.0, "#F2A9BF", mix("#F7CEDA", "#FFF7F6", (c.i - 4) / 2.4))))
    top = lambda x, y: np.interp(np.hypot(x, y), (0, .075, .130, .163), (.131, .118, .083, .035))
    for q in range(4):
        t, c = np.linspace(.75, TAU - .75, 9) + q * pi / 2 + pi, A3(cos(q * pi / 2), sin(q * pi / 2), 0) * .060
        P = [np.stack([c[0] + d * np.cos(t), c[1] + d * np.sin(t)], 1) for d in (.036, .021)]
        V = np.concatenate([np.column_stack([k, top(k[:, 0], k[:, 1]) + .003]) for k in P])
        a.skin(Skin(K.Piece(V, [(i, i + 1, 10 + i, 9 + i) for i in range(8)]), np.tile(A3(0, 0, 1), (18, 1))), flat("#EE8FB0"))
    for q in range(n):                                                         # 触手
        t, L = q * TAU / n, r.uniform(.22, .40)
        l = np.linspace(0, 1, 4)
        R = .165 - .03 * l + .012 * np.sin(l * 5 + q)
        ribbon(a, np.stack([R * cos(t), R * sin(t), -.005 - L * l], 1), (-sin(t), cos(t), 0), .0045 * (1 - .75 * l), lambda c, m: mix("#F4B4C8", "#FDE9EC", c.l), up=.1, sway=.05 * l.repeat(2))
    for q in range(4):                                                         # 口腕
        t, l = q * pi / 2 + pi / 4, np.linspace(0, 1, 8)
        R = .022 + .055 * l
        ribbon(a, np.stack([R * cos(t), R * sin(t), .055 - .36 * l], 1), (-sin(t), cos(t), 0), .034 * np.sin(pi * (l * .82 + .14)) + .004, lambda c, m: mix("#F6C3D2", "#FFF3F1", np.abs(c.e) * .7 + .2 * c.l), up=.1, sway=.05 * l.repeat(2),
               ruffle=lambda l_, e_, t=t: .016 * np.sin(l_ * 17 + t + (e_ > 0) * 1.6) * np.abs(e_))
    a.out(coll, at)


# ============================================================================ 珊瑚、礁石、海底小件
DEEP, WARM, TIP = "#A89786", "#EFE3D0", "#FFFCF2"


def coralc(z0, z1, tip="l", ev=9.0):
    """下深上浅，梢头一截发白（利落的交界）。"""
    def fn(c, m):
        return pick(getattr(m, tip) > ev, TIP, mix(DEEP, WARM, np.clip((c.z - z0) / (z1 - z0), 0, 1) ** .8))
    return fn


def CoralStag(coll, at):
    a = Asm("CoralStag")
    r, top = a.rng, .62
    a.skin(Skin(K.lathe([(.23, -.13), (.21, .0), (.13, .06), (.02, .085)], 9, r, .08)), flat("#9C8B7A"))
    def branch(p, d, rad, L, depth):
        d = unit(d)
        q = p + d * L * .52 + r.normal(0, .010, 3)
        e = q + unit(d + A3(0, 0, .42)) * L * .52
        if depth:
            a.skin(Skin(K.tube([p - d * rad * .5, q, e], (rad, rad * .90, rad * .80), 6, caps=False), l=0.0), coralc(-.1, top))
            f = unit(e - q)
            o = unit(np.cross(f, r.normal(0, 1, 3)))
            for s in (-1, 1):
                branch(e - f * rad * .3, f + s * o * r.uniform(.50, .75), rad * .76, L * r.uniform(.72, .92), depth - 1)
        else:
            f = unit(e - q)
            a.skin(tubeskin([p - d * rad * .4, q, e, e + f * rad * .9, e + f * rad * 1.35], (rad, rad * .90, rad * .74, rad * .56, rad * .20), 6), coralc(-.1, top, "l", .5))
    for i in range(6):
        t = i * TAU / 6 + r.uniform(-.25, .25)
        o = A3(cos(t), sin(t), 0)
        branch(o * .09 + A3(0, 0, -.02), o * (.95 if i % 2 else .50) + A3(0, 0, .85), .064, .33 if i % 2 else .31, 2)
    for i in range(5):
        t = i * TAU / 5 + .4
        o = A3(cos(t), sin(t), 0)
        branch(o * r.uniform(.12, .18) + A3(0, 0, .02), o + A3(0, 0, r.uniform(.45, .9)), .046, .25, 0)
    a.out(coll, at, occ=.30, floor=True)


def CoralTable(coll, at):
    a = Asm("CoralTable")
    r, n = a.rng, 30
    t = np.arange(n) * TAU / n

    def plate(c, R, seed):
        """一片：上面两圈色带，边上一圈发白的指状短枝。"""
        k = 1 + .10 * np.sin(2 * t + seed) + .06 * np.sin(5 * t + 2.1 * seed) + r.normal(0, .015, n)
        rows = [(.12, -.13), (.55, -.080), (.94, -.030), (1.0, .004), (.88, .030), (.62, .020), (.12, -.006)]
        V = []
        for q, z in rows:
            w = R * q * (1 + (k - 1) * q ** 2 + (.036 if q > .9 else 0) * (np.arange(n) % 2 * 2 - 1) / R ** .5)
            V.append(np.stack([c[0] + w * np.cos(t), c[1] + w * np.sin(t), c[2] + (z + .022 * np.sin(3 * t + seed) * q ** 2) * (.55 + .45 * R)], 1))
        sk = Skin(PG.loft(V), i=np.repeat(range(7), n), j=np.tile(np.arange(n), 7), q=np.repeat([w[0] for w in rows], n))
        a.skin(sk, lambda c_, m: pick(m.i < 2, mix("#7F7162", "#A8988A", c_.q), pick(m.i < 4, TIP, pick(m.i < 5, "#EADDC8", mix("#C6B7A2", "#DCCDB7", c_.q * 1.4)) * (1 + .030 * (np.floor(m.j) % 2 * 2 - 1))[:, None])))
    p = K.lathe([(.26, -.16), (.17, .02), (.13, .20), (.20, .36), (.34, .43)], 10, r, .06)
    a.skin(Skin(p), lambda c, m: mix("#85776A", "#B5A694", c.z / .4))
    plate((0, 0, .47), .86, .6)
    plate((.26, .20, .66), .50, 2.4)
    plate((-.42, -.34, .30), .44, 4.1)
    a.skin(tubeskin([(.20, .14, .40), (.25, .19, .62)], (.10, .15), 8), flat("#A8988A"))
    a.skin(tubeskin([(-.12, -.10, .02), (-.40, -.32, .24)], (.10, .13), 8), flat("#93857A"))
    a.out(coll, at, occ=.45, floor=True)


def CoralBrain(coll, at):
    """脑珊瑚：深色的底球上盘着一道道浅色的脊，一起弯、偶尔断开，露出来的底就是沟。"""
    a = Asm("CoralBrain")
    r = a.rng

    def on(f, t, h=0.0):
        R = (.425 + h) * (1 + .035 * np.sin(2 * t + 1) * np.sin(f) + .03 * np.sin(3 * t + 2 * f) * np.sin(f))
        return np.stack([R * np.sin(f) * np.cos(t), R * np.sin(f) * np.sin(t), .10 + .82 * R * np.cos(f)], -1)

    def over(f, t, h):
        """f 从 +X 极点量起，t 绕 X 轴、0 在正上方。换算到上面那个球面上。"""
        g = f + .110 * np.sin(4.6 * t + 2.0 * f) + .055 * np.sin(8.5 * t - 2.5 * f + 1)
        d = np.stack([np.cos(g), np.sin(g) * np.sin(t), np.sin(g) * np.cos(t)], -1)
        return on(np.arccos(np.clip(d[..., 2], -1, 1)), np.arctan2(d[..., 1], d[..., 0]), h)
    n = 16
    t = np.arange(n) * TAU / n
    f = np.array([.18, .65, 1.1, 1.55, 2.0, 2.35])
    a.skin(Skin(PG.loft(np.array([on(np.full(n, q), t) for q in f]))), lambda c, m: mix("#5F5247", "#97856F", (c.z + .05) / .45), occ=.5)
    for k in range(11):                                                       # 一道道从前往后翻过顶的弯脊
        f0 = .32 + .250 * k
        L = .45 * 3.9 * sin(f0)
        cut = np.r_[-1.95, np.sort(r.uniform(-1.3, 1.3, 1 if L < 1.2 else 2)), 1.95]
        for t0, t1 in zip(cut[:-1], cut[1:]):
            g = .055 / sin(f0)
            if t1 - t0 < 3.2 * g:
                continue
            q = np.linspace(t0 + (g if t0 > -1.9 else 0), t1 - (g if t1 < 1.9 else 0), max(3, int(round(.45 * sin(f0) * (t1 - t0) / .066))) + 1)
            l = np.linspace(0, 1, len(q))
            e = np.minimum(1, .40 + np.minimum(l, 1 - l) * len(q) * .6)
            rib = lambda d, h: over(f0 + d, q, h)
            V = np.concatenate([rib(-.098 * e, -.014), rib(0, .034 * e), rib(.098 * e, -.014)])
            c = len(q)
            F = [(b * c + j, b * c + j + 1, (b + 1) * c + j + 1, (b + 1) * c + j) for b in range(2) for j in range(c - 1)]
            s_ = np.dot(np.cross(V[1] - V[0], V[c] - V[0]), V[c] - A3(0, 0, .1))
            a.skin(Skin(K.Piece(V, F if s_ > 0 else [g[::-1] for g in F]), h=np.repeat([0, 1, 0], c)), lambda c_, m_: mix(mix("#9F8E7B", "#CDBDA6", (c_.z + .05) / .4), mix("#CFC1AC", "#FFF9EA", (c_.z + .05) / .40), c_.h ** .7), occ=.5)
    a.out(coll, at, occ=.12, floor=True)


def CoralFan(coll, at):
    """海扇：从根部散开的扇面，枝一路分叉、之间横着连起来，网眼是空的。扇面朝 ±Y。"""
    a = Asm("CoralFan")
    r, base = a.rng, A3(0, 0, -.04)
    env = lambda t: 1.13 * (1 - .13 * (t / 1.05) ** 2) * (1 + .03 * np.sin(5 * t + 1) + .02 * np.sin(11 * t))
    pos = lambda q, t: A3(q * env(t) * sin(t) * .70, .045 * sin(2.4 * t + 2 * q) + .05 * q * q, q * env(t) * cos(t)) + base
    rows, rho = [], np.linspace(.17, 1.0, 12)
    for i, q in enumerate(rho):
        n = max(5, int(round(1.9 * q * 1.05 / (.092 - .012 * q))))
        t = np.linspace(-.93, .93, n) + r.normal(0, .010 / q ** .5, n)
        rows.append([(q + (r.normal(0, .012) if 0 < i < 11 else r.uniform(-.05, .03) if i else 0), x) for x in t])
    seg = []
    for i in range(1, len(rows)):
        for j, (q, t) in enumerate(rows[i]):
            o = np.argsort([abs(t - x) for _, x in rows[i - 1]])
            seg.append((rows[i - 1][o[0]], (q, t), rho[i]))
            if len(o) > 1 and r.random() < .74:
                seg.append((rows[i - 1][o[1]], (q, t), rho[i]))
    sw = lambda V: .10 * np.clip(V[:, 2] / 1.1, 0, 1) ** 1.6
    V, F, N, Q = [], [], [], []
    for A_, B_, q in seg:
        p0, p1 = pos(*A_), pos(*B_)
        d = unit(np.cross(p1 - p0, (0, 1, 0)))
        w0, w1 = .0165 - .0070 * A_[0], .0165 - .0070 * B_[0]
        for s in (1, -1):
            o = len(V)
            V += [p0 - d * w0, p0 + d * w0, p1 + d * w1, p1 - d * w1]
            f = (o, o + 1, o + 2, o + 3)
            n = np.cross(V[o + 1] - V[o], V[o + 2] - V[o])
            F.append(f if n[1] * s > 0 else f[::-1])
            N += [unit(A3(.25 * sin(B_[1]), s, .35))] * 4
            Q += [A_[0], A_[0], B_[0], B_[0]]
    V = np.array(V)
    a.skin(Skin(K.Piece(V, F), np.array(N), q=Q, sway=sw(V)), lambda c, m: pick(m.q > .93, TIP, mix("#A08D7F", "#F2E6D4", c.q ** .8)), occ=.35)
    for t, q1 in ((-.80, .46), (-.45, .66), (-.14, .78), (.20, .74), (.52, .60), (.84, .42)):     # 主脉，有厚度
        q = np.linspace(.0, q1, 5)
        P = np.array([pos(x, t * min(1, .35 + x * 2.2)) for x in q])
        sk = tubeskin(P, np.interp(q, (0, .15, q1), (.034, .021, .008)), 5)
        a.skin(sk.put("sway", lambda c: sw(np.stack([c.x, c.y, c.z], 1))), lambda c, m: mix("#8F7D70", "#D9CAB8", c.l), occ=.4)
    p = K.lathe([(.10, -.16), (.085, -.02), (.045, .05), (.030, .12)], 8, r, .08)
    a.skin(Skin(p), flat("#8F7D70"))
    a.out(coll, at, occ=.20, floor=True)


def CoralTube(coll, at):
    a = Asm("CoralTube")
    r = a.rng
    for i, (x, y, R, h, lx, ly) in enumerate(((.02, .03, .115, .74, .05, .04), (-.20, .04, .090, .55, -.16, .02), (.20, -.06, .095, .60, .14, -.05), (.03, -.20, .080, .42, .02, -.14), (-.12, -.16, .062, .30, -.12, -.12), (.16, .17, .075, .46, .11, .12), (-.10, .21, .070, .38, -.06, .15), (.31, .08, .050, .24, .14, .03))):
        n = 11 if R > .07 else 9
        rows = [(.62, -.14, 0), (.84, h * .30, 1), (1.0, h * .78, 2), (1.06, h - .02, 3), (.94, h, 4), (.74, h - .025, 5), (.60, h - .13, 6)]
        V = []
        for q, z, k in rows:
            t = np.arange(n) * TAU / n + i
            s = (z / h) ** 2 if z > 0 else 0
            w = R * q * (1 + r.normal(0, .025, n) + .04 * np.sin(3 * t + i))
            V.append(np.stack([x + lx * s + w * np.cos(t), y + ly * s + w * np.sin(t), z + .12 * R * np.sin(t + i) * (k > 2)], 1))
        p = PG.loft(V)
        sk = Skin(p, k=np.repeat(range(7), n), j=np.tile(np.arange(n), 7))
        sk.F, sk.tag = [f for f in sk.F if len(f) == 4 or min(f) > n], sk.tag[:-1]
        a.skin(sk, lambda c, m: pick(m.k > 4.9, mix("#6A5548", "#3E322E", c.k - 5), pick(m.k > 3, TIP, mix(DEEP, "#EBDFCB", (c.z + .1) / .8) * (1 + .03 * (np.floor(m.j) % 2 * 2 - 1))[:, None])))
    a.out(coll, at, occ=.30, floor=True)


def puff(a, p, R, fn, sway, n=8, sq=.85, rows=(-1.15, -.45, .25, .85)):
    """一团圆头：略扁、边上起伏。l 从下 0 到上 1。"""
    t, r = np.arange(n) * TAU / n + a.rng.uniform(0, 1), a.rng
    V = np.array([np.stack([p[0] + R * cos(f) * np.cos(t) * (1 + .07 * (np.arange(n) % 2)), p[1] + R * cos(f) * np.sin(t) * (1 + .07 * (np.arange(n) % 2)), np.full(n, p[2] + R * sq * sin(f))], 1) for f in rows])
    sk = Skin(PG.loft(V), l=np.repeat(np.linspace(0, 1, len(rows)), n), j=np.tile(np.arange(n), len(rows)))
    a.skin(sk.put("sway", sway), fn)


def CoralBush(coll, at):
    """软珊瑚：粗干分叉，枝头一簇簇圆粒，像花椰菜。"""
    a = Asm("CoralBush")
    r = a.rng
    sw = lambda p: .11 * max(0., p[2] / .6) ** 1.5
    pf = lambda c, m: pick(m.l > .55, mix("#FBF2E3", TIP, c.l), mix("#B5A394", "#E2D2C0", c.l * 1.6))

    def limb(p0, p1, r0, r1, n=6):
        P = np.array([p0, (np.asarray(p0) + p1) / 2 + A3(0, 0, -.015), p1])
        sk = tubeskin(P, (r0, (r0 + r1) / 2, r1), n, caps=False)
        a.skin(sk.put("sway", lambda c: .11 * np.clip(c.z / .6, 0, 1) ** 1.5), lambda c, m: mix("#A39182", "#DCCDBB", c.z / .45))
    limb(A3(0, 0, -.14), A3(.01, 0, .17), .080, .058, 8)
    for i in range(7):
        t = i * TAU / 6.0 + .3
        o = A3(cos(t), sin(t), 0) if i < 6 else A3(.08, .05, 0)
        h = (.40 if i % 2 else .27) + r.uniform(-.03, .03) if i < 6 else .46
        e = o * (.17 if i % 2 else .22) + A3(0, 0, h)
        limb(A3(0, 0, .10 + .04 * (i % 2)) + o * .02, e, .034, .024)
        puff(a, e + A3(0, 0, .050), .058, pf, sw(e), 7, 1.0, (-1.0, -.1, .80))
        for k in range(4):
            u = t + k * pi / 2 + r.uniform(-.3, .3)
            q = e + A3(cos(u) * .062, sin(u) * .062, r.uniform(-.012, .024))
            puff(a, q, r.uniform(.040, .050), pf, sw(q), 6, 1.0, (-1.0, 0, .85))
    a.out(coll, at, occ=.16, floor=True)


def Anemone(coll, at):
    a = Asm("Anemone")
    r = a.rng
    p = K.lathe([(.150, -.12), (.125, .02), (.140, .075), (.165, .100), (.110, .108), (.040, .095)], 12, r, .03)
    p.F.append(tuple(5 * 12 + i for i in range(12)))
    a.skin(Skin(p, i=np.repeat(range(6), 12), j=np.tile(range(12), 6)), lambda c, m: pick(m.i > 4.9, "#C98F86", pick(m.i > 2, "#EAD3C0", mix("#B77A74", "#E3A99B", c.z / .10) * (1 + .05 * (np.floor(m.j) % 2 * 2 - 1))[:, None])))
    for i in range(26):
        q = math.sqrt((i + .5) / 26)
        t = i * 2.39996 + r.uniform(-.1, .1)
        o, R, L = A3(cos(t), sin(t), 0), .030 + .115 * q, r.uniform(.17, .23)
        b, s, z = o * R + A3(0, 0, .085), A3(-sin(t), cos(t), 0) * r.uniform(-.045, .045), A3(0, 0, 1)
        P = [b, b + o * L * .42 * q + z * L * .40 + s * .3, b + o * L * .62 * q + z * L * .78 + s, b + o * L * (.55 * q - .02) + z * L * 1.06 + s * 1.5, b + o * L * (.52 * q - .03) + z * L * 1.14 + s * 1.5]
        sk = tubeskin(P, (.0165, .0140, .0125, .0175, .0080), 4)
        a.skin(sk.put("sway", lambda c: .07 * np.clip((c.z - .09) / .22, 0, 1) + .05 * c.l), lambda c, m: pick(m.l > .74, "#F48CA6", mix("#D2B09A", "#FBF1DE", c.l * 1.5)))
    a.out(coll, at, occ=.12, floor=True)


def rock(name, seed, W, parts, faces, nb):
    def build(coll, at):
        a = Asm(name, .8)
        r = np.random.default_rng(seed)
        p = PG.blob([(A3(*c) * W, tuple(A3(*q) * W), e) for c, q, e in parts], W * .035, faces, 4)
        p.V += .030 * W * np.stack([K.perlin(p.V[:, 1] / W * 5 + 3, p.V[:, 2] / W * 5 + s, seed + s) for s in (1, 2, 3)], 1)
        sk = Skin(p)
        V, z = sk.D[:, :3].copy(), sk.D[:, 2] / W
        n1, n2 = K.perlin(V[:, 0] / W * 3.4 + 9, V[:, 1] / W * 3.4 + 2 + z * 2, seed), K.perlin(V[:, 0] / W * 4.2 + z * 3, V[:, 1] / W * 4.2 + 5, seed + 7)
        sk.put("g", sk.D[:, 5] * .55 + n1 * 1.1).put("w", n2 * 1.2 - np.abs(z - .20) * 1.2 + .10).cut("g", .52).cut("w", .16)
        a.skin(sk, lambda c, m: pick(m.g > .52, mix("#6E8A55", "#93A964", (c.g - .5) / .5), pick(m.w > .16, mix("#A08886", "#CBB0A9", (c.z / W + .05) / .42), mix("#6E6C6A", "#B3ACA0", (c.z / W + .05) / .42))), box=True)
        f = [i for i, q in enumerate(sk.F) if sk.D[list(q), 5].mean() > .05 and sk.D[list(q), 5].mean() < .85 and sk.D[list(q), 2].mean() > .06 * W]
        for i in r.choice(f, nb, replace=False):                               # 藤壶
            q = sk.D[list(sk.F[i])].mean(0)
            s = r.uniform(.030, .052) * W ** .45
            b = K.lathe([(s, -.2 * s), (s * .55, s * .80), (s * .34, s * .55)], 6, r, .05)
            R = K.frame(q[3:6])[:, [1, 2, 0]]
            b.V = b.V @ R.T + q[:3]
            b.F.append(tuple(range(12, 18)))
            a.skin(Skin(b, l=np.repeat([0, 1, 2], 6)), lambda c, m: pick(m.l > 1.9, "#5B5048", pick(m.l > 1, "#FFFBEF", mix("#CFC4B2", "#F6EEDD", c.l))))
        a.out(coll, at, occ=.5 * W ** .5, floor=True)
    return build


O = (0, 0, 0)
RockA = rock("RockA", 11, 1.2, [((0, 0, .10), (.42, .36, .30), O), ((.20, .12, .02), (.30, .30, .24), O), ((-.20, -.10, .0), (.30, .26, .22), O), ((-.02, .06, .28), (.26, .22, .16), (.2, .1, 0))], 230, 7)
RockB = rock("RockB", 23, 2.2, [((-.08, 0, .12), (.34, .32, .34), O), ((.24, .06, .05), (.27, .30, .24), O), ((-.10, .04, .40), (.22, .22, .20), (.1, .25, 0)), ((.10, -.22, -.02), (.28, .20, .18), O), ((-.32, .12, -.02), (.18, .22, .18), O)], 212, 8)
RockC = rock("RockC", 37, 3.5, [((-.20, .02, .08), (.29, .28, .28), O), ((.18, 0, .06), (.31, .27, .24), O), ((-.02, .04, .22), (.30, .24, .17), (0, .15, 0)), ((-.24, 0, .32), (.17, .18, .15), O), ((.36, -.08, -.02), (.16, .20, .16), O), ((.02, -.24, -.04), (.30, .14, .16), O)], 212, 8)


def Star(coll, at):
    a = Asm("Star", 2.2)
    n = 30
    t = np.arange(n) * TAU / n - pi / 2
    k = .5 + .5 * np.cos(5 * (t + pi / 2))
    R = .052 + .090 * k ** 1.7
    rows = [(1.0, -.012, 0), (1.03, .006, 1), (.80, .022 * 1.0, 2), (.42, .034, 3), (.08, .042, 4)]
    V = np.array([np.stack([R * q * np.cos(t), R * q * np.sin(t), z * (.55 + .45 * (1 - k * (q > .5)))], 1) for q, z, _ in rows])
    sk = Skin(PG.loft(V), i=np.repeat(range(5), n), k=np.tile(k, 5))
    a.skin(sk, lambda c, m: pick(m.i < 1, "#F2C9A0", mix("#D9502E", "#F58148", (c.i - 1) / 3)))
    P = [(q, f) for f in range(5) for q in (.045, .075, .102)] + [(0, 0)]
    V, F = [], []
    for q, f in P:
        c, s = -pi / 2 + f * TAU / 5, .0085 - .03 * q
        g = np.arange(5) * TAU / 5
        z = np.interp(q, (0, .012, .06, .115, .146), (.043, .042, .031, .0155, .006)) + .0045
        F.append(tuple(len(V) + i for i in range(5)))
        V += np.stack([q * cos(c) + s * np.cos(g), q * sin(c) + s * np.sin(g), np.full(5, z)], 1).tolist()
    a.skin(Skin(K.Piece(V, F), np.tile([0, 0, 1.0], (len(V), 1))), flat("#FFE3B8"))
    a.out(coll, at)


def Urchin(coll, at):
    a = Asm("Urchin", 2.5)
    r = a.rng
    puff(a, A3(0, 0, .045), .060, lambda c, m: mix("#2B2036", "#4C3A5E", c.l), 0.0, 10, .85, (-1.3, -.6, 0, .6, 1.25))
    i = np.arange(74) + .5
    z = 1 - 1.62 * i / 74
    t = i * 2.39996
    D = np.stack([np.sqrt(1 - z * z) * np.cos(t), np.sqrt(1 - z * z) * np.sin(t), z], 1)
    for d in unit(D + r.normal(0, .07, D.shape)):
        L, R = r.uniform(.050, .068), K.frame(d)
        g = np.arange(3) * TAU / 3
        b = A3(0, 0, .045) + d * .050 * A3(1, 1, .85)
        V = np.concatenate([b + (np.stack([0 * g, .0062 * np.cos(g), .0062 * np.sin(g)], 1)) @ R.T, [b + d * L]])
        a.skin(Skin(K.Piece(V, [(0, 1, 3), (1, 2, 3), (2, 0, 3)]), l=[0, 0, 0, 1]), lambda c, m: mix("#33263F", "#8D74A3", c.l), occ=.3)
    a.out(coll, at)


def Shell(coll, at):
    """扇贝：两瓣，上瓣掀开一点。壳顶朝 +Y、扇缘朝 -Y。"""
    a = Asm("Shell", 3.0)
    f = np.linspace(-1.08, 1.08, 19)
    rib = np.arange(19) % 2
    for s, tilt in ((1, -.24), (-1, .02)):
        rows = [.10, .36, .60, .80, .93, 1.0]
        V = []
        for q in rows:
            R = .083 * q * (1 - .06 * (f / 1.08) ** 2) * (1 + .035 * rib * q)
            x, y = R * np.sin(f) * 1.06, .062 - R * np.cos(f) * 1.45 - .0
            h = s * (.036 if s > 0 else .020) * np.sin(pi * min(q * .84 + .16, 1) ** .9) * np.cos(f * .85) + s * .0035 * (rib * 2 - 1) * q
            V.append(np.stack([x, y, h], 1))
        V = np.array(V)
        sk0 = K.Piece(V.reshape(-1, 3), [(i * 19 + j, i * 19 + j + 1, (i + 1) * 19 + j + 1, (i + 1) * 19 + j) for i in range(5) for j in range(18)])
        c = A3(0, .058, .0)
        sk0.V = (sk0.V - c) @ K.rot(tilt, 0, 0).T + c + A3(0, 0, .020)
        q, j = np.repeat(rows, 19), np.tile(rib, 6)
        for side in (1, -1):
            p = K.Piece(sk0.V, sk0.F if side > 0 else [g[::-1] for g in sk0.F])
            sk = Skin(p, q=q, j=j)
            if sk.D[:, 5].mean() * s < 0:
                outer = False
            else:
                outer = True
            a.skin(sk, (lambda c_, m: pick((m.q > .40) & (m.q < .60) | (m.q > .80) & (m.q < .90), "#E98C74", mix("#F6C6A6", "#FFF0DA", c_.j * .8 + .2)) * (.97 + .06 * c_.j)[:, None]) if outer else (lambda c_, m: mix("#F9DCCB", "#FFF8EC", c_.q)))
        P = np.array([(-.026, .060, 0), (.026, .060, 0), (.021, .042, s * .010), (-.021, .042, s * .010)])
        P = (P - c) @ K.rot(tilt, 0, 0).T + c + A3(0, 0, .020)
        for g in ((0, 1, 2, 3), (3, 2, 1, 0)):
            a.skin(Skin(K.Piece(P, [g])), flat("#F0B392"))
    a.out(coll, at)


# ============================================================================ 水草
def Kelp(coll, at):
    """昆布：短柄加五条长叶，叶边起浪，中间一道浅色带。"""
    a = Asm("Kelp", .6)
    H = 5.0
    sw = lambda V: .60 * np.clip(V[:, 2] / H, 0, 1) ** 1.35
    for i, (t, h, w, b) in enumerate(((.3, 5.0, .150, .75), (1.6, 4.1, .135, 1.05), (2.8, 4.6, .145, .90), (4.1, 3.3, .125, 1.35), (5.3, 3.8, .130, 1.15))):
        l, o = np.linspace(0, 1, 18), A3(cos(t), sin(t), 0)
        x = b * (l ** 1.5) * .8 + .20 * np.sin(l * 6.0 + i) * l
        y = .20 * np.sin(l * 7.5 + 2 * i) * l
        P = np.outer(x + .05, o) + np.outer(y, (-o[1], o[0], 0)) + np.outer(.12 + (h - .12) * l, (0, 0, 1))
        tw = .35 * np.sin(l * 4 + i) + t + pi / 2
        sd = np.stack([np.cos(tw), np.sin(tw), 0 * l], 1)
        W = w * np.interp(l, (0, .06, .2, .75, .93, 1), (.12, .60, 1, 1, .60, .08))
        G = ["#6E7F2F", "#7B8836", "#66792F", "#84903A", "#728334"][i]
        ribbon(a, P, sd, W, lambda c, m, G=G: pick(np.abs(m.e) < .3, mix("#8E9A45", "#C9C463", c.l), mix(mix("#4C5B27", G, c.l * 3), "#A9A648", c.l ** 1.6)), (-1, -.26, .26, 1), sway=sw, up=.9,
               ruffle=lambda l_, e_, i=i: .034 * np.sin(l_ * 38 + i + (e_ > 0) * 1.7) * np.clip(np.abs(e_) - .3, 0, 1) / .7 * np.clip(l_ * 8, 0, 1))
        a.skin(tubeskin([(0, 0, -.05), P[0] * (.6, .6, .7), P[1]], (.022, .018, .010), 5, caps=False), flat("#5E6430"))
    for i in range(5):
        t = i * TAU / 5
        a.skin(tubeskin([(0, 0, .05), (.07 * cos(t), .07 * sin(t), .0), (.13 * cos(t), .13 * sin(t), -.12)], (.020, .014, .006), 4, caps=False), flat("#6B6034"))
    a.out(coll, at)


def Arame(coll, at):
    """カジメ：一根粗短柄，柄头一簇带裂边的厚长叶，往上舒开、梢头才垂下来。"""
    a = Asm("Arame")
    r = a.rng
    sw = lambda V: .30 * np.clip(V[:, 2] / 1.3, 0, 1) ** 1.5
    sk = tubeskin([(0, 0, -.12), (.01, 0, .10), (.02, .01, .24), (.03, .02, .40)], (.034, .024, .022, .034), 7)
    a.skin(sk.put("sway", lambda c: .30 * np.clip(c.z / 1.3, 0, 1) ** 1.5), lambda c, m: mix("#54491F", "#767030", c.l))
    for i in range(5):
        t = i * TAU / 5 + .3
        a.skin(tubeskin([(0, 0, .04), (.06 * cos(t), .06 * sin(t), .0), (.10 * cos(t), .10 * sin(t), -.11)], (.018, .012, .005), 4, caps=False), flat("#54491F"))
    for i in range(11):
        t, q = i * 2.39996 + .2, i / 10
        o, L = A3(cos(t), sin(t), 0), r.uniform(.78, .92) * (1 - .06 * q)
        l = np.linspace(0, 1, 9)
        rr, up, dr = .72 - .50 * q, .96 + .30 * q, .72 - .48 * q
        P = A3(.025, .015, .22 + .17 * q) + np.outer(L * rr * (l ** 1.25 - .10 * l ** 3), o) + np.outer(L * (up * l - dr * l ** 2.5), (0, 0, 1))
        W = .070 * np.interp(l, (0, .15, .45, .85, 1), (.28, .85, 1, .74, .08)) * np.where(np.arange(9) % 2 == 1, 1.0, .64)
        G = ["#6B6428", "#7D7530", "#5F5C27"][i % 3]
        ribbon(a, P, (-o[1], o[0], r.uniform(-.2, .2)), W, lambda c, m, G=G: pick(np.abs(m.e) < .1, G, mix(mix("#46431D", G, c.l * 3), "#A39A48", c.l ** 1.5 * .7 + .3 * np.abs(c.e))), (-1, 0, 1), sway=sw, up=.6,
               ruffle=lambda l_, e_: -.016 * np.abs(e_) + .010 * e_ * np.sin(l_ * 20))
    a.out(coll, at, occ=.25)


def tape(a, P, side, w, G, tip, S, H, rib=.34, wave=.0, fold=.30, seed=0.0, root="#35502F"):
    """一片带状叶：沿中脉微微对折、两边起浪，中脉浅、叶缘深，根暗梢亮，老叶尖上带点枯黄。"""
    n = len(P)
    k = np.interp(np.linspace(0, 1, n), (0, .08, .35, .78, .94, 1), (.55, .80, 1, .92, .55, .06))
    lines = .5 + .5 * np.sin(np.linspace(0, 1, n) * 9 + seed)

    def col(c, m):
        e = np.abs(m.e)
        g = mix(mix(root, G, c.l * 2.4), tip, np.clip(c.l * 1.7 - .7, 0, 1) * .75)
        g = g * (1.10 - .24 * e ** 1.5)[:, None] * (1 + .05 * np.sin(c.l * 34 + seed * 3) * (e > .3))[:, None]      # 叶缘压深，叶面有一道道浅深
        g = pick(e < rib * .5, mix(mix(root, "#A9C27A", c.l * 2), "#D3DD9A", c.l), g)                                # 中脉
        return pick((c.l > .90) & (seed % 3 < 1), "#A8924E", g)
    ribbon(a, P, side, w * k, col, (-1, -.15, .15, 1), sway=lambda V: S * np.clip(V[:, 2] / H, 0, 1) ** 1.45, up=.55,
           ruffle=lambda l_, e_: w * (fold * np.abs(e_) + wave * np.sin(l_ * 26 + seed + (e_ > 0) * 1.3) * np.abs(e_) * np.clip(l_ * 5, 0, 1)))


def blades(name, n, H, w, spread, pal, tip, segs, S, curl=0.0, sink=-.10, wave=.35, short=.40):
    """一丛带状叶：外圈短而外倒，里圈长而直，各自扭一点；根部有几片枯鞘裹着。"""
    def build(coll, at):
        a = Asm(name)
        r = a.rng
        for i in range(n):
            t, q = i * 2.39996 + r.normal(0, .25), (i + .5) / n                       # q：里 0 → 外 1
            o = A3(cos(t), sin(t), 0)
            h = H * (1 - (1 - short) * q ** 1.4) * r.uniform(.86, 1.08)
            l = np.linspace(0, 1, segs + 1)
            b = (.18 + .95 * q) * spread * r.uniform(.7, 1.2)
            bend = .055 * H * np.sin(l * r.uniform(3.6, 5.4) + i) * l
            P = np.outer(.085 * math.sqrt(q) * H + b * h * l ** 1.9 + curl * h * np.sin(l * 6 + i) * l, o) + np.outer(bend + curl * h * np.cos(l * 5 + 2 * i) * l, (-o[1], o[0], 0)) + np.outer(sink + (h - sink) * (l - .20 * b * l ** 3), (0, 0, 1))
            u = t + pi / 2 + r.normal(0, .35) + r.uniform(-1.1, 1.1) * l + .9 * l * (curl > 0)
            tape(a, P, np.stack([np.cos(u), np.sin(u), 0 * u], 1), w * r.uniform(.80, 1.18) * (1 - .22 * q), pal[i % len(pal)], tip, S, H, wave=wave, seed=float(i * 1.7))
        for i in range(5):                                                            # 根部的枯鞘
            t = i * TAU / 5 + .5
            o = A3(cos(t), sin(t), 0)
            l = np.linspace(0, 1, 4)
            P = np.outer(.03 * H + .10 * H * l ** 1.4, o) + np.outer(sink + (.17 * H - sink) * l, (0, 0, 1))
            ribbon(a, P, (-o[1], o[0], 0), w * 1.25 * np.array([.8, 1, .8, .1]), lambda c, m: mix("#4A4327", "#8C7C46", c.l), (-1, 0, 1), up=.5)
        a.out(coll, at)
    return build


Seagrass = blades("Seagrass", 16, .74, .0140, .46, ["#5C9A46", "#6BA84E", "#4E8842", "#7AB255"], "#B4CF6C", 7, .27, short=.45)
Weed = blades("Weed", 13, .86, .0195, .30, ["#659C40", "#7AAE48", "#568F3C", "#86B650"], "#C2D572", 8, .34, .07, wave=.55, short=.42)


def WeedLeaf(coll, at):
    """眼子菜：一丛细软弯茎，互生的长圆叶一片片半透的褐绿色，叶子往上举再垂下来，梢头几片嫩叶簇着。"""
    a = Asm("WeedLeaf")
    r, H = a.rng, .98
    sw = lambda V: .34 * np.clip(V[:, 2] / H, 0, 1) ** 1.4

    def leaf(p, g, L, W, q, lift, droop):
        d, m_, f = A3(cos(g), sin(g), 0), np.linspace(0, 1, 5), r.uniform(0, 6)
        P = p + np.outer(L * (m_ - .16 * m_ ** 3), d) + np.outer(L * (lift * m_ - droop * m_ ** 2.3), (0, 0, 1)) + np.outer(L * .10 * np.sin(m_ * 4 + f), (-d[1], d[0], 0))
        G = mix("#4C6A30", "#9DB24C", np.array([q]))[0] * r.uniform(.90, 1.12)
        ribbon(a, P, (-d[1], d[0], .16 * r.choice((-1, 1))), W * np.interp(m_, (0, .16, .45, .78, 1), (.14, .78, 1, .68, .04)), lambda c, m: pick(np.abs(m.e) < .02, G * 1.34 + .012, (G * (1.18 - .34 * np.abs(m.e))[:, None]) * (1 + .10 * np.sin(np.abs(m.e) * 16 + c.l * 5))[:, None]), (-1, 0, 1), sway=sw, up=.8,
               ruffle=lambda l_, e_: W * (.36 * np.abs(e_) + .26 * np.sin(l_ * 15 + e_ * 2 + f) * np.abs(e_)))
    for i in range(6):
        t, h = i * 2.39996 + r.normal(0, .25), H * r.uniform(.50, 1.05)
        o = A3(cos(t), sin(t), 0)
        l = np.linspace(0, 1, 10)
        C = np.outer(.02 + .035 * math.sqrt(i) + (.10 + .16 * r.random()) * l ** 1.6 + .035 * np.sin(l * r.uniform(5, 8) + i) * l, o) + np.outer(.055 * np.sin(l * r.uniform(4, 6.5) + 2 * i) * l, (-o[1], o[0], 0)) + np.outer(-.08 + (h + .08) * l, (0, 0, 1))
        sk = tubeskin(C, np.interp(l, (0, .8, 1), (.0052, .0030, .0012)), 4, caps=False)
        a.skin(sk.put("sway", lambda c: .34 * np.clip(c.z / H, 0, 1) ** 1.4), lambda c, m: mix("#5A5A2C", "#A2A855", c.l))
        k = 8 if h > .7 * H else 6
        for j in range(k):
            q = .14 + .80 * j / (k - 1)
            p = np.array([np.interp(q, l, C[:, e]) for e in range(3)])
            leaf(p, t + j * 2.5 + r.normal(0, .35), .185 * (1 - .40 * q) * r.uniform(.82, 1.18), .0215 * (1 - .22 * q), q, r.uniform(.45, .85), r.uniform(.55, .95))
        for j in range(3):                                                            # 梢头的嫩叶
            leaf(C[-1] - (0, 0, .012), t + j * TAU / 3 + .4, .070 * r.uniform(.8, 1.2), .0105, 1.08, 1.5, .5)
    a.out(coll, at)


def WeedPlume(coll, at):
    """金鱼藻：一根根毛茸茸的穗子，一轮轮细叉叶往上拢，越往梢越密，梢头收成一个绒球。"""
    a = Asm("WeedPlume")
    r, H = a.rng, .92
    sw = lambda V: .36 * np.clip(V[:, 2] / H, 0, 1) ** 1.4
    for i in range(5):
        t, h = i * 2.39996 + r.normal(0, .3), H * r.uniform(.48, 1.05)
        o = A3(cos(t), sin(t), 0)
        l = np.linspace(0, 1, 10)
        C = np.outer(.02 + .03 * math.sqrt(i) + (.06 + .15 * r.random()) * l ** 1.5 + .035 * np.sin(l * 6 + i) * l, o) + np.outer(.05 * np.sin(l * 5 + i * 2) * l, (-o[1], o[0], 0)) + np.outer(-.08 + (h + .08) * l, (0, 0, 1))
        sk = tubeskin(C, np.interp(l, (0, 1), (.0050, .0022)), 4, caps=False)
        a.skin(sk.put("sway", lambda c: .36 * np.clip(c.z / H, 0, 1) ** 1.4), lambda c, m: mix("#4B5A2E", "#7E9A48", c.l))
        n = int(7 + 9 * h / H)
        for j in range(n):
            q = .10 + .90 * (j / (n - 1)) ** .74                                      # 越往梢一轮挨着一轮
            p = np.array([np.interp(q, l, C[:, k]) for k in range(3)])
            L = .088 * (1 - .50 * q ** 4) * r.uniform(.88, 1.12)
            rise = .55 + .9 * q ** 3
            for k in range(6):
                g = k * TAU / 6 + j * .45 + r.normal(0, .08)
                d = A3(cos(g), sin(g), 0)
                m_ = np.linspace(0, 1, 3)
                P = p + np.outer(L * (m_ - .30 * m_ ** 2 * q), d) + np.outer(L * (rise * m_ + (.25 * q - .30) * m_ ** 2), (0, 0, 1))
                ribbon(a, P, (-d[1], d[0], .3), .0058 * np.array([.7, 1, .12]), lambda c, m, q=q: mix(mix("#35522A", "#6F9A44", c.l * .7 + q * .5), "#BFD673", np.clip(c.l * q * 1.5 - .3, 0, 1)), (-1, 1), sway=sw, up=.7)
    a.out(coll, at)


def Lily(coll, at):
    """睡莲：六片带缺口的圆叶浮在 z=0，一朵白花，几根细梗伸到水下。"""
    a = Asm("Lily", .8)
    r = a.rng
    for i, (x, y, R, t) in enumerate(((-.26, -.20, .235, .4), (.22, -.30, .215, 2.0), (.42, .08, .225, 3.4), (.10, .34, .205, 4.6), (-.36, .24, .215, 5.6), (-.52, -.02, .13, 1.2))):
        n = 12
        f = np.r_[np.linspace(.16, TAU - .16, n)] + t
        k = 1 + .03 * np.sin(4 * f + i)
        V = [(x, y, .006)] + [(x + R * .62 * q * cos(g), y + R * .62 * q * sin(g), .008) for g, q in zip(f, k)] + [(x + R * q * cos(g), y + R * q * sin(g), .013 + .006 * (j % 2)) for j, (g, q) in enumerate(zip(f, k))]
        F = [(0, 1 + j, 2 + j) for j in range(n - 1)] + [(1 + j, 1 + n + j, 2 + n + j, 2 + j) for j in range(n - 1)]
        l = np.r_[0, np.full(n, .62), np.ones(n)]
        G = ["#5E9E4B", "#6BAA50", "#559449", "#76B257"][i % 4]
        up = np.tile([0, 0, 1.0], (len(V), 1))
        a.skin(Skin(K.Piece(V, F), up, l=l, j=np.r_[0, np.arange(n), np.arange(n)]), lambda c, m, G=G: mix("#A8CF74", G, c.l * 1.7) * (1 + .055 * (np.floor(m.j) % 2 * 2 - 1))[:, None])
        a.skin(Skin(K.Piece(V, [(0,) + tuple(range(2 * n, n, -1))]), -up), flat("#A2685A"))
        a.skin(tubeskin([(x, y, .004), (x * .6, y * .6, -.32), (x * .2, y * .2, -.75)], (.006, .006, .005), 3, caps=False), flat("#7C8A48"))
    c = A3(-.02, .02, .012)
    for n, R, el, w, z, col in ((8, .125, .30, .036, .0, "#F6EFEA"), (7, .105, .72, .031, .012, "#FFFDF8"), (5, .078, 1.08, .025, .020, "#FFFFFF")):
        for i in range(n):
            t = i * TAU / n + z * 30
            o, s = A3(cos(t), sin(t), 0), A3(-sin(t), cos(t), 0)
            d = o * cos(el) + A3(0, 0, sin(el))
            b = c + A3(0, 0, z) + o * .012
            V = [b, b + d * R * .55 + s * w, b + d * R + A3(0, 0, R * .10), b + d * R * .55 - s * w]
            nn = unit(A3(0, 0, 1) * cos(el) - o * sin(el))
            for sd in (1, -1):
                g = (0, 1, 2, 3)[::sd]
                g = g if np.dot(np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]), nn * sd) > 0 else g[::-1]
                a.skin(Skin(K.Piece(V, [g]), np.tile(unit(nn * sd + A3(0, 0, .7)), (4, 1)), l=[0, .55, 1, .55]), lambda q, m, col=col: mix("#F4D9D6", col, q.l * 1.6))
    puff(a, c + A3(0, 0, .034), .020, flat("#F6C234"), 0.0, 6, .8, (-.6, .2, .9))
    a.out(coll, at)


# ============================================================================ surf：招牌
T.GLYPH.update({
    "冲": [[(.08, .84), (.21, .72)], [(.05, .12), (.26, .42)], [(.38, .74), (.38, .36), (.93, .36), (.93, .74), (.38, .74)], [(.655, .98), (.655, .02)]],
    "浪": T._W3 + [[(.62, .99), (.67, .90)], [(.42, .84), (.86, .84), (.86, .50), (.42, .50)], [(.42, .67), (.86, .67)], [(.42, .84), (.42, .05), (.60, .16)], [(.88, .40), (.70, .28)], [(.56, .50), (.72, .22), (.97, .04)]],
    "浮": T._W3 + [[(.90, .97), (.62, .91), (.36, .89)], [(.40, .80), (.46, .68)], [(.61, .81), (.64, .69)], [(.90, .81), (.80, .68)], [(.40, .57), (.85, .57), (.65, .43)], [(.65, .43), (.66, .06), (.54, .11)], [(.32, .32), (.98, .32)]],
    "潜": T._W3 + [[(.33, .87), (.62, .87)], [(.31, .71), (.63, .71)], [(.48, .98), (.46, .68), (.33, .51)], [(.49, .69), (.61, .54)], [(.68, .87), (.95, .87)], [(.66, .71), (.98, .71)], [(.82, .98), (.79, .68), (.67, .51)], [(.83, .69), (.97, .51)],
                    [(.44, .43), (.44, .03), (.86, .03), (.86, .43), (.44, .43)], [(.44, .23), (.86, .23)]],
})
CELLS = dict(b_surf=(.02, 1.36, 1.98, 1.98), b_dive=(.02, .70, 1.98, 1.32), b_chart=(.02, .02, .98, .66), b_flag=(1.02, .02, 1.98, .66))


def tex_surf():
    """两块招牌（冲浪、浮潜）、一张鱼类图、一块条纹布。"""
    def paint():
        p, r = K.Painter("TEX_M6_Surf", 1024, 2.0, "#D9D2C2", tile=False, seed=621), np.random.default_rng(6)

        def write(text, x, y, h, col, gap=1.14, w=.115):
            for i, ch in enumerate(text):
                n_ = len(T.GLYPH[ch])
                for s_ in T.GLYPH[ch]:
                    P = (np.asarray(s_, float) + r.normal(0, .005, (len(s_), 2))) * h + [x + i * h * gap, y]
                    d, ww = P[1:] - P[:-1], w * (.74 if n_ > 9 else 1.0) * h
                    for q, e in zip((P[1:] + P[:-1]) / 2, d):
                        L = float(np.linalg.norm(e)) + ww * 1.05
                        p.strokes(1, (L, L), (ww * .96, ww * 1.06), [col], xy=[q], ang=(math.atan2(e[1], e[0]), 0), flip=False, brush="flat", grain=.02, jit=.005, brk=(.35, .6))
                    if len(d) > 1:
                        T.at(p, P[1:-1], ww * .98, ww * .98, col, 0, "dab", da=0)

        def fishy(x, y, L, col, belly, s=1):
            T.at(p, [(x, y)], L * .74, L * .36, col, 0, "leaf", da=0, flip=False)
            T.at(p, [(x + s * L * .02, y - L * .06)], L * .50, L * .13, belly, 0, "leaf", da=0)
            for k in (-1, 1):
                T.at(p, [(x + s * L * .42, y + k * L * .09)], L * .26, L * .11, col, k * s * .7, "leaf", da=0, flip=False)
            T.at(p, [(x - s * L * .23, y + L * .03)], L * .06, L * .06, "#2A2A2E", 0, "dab", da=0)

        T.fill(p, 0, 0, 2, 2, ["#D9D2C2", "#D2CBBA"], n=12, over=1.05)
        for n, c, k in (("b_surf", ["#3E8C98", "#398490", "#46959F"], 5), ("b_dive", ["#F3EAD3", "#EEE3C8", "#F7F0DE"], 5), ("b_chart", ["#F5EDD8", "#F0E6CC"], 6)):
            T.fill(p, *CELLS[n], c, n=k, over=1.03, jit=.012, grain=.05)
        write("冲浪", .74, 1.455, .44, "#FBF5E4", 1.18)
        for k in range(3):                                                       # 三道浪头
            for j in range(9):
                t = j / 8
                T.at(p, [(.16 + .40 * t, 1.50 + k * .12 + .035 * sin(t * TAU * 1.5 + k))], .085, .030 - .006 * k, ["#FBF5E4", "#F2D57E", "#FBF5E4"][k], .035 * TAU * 1.5 / .40 * cos(t * TAU * 1.5 + k), "leaf", da=0)
        write("浮潜", .74, .795, .44, "#2F7F8E", 1.18)
        fishy(.36, 1.01, .46, "#F08A3C", "#FBD9A0", -1)
        for x, y, d in ((.60, 1.12, .030), (.64, 1.19, .022), (.61, 1.24, .016)):
            T.at(p, [(x, y)], d, d, "#8CC4CB", 0, "dab", da=0)
        for i, (c, b) in enumerate((("#2F78CE", "#F7CF4A"), ("#D9534C", "#F6C9B8"), ("#F2B632", "#FFF3D0"), ("#35A08F", "#F2A0A2"), ("#EE7A34", "#FFF6E6"), ("#5C7F93", "#E8EEE9"))):
            fishy(.27 + .46 * (i % 2), .52 - .18 * (i // 2), .30, c, b, 1 if i % 3 else -1)
        for k in range(8):
            x0, y0, x1, y1 = CELLS["b_flag"]
            w = (x1 - x0) / 8
            T.at(p, [(x0 + (k + .5) * w, (y0 + y1) / 2)], (y1 - y0) * 1.03, w * 1.10, ("#3E8C98", "#F6EFDC")[k % 2], pi / 2, da=0)
        return p.render()
    return K.tex("TEX_M6_Surf", paint)


def surf_mats():
    mats()
    c, b = tex_life()
    T.M.put("gear", K.mat_paint("MAT_M6_Gear", c, b, 1.0), K.mean_hex(c))        # 板、面镜、脚蹼、泳圈、浮标：和生物同一张笔触
    T.M.put("signb", K.mat_paint("MAT_M6_Sign", *tex_surf(), 2.0), np.ones(3))
    T.SIGN.update(CELLS)
    T.LIT = T.LIT + ("signb",)


# ---------------------------------------------------------------------------- 冲浪板
CREAM, RED, TEAL, YOLK = "#F8F0DD", "#D9503C", "#2F93A0", "#F3C23C"


def board(a, base, stripes, nose=None, under="#EDE2CB"):
    """长板：板面中心在原点、板面朝 +Z、板头朝 -Y。stripes = [(x0, x1, 颜色)]，nose = (到哪里, 颜色) 板头一段色块。"""
    y = np.array([-1.05, -1.035, -.99, -.90, -.74, -.50, -.20, .12, .42, .68, .87, .98, 1.035, 1.05])
    hw = np.array([.030, .080, .135, .192, .240, .270, .285, .283, .264, .228, .188, .152, .118, .085])
    th = .036 * np.interp(np.abs(y) / 1.05, (0, .5, .85, 1), (1, .95, .62, .30))
    rk = .165 * np.clip(-y / 1.05, 0, 1) ** 2.7 + .045 * np.clip(y / 1.05, 0, 1) ** 2.6
    e = np.array([(-1, 0), (-.95, .55), (-.78, .86), (-.40, .97), (0, 1), (.40, .97), (.78, .86), (.95, .55), (1, 0), (.90, -.62), (.55, -.95), (0, -1), (-.55, -.95), (-.90, -.62)])
    R = [np.stack([e[:, 0] * w, 0 * e[:, 0] + q, z + (e[:, 1] - 1) * h - (.036 - h) * .2], 1) for q, w, h, z in zip(y, hw, th, rk)]
    sk = Skin(PG.loft(R), d=np.tile(e[:, 1], len(y)), yy=np.repeat(y, len(e)))
    sk.put("sx", lambda q: q.x + np.where(q.d < -.3, 9.0, 0)).cut("sx", *[x for s in stripes for x in s[:2]])
    if nose:
        sk.cut("yy", nose[0])

    def col(c, m):
        q = np.broadcast_to(hexc(base), (len(c.x), 3))
        for x0, x1, k in stripes:
            q = pick((m.x > x0) & (m.x < x1) & (m.d > -.2), k, q)
        q = pick((m.yy < nose[0]) & (m.d > -.2), nose[1], q) if nose else q
        return pick(m.d < -.25, under, q)
    a.skin(sk, col, "gear")
    t = np.array([(0, 1), (.30, .55), (.75, .35), (1, 0), (.75, -.35), (.30, -.55)])       # 尾鳍
    R = [np.stack([.008 * k * t[:, 1], y0 + c * t[:, 0], 0 * t[:, 0] + z], 1) for z, y0, c, k in ((-.050, .70, .185, 1), (-.115, .755, .140, .85), (-.180, .825, .085, .6), (-.228, .895, .025, .3))]
    a.skin(Skin(PG.loft(R)), flat(stripes[0][2] if stripes else RED), "gear")


def Board(coll, at):
    a = Asm("Board", .6)
    board(a, CREAM, [(-.115, -.045, RED), (.020, .090, TEAL)])
    a.out(coll, at)


OLD, NEW = "#8C7154", "#B08E66"


def signboard(a, cell, w, z0, y, x=0.0, frame="#8C6B48"):
    """一块带框的木招牌，朝 -Y；高按图集比例。"""
    h = w * .62 / 1.96
    a.put(T.cbox(a.rng, x - w / 2, x + w / 2, y, y + .035, z0, z0 + h, .010, .001), "wood", frame, .02)
    T.picture(a, cell, x - w / 2 + .025, x + w / 2 - .025, z0 + .022, z0 + h - .022, y - .006, "signb")
    for q in (z0 + .012, z0 + h - .012):
        a.put(T.cbox(a.rng, x - w / 2 - .02, x + w / 2 + .02, y - .018, y + .03, q - .016, q + .016, .006), "wood", frame, .03)
    for q in (-1, 1):
        a.put(T.cbox(a.rng, x + q * w / 2 - .016, x + q * w / 2 + .016, y - .016, y + .03, z0, z0 + h, .006), "wood", frame, .03)
    return z0 + h


def Rack(coll, at):
    a = Asm("Rack")
    r = a.rng
    for x in (-1.32, 1.32):
        T.beam(a, (x, .16, -.35), (x + .015, .16, 2.86), .095, .095, "wood", OLD, up=(0, -1, 0), segs=4)
        T.beam(a, (x, .20, 1.75), (x, .98, -.12), .07, .07, "wood", OLD, up=(1, 0, 0), segs=2)
        T.beam(a, (x, .12, .11), (x, -.42, .11), .08, .08, "wood", OLD)
        for z in (2.62, 2.65, 2.68):
            a.put(K.lathe([(.070, -.014), (.078, 0), (.070, .014)], 8).move(x + .012, .16, z), "wood", "#D8C08C", .03, smooth=True)
    T.beam(a, (-1.52, .16, 2.78), (1.52, .16, 2.78), .10, .10, "wood", NEW, segs=4)
    for z in (.72, 1.52):
        T.beam(a, (-1.40, .085, z), (1.40, .085, z), .055, .085, "wood", NEW, up=(0, 0, 1), segs=3)
    T.beam(a, (-1.40, -.24, .13), (1.40, -.24, .13), .26, .045, "wood", NEW, segs=3)
    T.beam(a, (-1.40, -.385, .17), (1.40, -.385, .17), .035, .10, "wood", OLD, segs=3)
    for x in (-1.18, -.42, .42, 1.18):
        for z in (.72, 1.52):
            a.put(K.tube([(x, .10, z + .02), (x, -.10, z + .035), (x, -.24, z + .065)], (.022, .021, .019), 7), "wood", NEW, .04, smooth=True)
    s, c = sin(.10), cos(.10)
    R = np.array([(-1, 0, 0), (0, -s, -c), (0, -c, s)]).T
    for x, kw in ((-.80, dict(base=YOLK, stripes=[(-.030, .030, "#FBF5E4")], nose=(-.70, "#FBF5E4"))), (0.0, dict(base=CREAM, stripes=[(-.115, -.045, RED), (.020, .090, TEAL)])), (.80, dict(base=TEAL, stripes=[(-.150, -.090, "#F6EFDC"), (.090, .150, "#F6EFDC")], nose=(-.78, "#EE8A5E"))),):
        with a.at((x, -.205 + 1.05 * s, .165 + 1.05 * c), R=R):
            board(a, **kw)
    z1 = signboard(a, "b_surf", 1.24, 2.31, .10)
    for x in (-.45, .45):
        T.rod(a, [(x, .12, z1 - .02), (x, .12, 2.74)], .010, "wood", "#D8C08C")
    for x, z, h, k in ((-1.02, 0, .10, 5), (1.05, .0, .08, 4)):                     # 脚边两块压板的石头
        a.put(K.stone(r, .30, .24, .20).move(x * 1.05, -.52, .06), "gear", "#B9B2A4", .05)
    ob = a.out(coll, at, occ=.5, floor=True)
    T.put_col(coll, "Rack", 1, at, -1.42, 1.42, -.42, .26, 0, 2.25)
    for i, x in enumerate((-1.32, 1.32)):
        T.put_col(coll, "Rack", 2 + i, at, x - .06, x + .06, .10, .98, 0, 1.2)
    return ob


# ---------------------------------------------------------------------------- 面镜、呼吸管、脚蹼
HEAD, FOOT = A3(0, .010, 1.180), A3(.054, 0, .075)
HALF_LENS = [(0, 1.327), (.045, 1.329), (.072, 1.321), (.0865, 1.301), (.0885, 1.277), (.078, 1.254), (.052, 1.2395), (.022, 1.2345), (0, 1.236)]


def hero_geo(names):
    """从已导出的 hero 包读主角的静止网格（顶点、三角、sRGB 颜色）：面镜照着头发外轮廓做，也用来出贴合检查图。"""
    with open(os.path.join(X.OUT, "hero.json"), encoding="utf-8") as f:
        d = json.load(f)
    with open(os.path.join(X.OUT, "hero.bin"), "rb") as f:
        b = f.read()
    V, F, C, n = [], [], [], 0
    for o in d["objects"]:
        for p in o["parts"] if o["name"] in names else ():
            q = np.frombuffer(b, "<u2", p["v"] * 3, p["position"]).reshape(-1, 3) / 65535
            V.append(np.array(p["min"]) + q * (np.array(p["max"]) - p["min"]))
            F.append(np.frombuffer(b, "<u2" if p["it"] == "u16" else "<u4", p["n"], p["index"]).reshape(-1, 3).astype(int) + n)
            C.append((np.frombuffer(b, "u1", p["v"] * 4, p["col"]).reshape(-1, 4)[:, :3] / 255) ** 2 * 4)
            n += p["v"]
    return np.concatenate(V), np.concatenate(F), np.concatenate(C)


def hull2(P):
    """平面凸包，逆时针。"""
    P = sorted(map(tuple, P))
    h = []
    for q in (P, P[::-1]):
        s = []
        for p in q:
            while len(s) > 1 and (s[-1][0] - s[-2][0]) * (p[1] - s[-2][1]) - (s[-1][1] - s[-2][1]) * (p[0] - s[-2][0]) <= 0:
                s.pop()
            s.append(p)
        h += s[:-1]
    return np.array(h)


def lens_ring(n=28):
    P = np.array(HALF_LENS)
    P = np.concatenate([P, (P * [-1, 1])[-2:0:-1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]
    t = np.arange(n) / n * d[-1]
    Q = np.stack([np.interp(t, d, np.r_[P[:, i], P[0, i]]) for i in (0, 1)], 1)
    return .25 * np.roll(Q, 1, 0) + .5 * Q + .25 * np.roll(Q, -1, 0)


def goggles(a, frame, skirt, back, glass=None):
    """镜框（世界坐标，脸朝 -Y）。back(x, z) 给裙边贴到哪里；glass 给颜色就装上不透明镜片（陈列用），不给则敞着，能看见眼睛。"""
    Q = lens_ring()
    n = len(Q)
    o = unit(np.stack([Q[:, 0] * .8, Q[:, 1] - 1.282], 1))
    front = lambda x: -.151 + 3.4 * x * x
    sec = [(-.0065, .003), (-.001, -.002), (.0065, .001), (.0075, .017), (.0035, None), (-.0065, .016)]
    V = []
    for dr, dy in sec:
        q = Q + o * dr
        y = front(q[:, 0]) + (dy or 0) if dy is not None else np.array([back(x, z) for x, z in q])
        V.append(np.stack([q[:, 0], y, q[:, 1]], 1))
    V = np.array(V)
    k = len(sec)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) % k * n + (j + 1) % n, (i + 1) % k * n + j) for i in range(k) for j in range(n)]
    V = V.reshape(-1, 3)
    if sum(np.dot(V[f[0]], np.cross(V[f[1]], V[f[2]]) + np.cross(V[f[2]], V[f[3]])) for f in F) < 0:
        F = [f[::-1] for f in F]
    sk = Skin(K.Piece(V, F), i=np.repeat(range(k), n))
    sk.tag = np.repeat([0, 0, 0, 1, 1, 0], n).astype(float)
    a.skin(sk, lambda c, m: pick(m.tag > .5, skirt, frame), "gear", occ=.5)
    if glass:
        P = np.stack([Q[:, 0] * .95, front(Q[:, 0]) + .008, 1.282 + (Q[:, 1] - 1.282) * .95], 1)
        f = tuple(range(n))
        f = f if np.cross(P[1] - P[0], P[n // 3] - P[0])[1] < 0 else f[::-1]
        a.skin(Skin(K.Piece(P, [f]), np.tile([0, -1.0, 0], (n, 1)), z0=P[:, 2]), lambda c, m: mix(glass, "#E3F3F3", (c.z0 - 1.25) / .10), "gear", occ=.2)
    for x0, w in ((-.0735, .0042), (-.0635, .0019)):                                  # 镜片上两道反光
        P = [(x0 + q * .011 + e * w, front(x0) + .0055, 1.281 + q * .030) for e, q in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
        a.skin(Skin(K.Piece(P, [(0, 1, 2, 3)]), np.tile(unit(A3(0, -1, .5)), (4, 1))), flat("#FFFFFF"), "gear", occ=0)


def snorkel(a, P, tube, tip, dark="#2F3B45", n=17):
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n)
    Q = np.stack([spline(t, d, P[:, i]) for i in range(3)], 1)
    a.skin(tubeskin(Q, np.interp(np.linspace(0, 1, n), (0, .10, .14, 1), (.0070, .0080, .0112, .0112)), 7), lambda c, m: pick(m.l < .13, dark, pick(m.l > .88, tip, pick((m.l > .80) & (m.l < .84), tip, tube))), "gear", occ=.4)
    e = unit(Q[-1] - Q[-2])
    a.skin(Skin(K.lathe([(.0075, 0), (.001, .0004)], 7).turn(K.frame(e)[:, [1, 2, 0]]).move(*(Q[-1] + e * .0008))), flat(dark), "gear", occ=0)
    return Q


def Mask(coll, at):
    from mathutils.bvhtree import BVHTree
    V, F, _ = hero_geo(("HERO_skin", "HERO_hair"))
    V2, F2, _ = hero_geo(("HERO_skin",))
    all_, face, Vc = BVHTree.FromPolygons(V.tolist(), F.tolist()), BVHTree.FromPolygons(V2.tolist(), F2.tolist()), K.Vector
    a = Asm("Mask", 2.0)

    def back(x, z):
        h = face.ray_cast(Vc((x, -.4, z)), Vc((0, 1, 0)))[0]
        return h.y - .0015 if h is not None else -.07

    def reach(az, z):
        d = Vc((sin(az), -cos(az), 0))
        h = all_.ray_cast(Vc((0, .012, z)) + d * .5, -d)[0]
        return (h - Vc((0, .012, z))).length if h is not None else 0.0
    with a.at(-HEAD):
        goggles(a, TEAL, "#CFE4DF", back)
        for s in (-1, 1):
            a.put(T.cbox(a.rng, -.007, .007, -.014, .014, -.013, .013, .003, .0005).turn(0, 0, s * .45).move(s * .0965, -.110, 1.284), "gear", "#256F7B", 0)
        az = np.radians(np.arange(66, 296, 6))
        zf = lambda t: 1.284 + .018 * np.sin((t - az[0]) / (az[-1] - az[0]) * pi)
        P = [(.100, -.102), (-.100, -.102)] + [((q := max(reach(t, zf(t) + e) for e in (-.012, 0, .012)) + .0060) * sin(t), .012 - q * cos(t)) for t in az]
        H = hull2(P)                                                                  # 带子是绷紧的：沿头发外轮廓的凸包走，不陷进发束之间
        i0 = int(np.argmin(np.linalg.norm(H - P[0], axis=1)))
        H = np.roll(H, -i0, 0)
        i1 = int(np.argmin(np.linalg.norm(H - P[1], axis=1)))
        H = H[:i1 + 1]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]
        t = np.linspace(0, d[-1], 25)
        Q = np.stack([np.interp(t, d, H[:, i]) for i in (0, 1)], 1)
        ang = np.unwrap(np.arctan2(Q[:, 0], -(Q[:, 1] - .012)))
        ribbon(a, np.column_stack([Q, zf(ang)]), (0, 0, 1), .0115 * np.interp(np.linspace(0, 1, 25), (0, .1, .35, .65, .9, 1), (.75, .85, 1.25, 1.25, .85, .75)), flat("#2A7A87"), up=.15, mat="gear")
        w = max(reach(math.radians(q), z) for q in range(-84, -58, 4) for z in np.linspace(1.235, 1.33, 8)) + .0145
        x, y = -w * sin(math.radians(72)), .012 - w * cos(math.radians(72))
        P = [(-.002, -.121, 1.2205), (-.030, -.1385, 1.2130), (-.080, -.1330, 1.2060), (-.128, -.100, 1.2120), (x + .004, y - .012, 1.245), (x, y, 1.300), (x - .002, y + .008, 1.400), (x + .012, y + .028, 1.500), (x + .022, y + .046, 1.575)]
        snorkel(a, P, "#F7EFDC", "#E8543C")
        a.skin(Skin(PG.loft([np.array([(u, -.1165 - q, 1.2205 + v) for u, v in ((-.0135, 0), (-.007, .0062), (.007, .0062), (.0135, 0), (.007, -.0062), (-.007, -.0062))]) for q in (0, .009)])), flat("#2F3B45"), "gear", occ=0)
        a.put(T.cbox(a.rng, -.008, .008, -.016, .010, -.016, .016, .003, .0005).turn(0, 0, -.32).move(x + .006, y + .002, 1.292), "gear", "#256F7B", 0)
    a.out(coll, at, occ=.03, of="head")


def flippers(a, s, dark, lite, rib):
    """一只脚蹼（世界坐标，站在 z=0 上，s=1 左脚 -1 右脚）：鞋套包住靴头，后跟一圈带子，蹼面往外撇 12°。"""
    x0 = .057
    t = np.arange(10) * TAU / 10
    R = []
    for y, w, z in ((-.050, .0475, .080), (-.080, .0500, .079), (-.108, .0485, .071), (-.134, .0410, .058), (-.156, .0300, .034)):
        c, q = np.cos(t), np.sin(t)
        R.append(np.stack([s * (x0 + .002 + w * np.sign(c) * np.abs(c) ** .75), 0 * t + y, np.where(q > 0, .020 + (z - .020) * np.abs(q) ** .8, .020 - .027 * np.abs(q) ** .5)], 1))
    a.skin(Skin(PG.loft(R), i=np.repeat(range(5), 10)), lambda c, m: pick(m.i < 1, rib, dark), "gear", occ=.4)
    P = np.array([(-.044, -.055, .040), (-.045, .0, .044), (-.041, .036, .047), (-.022, .058, .048), (.002, .064, .048), (.026, .056, .048), (.042, .034, .047), (.045, .0, .044), (.047, -.055, .040)])
    ribbon(a, P * [s, 1, 1] + (s * x0, 0, 0), (0, 0, 1), .010, flat(dark), up=.1, mat="gear")
    f = s * .21
    d, sd = A3(sin(f), -cos(f), 0), A3(cos(f), sin(f), 0)
    e = [(-1, .5), (-.95, 1.6), (-.84, 1.6), (-.78, .4), (0, .5), (.78, .4), (.84, 1.6), (.95, 1.6), (1, .5), (.5, -.4), (-.5, -.4)]
    R = []
    for l, wi, wo, z in ((0, .034, .036, .022), (.07, .042, .050, .020), (.17, .054, .076, .015), (.27, .064, .098, .011), (.325, .067, .106, .010)):
        c = A3(s * (x0 + .002), -.112, z)
        R.append(np.array([c + d * (l + .020 * (abs(q) - .5) * (l > .3)) + sd * s * q * (wo if q > 0 else wi) + (0, 0, h * .0052) for q, h in e]))
    k = len(e)
    a.skin(Skin(PG.loft(R), i=np.repeat(range(5), k), q=np.tile(np.arange(k), 5)), lambda c, m: pick(((m.q < 3) | (m.q > 5) & (m.q < 8)) & (m.i < 3.99), dark, pick(m.i > 3, rib, lite)), "gear", occ=.4)


def _fin(s, name, bone):
    def build(coll, at):
        a = Asm(name, 1.6)
        with a.at(-FOOT * A3(s, 1, 1)):
            flippers(a, s, "#256F7B", YOLK, "#F9E08A")
        a.out(coll, at, occ=.06, of=bone)
    return build


FinL, FinR = _fin(1, "FinL", "foot.L"), _fin(-1, "FinR", "foot.R")


# ---------------------------------------------------------------------------- 小屋、浮标
def swimring(a, R, r, cols, n=16, m=7):
    """泳圈，平放，中心在原点。一截一色。"""
    t, u = np.arange(n) * TAU / n, np.arange(m) * TAU / m
    V = np.array([np.stack([(R + r * np.cos(u)) * cos(q), (R + r * np.cos(u)) * sin(q), r * np.sin(u)], 1) for q in t]).reshape(-1, 3)
    F = [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
    N = np.array([(cos(p) * cos(q), cos(p) * sin(q), sin(p)) for q in t for p in u])
    if np.dot(np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]]), N[0]) < 0:
        F = [f[::-1] for f in F]
    sk = Skin(K.Piece(V, F), N)
    sk.tag = np.repeat(np.arange(n), m).astype(float)
    a.skin(sk, lambda c, q: pick(np.floor(q.tag / 2) % 2 == 0, cols[0], cols[1]), "gear", occ=.5)


def thatch(a, e0, e1, r0, r1, nu, layers=6):
    """一面草坡：一层压一层，层边剪得参差。e0-e1 檐口，r0-r1 屋脊，从外面看左到右。"""
    e0, e1, r0, r1 = (A3(*q) for q in (e0, e1, r0, r1))
    nn = unit(np.cross(e1 - e0, (r0 + r1) / 2 - (e0 + e1) / 2))
    S_, W = float(np.linalg.norm((r0 + r1) / 2 - (e0 + e1) / 2)), float(np.linalg.norm(e1 - e0))
    u = np.linspace(0, 1, nu + 1)
    at_ = lambda q, h: (e0 + (r0 - e0) * q[:, None]) * (1 - u[:, None]) + (e1 + (r1 - e1) * q[:, None]) * u[:, None] + nn * np.reshape(h, (-1, 1))
    for k in range(layers):
        q0, q1 = k / layers, min(1.0, (k + 1.45) / layers)
        j = a.rng.normal(0, .012, nu + 1) + .012 * (np.arange(nu + 1) % 2)
        lo = np.full(nu + 1, q0) + j - (.02 if k == 0 else 0)
        rows = [at_(lo + .004, -.005 if k else -.06), at_(lo, .062 + a.rng.normal(0, .006, nu + 1)), at_((lo + q1) / 2, .066), at_(np.full(nu + 1, q1), .012)]
        V = np.concatenate(rows)
        n = nu + 1
        F = [(i * n + c, i * n + c + 1, (i + 1) * n + c + 1, (i + 1) * n + c) for i in range(3) for c in range(nu)]
        ln = np.r_[0, .07, .07 + S_ * (q1 - q0) / 2, .07 + S_ * (q1 - q0)]
        o = a.rng.uniform(0, 3, 2)
        uv = [(ln[i + b] + o[0], W * u[c + d] + o[1]) for i in range(3) for c in range(nu) for b, d in ((0, 0), (0, 1), (1, 1), (1, 0))]
        tone = a.rng.uniform(.90, 1.10, n) * (1.0 + .05 * (k % 2))
        a.put(K.Piece(V, F, None, np.array(uv)), "wood", "#DCC080", .02, k=np.concatenate([.52 * tone, 1.0 * tone, 1.02 * tone, .86 * tone]), smooth=True, occ=.6)


def Hut(coll, at):
    """海滩小屋：3 × 2.4 m 的板棚，草顶，柜台朝 -Y。"""
    a = Asm("Hut")
    r = a.rng
    W, D, H = 1.5, 1.2, 2.10
    PL = ["#B7966C", "#A98A62", "#C2A279", "#B08F68"]
    for x in np.arange(-W + .15, W, .30):                                          # 地板
        a.put(K.plank(r, 2 * D, .294, .045, segs=1).turn(0, 0, pi / 2).move(x, -D, .13), "wood", PL[r.integers(4)], .04)
    for x in (-W, W):
        for y in (-D, D):
            T.beam(a, (x, y, -.35), (x, y, H + .08), .12, .12, "wood", OLD, up=(0, -1, 0), segs=3)
    for y in (-D, D):
        T.beam(a, (-W - .10, y, H + .10), (W + .10, y, H + .10), .11, .11, "wood", OLD, segs=2)
    for x in (-W, W):
        T.beam(a, (x, -D - .10, H + .02), (x, D + .10, H + .02), .10, .10, "wood", OLD, segs=2)

    def planks(p0, d, n, w, z0, z1, cols):
        """一排竖板：从 p0 沿 d 排 n 块。板厚正中夹一张深色衬面，板缝里不透光。"""
        q0, q1 = A3(*p0), A3(*p0) + A3(*d) * n * w
        for g in ((0, 1, 2, 3), (3, 2, 1, 0)):
            a.put(K.Piece([q0 + (0, 0, z0 + .03), q1 + (0, 0, z0 + .03), q1 + (0, 0, z1 - .03), q0 + (0, 0, z1 - .03)], [g]).box_uv(r), "wood", "#5B4836", 0)
        for i in range(n):
            q = A3(*p0) + A3(*d) * (i + .5) * w
            a.put(K.plank(r, z1 - z0 + r.uniform(-.015, .015), w * .965, .028, segs=1, warp=.002).turn(K.frame((0, 0, 1), (d[1], -d[0], 0))).move(q[0], q[1], z0), "wood", cols[r.integers(len(cols))], .05)
    BL = ["#8FB9B8", "#86B0B0", "#9AC2BE", "#A4C4BA"]                                 # 刷过一层淡蓝漆的板
    planks((-W + .06, D, 0), (1, 0, 0), 15, .192, .10, H + .05, PL)
    planks((-W, -D + .06, 0), (0, 1, 0), 12, .19, .10, H - .02, BL)
    planks((W, -D + .06, 0), (0, 1, 0), 12, .19, .10, H - .02, BL)
    planks((-W + .06, -D, 0), (1, 0, 0), 15, .192, .08, .92, BL)
    for z in (.20, .84):
        T.beam(a, (-W + .05, -D - .028, z), (W - .05, -D - .028, z), .07, .024, "wood", "#F2EAD6", up=(0, -1, 0), segs=2)
    zc = 1.0
    for y in (-D - .22, -D - .03, -D + .16):                                          # 柜台板
        T.beam(a, (-W - .06, y, zc - .025), (W + .06, y, zc - .025), .186, .045, "wood", "#C9A877", segs=3)
    for x in (-1.2, 0, 1.2):
        T.beam(a, (x, -D - .02, .62), (x, -D - .27, zc - .05), .05, .05, "wood", OLD, up=(1, 0, 0))
    # 草顶
    ex, ey, ez, rx, rz = W + .42, D + .46, H + .02, .62, 3.22
    C4, G2 = [(-ex, -ey, ez), (ex, -ey, ez), (ex, ey, ez), (-ex, ey, ez)], [(-rx, 0, rz), (rx, 0, rz)]
    thatch(a, C4[0], C4[1], G2[0], G2[1], 17)
    thatch(a, C4[2], C4[3], G2[1], G2[0], 14)
    thatch(a, C4[1], C4[2], G2[1], G2[1], 12)
    thatch(a, C4[3], C4[0], G2[0], G2[0], 12)
    for q, g in ((0, 0), (1, 1), (2, 1), (3, 0)):                                  # 四条戗脊：一束束草压住接缝
        p0, p1 = A3(*C4[q]), A3(*G2[g])
        d = p1 - p0
        P = np.array([p0 - d * .02, p0 + d * .33, p0 + d * .66, p1]) + (0, 0, .035)
        a.put(K.tube(P, (.085, .080, .078, .085), 7, r, .05), "wood", "#CFB274", .03, smooth=True)
    for q0, q1, g0, g1 in ((0, 1, 0, 1), (2, 3, 1, 0), (1, 2, 1, 1), (3, 0, 0, 0)):          # 顶棚里子
        P = [A3(*C4[q1]), A3(*C4[q0]), A3(*G2[g0])] + ([A3(*G2[g1])] if g0 != g1 else [])
        a.put(K.Piece(np.array(P) - (0, 0, .09), [tuple(range(len(P)))]).box_uv(r), "wood", "#8B7048", 0, occ=.5)
    a.put(K.tube([(-rx - .16, 0, rz + .02), (-.2, 0, rz + .075), (.25, 0, rz + .07), (rx + .16, 0, rz + .03)], (.105, .125, .125, .105), 9, r, .05), "wood", "#CDB072", .02, smooth=True)
    for x in (-.55, -.18, .18, .55):
        a.put(K.lathe([(.125, -.020), (.142, 0), (.125, .020)], 10).turn(0, pi / 2, 0).move(x, 0, rz + .065), "wood", "#8E7046", .04, smooth=True)
        for s in (-1, 1):
            T.beam(a, (x + s * .03, -s * .10, rz + .24), (x - s * .03, s * .36, rz - .22), .035, .035, "wood", OLD, up=(1, 0, 0))
    # 招牌
    z1 = signboard(a, "b_dive", 1.90, 2.10, -ey - .10)
    for x in (-.78, .78):
        T.beam(a, (x, -ey - .06, 2.16), (x, -ey + .34, 2.62), .045, .045, "wood", OLD, up=(1, 0, 0))
        T.rod(a, [(x, -ey - .06, z1 - .02), (x, -ey + .42, z1 + .02)], .010, "wood", "#D8C08C")
    # 屋里：鱼类图、搁板、毛巾
    T.picture(a, "b_chart", -.52, .38, 1.22, 1.82, D - .035, "signb")
    for q in (1.20, 1.84):
        T.beam(a, (-.56, D - .045, q), (.42, D - .045, q), .035, .025, "wood", OLD)
    T.beam(a, (.55, D - .15, 1.42), (1.42, D - .15, 1.42), .24, .035, "wood", "#C9A877")
    T.beam(a, (-1.42, D - .15, 1.42), (-.68, D - .15, 1.42), .24, .035, "wood", "#C9A877")
    for i, (x, c) in enumerate(((.68, "#EE8A5E"), (.90, "#F6EFDC"), (1.12, "#5FB0B4"), (1.32, YOLK), (-1.28, "#5FB0B4"), (-1.04, "#F6EFDC"), (-.82, "#E8705A"))):
        for k in range(1 + (i % 2 == 0)):
            a.put(T.cbox(r, x - .085, x + .085, D - .25, D - .06, 1.44 + .055 * k, 1.49 + .055 * k, .018), "gear", c if k % 2 == 0 else "#FBF5E4", .03)
    # 柜台上：两副面镜、一双脚蹼、一只泳圈、一桶呼吸管
    for x, yaw, c, g in ((-1.08, .25, "#E8543C", "#7FC3CC"), (-.72, -.12, TEAL, "#8FCDD2")):
        with a.at((x, -D - .10, zc + .055), R=K.rot(-.55, 0, 0) @ K.rot(0, 0, yaw)):
            with a.at((0, .13 * 1.25, -1.275 * 1.25), R=np.eye(3) * 1.25):
                goggles(a, c, "#F1EDE0", lambda x_, z_: -.080 + 3.0 * x_ * x_, g)
    for s, x in ((1, -.26), (-1, -.26)):
        with a.at((x, -D - .02, zc + .004), yaw=.12 * s), a.at((0, 0, 0), R=np.eye(3) * 1.05):
            flippers(a, s, "#E8543C", "#F6D35A", "#FBF1C8")
    with a.at((.42, -D - .06, zc + .30), R=K.rot(pi / 2 - .22, 0, 0) @ K.rot(0, 0, .2)):
        swimring(a, .205, .078, ("#E8543C", "#FBF5E4"))
    a.put(K.lathe([(.085, 0), (.105, .20), (.112, .205), (.112, .222), (.095, .222), (.085, .06), (.001, .06)], 12, r, .01).move(1.08, -D - .06, zc), "gear", "#6FA9B4", .02, smooth=True)
    for q, c in ((.3, "#E8543C"), (1.9, YOLK), (3.4, "#3E8C98"), (4.9, "#E8705A")):
        o = A3(cos(q), sin(q), 0)
        b = A3(1.08, -D - .06, zc)
        a.skin(tubeskin([b + o * .03 + (0, 0, .07), b + o * .075 + (0, 0, .26), b + o * .115 + (0, 0, .42), b + o * .10 + (0, 0, .47), b + o * .05 + (0, 0, .485)], .013, 6), lambda k_, m, c=c: pick(m.l > .70, "#2F3B45", pick((m.l > .45) & (m.l < .55), "#FBF5E4", c)), "gear", occ=.4)
    # 侧墙和柱子上挂的
    for x, y, z, cs in ((-W - .10, -.35, 1.28, (YOLK, "#3E8C98")), (W + .10, -.40, 1.30, ("#5FB0B4", "#FBF5E4"))):
        with a.at((x, y, z), R=K.rot(0, pi / 2, 0)):
            swimring(a, .25, .085, cs)
        T.rod(a, [(x * .985, y, z + .42), (x, y, z + .30)], .008, "wood", "#D8C08C")
    for i, (c, l) in enumerate((("#256F7B", YOLK),)):                                     # 挂着的脚蹼，蹼面朝下
        for s in (1, -1):
            with a.at((W + .035, .28 + i * .42, 1.62), R=K.rot(0, 0, pi / 2) @ K.rot(pi / 2, 0, 0)), a.at((0, 0, 0), R=np.eye(3) * 1.1):
                flippers(a, s, c, l, "#FBF1C8")
    # 檐下一串三角旗
    x = np.linspace(-W - .15, W + .15, 14)
    y0, zz = -D - .13, 2.02 - .10 * (1 - (np.linspace(-1, 1, 14)) ** 2)
    T.rod(a, np.stack([x, 0 * x + y0, zz], 1), .005, "wood", "#EFE6CF", 4)
    for i in range(13):
        c = (x[i] + x[i + 1]) / 2
        zt = (zz[i] + zz[i + 1]) / 2
        P = np.array([(x[i] + .02, y0, zz[i]), (x[i + 1] - .02, y0, zz[i + 1]), (c, y0 - .02, zt - .20)])
        for f in ((0, 2, 1), (0, 1, 2)):
            a.put(K.Piece(P, [f]).box_uv(r), "gear", ("#E8543C", "#FBF5E4", "#3E8C98", YOLK)[i % 4], .02, sway=[0, 0, .05], occ=.2)
    ob = a.out(coll, at, occ=.55, floor=True)
    T.put_col(coll, "Hut", 1, at, -W - .08, W + .08, -D - .08, D + .08, 0, 2.3)
    T.put_col(coll, "Hut", 2, at, -W - .10, W + .10, -D - .33, -D, 0, 1.04)
    return ob


def Buoy(coll, at):
    a = Asm("Buoy", 1.0)
    pr = [(.020, -.300), (.170, -.275), (.262, -.180), (.298, -.040), (.300, .040), (.292, .125), (.215, .185), (.120, .390), (.092, .470), (.092, .540), (.060, .565), (.010, .570)]
    p = K.lathe(pr, 18)
    p.F.append(tuple(range(17, -1, -1)))
    a.skin(Skin(p, i=np.repeat(range(12), 18), j=np.tile(range(18), 12)), lambda c, m: pick(m.i < 3, "#C9432F", pick(m.i < 5, "#FBF6E8", pick(m.i < 6, "#E2523A", pick(m.i < 7, "#FBF6E8", pick(m.i < 8, "#E2523A", "#FBF6E8"))))), "gear")
    a.skin(Skin(K.lathe([(.300, .028), (.322, .040), (.322, .062), (.300, .074)], 18)), flat("#3A4A55"), "gear")
    a.put(K.lathe([(.004, .565), (.040, .580), (.046, .612), (.030, .645), (.004, .655)], 8), "gear", YOLK, 0, smooth=True)
    for q in range(3):
        t = q * TAU / 3 + .4
        o, s = A3(cos(t), sin(t), 0), A3(-sin(t), cos(t), 0)
        a.skin(tubeskin([o * .285 - s * .07 + (0, 0, .10), o * .345 - s * .05 + (0, 0, .118), o * .345 + s * .05 + (0, 0, .118), o * .285 + s * .07 + (0, 0, .10)], .012, 5), flat("#3A4A55"), "gear")
    a.skin(tubeskin([(0, 0, -.28), (.01, 0, -.42), (0, .01, -.62)], (.016, .012, .012), 5), flat("#8A7550"), "gear")
    a.out(coll, at, occ=.2)


# ============================================================================ 入口
FISH = [Carp, Trout, Bass, Smelt, Damsel, Clown, Butterfly, Bream, Mackerel, Parrot]
REEF = [(CoralStag, 0, 8), (CoralTable, 2.2, 8), (CoralBrain, 4.4, 8), (CoralFan, 6.0, 8), (CoralTube, 7.7, 8), (CoralBush, 9.1, 8), (Anemone, 10.3, 8), (Star, 11.2, 7.6), (Urchin, 11.2, 8.2), (Shell, 11.7, 7.8),
        (RockA, 0, 12), (RockB, 2.6, 12), (RockC, 6.4, 12), (Seagrass, 9.4, 11.6), (Weed, 10.6, 11.6), (WeedLeaf, 17.4, 11.6), (WeedPlume, 18.8, 11.6), (Arame, 12.0, 11.8), (Lily, 13.8, 11.6), (Kelp, 15.6, 12)]
TRI = dict(Carp=700, Trout=700, Bass=700, Smelt=200, Damsel=700, Clown=700, Butterfly=700, Bream=700, Mackerel=300, Parrot=700, Turtle=1600, Jelly=600, CoralStag=2200, CoralTable=1600, CoralBrain=1100, CoralFan=1800, CoralTube=1100, CoralBush=1400,
           Anemone=1100, RockA=700, RockB=700, RockC=700, Kelp=1400, Arame=900, Seagrass=1500, Weed=1500, WeedLeaf=2700, WeedPlume=4200, Lily=700, Board=900, Rack=5000, Hut=9000, Mask=1200, FinL=300, FinR=300)


def sealife():
    return [(f, i * 1.0, 0) for i, f in enumerate(FISH)] + [(Ray, 11.5, 0), (Turtle, 13.5, 0), (Jelly, 15.0, 0)] + REEF


def surf():
    return [(Board, 0, 0), (Rack, 3, 0), (Hut, 8, 0), (Buoy, 11.5, 0), (Mask, 13, 0), (FinL, 14, 0), (FinR, 14.6, 0)]


def main():
    for n in [q for q in K.argv() if not q.startswith("-")] or ["sealife", "surf"]:
        K.stage(floor=None)
        for m in [m for m in bpy.data.materials if m.name.startswith(("MAT_M5_Town_", "MAT_M6_"))]:
            bpy.data.materials.remove(m)
        (surf_mats if n == "surf" else mats)()
        coll = K.ensure_coll("AST_M6_" + n)
        print("【%s】" % n, flush=True)
        for fn, x, y in globals()[n]():
            name = fn.__name__ if fn.__name__ != "build" else next(k for k, v in globals().items() if v is fn)
            if not ONLY or name in ONLY:
                fn(coll, (x, y, 0))
        over = ["%s %d" % (o.name, K.tris_of(o)) for o in coll.objects if o.name in TRI and K.tris_of(o) > TRI[o.name]]
        if over:
            print("面数超了：", over, flush=True)
        if not ONLY:
            if over:
                raise SystemExit("面数超了")
            X.export(n, coll)
        if SHOT:
            for m in T.M.list:                                                  # 网页端单面绘制：检查图也剔除背面，翻面的一眼看得出来
                m.use_backface_culling = '"double"' not in m["wb_web"]
            shots(n, coll)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


# ---------------------------------------------------------------------------- 检查图
def plane(name, P, col, lo=-1.0, hi=-.5):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, q)) for q in P], [], [(0, 1, 2, 3)])
    me.materials.append(K.mat_flat("MAT_STAGE_" + name, col, lo=lo, hi=hi))
    ob = bpy.data.objects.new("STAGE_" + name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def row(k, coll, names, gap=.35, eye=(.25, -1.0, .42), lens=40, res=(1600, 900), aim=.45):
    """几件按宽度排成一排，取景自动套住。"""
    obs = [coll.objects[n] for n in names if n in coll.objects]
    if not obs:
        return
    show(coll, names)
    keep, x, lo = [o.location.copy() for o in obs], 0.0, []
    for o in obs:
        b = np.array(o.bound_box)
        o.location = (x - b[:, 0].min(), 0, 0)
        x += b[:, 0].max() - b[:, 0].min() + gap
        lo.append(b[:, 2].max())
    w, h = x - gap, max(lo)
    d = max(w * lens / 36 * 1.12, h * lens / 36 * res[0] / res[1] * 1.25) + .5
    c = A3(w / 2, 0, h * aim)
    K.shoot(os.path.join(SHOT, k + ".png"), c + unit(A3(*eye)) * d, c, lens, res, 16)
    for o, q in zip(obs, keep):
        o.location = q


def show(coll, names):
    for o in coll.objects:
        o.hide_render = o.name.split("_Fin")[0] not in names or o.name.startswith("COL_")


def shots(n, coll):
    pic = lambda k, eye, look, lens, res=(1600, 1000): K.shoot(os.path.join(SHOT, k + ".png"), eye, look, lens, res, 16)
    have = {o.name: o for o in coll.objects}
    want = os.environ.get("M6_VIEWS", "").split(",") if os.environ.get("M6_VIEWS") else None
    ok = lambda k: want is None or k in want
    if n == "sealife":
        fs = [f.__name__ for f in FISH if f.__name__ in have]
        if fs:                                                                 # 鱼统一放大到 1 m，两列排开，方便比形
            keep = {q: have[q].matrix_world.copy() for q in fs}
            show(coll, fs)
            bg = plane("Back", [(1.2, -6, -8), (1.2, 8, -8), (1.2, 8, 6), (1.2, -6, 6)], "#A9CBD3")
            rows = (len(fs) + 1) // 2
            for i, q in enumerate(fs):
                o = have[q]
                o.scale = (1 / o.dimensions[1],) * 3
                o.location = (0, 1.2 * (i % 2), -.72 * (i // 2))
            bpy.context.view_layer.update()
            c = (0, .6, -.72 * (rows - 1) / 2)
            if ok("fish_side"):
                pic("fish_side", (-9, c[1], c[2] + .3), c, 36 * 9 / max(2.6, .82 * rows), (int(1700 * min(1, 2.6 / (.82 * rows))), 1700) if rows > 3 else (1700, 1000))
            if ok("fish_oblique"):
                bg.hide_render = True
                pic("fish_oblique", (-6.6, c[1] - 5.6, c[2] + 4.2), c, 36 * 9.6 / max(2.7, .82 * rows), (int(1700 * min(1, 2.4 / (.82 * rows))), 1700) if rows > 3 else (1700, 1000))
            bpy.data.objects.remove(bg)
            for q in fs:
                have[q].scale, have[q].location = (1, 1, 1), keep[q].translation
        big = [q for q in ("Ray", "Turtle", "Jelly") if q in have]
        if big and ok("big"):
            show(coll, big)
            bg = plane("Deep", [(5, -8, -1.2), (22, -8, -1.2), (22, 9, -1.2), (5, 9, -1.2)], "#8FC0CC")
            fs = []
            for i, (q, eye, look, lens) in enumerate((("Ray", (.5, -1.9, 1.7), (0, .25, 0), 34), ("Turtle", (1.0, -2.0, 1.1), (0, -.05, 0), 44), ("Jelly", (.35, -.95, .30), (0, 0, -.12), 44),
                                                      ("Ray", (-.6, -1.7, -.9), (0, .2, 0), 32), ("Turtle", (-.35, -1.6, .35), (0, -.4, 0), 50), ("Turtle", (.3, .4, 2.6), (0, 0, 0), 48))):
                if q in have:
                    o = have[q].location
                    bg.hide_render = eye[2] < 0
                    fs.append(K.shoot(os.path.join(SHOT, "big_%d.png" % i), o + K.Vector(eye), o + K.Vector(look), lens, (800, 640), 16))
            K.montage(os.path.join(SHOT, "big.png"), fs, 3, (800, 640))
            bpy.data.objects.remove(bg)
        sand = plane("Sand", [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], "#DCCBA0", .42, 1.30)
        for k, names, kw in (("coral1", ("CoralStag", "CoralTable", "CoralBrain", "CoralFan"), {}), ("coral2", ("CoralTube", "CoralBush", "Anemone"), {}), ("small", ("Star", "Urchin", "Shell"), dict(gap=.08, eye=(.2, -1, .7))),
                             ("rocks", ("RockA", "RockB", "RockC"), {}), ("weeds", ("Seagrass", "Weed", "WeedLeaf", "WeedPlume"), dict(eye=(.2, -1, .5))), ("kelp", ("Kelp",), dict(res=(900, 1100), eye=(.2, -1, .02), aim=.5))):
            if ok(k):
                row(k, coll, names, **kw)
        bpy.data.objects.remove(sand)
        return
    sand = plane("Sand", [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], "#E8D9B4", .42, 1.30)
    for o in coll.objects:
        o.hide_render = o.name.startswith("COL_")
    if ok("rack") and "Rack" in have:
        if "Board" in have:
            have["Board"].location, have["Board"].rotation_euler = (.3, -1.6, .35), (.5, 0, .9)
        pic("rack", (.9, -6.8, 1.9), (2.4, 0, 1.25), 34)
    if ok("hut") and "Hut" in have:
        pic("hut", (5.6, -6.4, 1.9), (8.3, 0, 1.45), 34)
        pic("hut_counter", (7.6, -3.6, 1.75), (7.9, -1.1, 1.15), 34)
        pic("hut_side", (13.0, -3.6, 2.4), (8.6, 0, 1.4), 36)
    if ok("buoy") and "Buoy" in have:
        sand.hide_render = True
        pic("buoy", (10.6, -1.9, .7), (11.5, 0, .08), 48, (900, 900))
        sand.hide_render = False
    if ok("fit") and "Mask" in have:                                             # 戴到主角头上、脚上看贴合
        V, F, C = hero_geo(("HERO_skin", "HERO_hair", "HERO_cloth"))
        a = K.Geo().add(K.Piece(V + (20, 0, 0), F), C, smooth=True)
        hero = a.to_object("STAGE_Hero", bpy.context.scene.collection, PG.mat_vcol("MAT_STAGE_Hero"))
        e = Asm("STAGE_Eyes")
        for s in (-1, 1):
            t = np.arange(12) * TAU / 12
            P = np.stack([20 + s * .039 + .0125 * np.cos(t), np.full(12, -.1115), 1.2835 + .0190 * np.sin(t)], 1)
            e.skin(Skin(K.Piece(P, [tuple(range(12))])), flat("#4A2A1C"), "gear")
        e = e.done(coll, (0, 0, 0), None, occ=0)
        have["Mask"].location = K.Vector(HEAD + A3(20, 0, 0))
        for q, s in (("FinL", 1), ("FinR", -1)):
            if q in have:
                have[q].location = K.Vector(FOOT * A3(s, 1, 1) + A3(20, 0, 0))
        bpy.context.view_layer.update()
        fs = []
        for i, (eye, look, lens) in enumerate((((20, -1.0, 1.33), (20, 0, 1.31), 70), ((19.45, -.85, 1.42), (20, 0, 1.32), 70), ((19.0, .15, 1.36), (20, 0, 1.33), 70), ((20.55, .85, 1.48), (20, 0, 1.32), 70), ((19.4, -1.0, .75), (20, -.12, .05), 60), ((20.9, -1.9, 1.3), (20, 0, .78), 40))):
            K.shoot(os.path.join(SHOT, "fit_%d.png" % i), eye, look, lens, (800, 700), 16)
            fs.append(os.path.join(SHOT, "fit_%d.png" % i))
        K.montage(os.path.join(SHOT, "fit.png"), fs, 3, (800, 700))
        bpy.data.objects.remove(hero)
    bpy.data.objects.remove(sand)


if __name__ == "__main__":
    main()
