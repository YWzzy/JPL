"""《风过青湾》M14 雨具：行人的雨伞、雨衣，撑伞和顶风走的动作，主角的透明伞，被风吹跑的草帽。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python scripts/m14_rain.py -- pack anim

写出 rainwear.json/.bin（网格）和 rainwear-anim.json/.bin（动作）。参数可以只给 pack 或 anim；M14_SHOOT=目录 时读回来出检查图。
人物、骨架、图集、步法全部借 m7_folk，不改 people.*：
  雨衣   <人名>_rain、<人名>_rain_mid：整个人重做一份。先照这个人穿好衣服、背好包的真实轮廓量一圈（Env），雨衣比它大一指，
         盖在里面的面直接删掉，所以怎么动都不会从雨衣里戳出来。戴帽子的不戴兜帽，没戴帽子的把兜帽罩上。
  雨伞   Brolly_plain（可染色）、Brolly_clear（透明塑料伞，伞面另一种材质 MAT_M14_Vinyl）、Brolly_kid、Brolly_wagasa（蛇の目伞）。
         跟着握伞的手走：静止姿势里伞杆沿 -Y（小臂平抬后就竖直了，和金刚杖同一个办法）。_mid 是远处用的。
         收伞由页面在顶点着色器里做：离伞杆越远的点越往下并拢，尺寸写在 props（top 伞顶到手心、R 半径）。
  动作   把 m7_folk 的动作重放一遍，每一帧在解算前改掉握伞的那条手臂；of 写原来的动作名，手里的包、手杖照旧跟着画。
"""
import importlib.util
import json
import math
import os
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m7_folk", S + "/m7_folk.py")
F7 = importlib.util.module_from_spec(spec)
sys.modules["m7_folk"] = F7
spec.loader.exec_module(F7)
K, X = F7.K, F7.X
A3, D, TAU, pi, unit, sm, rings, sweep, ball, rbox, flip = F7.A3, F7.D, F7.TAU, math.pi, F7.unit, F7.sm, F7.rings, F7.sweep, F7.ball, F7.rbox, F7.flip
IDX, REST, SH, ARM, UP, FO, GRIP = F7.IDX, F7.REST, F7.SH, F7.ARM, F7.UP, F7.FO, F7.GRIP

# 谁穿雨衣：hem 下摆高度（基准身高里的米）、hood 罩不罩兜帽、tints 可染的颜色
COATS = dict(
    Kid=dict(hem=.560, hood=False, tint="#F4C22E", tints="#F4C22E,#F4C22E,#F08A3C,#6FB7DB", boots="rubber:#D9533B", band=True),
    GrandmaF=dict(hem=.560, hood=True, tint="#B9A3CF", tints="#B9A3CF,#8FB9C6,#E3A9A0", boots=None),
    FarmerM=dict(hem=.600, hood=False, tint="#4F7A5C", tints="#4F7A5C,#3F5F86,#C9B25E", boots=None),
    HikerM=dict(hem=.620, hood=False, tint="#E07A2E", tints="#E07A2E,#2F7F96,#C9463A", boots=None),
    HikerF=dict(hem=.600, hood=False, tint="#D9527A", tints="#D9527A,#3E93A8,#E3B23C", boots=None),
    TouristF=dict(hem=.600, hood=True, tint="#F2EFE6", tints="#F2EFE6,#A9D3DE,#F3C9C4,#F1DC8E", boots=None),
    StudentF=dict(hem=.580, hood=True, tint="#7FB6D6", tints="#7FB6D6,#F0C9CF,#EADFB8", boots=None),
)


