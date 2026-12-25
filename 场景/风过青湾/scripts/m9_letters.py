"""《风过青湾》六封信的随身物 → 资产包 letters。

    Blender -b --factory-startup --python-exit-code 1 --python m9_letters.py
M9_SHOT=<目录> 顺手出检查图。

全部用一种材质（TEX_M6_Life 的中性笔触 × 顶点色）。原点约定（Z 朝上，米）：
  Bread       面包，垫着一方布，底部中心
  Bough       一枝樱花，断口在原点，沿 +Z 伸出
  BrollyOpen  撑开的伞，原点在握柄，伞杆沿 +Z
  BrollyShut  收起的伞，同上；BrollyCover 空伞套，平躺，沿 X
  Bottle      瓶子，里面卷着信，瓶底中心在原点，瓶口朝 +Z；BottleEmpty 空的一只
  Bell        小羊的铃铛和红绳结，挂点在原点，往下垂
  Flag        信箱小旗，原点在转轴，旗杆沿 +Z（竖起的样子）
  TowerLamp   风车塔顶的大灯，底部中心；TowerLamp_Glass 灯玻璃，由页面自己发光
  Note        压着小石子的纸条，底部中心
"""
import importlib.util
import math
import os
import sys
import zlib

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
X = K.load("m4_export")
import numpy as np              # noqa: E402

sin, cos, pi, TAU, unit = math.sin, math.cos, math.pi, 2 * math.pi, K.unit
SHOT = os.environ.get("M9_SHOT", "")
K.stage(floor="#8FA86A" if SHOT else None)
COLL = K.ensure_coll("AST_Letters")
c_, b_ = K.tex("TEX_M6_Life")
MAT, MEAN = K.mat_paint("MAT_M9_Letters", c_, b_, 1.0), K.mean_hex(c_)


class Obj(K.Geo):
    """一件道具：put() 收小件，done() 落成物体、烘遮蔽。col 为十六进制，或 (n,3) 的逐顶点倍率。"""

    def __init__(self, name):
        super().__init__()
        self.name, self.rng, self.sw = name, np.random.default_rng(zlib.crc32(name.encode())), []

    def put(self, p, col, j=0.03, smooth=True, sway=0.0):
        if isinstance(col, str):
            col = K.tint_of(col, MEAN) * (1 + self.rng.normal(0, j))
        if p.uv is None:
            p.box_uv(self.rng)
        self.add(p, col, 0, smooth)
        self.sw.append(np.broadcast_to(np.asarray(sway, float), (len(p.V),)))
        return self

    def done(self, dist=0.25, strength=0.9, floor=False, sharp=40, **props):
        ob = self.to_object(self.name, COLL, [MAT], sharp=sharp)
        K.bake_occ(ob, dist=dist, strength=strength, floor=floor)
        sw = np.concatenate(self.sw)
        if sw.max() > 0:
            ob.data.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", sw.astype(np.float32))
        for k, v in props.items():
            ob[k] = v
        print("  %-14s %6d 三角" % (self.name, self.tris), flush=True)
        return ob


def mix(a, b, t):
    """两个颜色之间的逐顶点倍率。"""
    t = np.clip(np.asarray(t, float), 0, 1)[:, None]
    return K.tint_of(a, MEAN) * (1 - t) + K.tint_of(b, MEAN) * t


def leaf(L, W, bend=0.5, fold=0.2, seg=4, prof=0.75, tip=0.1):
    """叶或花瓣：根在原点，沿 +X 伸出，正面朝 +Z，梢头往下弯。"""
    t = np.linspace(0, 1, seg + 1)
    a, d = bend * t ** 1.3, np.diff(t, prepend=0) * L
    x, z = np.cumsum(np.cos(a) * d), -np.cumsum(np.sin(a) * d)
    w = 0.5 * W * np.maximum(np.sin(pi * t ** prof), 0) ** 0.8
    w[0], w[-1] = max(w[0], 0.08 * W), max(w[-1], tip * 0.5 * W)
    V = np.concatenate([np.stack([x, s * w, z + abs(s) * fold * w], 1) for s in (-1, 0, 1)])
    q = seg + 1
    return K.Piece(V, [(r * q + i, r * q + i + 1, (r + 1) * q + i + 1, (r + 1) * q + i) for r in (0, 1) for i in range(seg)])


def aim(p, pos, d, up=(0, 0, 1)):
    return p.turn(K.frame(unit(np.asarray(d, float)), up)).move(*pos)


def both(o, p, col, **kw):
    """薄片两面都要看得见：背面再贴一层，朝向相反。"""
    o.put(p, col, **kw)
    q = p.copy()
    q.F = [f[::-1] for f in q.F]
    q.uv = None
    n = np.zeros_like(q.V)
    for f in p.F:
        k = np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]])
        for i in f:
            n[i] += k
    q.V = q.V - n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) * 0.0012
    o.put(q, col if isinstance(col, str) else col * 0.92, **kw)


def bread():
    o = Obj("Bread")
    g = o.rng

    def cloth(u, v):
        x, y = (u - .5) * .40, (v - .5) * .30
        edge = np.maximum(np.abs(u - .5), np.abs(v - .5)) * 2
        return np.stack([x + .012 * np.sin(v * 9), y + .010 * np.sin(u * 11 + 1), .004 + .010 * edge ** 3 * (1 + np.sin(u * 21) * np.sin(v * 17)) + .003 * np.sin(u * 13 + v * 7) ** 2], 1)
    p = K.sheet(cloth, 22, 16)
    u, v = p.V[:, 0] / .40 + .5, p.V[:, 1] / .30 + .5
    line = (np.abs(np.abs(u - .5) - .42) < .028) | (np.abs(np.abs(v - .5) - .40) < .036)
    both(o, p, np.where(line[:, None], K.tint_of("#C6604A", MEAN), K.tint_of("#F3EBDA", MEAN)))
    # 面包身：两头收圆的长条，顶上三道斜口子裂开，露出浅色的瓤
    nu, nv, L, W, H = 46, 30, .148, .078, .092
    a = np.linspace(0, 1, nu + 1)
    V, C = [], []
    for i, s in enumerate(a):
        x = -L + 2 * L * s
        r = max(1 - abs(x / L) ** 2.6, 0) ** .5
        for j in range(nv):
            q = TAU * j / nv
            cy, cz = cos(q), sin(q)
            y, z = W * r * cy, H * r * (cz if cz > 0 else cz * .16)
            cut = 0.0
            if cz > .1:
                for c0 in (-.078, 0.0, .078):
                    d = (x - c0) - y * .55
                    k = math.exp(-(d / .013) ** 2) * min(1, (cz - .1) * 2.4) * min(1, r * 1.4)
                    lip = math.exp(-((abs(d) - .021) / .007) ** 2) * min(1, (cz - .1) * 2)
                    z += -.016 * k + .007 * lip
                    cut = max(cut, k)
            V.append((x, y, z + .024 + g.normal(0, .0007)))
            top = max(cz, 0) * r
            base = np.array(K.tint_of("#B9702F", MEAN)) * (1 - top * .55) + np.array(K.tint_of("#D9923F", MEAN)) * top * .55
            base = base * (1 - .30 * max(0, -cz)) if cz < 0 else base
            C.append(base * (1 - cut) + np.array(K.tint_of("#F2D9A4", MEAN)) * cut)
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + (j + 1) % nv, i * nv + (j + 1) % nv) for i in range(nu) for j in range(nv)]
    F = [f[::-1] for f in F]
    o.put(K.Piece(np.array(V), F), np.array(C))
    for _ in range(26):                                                          # 顶上撒的面粉
        s, q = g.uniform(-.8, .8), g.uniform(.9, 2.2)
        x, r = s * L, max(1 - abs(s) ** 2.6, 0) ** .5
        pos = np.array([x, W * r * cos(q), .0255 + H * r * sin(q)])
        o.put(aim(leaf(g.uniform(.010, .022), g.uniform(.006, .012), .1, 0, 2, .9, .5), pos, (g.normal(), g.normal(), 0), unit((0, cos(q), sin(q)))), "#F6E7C6")
    o.done(floor=True)


def flower(o, pos, n, r, col, bud=False):
    g, n = o.rng, unit(np.asarray(n, float))
    M = K.frame(n, (.3, .1, 1) if abs(n[2]) < .9 else (1, .2, 0))
    a0 = g.uniform(0, TAU)
    for k in range(5):
        a = a0 + TAU * k / 5 + g.normal(0, .05)
        d = M[:, 1] * cos(a) + M[:, 2] * sin(a)
        p = leaf(r * g.uniform(.94, 1.06), r * 1.02, .35, .12, 3, .92, .55)
        t = p.V[:, 0] / r
        both(o, aim(p, np.asarray(pos) + n * .002, d + n * (1.9 if bud else .34), n), mix(col[0], col[1], t ** .8), sway=.006)
    if not bud:
        o.put(K.lathe([(.001, 0), (r * .16, r * .02), (r * .12, r * .10), (.001, r * .14)], 7).turn(M @ K.rot(0, pi / 2, 0)).move(*(np.asarray(pos) + n * .003)), "#D98A5C")