# ============================================================================ 量轮廓
class Env:
    """照着已经穿好衣服的人量出的外轮廓：躯干按（方位, 高度）、手臂按离肩的距离、头按（方位, 高度）。"""

    def __init__(self, f, hem, na=36):
        P, W, B = [], [], []
        at = 0
        for V, L, T, w in zip(f.g.V, f.g.L, f.g.T, f.W):         # 面上多取几个点，光看顶点会漏掉大平面的中间
            s = np.r_[0, np.cumsum(T)[:-1]]
            for i, k in zip(s, T):
                q = L[i:i + k] - at
                v, ww = V[q], w[q]
                P += [v, (v + np.roll(v, -1, 0)) / 2, v.mean(0)[None]]
                W += [ww, (ww + np.roll(ww, -1, 0)) / 2, ww.mean(0)[None]]
            at += len(V)
        P, W = np.concatenate(P), np.concatenate(W)
        g = lambda *n: sum(W[:, IDX[k]] for k in n)
        arm, head = g("upperarm.L", "upperarm.R", "forearm.L", "forearm.R", "hand.L", "hand.R"), g("head")
        self.na, self.a = na, np.arange(na) * TAU / na
        # —— 躯干 ——
        b = P[(arm < .35) & (head < .3) & (P[:, 2] > hem - .10) & (P[:, 2] < 1.43)]
        self.z = np.r_[hem, np.linspace(hem + .07, 1.26, 11), 1.30, 1.34, 1.375, 1.404]
        self.yc = np.array([np.mean([q[:, 1].min(), q[:, 1].max()]) if len(q) else 0 for q in (b[np.abs(b[:, 2] - z) < .05] for z in self.z)])
        self.yc = np.convolve(np.pad(self.yc, 2, "edge"), np.ones(5) / 5, "valid")
        self.yc[-3:] = np.interp(self.z[-3:], [1.34, 1.404], [self.yc[-4], .012 - f.hunch])
        self.r = self.table(b, self.z, self.yc, .045, .045)
        r = self.r
        for i in range(len(self.z)):                             # 一圈里凹进去的地方，布是绷直的
            r[i] = self.hull(r[i])
        top = np.nonzero(self.z <= 1.265)[0][-1]
        for i in range(top - 1, -1, -1):                         # 往下垂：上面宽到哪儿，下面至少差不多宽，越往下再放开一点
            dz = self.z[i + 1] - self.z[i]
            r[i] = np.maximum(r[i], r[i + 1] * (1 - .10 * dz) + .055 * dz)
        for _ in range(2):
            s = (np.roll(r, 1, 1) + 2 * r + np.roll(r, -1, 1)) / 4
            s[1:top] = (s[:top - 1] + 2 * s[1:top] + s[2:top + 1]) / 4
            r = np.maximum(s, self.r * .985)
        self.r = r = r + np.interp(self.z, [hem, .95, 1.30, 1.404], [.034, .020, .012, .007])[:, None]
        # 肩头：每个方位各有各的高度（背着包的那几面高出一截），从那里收进领口，不是到同一个高度一刀切平
        i0, yn = top, self.yc[-1]
        x, y = b[:, 0], b[:, 1] - self.yc[i0]
        ang, rad = np.arctan2(x, -y) % TAU, np.hypot(b[:, 0], b[:, 1] - yn)
        zs = np.zeros(na)
        for j, q in enumerate(self.a):
            m = (np.abs((ang - q + pi) % TAU - pi) < TAU / na * 1.2) & (rad > .105) & (b[:, 2] > 1.20)
            zs[j] = b[m][:, 2].max() if m.any() else 1.335
        zs = np.clip(np.maximum(zs, np.maximum(np.roll(zs, 1), np.roll(zs, -1)) - .012), 1.325, 1.425)
        for _ in range(3):
            zs = np.maximum((np.roll(zs, 1) + 2 * zs + np.roll(zs, -1)) / 4, zs - .004)
        full, nk = np.maximum(r[i0], self.table(b[b[:, 2] > 1.20], np.array([1.30]), self.yc[[i0]], .10, .05)[0] + .014), .082
        self.zz = np.repeat(self.z[:, None], na, 1)              # 这一圈在各方位真正的高度
        self.zz[i0 + 1], self.zz[i0 + 2], self.zz[i0 + 3] = np.maximum(zs - .042, 1.272), zs - .004, zs * .55 + 1.404 * .45 + .010
        r[i0 + 1], r[i0 + 2], r[i0 + 3], r[i0 + 4] = full * .985, full * .90, full * .42 + nk * .58, nk
        self.yc[i0 + 1:i0 + 5] = [self.yc[i0], self.yc[i0] * .9 + yn * .1, self.yc[i0] * .42 + yn * .58, yn]
        # —— 手臂（右边镜像过来一起量）——
        q = P[arm > .5] * [1, 1, 1]
        q[:, 0] = np.abs(q[:, 0])
        t = (q - SH) @ ARM
        rad = np.linalg.norm(q - SH - np.outer(t, ARM), axis=1)
        tk = np.array([k[0] for k in F7.ARM_M])
        self.arm = [(tt, max(a, min(rad[np.abs(t - tt) < .035].max() if (np.abs(t - tt) < .035).any() else 0, .085)) + .013 * sm(-.004, .06, tt), max(c, min(rad[np.abs(t - tt) < .035].max() if (np.abs(t - tt) < .035).any() else 0, .085)) + .013 * sm(-.004, .06, tt)) for tt, a, c in F7.ARM_M]
        for i in range(4):                                       # 肩头的圆弧照原样，只放大一圈
            tt, a, c = F7.ARM_M[i]
            self.arm[i] = (tt - .006, a * 1.10 + .008, c * 1.10 + .008)
        # —— 头 ——
        h = P[(head > .6)]
        self.top, self.hc = h[:, 2].max(), A3(0, (h[:, 1].max() + h[h[:, 2] > 1.60][:, 1].min()) / 2, 0)
        self.hz = 1.392 + (self.top + .020 - 1.392) * np.array([0, .12, .26, .41, .56, .70, .82, .91, .97, 1.0])
        hr = self.table(h, self.hz, np.full(len(self.hz), self.hc[1]), .03, .05)
        for i in range(len(hr)):
            hr[i] = self.hull(hr[i])
        for i in range(4, -1, -1):
            hr[i] = np.maximum(hr[i], hr[i + 1] * (.96 if i > 1 else .88))
        full = hr[3:6].max(0)
        fr = np.array([1, 1, 1, 1, 1, .97, .86, .66, .40, .04])[:, None]
        self.hr = np.minimum(np.maximum(hr, full * .90 * fr), full * 1.02 * np.maximum(fr, .04)) * np.r_[np.ones(9), .2][:, None] + .017 * np.r_[np.ones(8), .8, .2][:, None]

    def table(self, P, zs, yc, dz, floor):
        out = np.zeros((len(zs), self.na))
        for i, z in enumerate(zs):
            q = P[np.abs(P[:, 2] - z) < dz]
            if not len(q):
                out[i] = out[i - 1] if i else floor
                continue
            x, y = q[:, 0], q[:, 1] - yc[i]
            a, r = np.arctan2(x, -y) % TAU, np.hypot(x, y)
            for j, b in enumerate(self.a):
                d = np.abs((a - b + pi) % TAU - pi)
                m = d < TAU / self.na * 1.1
                out[i, j] = (r[m] * np.cos(d[m])).max() if m.any() else 0
        for i in range(len(zs)):                                 # 没量到的方位用两旁的补
            z = out[i] <= 0
            if z.all():
                out[i] = floor
            elif z.any():
                k = np.nonzero(~z)[0]
                out[i] = np.interp(np.arange(self.na), np.r_[k - self.na, k, k + self.na], np.tile(out[i][k], 3))
        return out

    def hull(self, r):
        """极坐标一圈的凸包。"""
        p = np.stack([np.sin(self.a) * r, np.cos(self.a) * r], 1)
        n = len(p)
        out = r.copy()
        for j in range(n):
            u = p[j] / max(r[j], 1e-9)
            for i in range(1, n // 2):
                for k in range(1, n // 2):
                    if i + k >= n // 2:
                        break
                    a, b = p[(j - i) % n], p[(j + k) % n]
                    d = np.array([[u[0], a[0] - b[0]], [u[1], a[1] - b[1]]])
                    det = d[0, 0] * d[1, 1] - d[0, 1] * d[1, 0]
                    if abs(det) > 1e-9:
                        out[j] = max(out[j], (a[0] * d[1, 1] - a[1] * d[0, 1]) / det)
        return out

    def at(self, T, zs, a, z):
        a, z = np.broadcast_arrays(np.asarray(a, float) % TAU, np.asarray(z, float))
        j = a / TAU * self.na
        j0 = np.floor(j).astype(int)
        t = j - j0
        i = np.clip(np.searchsorted(zs, z, "right") - 1, 0, len(zs) - 2)
        k = np.clip((z - zs[i]) / (zs[i + 1] - zs[i]), 0, 1)
        g = lambda ii: T[ii, j0 % self.na] * (1 - t) + T[ii, (j0 + 1) % self.na] * t
        return g(i) * (1 - k) + g(i + 1) * k

    def pt(self, a, z, off=0.0):
        """雨衣表面。竖着垂的几道褶越往下越深。"""
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        lo = sm(1.12, self.z[0], z)
        r = self.at(self.r, self.z, a, z) + off + .010 * lo * (np.sin(7 * a + 1.3 * np.sin(z * 9)) * .6 + np.sin(11 * a + 2) * .4 + .6)
        return np.stack([r * np.sin(a), np.interp(z, self.z, self.yc) - r * np.cos(a), self.at(self.zz, self.z, a, z) + np.asarray(off, float) * sm(1.27, 1.35, z)], -1)

    def hood(self, a, z, off=0.0):
        r = self.at(self.hr, self.hz, a, z) + off
        return np.stack([r * np.sin(a), self.hc[1] - r * np.cos(a), z + np.asarray(off, float) * sm(self.hz[5], self.hz[8], z)], -1)


def w_coat(V):
    up = V[:, 2] > .97
    return np.where(up[:, None], F7.w_torso(V), F7.w_skirt(V, .35))


def strip(f, drop):
    """删掉四角都被盖住的面，连同用不到的点。drop(V, W) → 逐点布尔。"""
    g, N, W, O, Y, R, at = K.Geo(), [], [], [], [], [], 0
    for i, V in enumerate(f.g.V):
        L, T, uv = f.g.L[i] - at, f.g.T[i], f.g.uv[i]
        at += len(V)
        hid = drop(V, f.W[i])
        s = np.r_[0, np.cumsum(T)[:-1]]
        keep = [k for k in range(len(T)) if not hid[L[s[k]:s[k] + T[k]]].all()]
        if not keep:
            continue
        F = [L[s[k]:s[k] + T[k]] for k in keep]
        used = np.unique(np.concatenate(F))
        re = np.full(len(V), -1)
        re[used] = np.arange(len(used))
        g.add(K.Piece(V[used], [tuple(int(q) for q in re[q]) for q in F], f.g.w[i][keep], np.concatenate([uv[s[k]:s[k] + T[k]] for k in keep])), f.g.c[i][used], smooth=True)
        for a, b in ((N, f.N), (W, f.W), (O, f.O), (Y, f.Y), (R, f.R)):
            a.append(np.asarray(b[i])[used])
    f.g, f.N, f.W, f.O, f.Y, f.R = g, N, W, O, Y, R


# ============================================================================ 雨衣
def coat(f, c):
    """给攒好的人 f 罩上雨衣。"""
    hem, hood, t1 = c["hem"], c["hood"], .470
    e = Env(f, hem)
    J = lambda W, *n: sum(W[:, IDX[k]] for k in n)

    def hidden(V, W):
        arm, head, nk = J(W, "upperarm.L", "upperarm.R", "forearm.L", "forearm.R", "hand.L", "hand.R"), J(W, "head"), J(W, "neck")
        q = V * [1, 1, 1]
        q[:, 0] = np.abs(q[:, 0])
        t = (q - SH) @ ARM
        boot = (V[:, 2] < .275) & (J(W, "foot.L", "foot.R", "toe.L", "toe.R", "shin.L", "shin.R") > .5) if c["boots"] else np.zeros(len(V), bool)
        lid = (V[:, 2] > 1.38) & (nk < .55) & (V[:, 1] > e.hc[1] - .012) if hood else np.zeros(len(V), bool)       # 兜帽里的后脑勺
        return np.where(arm > .5, t < t1 - .045, (head < .35) & (nk < .55) & (V[:, 2] > hem + .055) & (V[:, 2] < 1.44)) | boot | lid
    strip(f, hidden)
    f.z = "shell"
    n = f.n(28, 12)
    a = np.arange(n) * TAU / n
    zs = np.array([hem, hem + .012, hem + .10, .74, .86, .97, 1.08, 1.18, 1.26, 1.30, 1.34, 1.375, 1.404]) if not f.mid else np.array([hem, .85, 1.10, 1.30, 1.34, 1.404])
    zs = np.array(sorted({z for z in zs if z >= hem}))
    rows = [e.pt(a, np.full(n, z)) for z in zs]
    kk = [1.0] * len(zs)
    if not f.mid:                                                # 下摆往里折一圈，看得见里子
        rows.insert(0, e.pt(a, np.full(n, hem + .05), -.012))
        kk = [.50, .78] + kk[1:]
    p = rings(np.array(rows))
    dent = np.concatenate([np.clip(-(np.sin(7 * a + 1.3 * np.sin(z * 9)) * .6 + np.sin(11 * a + 2) * .4), 0, 1) * float(sm(1.12, hem, z)) for z in np.r_[[] if f.mid else hem + .05, zs]])
    f.add(p, "dye", w_coat(p.V), np.repeat(kk, n) * (1 - .20 * dent))
    F7.sleeve(f, "dye", t1, 1.0, 9, None if f.mid else (.020, "shell:dye"), knots_=e.arm)
    # 领子：没有兜帽的立起一圈；背后再压一道收着的帽兜
    if not hood:
        r0 = [(1.396, .004), (1.425, .010), (1.440, .013), (1.438, .006), (1.400, -.002)]
        m = f.n(16, 8)
        b = np.arange(m) * TAU / m
        ring = lambda z, o: np.stack([(np.interp(z, [1.39, 1.44], [.080, .076]) + o) * np.sin(b), e.yc[-1] - (np.interp(z, [1.39, 1.44], [.080, .076]) + o) * np.cos(b) * 1.02, np.full(m, z) + .008 * np.cos(b + pi)], 1)
        q = rings(np.array([ring(z, o) for z, o in (r0 if not f.mid else r0[:3])]))
        f.add(q, "dye", "chest", np.repeat([.85, 1, 1.06, .8, .5][:len(r0) if not f.mid else 3], m))
    else:
        op = lambda u: np.radians(np.interp(u, [0, .10, .24, .42, .58, .70, .80, .88, 1], [16, 34, 56, 66, 64, 54, 30, 0, 0]))
        hz = e.hz if not f.mid else e.hz[[0, 2, 4, 6, 8, 9]]
        m = f.n(17, 9)
        G = np.array([e.hood(np.linspace(op(u), TAU - op(u), m), np.full(m, z)) for z, u in zip(hz, (hz - hz[0]) / (hz[-1] - hz[0]))])
        # 帽口往前探一点，像真的兜帽檐；最底下一圈收进领口
        rim = np.exp(-((np.linspace(0, 1, m)[None] - np.array([0, 1])[:, None]) / .07) ** 2).sum(0)
        G[1:-2, :, 1] -= .014 * rim
        G[0, :, :2] = (G[0, :, :2] - e.hc[:2]) * .80 + [0, e.yc[-1] * .5 + e.hc[1] * .5]
        q = F7.slab(G, .007, True) if not f.mid else rings(G, closed=False)
        w = F7.wt(len(q.V), head=sm(1.43, 1.50, q.V[:, 2]), neck=sm(1.50, 1.44, q.V[:, 2]) * .6, chest=sm(1.44, 1.41, q.V[:, 2]) * .8)
        k = np.ones(len(q.V))
        if not f.mid:
            k[len(q.V) // 2:] = .62
        f.add(q, "dye", w, k)
    if not f.mid:
        # 前襟：一条压边、四粒按扣，两个斜插袋的盖，胸前一道反光条（孩子的那件）
        z = np.linspace(hem + .02, 1.392, 9)
        for s, q in ((.115, .80), (-.02, 1.08)):
            P = e.pt(np.full(9, s), z, .0045)
            r, nn = F7.ribbon(P, unit(e.pt(np.full(9, s), z, .03) - P), .006 if s > 0 else .030, False)
            f.add(r, "dye", w_coat(r.V), q, nrm=nn)
        for v in np.linspace(hem + .16, 1.34, 5):
            F7.dot(f, e.pt, .045, v, .0085, "metal:#D9D4C8", w_coat, 7, .0075)
        for s in (1, -1):
            ang = np.linspace(.62, 1.05, 4) * s
            R = [e.pt(ang, np.full(4, zz) + .02 * (np.abs(ang) - .8), o) for zz, o in ((.905, .004), (.904, .010), (.870, .011), (.868, .004))]
            r = rings(np.array(R[::-1] if s > 0 else R), closed=False)
            if (F7.vnormals(r).mean(0) @ unit(e.pt(.8 * s, .89, .05) - e.pt(.8 * s, .89))) < 0:
                flip(r)
            f.add(r, "dye", w_coat(r.V), .93)
        if c.get("band"):
            q = rings(np.array([e.pt(a, np.full(n, zz), .0025) for zz in (1.045, 1.085)]))
            f.add(q, "plain:#E9EDEA", w_coat(q.V))
        for q in ([(.9, 1.22), (1.3, 1.10), (1.1, .98)], [(-.7, 1.18), (-1.2, 1.06), (-1.35, .92)], [(2.5, 1.20), (2.9, 1.02), (2.7, .84)], [(3.7, 1.16), (3.4, .96), (3.6, .80)]):
            f.line(e.pt, q, .007, w_coat, "dye", .70, 6, .0026)
    if c["boots"]:
        F7.shoes(f, c["boots"], "#3A3432", "boot", 1.05, w=1.12, thick=.026)
        m = f.n(10, 6)
        b = np.arange(m) * TAU / m
        L = F7.Limb([(.05, .047, .057, .006), (.10, .050, .057, .008), (.16, .053, .060, .013), (.28, .060, .066, .018)], False)
        zr = [(.08, 0), (.16, 0), (.252, 0), (.253, .006), (.276, .006), (.277, -.006), (.24, -.008)] if not f.mid else [(.07, 0), (.27, 0)]
        f.add(rings(np.array([L.pt(b, np.full(m, zz), o) for zz, o in zr])), c["boots"], F7.w_leg(np.repeat([zz for zz, _ in zr], m)), np.repeat([1, 1, 1, 1.05, 1.05, .6, .45] if not f.mid else [1, 1], m), True)
    return e


# ============================================================================ 雨伞
AX, EX, EY = A3(0, -1, 0), A3(1, 0, 0), A3(0, 0, 1)              # 静止姿势里伞自己的三个轴：杆、左右、前后
BROLLY = dict(plain=dict(top=.860, R=.500, dep=.165, ribs=8), clear=dict(top=.860, R=.500, dep=.175, ribs=8), kid=dict(top=1.020, R=.560, dep=.215, ribs=8), wagasa=dict(top=.830, R=.545, dep=.190, ribs=16))


def brolly(f, kind, put, mid=False):
    """put(Piece, 颜色, 逐点明暗)：伞自己的坐标里（z 沿伞杆，手心在原点）收小件。返回伞面的面号范围。"""
    b = BROLLY[kind]
    top, R, dep, nr = b["top"], b["R"], b["dep"], b["ribs"]
    paper, clear = kind == "wagasa", kind == "clear"
    ex = 1.12 if paper else 1.95
    h = lambda s: top - dep * np.asarray(s, float) ** ex         # s：离伞杆的比例
    sub = (1 if paper else 3) if not mid else 1
    n = nr * sub if not mid else 8
    a = np.arange(n) * TAU / n
    rib = 1 - np.abs(np.cos(a * nr / 2)) ** 2 if sub > 1 else np.zeros(n)                                                # 两根伞骨正中为 1
    sag = lambda s: np.stack([(s * R * (1 - .055 * rib * s ** 2)) * np.cos(a), (s * R * (1 - .055 * rib * s ** 2)) * np.sin(a), h(s) - .016 * rib * s ** 1.5], 1)
    ss = ([.03, .16, .34, .52, .70, .86, .955, 1.0] if not paper else [.03, .15, .30, .46, .52, .68, .74, .88, 1.0]) if not mid else [.04, .5, 1.0]
    rows = np.array([sag(s) for s in ss])
    p = rings(rows[::-1], cap=(False, True))
    p.uv = p.uv if p.uv is not None else None
    s_ = np.r_[np.repeat(ss[::-1], n), 0]
    ang = np.r_[np.tile(np.arange(n) // sub, len(ss)), 0]
    k = 1.0 + .045 * (ang % 2) - .10 * np.r_[np.tile(rib, len(ss)), 0] * s_                                            # 一片明一片暗，伞骨处绷紧发亮
    if clear:
        col, inn = "plain:#EAF3F6", "plain:#D6E6EC"
    elif paper:
        white = (s_ > .50) & (s_ < .76)
        c = np.where(white[:, None], F7.tint("paper:#F4EEDF"), F7.tint("paper:dye"))
        col = c
    else:
        col = "shell:dye"
    faces = []

    def skin(q, cc, kk, dye=None, inside=False):
        faces.append(put(q, cc, kk, dye, inside))
    if paper:
        skin(p, col, k, (~white).astype(float))
        q = K.Piece(p.V - [0, 0, .004], [t for t in p.F], None, p.uv.copy())
        skin(flip(q), col * .70, k, (~white).astype(float), True)
    else:
        rim = np.where(s_ > .93, .86 if not clear else 1.0, 1.0)
        skin(p, col, k * rim)
        q = K.Piece(p.V - [0, 0, .0035], list(p.F), None, p.uv.copy())
        skin(flip(q), inn if clear else col, k * (.90 if clear else .60), None, True)
    # 伞骨、撑杆、伞杆、握把
    wood, dark = ("#C9A26A", "#8E6A3E") if paper else ("#E9ECEC", "#C9CED0") if clear else ("#3C4046", "#2C2F34")
    if not mid:
        for i in range(nr):
            t = TAU * i / nr
            u = A3(math.cos(t), math.sin(t), 0)
            P = [u * R * s + [0, 0, float(h(s)) - .0075] for s in (.03, .35, .68, .99)]
            put(sweep(P, [.0030, .0030, .0028, .0024] if not paper else [.0042, .0042, .0040, .0036], 4), "metal:" + wood if not paper else "leather:" + wood, 1)
            low = top - (.30 if not paper else .26)
            put(sweep([u * .012 + [0, 0, low], u * R * .52 + [0, 0, float(h(.52)) - .009]], .0024 if not paper else .0034, 4), "metal:" + dark if not paper else "leather:" + dark, 1)
            if not paper:
                put(ball(u * R * 1.004 + [0, 0, float(h(1)) - .004], (.0055, .0055, .0055), 6, 3), "plain:#F4F2EA", 1)
        put(sweep([(0, 0, top - (.33 if not paper else .30)), (0, 0, top - (.285 if not paper else .24))], .0135 if not paper else .020, 8), "plain:" + dark if not paper else "leather:" + dark, 1)
    r = .0062 if not paper else .0125
    m = 7 if not mid else 4
    put(sweep([(0, 0, -.05 if not paper else -.20), (0, 0, .3), (0, 0, top + (.045 if not paper else .012))], [r, r, r * .8], m), ("metal:" if not paper else "leather:") + ("#D9DCDC" if clear else wood), 1)
    if paper:
        if not mid:
            put(sweep([(0, 0, top - .016), (0, 0, top + .004), (0, 0, top + .022)], [.040, .034, .010], 10), "leather:#3B2A22", 1)
            for z0, z1 in ((-.10, .09),):                        # 握把缠藤
                put(sweep([(0, 0, z0), (0, 0, z1)], .0150, 8), "straw:#D9B26A", 1)
    else:                                                        # 弯钩握把
        hk = [(0, 0, .055), (0, 0, -.035)] + [(0, .030 - .030 * math.cos(t), -.035 - .030 * math.sin(t)) for t in (np.linspace(.5, pi, 5) if not mid else [1.6, pi])]
        put(sweep(hk, .0125, 8 if not mid else 4), {"clear": "plain:#F3F1EC", "kid": "plain:#F4F2EA", "plain": "leather:#7A4E30"}[kind], 1)
    return faces


def brollies(coll, mat, vinyl, rig):
    for kind in BROLLY:
        side = "R" if kind == "wagasa" else "L"
        g0 = GRIP * [1 if side == "L" else -1, 1, 1]
        for mid in (False, True):
            f = F7.Fig("Brolly_" + kind + ("_mid" if mid else ""))
            count, vin = [0], []

            def put(p, col, k, dye=None, inside=False):
                if p.uv is None:
                    p.box_uv()
                q = K.Piece(g0 + p.V[:, :1] * EX + p.V[:, 1:2] * EY + p.V[:, 2:] * AX, list(p.F), None, p.uv)
                mt = None if isinstance(col, str) else "paper"
                kk = np.broadcast_to(np.asarray(k, float), (len(q.V),))
                f.add(q, col, "hand." + side, kk, mat=mt, occ=.5)
                if dye is not None:
                    f.Y[-1] = np.asarray(dye, float)
                a = count[0]
                count[0] += len(q.F)
                return a, count[0]
            faces = brolly(f, kind, put, mid)
            ob = f.build(coll, mat, rig, .45, .10)
            if kind == "clear":
                ob.data.materials.append(vinyl)
                m = np.zeros(len(ob.data.polygons), np.int32)
                for a, b in faces:
                    m[a:b] = 1
                ob.data.polygons.foreach_set("material_index", m)
            b = BROLLY[kind]
            for k, v in dict(of="brolly", bone="hand." + side, clips="", top=b["top"], R=b["R"], gx=float(g0[0]), gy=float(g0[1]), gz=float(g0[2])).items():
                ob[k] = v
            print("  %-20s 三角 %5d" % (f.name, K.tris_of(ob)), flush=True)


# ============================================================================ 单件：主角的伞、吹跑的草帽
def props(coll, mat, vinyl):
    """不跟骨架：主角的透明伞（手心在原点，伞杆沿 +Z）、草帽（帽口中心在原点）。"""
    F = F7
    f = F.Fig("BROLLY_HERO")
    count = [0]

    def put(p, col, k, dye=None, inside=False):
        if p.uv is None:
            p.box_uv()
        f.add(p, col, "root", np.broadcast_to(np.asarray(k, float), (len(p.V),)), mat=None if isinstance(col, str) else "paper", occ=.5)
        a = count[0]
        count[0] += len(p.F)
        return a, count[0]
    faces = brolly(f, "clear", put)
    b = BROLLY["clear"]                                          # 伞边一圈朱红的包边：和她的围巾是一个颜色
    n = b["ribs"] * 3
    a = np.arange(n) * TAU / n
    rib = 1 - np.abs(np.cos(a * b["ribs"] / 2)) ** 2
    ring = lambda s, dz: np.stack([s * b["R"] * (1 - .055 * rib) * np.cos(a), s * b["R"] * (1 - .055 * rib) * np.sin(a), b["top"] - b["dep"] * s ** 1.95 - .016 * rib + dz], 1)
    put(rings(np.array([ring(1.004, -.003), ring(.975, .0035)])), "canvas:#C9402F", 1)
    put(flip(rings(np.array([ring(1.004, -.005), ring(.975, -.0055)]))), "canvas:#A93427", .8)
    ob = f.build(coll, mat, f_rig(), .45, .10)
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    ob.data.materials.append(vinyl)
    m = np.zeros(len(ob.data.polygons), np.int32)
    for a_, b_ in faces:
        m[a_:b_] = 1
    ob.data.polygons.foreach_set("material_index", m)
    ob["top"], ob["R"] = b["top"], b["R"]
    print("  %-20s 三角 %5d" % (f.name, K.tris_of(ob)), flush=True)

    f = F.Fig("HAT_STRAW")
    n = 22
    a = np.arange(n) * TAU / n
    rows = [(.088, .000, .55), (.120, -.004, .95), (.176, -.013 + .004, 1), (.180, -.006, 1.04), (.122, .008, 1), (.094, .013, .92), (.090, .050, 1), (.083, .082, 1.02), (.060, .102, 1.05), (.020, .106, 1.05)]
    wav = lambda r: .010 * np.sin(2 * a + .6) * max(0, (r - .10) / .08)
    p = rings(np.array([np.stack([r * np.sin(a), -r * np.cos(a) * 1.08, z + wav(r)], 1) for r, z, _ in rows]), cap=(False, True))
    f.add(p, "straw:#E6CB86", "root", np.r_[np.repeat([k for *_, k in rows], n), 1.05])
    q = rings(np.array([np.stack([r * np.sin(a), -r * np.cos(a) * 1.08, np.full(n, z)], 1) for r, z in ((.0965, .013), (.0955, .038), (.090, .039))]))
    f.add(q, "cotton:#B8443A", "root")
    q = rings(np.array([np.stack([r * np.sin(a), -r * np.cos(a) * 1.08, np.full(n, z)], 1) for r, z in ((.088, .000), (.084, .050), (.074, .080), (.010, .094))][::1]))
    f.add(flip(q), "straw:#B99A5C", "root", .7)
    ob = f.build(coll, mat, f_rig(), .7, .12)
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    print("  %-20s 三角 %5d" % (f.name, K.tris_of(ob)), flush=True)


RIG = [None]


def f_rig():
    return RIG[0]


# ============================================================================ 动作
def hold(P, side, grip, lean, bob=1.0):
    """把一条手臂改成撑伞：手心在 grip（跟着髋走），伞杆朝 lean（左右, 前后, 上）。"""
    s = 1 if side == "L" else -1
    c = np.asarray(P["hip"], float) * [1, 1, bob]
    up = unit(A3(*lean) * [s, 1, 1])
    g = c + A3(*grip) * [s, 1, 1]
    r = F7.aim(AX, A3(1, 0, 0), up, A3(1, -.10 * s, 0))
    P["arms"] = {**P["arms"], side: ("ik", g - r @ (GRIP * [s, 1, 1] - REST[IDX["hand." + side]]), (s * .55, .55, -1), r)}
    P["clav"] = {**P.get("clav", {}), side: (2, 4)}
    return P


def shield(P, side, t):
    """顶风：一只手按住帽子或头发，上身往前压，低头。"""
    s = 1 if side == "L" else -1
    c = np.asarray(P["hip"], float)
    e, h = np.array(P["chest"], float), np.array(P["head"], float)
    P["chest"] = (e[0] + 13, e[1], e[2])
    P["hips"] = (P["hips"][0] + 5, *P["hips"][1:])
    P["hip"] = c + [0, .022, -.006]
    P.pop("spine", None)
    P["head"] = (h[0] * .5 + 13, h[1], h[2] * .5)
    tgt = c + A3(s * .105, -.255 + .004 * math.sin(t * 9), 1.555 + .004 * math.sin(t * 13))
    P["arms"] = {**P["arms"], side: ("ik", tgt, (s * .9, -.25, -.5), F7.hand_rot(side, (-s * .55, -.10, .72), (-s * .30, .55, -.62)))}
    P["clav"] = {**P.get("clav", {}), side: (10, 4)}
    return P


def cover(P, side, t):
    """没带伞：小跑着用一只手挡在头顶。"""
    s = 1 if side == "L" else -1
    c = np.asarray(P["hip"], float)
    P["head"] = (P["head"][0] + 9, P["head"][1], P["head"][2] * .5)
    P["arms"] = {**P["arms"], side: ("ik", c + A3(s * .085, -.235, 1.690 + .006 * math.sin(t * TAU * 2)), (s * .9, -.35, -.15), F7.hand_rot(side, (-s * .95, .12, .12), (0, .10, -1)))}
    P["clav"] = {**P.get("clav", {}), side: (14, 4)}
    return P


G0, L0 = (.200, -.225, 1.100), (-.090, .165, .84)               # 握伞的手、伞杆的倾斜：伞心落在头顶偏外一点，杆子不碰脸
PLAN = [  # 新名字、原动作、怎么改
    ("walkRain", "walk", lambda P, i: hold(P, "L", G0, L0)), ("walkFRain", "walkF", lambda P, i: hold(P, "L", G0, L0)), ("walkBagRain", "walkBag", lambda P, i: hold(P, "L", G0, L0)),
    ("walkOldRain", "walkOld", lambda P, i: hold(P, "L", (.215, -.370, 1.085), (-.100, .105, .84))), ("walkKidRain", "walkKid", lambda P, i: hold(P, "L", (.255, -.255, 1.075), (-.120, .100, .95))),
    ("walkKimonoRain", "walkKimono", lambda P, i: hold(P, "R", G0, L0)), ("idleRain", "idle", lambda P, i: hold(P, "L", G0, L0)), ("idleKidRain", "idle", lambda P, i: hold(P, "L", (.255, -.255, 1.075), (-.120, .100, .95))),
    ("phoneRain", "idlePhone", lambda P, i: hold(P, "L", (.225, -.215, 1.095), (-.120, .120, .84))), ("talkRain", "talk", lambda P, i: hold(P, "L", G0, L0)), ("waveRain", "wave", lambda P, i: hold(P, "L", G0, L0)),
    ("idleKimonoRain", "idleKimono", lambda P, i: hold(P, "R", G0, L0)), ("sitRain", "sit", lambda P, i: hold(P, "L", G0, L0)),
    ("walkWind", "walk", lambda P, i: shield(P, "L", i / 32)), ("walkFWind", "walkF", lambda P, i: shield(P, "L", i / 31)), ("walkBagWind", "walkBag", lambda P, i: shield(P, "L", i / 32)), ("walkKidWind", "walkKid", lambda P, i: shield(P, "L", i / 24)),
    ("idleWind", "idle", lambda P, i: shield(P, "L", i / 60)), ("dashRain", "jog", lambda P, i: cover(P, "L", i / 21)),
]


def remake():
    """逐个重放：solve 换成先改手臂再解算的版本。clips() 一次会算全部动作，这里只留要的那一段。"""
    base, out = F7.solve, []
    src = {}
    grab = {}

    def spy(P):                                                  # 先原样跑一遍，把每段动作每一帧的姿势记下来
        grab.setdefault(F7.CUR[0], []).append({k: (dict(v) if isinstance(v, dict) else np.array(v, float) if not isinstance(v, (int, float)) else v) for k, v in P.items()})
        return base(P)
    inner = F7.arm_pose

    def aside(k, P):                                             # 伸手时要先试算一次手现在在哪，那一次不算正式的一帧
        F7.solve = base
        try:
            return inner(k, P)
        finally:
            F7.solve = spy
    F7.solve, F7.arm_pose = spy, aside
    C = F7.clips()
    F7.solve, F7.arm_pose = base, inner
    for name, of, fix in PLAN:
        poses = grab[of]
        n = len(C[of][0])
        assert len(poses) == n, "%s 录到 %d 帧，应为 %d" % (of, len(poses), n)
        F7.CUR[0] = name
        F = np.array([base(fix({k: (dict(v) if isinstance(v, dict) else v) for k, v in P.items()}, i)) for i, P in enumerate(poses)])
        out.append((name, of, F, C[of][1], C[of][2]))
    return out


def write_anim(out):
    names = [b[0] for b in F7.BONES]
    doc = json.load(open(os.path.join(X.OUT, "people-anim.json"), encoding="utf-8"))
    order = doc["bones"]
    clips, A, at = [], [], 0
    for name, of, F, d, loop in remake():
        clips.append(dict(name=name, of=of, start=at, frames=len(F), fps=F7.FPS, dist=round(float(d), 4), loop=loop))
        A.append(F[:, [IDX[n] for n in order]])
        at += len(F)
        q = [s for m, k, s in F7.STRETCH if m == name and k == "arm"]
        step = np.abs(np.diff(F, axis=0)).max()
        print("  动作 %-15s ← %-11s %3d 帧 手臂伸到 %.2f 帧间最大 %.3f" % (name, of, len(F), max(q) if q else 0, step), flush=True)
    A = np.concatenate(A).astype("<f4")
    assert len(names) == len(order)
    A.tofile(os.path.join(out, "rainwear-anim.bin"))
    json.dump(dict(bones=order, clips=clips), open(os.path.join(out, "rainwear-anim.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("导出 动作 %d 段 %d 帧 %.2f MB" % (len(clips), at, A.nbytes / 1e6), flush=True)


# ============================================================================ 检查图
def shots(out, pic):
    doc, obs = F7.read_pack(out, "rainwear")
    d2, old = F7.read_pack(X.OUT, "people")
    obs = {**old, **obs}
    doc["materials"] = {**d2["materials"], **doc["materials"]}
    a = json.load(open(os.path.join(out, "rainwear-anim.json"), encoding="utf-8"))
    F = np.fromfile(os.path.join(out, "rainwear-anim.bin"), "<f4").reshape(-1, len(a["bones"]), 3, 4)
    clip = {c["name"]: (c, F) for c in a["clips"]}
    A0, F0 = F7.read_anim(X.OUT)
    clip.update({c["name"]: (c, F0) for c in A0["clips"]})

    def mats():
        M = {}
        for k, s in doc["materials"].items():
            if k == "MAT_M14_Vinyl":
                m = bpy.data.materials.new(k)
                m.use_nodes = True
                b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                b.inputs["Alpha"].default_value = .28
                M[k] = m
            else:
                M.update(F7.web_mats(dict(materials={k: s})))
        return M

    def put(coll, M, n, c, i, at, yaw, br=None, tint=None, btint="#2F4A6B"):
        o = obs[n]
        q, FF = clip[c]
        m = FF[q["start"] + i % q["frames"]]
        s = o["props"]["scale"]
        for p in o["parts"]:
            F7.show(coll, n, p, m, at, s, yaw, tint or o["props"].get("tint"), M)
        base = n.replace("_rain", "").replace("_mid", "")
        for k, e in obs.items():
            if e["props"].get("of") == base and (q.get("of") or q["name"]) in e["props"]["clips"].split(","):
                for p in e["parts"]:
                    F7.show(coll, k, p, m, at, s, yaw, None, M)
        if br:
            for p in obs["Brolly_" + br]["parts"]:
                F7.show(coll, br, p, m, at, s, yaw, btint or "#FFFFFF", M)
    want = os.environ.get("M14_PIC", "coat,back,walk,idle,wind,item").split(",")
    CL = dict(Kid="walkKidRain", GrandmaF="walkCart", HikerM="walkPole")
    lineup = [("OfficeM", "walkBagRain", "plain"), ("OfficeF", "walkFRain", "clear"), ("Mother", "walkBagRain", "plain"), ("Kid_rain", "walkKidRain", "kid"), ("GrandpaM", "walkOldRain", "plain"), ("KimonoF", "walkKimonoRain", "wagasa"), ("StudentM", "dashRain", None), ("GrandmaF_rain", "walkCart", None)]
    if "coat" in want or "back" in want:
        for k, y in (("coat", -.25), ("back", pi - .35)):
            if k not in want:
                continue
            sc, coll = F7.stage()
            M = mats()
            for i, n in enumerate(COATS):
                put(coll, M, n + "_rain", CL.get(n, "walkF"), 7, (i * .95, 0, 0), y, "kid" if n == "Kid" else None)
            w = (len(COATS) - 1) * .95 / 2
            K.shoot("%s/%s.png" % (pic, k), (w, -10, 1.3), (w, 0, .92), 36 * 10 / (2 * w + 1.2), (1900, 640), 16)
    if "walk" in want:
        for j, (nm, y) in enumerate((("walk", -.5), ("walk2", pi / 2 - .3))):
            sc, coll = F7.stage()
            M = mats()
            for i, (n, c, b) in enumerate(lineup):
                put(coll, M, n, c, 6 + 5 * i, (i * 1.25, 0, 0), y, b, btint=["#2F4A6B", "", "#B5483C", "#F2C540", "#3D5A48", "#A8322C", "", ""][i])
            w = (len(lineup) - 1) * 1.25 / 2
            K.shoot("%s/%s.png" % (pic, nm), (w, -12, 1.5), (w, 0, 1.05), 36 * 12 / (2 * w + 1.4), (1900, 560), 16)
    if "idle" in want:
        sc, coll = F7.stage()
        M = mats()
        L = [("OfficeF", "phoneRain", "clear"), ("StudentF", "talkRain", "clear"), ("TouristM", "idleRain", "plain"), ("KimonoF", "idleKimonoRain", "wagasa"), ("Kid_rain", "idleKidRain", "kid"), ("Mother", "waveRain", "plain")]
        for i, (n, c, b) in enumerate(L):
            put(coll, M, n, c, 40, (i * 1.2, 0, 0), -.3, b, btint=["", "", "#3D5A48", "#A8322C", "#F2C540", "#B5483C"][i])
        K.shoot("%s/idle.png" % pic, (3, -10, 1.45), (3, 0, 1.05), 36 * 10 / 7.4, (1900, 640), 16)
    if "wind" in want:
        sc, coll = F7.stage()
        M = mats()
        L = [("OfficeM", "walkBagWind"), ("OfficeF", "walkFWind"), ("StudentM", "walkWind"), ("Kid", "walkKidWind"), ("TouristF", "idleWind"), ("StudentF", "dashRain")]
        for i, (n, c) in enumerate(L):
            put(coll, M, n, c, 6 + 4 * i, (i * 1.15, 0, 0), pi / 2 - .5)
        K.shoot("%s/wind.png" % pic, (2.9, -10, 1.4), (2.9, 0, .95), 36 * 10 / 7.0, (1900, 640), 16)
    if "item" in want:
        sc, coll = F7.stage()
        M = mats()
        for i, n in enumerate(("BROLLY_HERO", "HAT_STRAW")):
            for p in obs[n]["parts"]:
                F7.show(coll, n, p, None, (i * .9, 0, .5 + .3 * i), 1.0 + i, 0, None, M)
        K.shoot("%s/item.png" % pic, (.5, -4, 1.0), (.5, 0, .95), 60, (1300, 800), 24)


def main():
    out, pic, arg = os.environ.get("M14_OUT") or X.OUT, os.environ.get("M14_SHOOT"), K.argv()
    os.makedirs(out, exist_ok=True)
    if "pack" in arg:
        K.stage(floor=None)
        coll = K.ensure_coll("AST_M14_rain")
        col, brk = F7.load_atlas()
        mat, vinyl, rig = K.mat_paint("MAT_M7_Folk", col, brk, F7.SPAN), K.mat_paint("MAT_M14_Vinyl", col, brk, F7.SPAN), F7.rig_object(coll)
        RIG[0] = rig
        for n in [q for q in os.environ.get("M14_ONLY", "").split(",") if q] or COATS:
            c = COATS[n]
            for mid in (False, True):
                f = F7.Fig(n + "_rain" + ("_mid" if mid else ""), mid)
                pr = F7.FOLK[n](f)
                coat(f, c)
                ob = f.build(coll, mat, rig)
                for k, v in {**pr, "scale": round(pr["h"] / 1.68, 5), "tint": c["tint"], "tints": c["tints"]}.items():
                    ob[k] = v
                print("  %-20s 三角 %5d" % (f.name, K.tris_of(ob)), flush=True)
        brollies(coll, mat, vinyl, rig)
        props(coll, mat, vinyl)
        X.export("rainwear", coll, out)
        F7.move_dye(out, "rainwear")
    if "anim" in arg:
        write_anim(out)
    if pic:
        os.makedirs(pic, exist_ok=True)
        shots(out, pic)


if __name__ == "__main__":
    main()