def bough():
    o = Obj("Bough")
    g = o.rng
    main = [(0, 0, 0), (.012, .006, .10), (.004, .020, .22), (.030, .030, .35), (.024, .052, .48), (.060, .060, .62)]
    o.put(K.tube(main, [.0115, .0100, .0088, .0070, .0052, .0030], 8, g, .05), "#6B4A3C")
    o.put(K.lathe([(.001, -.0015), (.0105, -.001), (.0112, .002)], 10), "#E2BE93")
    twigs = [(main[2], (.13, -.05, .16), 3), (main[3], (-.13, .03, .15), 3), (main[4], (.10, .09, .13), 3), (main[1], (-.08, -.06, .15), 2), (main[4], (-.08, -.04, .16), 2)]
    pink = [("#E88FA8", "#FBE1E6"), ("#E798AE", "#FDEBEC"), ("#DE7E9B", "#F7D2DB")]
    ends = [(np.array(main[-1]), np.array([.3, .1, 1.0]))]
    for at, d, m in twigs:
        at, d = np.array(at), np.array(d)
        pts = [at + d * t + np.array([0, 0, .03 * t * t]) for t in (0, .35, .7, 1)]
        o.put(K.tube(pts, [.0052, .0042, .0032, .0020], 6, g, .06), "#74503F")
        for t in (.28, .50, .75, 1.0)[-m - 1:]:
            ends.append((at + d * t + np.array([0, 0, .03 * t * t]), unit(d + g.normal(0, .05, 3))))
    for at, d in ends:                                                           # 每处一小簇：三四朵开的，一两个花苞，带细梗
        for k in range(g.integers(4, 6)):
            n = unit(d * .55 + unit(g.normal(0, 1, 3)))
            tip = at + n * g.uniform(.026, .044)
            o.put(K.tube([at, at + n * .014, tip], .0010, 4), "#8A9A4E")
            flower(o, tip, n + np.array([0, 0, .15]), g.uniform(.023, .029), pink[g.integers(3)])
        for k in range(g.integers(1, 3)):
            n = unit(d + unit(g.normal(0, 1, 3)) * .8)
            tip = at + n * .034
            o.put(K.tube([at, tip], .0010, 4), "#8A9A4E")
            flower(o, tip, n, .013, ("#CF5F83", "#E88FA8"), bud=True)
    for t in (.30, .42, .55):                                                     # 主枝上也贴着几簇
        at = np.array([np.interp(t, [q[2] for q in main], [q[i] for q in main]) for i in (0, 1)] + [t])
        for k in range(4):
            n = unit(np.append(g.normal(0, 1, 2), .35))
            tip = at + n * g.uniform(.024, .038)
            o.put(K.tube([at, tip], .0010, 4), "#8A9A4E")
            flower(o, tip, n, g.uniform(.022, .028), pink[g.integers(3)])
    for at, d in ends[::3]:
        both(o, aim(leaf(.055, .022, .5, .3, 4, .7), at, d + g.normal(0, .5, 3)), "#A8704E", sway=.006)
    o.done(dist=.10, strength=.55)


NAVY, CREAM, RIBS = "#2F5C74", "#F1E6CC", 8


def crook(o, z0):
    """木弯柄和伞杆，握柄在原点。"""
    a = np.linspace(0, pi * 1.06, 12)
    hook = [(.034 * (1 - cos(t)), 0, -.075 - .034 * sin(t)) for t in a]
    o.put(K.tube([(0, 0, .02), (0, 0, -.05)] + hook, .0098, 9, o.rng, .02), "#A06A3C")
    o.put(K.lathe([(.0102, .016), (.0125, .020), (.0125, .034), (.0070, .038)], 12), "#D9B25E")
    o.put(K.tube([(0, 0, .03), (0, 0, z0 * .5), (0, 0, z0)], .0058, 8), "#7D5637")
    o.put(K.lathe([(.007, z0 - .01), (.011, z0), (.006, z0 + .035), (.002, z0 + .05)], 8), "#D9B25E")


def brolly_open():
    o, H, R = Obj("BrollyOpen"), .80, .64
    crook(o, H)

    def dome(r, a, lift=0.0):
        s = np.abs(np.sin(RIBS / 2 * a))
        return H - .012 + lift - .235 * r ** 1.9 - .032 * s * r ** 2, r * R * (1 - .055 * s * r ** 3)
    for k in range(RIBS):
        for inn in (False, True):
            def fn(u, v, k=k, inn=inn):
                a = TAU * (k + u) / RIBS
                z, r = dome(.015 + .985 * v, a, -.007 if inn else 0.0)
                return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
            p = K.sheet(fn, 6, 13, flip=not inn)
            r = np.linalg.norm(p.V[:, :2], axis=1) / R
            band = (r > .60) & (r < .78)
            col = np.where(band[:, None], K.tint_of(CREAM, MEAN), K.tint_of(NAVY, MEAN))
            o.put(p, col * (.80 if inn else 1.0), sway=.010 * r ** 2)
        a = TAU * k / RIBS
        rib = [(r * cos(a), r * sin(a), z - .012) for z, r in (dome(t, a) for t in np.linspace(.03, 1, 7))]
        o.put(K.tube(rib, .0026, 5), "#C9A25A")
        z, r = dome(.50, a)
        o.put(K.tube([(.010 * cos(a), .010 * sin(a), H - .33), (r * cos(a), r * sin(a), z - .014)], .0022, 4), "#C9A25A")
        z, r = dome(1.0, a)
        o.put(K.lathe([(.001, -.006), (.005, 0), (.001, .006)], 6).move(r * cos(a), r * sin(a), z - .004), "#D9B25E")
    o.put(K.lathe([(.007, H - .35), (.013, H - .345), (.013, H - .315), (.007, H - .31)], 10), "#7D5637")
    o.done(dist=.35, strength=.6)


def brolly_shut():
    o, H = Obj("BrollyShut"), .80
    crook(o, H)
    n, m = 48, 18
    V, C = [], []
    for i in range(m + 1):
        t = i / m
        z = .20 + (H - .20) * t
        r0 = .034 * (1 - t) ** .75 + .008
        for j in range(n):
            a = TAU * j / n + t * 1.1
            f = abs(math.sin(RIBS / 2 * a))
            r = r0 * (.72 + .42 * f ** .6)
            V.append((r * cos(a), r * sin(a), z + (.018 * f if i == 0 else 0)))
            C.append(np.array(K.tint_of(CREAM if .24 < t < .42 else NAVY, MEAN)) * (.78 + .28 * f))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m) for j in range(n)]
    o.put(K.Piece(np.array(V), F), np.array(C))
    o.put(K.lathe([(.034, .31), (.0385, .315), (.0385, .333), (.034, .338)], 20), CREAM)
    o.done(dist=.12, strength=.7)


def brolly_cover():
    """空伞套：软塌塌的一条布，口上有束绳，侧面绣着一个「渡」字的影子（几笔针脚，看不真切也没关系）。"""
    o = Obj("BrollyCover")

    def fn(u, v):
        x = (u - .5) * .66
        w = .046 * (1 - .55 * u ** 2.4) * (1 - .9 * np.maximum(u - .96, 0) / .04)
        a = v * TAU
        return np.stack([x, w * np.cos(a) + .016 * np.sin(x * 7), np.maximum(.0165 * (1 + .30 * np.sin(x * 26 + 1) * np.cos(a)) * (1 - .4 * u) * (np.sin(a) + .92), .001)], 1)
    p = K.sheet(fn, 40, 18, .66, .2, flip=True)
    u = p.V[:, 0] / .66 + .5
    o.put(p, np.where((u < .07)[:, None], K.tint_of(CREAM, MEAN), K.tint_of(NAVY, MEAN)))
    o.put(K.tube([(-.30, -.05, .030), (-.33, -.075, .006), (-.30, -.11, .004), (-.35, -.13, .004)], .0028, 6), "#D8B36A")
    for a, b in (((.0, 0), (.010, .006)), ((-.002, .013), (.009, .017)), ((-.004, .024), (.012, .027)), ((.020, .029), (.046, .029)), ((.022, .029), (.018, .002)), ((.026, .021), (.044, .021)), ((.030, .025), (.030, .015)), ((.040, .025), (.040, .015)), ((.026, .013), (.043, .013)), ((.040, .012), (.024, .000)), ((.028, .008), (.046, .000))):
        q = [(-.16 + x * 1.5, -.024 + y * 1.5) for x, y in (a, b)]
        z = [.0165 * 1.92 * (1 - .4 * (x / .66 + .5)) + .0012 + .0165 * .3 * math.sin(x * 26 + 1) * 0 for x, _ in q]
        o.put(K.tube([(q[0][0], q[0][1], z[0]), (q[1][0], q[1][1], z[1])], .0014, 4), "#F4E8CC")
    o.done(floor=True, dist=.15)


def bottle(name, letter):
    o, g = Obj(name), np.random.default_rng(5)
    prof = [(.002, .010), (.030, .004), (.046, .008), (.050, .022), (.050, .150), (.046, .176), (.030, .204), (.0185, .222), (.0165, .262), (.0215, .264), (.0215, .280), (.0165, .284)]
    p = K.lathe(prof, 26, g, .006)
    ang, z = np.arctan2(p.V[:, 1], p.V[:, 0]), p.V[:, 2]
    col = mix("#5F9C86", "#9CCBB2", .5 + .5 * np.sin(ang * 1 + .6)) * (.92 + .16 * np.clip(z / .28, 0, 1))[:, None]
    o.put(p, col)
    for a0, w in ((.9, .16), (1.35, .05), (3.9, .09)):                              # 玻璃上的高光：两三道平涂的亮条
        def fn(u, v, a0=a0, w=w):
            a, zz = a0 + (u - .5) * w * 2, .030 + v * .112
            r = .0512 + .0006 * np.sin(v * pi)
            return np.stack([r * np.cos(a), r * np.sin(a), zz], 1)
        o.put(K.sheet(fn, 3, 6), "#E6F6EA")
    if letter:                                                                   # 里面卷着的信：贴着瓶壁透出来的一卷米白
        for a0 in (-1.75, 1.9):
            def fn(u, v, a0=a0):
                a, zz = a0 + (u - .5) * 1.5, .026 + v * .128 + .006 * np.sin(u * 5)
                return np.stack([.0508 * np.cos(a), .0508 * np.sin(a), zz], 1)
            o.put(K.sheet(fn, 10, 8), "#EFE3C2")
            for h in (.055, .092, .126):
                def ln(u, v, h=h, a0=a0):
                    a = a0 + (u - .5) * 1.05
                    return np.stack([.0514 * np.cos(a), .0514 * np.sin(a), h + .004 * v + .003 * np.sin(u * 7)], 1)
                o.put(K.sheet(ln, 8, 1), "#9A7F5E")
    o.put(K.lathe([(.0150, .268), (.0185, .284), (.0190, .306), (.0150, .310), (.002, .311)], 14, g, .02), "#C89B66")
    o.put(K.tube([(.024 * cos(t), .024 * sin(t), .240 + .004 * sin(t * 2)) for t in np.linspace(0, TAU, 17)], .0026, 5), "#C4523E")
    o.put(K.tube([(.024, 0, .240), (.040, .004, .222), (.044, .010, .196)], .0024, 5), "#C4523E")
    o.done(dist=.10, strength=.5, floor=True)


def bell():
    o = Obj("Bell")
    o.put(K.lathe([(.004, -.004), (.010, -.010), (.015, -.022), (.019, -.036), (.024, -.046), (.0215, -.0465), (.012, -.030), (.002, -.022)][::-1], 18), "#D7A23B")
    o.put(K.lathe([(.001, -.056), (.0055, -.051), (.001, -.045)], 9), "#7A5A2C")
    o.put(K.tube([(.006 * cos(t), 0, .002 + .007 * sin(t)) for t in np.linspace(0, TAU, 11)], .0018, 5), "#B98A33")
    for s in (-1, 1):
        both(o, aim(leaf(.040, .026, .8, .3, 5, .9, .4), (0, -.004, .004), (s, -.25, .45)), "#CF4B3C")
        both(o, aim(leaf(.046, .014, .5, .1, 4, .4, .8), (0, -.005, .002), (s * .45, -.35, -1)), "#BE4236")
    o.put(K.lathe([(.001, -.008), (.009, -.004), (.009, .004), (.001, .008)], 10).turn(pi / 2, 0, 0).move(0, -.006, .003), "#DD5B49")
    o.done(dist=.05, strength=.5)


def flag():
    o = Obj("Flag")
    o.put(K.plank(o.rng, .30, .020, .009, .002, warp=0).turn(0, -pi / 2, 0), "#8C6B48", smooth=False)

    def fn(u, v):
        x = .006 + u * .150
        return np.stack([x, .010 * np.sin(u * 5.2) * u, .185 + (v - .5) * .098 * (1 - .10 * u) + .115 / 2], 1)
    both(o, K.sheet(fn, 10, 5), "#D3483A", sway=.004)
    o.put(K.lathe([(.001, -.008), (.013, -.007), (.013, .007), (.001, .008)], 12).turn(pi / 2, 0, 0), "#D9B25E")
    o.done(dist=.08, strength=.5)


def tower_lamp():
    o, g, n = Obj("TowerLamp"), Obj("TowerLamp_Glass"), 6
    fr = "#3E5A5E"

    def ring(z, r, h, w):
        o.put(K.lathe([(r - w, z), (r, z), (r, z + h), (r - w, z + h), (r - w, z)], n), fr, smooth=False)
    ring(.05, .36, .07, .30)
    ring(.12, .30, .045, .06)
    ring(.70, .30, .045, .06)
    o.put(K.lathe([(.05, 0), (.13, 0), (.12, .06)], 14), fr)
    for k in range(n):
        a = TAU * k / n
        o.put(K.tube([(.285 * cos(a), .285 * sin(a), .13), (.285 * cos(a), .285 * sin(a), .74)], .014, 6), fr)
    o.put(K.lathe([(.38, .745), (.385, .765), (.22, .92), (.13, .965), (.12, 1.02), (.07, 1.05), (.002, 1.06)], n), "#B5603E", smooth=False)
    o.put(K.tube([(.055 * cos(t), 0, 1.10 + .055 * sin(t)) for t in np.linspace(0, TAU, 15)], .009, 6), fr)
    g.put(K.lathe([(.235, .165), (.262, .17), (.262, .70), (.235, .705)], n).turn(0, 0, 0), "#FFF0C4", smooth=False)
    o.done(dist=.4, strength=.6)
    g.done(dist=.4, strength=0.0, of="TowerLamp")


def note():
    o = Obj("Note")

    def fn(u, v):
        x, y = (u - .5) * .15, (v - .5) * .105
        return np.stack([x, y, .003 + .012 * np.abs(u - .5) ** 2 * 4 + .010 * np.maximum(u - .8, 0) * 5 * v], 1)
    p = K.sheet(fn, 12, 8)
    both(o, p, "#F6EED8")
    for k in range(4):
        def ln(u, v, k=k):
            x, y = -.052 + u * (.092 if k < 3 else .05), .030 - k * .018 + v * .0030 + .0012 * np.sin(u * 14 + k)
            return np.stack([x, y, .0048 + .012 * np.abs(x / .15) ** 2 * 4], 1)
        o.put(K.sheet(ln, 10, 1), "#6B5746")
    o.put(K.stone(o.rng, .040, .032, .024, n=2, corner=.45, rough=.05).move(.045, -.022, .016), "#9C968A")
    o.done(floor=True, dist=.08)


for fn in (bread, bough, brolly_open, brolly_shut, brolly_cover, bell, flag, tower_lamp, note):
    fn()
bottle("Bottle", True)
bottle("BottleEmpty", False)

if SHOT:                                                                         # 排开拍一张，看形状和颜色
    keep = {o.name: tuple(o.location) for o in COLL.objects}
    row = dict(Bread=(0, 0, 0), Bough=(.55, 0, .02), BrollyOpen=(1.5, .2, .12), BrollyShut=(2.35, 0, .12), BrollyCover=(3.0, 0, 0), Bottle=(3.6, 0, 0), BottleEmpty=(3.8, 0, 0), Bell=(4.1, 0, .12), Flag=(4.4, 0, .02), TowerLamp=(5.1, .3, 0), TowerLamp_Glass=(5.1, .3, 0), Note=(4.15, -.35, 0))
    for o in COLL.objects:
        o.location = row[o.name]
    fs = [K.shoot(os.path.join(SHOT, "l%d.png" % i), e, l, f, (900, 620), 16) for i, (e, l, f) in enumerate((((.1, -.75, .42), (.05, 0, .05), 60), ((.6, -1.6, .45), (.58, 0, .33), 70), ((1.5, -2.6, .35), (1.5, 0, .62), 55), ((2.7, -1.5, .75), (2.7, 0, .28), 45), ((3.85, -1.0, .32), (3.85, 0, .12), 60), ((4.9, -2.1, .8), (4.9, 0, .5), 55)))]
    K.montage(os.path.join(SHOT, "letters.png"), fs, 3, (900, 620))
    for o in COLL.objects:
        o.location = keep[o.name]
X.export("letters", COLL)
