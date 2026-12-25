"""《风过青湾》M4 动物：羊、羊羔、牧羊人、牧羊犬、猫、母鸡、小鸟、蝴蝶 → 资产包 sheep / shepherd / critters。

    Blender -b --factory-startup --python m4_animals.py -- [sheep] [shepherd] [critters]      不写就全做

做法：先用一组椭球、锥管写出身体的「有向距离场」，再取它的表面当网格。好处是大形圆润连贯，骨骼权重、毛色都能按
「离哪个部件近」自动混出来，不用手刷。羊毛是真的一团一团长在这个表面上的卷毛，看不见的面会剔掉。
骨骼全部朝 +Y、不带旋转（rest 只有平移），网页端就能用很省的矩阵算法一次算完一整群。
角 wear 通道在这里另有用途：0 = 可以被每只动物的毛色染，0.36 = 皮肤（暗部透一点暖），0.5 = 固定色（蹄、鼻、冠），1 = 不受光（眼睛）。
左右：面朝 -Y 时，左 L = +X，右 R = -X。
"""
import importlib.util
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", os.path.join(HERE, "m4_kit.py"))
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, X = K.load("m4_textures"), K.load("m4_export")
unit, TAU = K.unit, K.TAU
smooth = K.smoothstep
FIXED, EYE, SKIN = 0.5, 1.0, 0.36


# ============================================================================ 贴图
def tex_wool():
    """羊毛：一格 0.8 m。大片奶白软晕打底，上面是一圈圈小卷，线很淡；破边图是一颗颗圆斑，明暗交界会碎成扇贝边。"""
    def paint():
        p = K.Painter("TEX_M4_Animals_Wool", 1024, 0.8, "#EFE6D3", seed=61)
        t = ["#F3EBDA", "#EFE6D3", "#F1E9D8", "#ECE2CE", "#F0E7D6"]
        p.strokes(70, (0.20, 0.45), (0.14, 0.30), t, ang=(0, 2), brush="wash", alpha=0.8, brk=(0.3, 0.7))
        p.strokes(900, (0.040, 0.075), (0.036, 0.062), t, ang=(0, 2), brush="dab", brk=(0.22, 0.78), jit=0.006)
        p.strokes(500, (0.022, 0.044), (0.020, 0.036), t, ang=(0, 2), brush="dab", brk=(0.25, 0.80), jit=0.006)
        r = np.random.default_rng(62)
        for cols, n, br, w in ((["#E2D5BC", "#DFD1B7", "#E4D8C1"], 110, (0.1, 0.35), (0.0026, 0.0040)), (["#FBF6EA", "#F9F3E5"], 70, (0.65, 0.85), (0.0030, 0.0050))):
            c, r0, a0 = r.uniform(0, 0.8, (n, 2)), r.uniform(0.011, 0.024, n), r.uniform(0, TAU, n)      # 每个小卷由一串短笔接成弧
            s = np.linspace(0, 1, 9)
            th = a0[:, None] + s[None] * r.uniform(2.4, 4.6, n)[:, None]
            rr = r0[:, None] * (1 - 0.45 * s[None])
            xy = np.stack([c[:, :1] + rr * np.cos(th), c[:, 1:] + rr * np.sin(th)], -1).reshape(-1, 2)
            dirs = (th + math.pi / 2).ravel()
            p.strokes(0, (0.009, 0.013), w, cols, ang=lambda x, y, d=dirs: d, brush="leaf", xy=xy, brk=br, flip=False, jit=0.01, grain=0.05)
        return p.render()
    return K.tex("TEX_M4_Animals_Wool", paint)


def tex_hide():
    """短毛、皮肤、羽毛通用：一格 0.5 m，中性浅灰，短笔顺着竖向走，对比很低，颜色全交给顶点色。"""
    def paint():
        p = K.Painter("TEX_M4_Animals_Hide", 1024, 0.5, "#C9C2B9", seed=63)
        t = ["#CFC8BF", "#C6BFB6", "#CCC4B8", "#C1BAB2", "#CAC5BE"]
        v = math.pi / 2
        p.strokes(60, (0.12, 0.28), (0.06, 0.14), t, ang=(v, 0.4), brush="wash", alpha=0.8, brk=(0.25, 0.75))
        p.strokes(1300, (0.020, 0.052), (0.008, 0.018), t, ang=(v, 0.30), brush="leaf", brk=(0.1, 0.9), jit=0.02, grain=0.06)
        p.strokes(520, (0.014, 0.040), (0.0030, 0.0062), ["#D3CCC3", "#D1CAC2"], ang=(v, 0.30), brush="leaf", brk=(0.55, 0.85), grain=0.05)
        p.strokes(380, (0.014, 0.036), (0.0022, 0.0042), ["#B8B1A8", "#BBB3AA"], ang=(v, 0.30), brush="line", brk=(0.15, 0.4))
        return p.render()
    return K.tex("TEX_M4_Animals_Hide", paint)


def tex_cloth():
    """粗呢斗篷与布衣：一格 1.0 m，中性灰，只有顺着布纹往下走的宽枯笔。"""
    def paint():
        p = K.Painter("TEX_M4_Animals_Cloth", 1024, 1.0, "#BDB9B4", seed=65)
        t = ["#C4C0BB", "#BBB7B2", "#B4B0AC", "#C0BBB3", "#B8B6B4"]
        v = math.pi / 2
        p.strokes(70, (0.30, 0.70), (0.12, 0.30), t, ang=(v, 0.15), brush="wash", alpha=0.9, brk=(0.2, 0.8))
        p.strokes(520, (0.10, 0.34), (0.020, 0.055), t, ang=(v, 0.12), brush="dry", brk=(0.1, 0.9), grain=0.08, jit=0.018)
        p.strokes(260, (0.06, 0.20), (0.006, 0.014), ["#B0ACA8", "#CBC7C1"], ang=(v, 0.10), brush="leaf", brk=(0.1, 0.9), grain=0.05)
        return p.render()
    return K.tex("TEX_M4_Animals_Cloth", paint)


# ============================================================================ 有向距离场：身体大形
class Body:
    """椭球 + 锥管的平滑并集。每个部件带骨头名、颜色、融合半径 k（米）。"""

    def __init__(self):
        self.p = []

    def ell(self, c, r, bone, col="#FFFFFF", k=0.03, R=None):
        self.p.append(("e", np.array(c, float), np.array(r, float) * np.ones(3), np.eye(3) if R is None else np.asarray(R), bone, K.srgb(col), k))
        return self

    def cone(self, a, b, ra, rb, bone, col="#FFFFFF", k=0.03):
        self.p.append(("c", np.array(a, float), np.array(b, float), (ra, rb), bone, K.srgb(col), k))
        return self

    def pair(self, kind, a, b, *rest, **kw):
        """左右各一份。骨头名里的 # 换成 L / R。"""
        R = kw.pop("R", None)
        for s, side in ((1, "L"), (-1, "R")):
            m = np.array([s, 1, 1.0])
            args = [q.replace("#", side) if isinstance(q, str) else q for q in rest]
            if kind == "ell":
                Rm = None if R is None else np.diag(m) @ np.asarray(R) @ np.diag(m)
                self.ell(np.array(a) * m, b, *args, R=Rm, **kw)
            else:
                self.cone(np.array(a) * m, np.array(b) * m, *args, **kw)
        return self

    def dist(self, P):
        P = np.asarray(P, float)
        out = np.empty((len(P), len(self.p)))
        for i, q in enumerate(self.p):
            if q[0] == "e":
                v = (P - q[1]) @ q[3]
                k0 = np.linalg.norm(v / q[2], axis=1)
                k1 = np.maximum(np.linalg.norm(v / q[2] ** 2, axis=1), 1e-9)
                out[:, i] = k0 * (k0 - 1) / k1
            else:
                ab = q[2] - q[1]
                t = np.clip((P - q[1]) @ ab / (ab @ ab), 0, 1)
                out[:, i] = np.linalg.norm(P - q[1] - t[:, None] * ab, axis=1) - (q[3][0] + (q[3][1] - q[3][0]) * t)
        return out

    def __call__(self, P):
        D = self.dist(P)
        d = D[:, 0]
        for i in range(1, D.shape[1]):
            k = self.p[i][-1]
            h = np.clip(0.5 + 0.5 * (d - D[:, i]) / k, 0, 1)
            d = d * (1 - h) + D[:, i] * h - k * h * (1 - h)
        return d

    def grad(self, P, e=0.004):
        P = np.asarray(P, float)
        return unit(np.stack([self(P + o) - self(P - o) for o in np.eye(3) * e], 1))

    def near(self, P, s):
        D = self.dist(P)
        w = np.exp(-(D - D.min(1, keepdims=True)) / s)
        return w / w.sum(1, keepdims=True)

    def weights(self, P, s=0.03):
        """→ {骨头: (n,)}"""
        w, out = self.near(P, s), {}
        for i, q in enumerate(self.p):
            out[q[-3]] = out.get(q[-3], 0) + w[:, i]
        return out

    def color(self, P, s=0.012):
        return self.near(P, s) @ np.array([K.to_lin(q[-2]) for q in self.p])

    def snap(self, P, n=4):
        for _ in range(n):
            P = P - np.clip(self(P), -0.05, 0.05)[:, None] * self.grad(P)
        return P

    def bounds(self):
        lo, hi = np.full(3, 9.0), np.full(3, -9.0)
        for q in self.p:
            pts = [(q[1], q[2].max())] if q[0] == "e" else [(q[1], q[3][0]), (q[2], q[3][1])]
            for c, r in pts:
                lo, hi = np.minimum(lo, c - r), np.maximum(hi, c + r)
        return lo, hi


def nets(f, lo, hi, h):
    """表面网：在格子里取距离场零面，每个过界的格子一个点，得到大小均匀的四边形网格。"""
    lo, hi = np.asarray(lo, float) - 2 * h, np.asarray(hi, float) + 2 * h
    n = np.ceil((hi - lo) / h).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * h for i in range(3)], indexing="ij"), -1)
    D = f(G.reshape(-1, 3)).reshape(n)
    m = n - 1
    acc, cnt = np.zeros((*m, 3)), np.zeros(m)
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        for i in (0, 1):
            for j in (0, 1):
                off = np.zeros(3, int)
                off[o1], off[o2] = i, j
                a = D[tuple(slice(off[k], off[k] + m[k]) for k in range(3))]
                off2 = off.copy()
                off2[ax] = 1
                b = D[tuple(slice(off2[k], off2[k] + m[k]) for k in range(3))]
                c = (a < 0) != (b < 0)
                t = np.where(c, a / np.where(c, a - b, 1), 0)
                q = np.broadcast_to(off.astype(float), (*m, 3)).copy()
                q[..., ax] = t
                acc += q * c[..., None]
                cnt += c
    act = cnt > 0
    idx = np.full(m, -1)
    idx[act] = np.arange(act.sum())
    ijk = np.stack(np.nonzero(act), 1)
    V = lo + (ijk + acc[act] / cnt[act][:, None]) * h
    F = []
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        s0, s1 = [slice(None)] * 3, [slice(None)] * 3
        s0[ax], s1[ax] = slice(0, m[ax]), slice(1, m[ax] + 1)
        a, b = D[tuple(s0)], D[tuple(s1)]
        e = np.stack(np.nonzero((a < 0) != (b < 0)), 1)
        e = e[(e[:, o1] > 0) & (e[:, o2] > 0) & (e[:, o1] < m[o1]) & (e[:, o2] < m[o2])]
        neg = a[tuple(e.T)] < 0
        u, v = np.eye(3, dtype=int)[o1], np.eye(3, dtype=int)[o2]
        q = np.stack([idx[tuple((e - u - v).T)], idx[tuple((e - v).T)], idx[tuple(e.T)], idx[tuple((e - u).T)]], 1)
        F.append(np.where(neg[:, None], q, q[:, ::-1]))
    return V, np.concatenate(F)


def relax(f, V, F, n=6):
    """沿表面把点摊匀，再贴回零面：三角形更整齐，棱线不锯齿。"""
    E = np.concatenate([np.stack([F[:, i], F[:, (i + 1) % F.shape[1]]], 1) for i in range(F.shape[1])])
    deg = np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1)[:, None]
    for _ in range(n):
        S = np.zeros_like(V)
        np.add.at(S, E[:, 0], V[E[:, 1]])
        np.add.at(S, E[:, 1], V[E[:, 0]])
        V = f.snap(0.4 * V + 0.6 * S / deg, 1)
    return f.snap(V, 3)


def decimate(V, F, tris):
    """塌边减面：弯的地方多留，平的地方少留。"""
    me = bpy.data.meshes.new("TMP")
    me.from_pydata(V.tolist(), [], F.tolist())
    ob = bpy.data.objects.new("TMP", me)
    bpy.context.scene.collection.objects.link(ob)
    n = sum(len(f) - 2 for f in F.tolist())
    if n > tris:
        md = ob.modifiers.new("d", "DECIMATE")
        md.ratio = tris / n
    md = ob.modifiers.new("t", "TRIANGULATE")
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    V2 = X._raw(m2.vertices, "co", 3).astype(float)
    F2 = X._raw(m2.loops, "vertex_index", 1, np.int32).reshape(-1, 3)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return V2, F2


def shell(f, h, tris, lo=None, hi=None, it=6):
    """距离场 → (V, F, N)，法线直接取自距离场，减面以后明暗依然圆顺。"""
    a, b = f.bounds()
    V, F = nets(f, a if lo is None else lo, b if hi is None else hi, h)
    V = relax(f, V, F, it)
    V, F = decimate(V, F, tris)
    V = f.snap(V, 2)
    N = f.grad(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (np.einsum("ij,ij->i", fn, N[F[:, 0]]) < 0).mean() > 0.5:
        F = F[:, ::-1]
    return V, F, N


# ============================================================================ 带权重的几何
class Skin(K.Geo):
    """m4_kit 的 Geo，另外记下每点的骨骼权重、法线、遮蔽。"""

    def __init__(self):
        super().__init__()
        self.N, self.W, self.O, self.S = [], [], [], []

    def put(self, V, F, col, W, N=None, occ=0.0, mask=0.0, uv=None, mat=0, line=True):
        """W：骨头名，或 {骨头: 权重数组}；mask：每面一个值或常数，见文件头。uv：逐点坐标（米）。line=False 不描边（记在 sway 通道）。"""
        V = np.asarray(V, float)
        F = [tuple(int(i) for i in f) for f in F]
        pc = K.Piece(V, F, np.broadcast_to(np.asarray(mask, float), (len(F),)).copy())
        cu = np.zeros((sum(map(len, F)), 2)) if uv is None else np.asarray(uv)[np.concatenate([np.array(f) for f in F])]
        self.add(pc, col, mat, True, cu)
        self.N.append(np.zeros((len(V), 3)) if N is None else np.asarray(N, float))
        self.W.append({W: np.ones(len(V))} if isinstance(W, str) else {k: np.broadcast_to(v, (len(V),)) for k, v in W.items()})
        self.O.append(np.broadcast_to(np.asarray(occ, float), (len(V),)))
        self.S.append(np.full(len(V), 0.0 if line else 1.0))
        return self

    def build(self, name, coll, mats, rig, bake=0.0, dist=0.25):
        ob = self.to_object(name, coll, mats)
        me = ob.data
        N = np.concatenate(self.N)
        own = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("normal", own)
        bad = np.linalg.norm(N, axis=1) < 0.5
        N[bad] = own.reshape(-1, 3)[bad]
        occ = np.concatenate(self.O).copy()
        if bake:
            K.bake_occ(ob, dist=dist, rays=40, floor=False)
            b = np.empty(len(me.vertices), np.float32)
            me.attributes["occ"].data.foreach_get("value", b)
            occ = np.where(occ < 0, -occ, np.clip(occ + b * bake, 0, 1))      # 负值表示写死，不叠烘焙
        at = me.attributes.get("occ") or me.attributes.new("occ", "FLOAT", "POINT")
        at.data.foreach_set("value", occ.astype(np.float32))
        if max(q.max() for q in self.S) > 0:
            me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(self.S).astype(np.float32))
        me.normals_split_custom_set_from_vertices(unit(N).tolist())
        bones = [b.name for b in rig.data.bones]
        gi = {b: ob.vertex_groups.new(name=b).index for b in bones}
        bm = bmesh.new()
        bm.from_mesh(me)
        dl = bm.verts.layers.deform.verify()
        bm.verts.ensure_lookup_table()
        at = 0
        for W in self.W:
            n = len(next(iter(W.values())))
            for k, w in W.items():
                g = gi[k]
                for i in np.nonzero(w > 0.004)[0]:
                    bm.verts[at + int(i)][dl][g] = float(w[i])
            at += n
        bm.to_mesh(me)
        bm.free()
        md = ob.modifiers.new("骨架", "ARMATURE")
        md.object = rig
        print("%s：%d 面" % (name, self.tris), flush=True)
        return ob


def rig(name, bones):
    """bones：[(名字, 父, (x, y, z)), ...]，每根都朝 +Y，静止姿势只有平移。"""
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, par, p in bones:
        b = arm.edit_bones.new(n)
        b.head, b.tail, b.roll = p, (p[0], p[1] + 0.04, p[2]), 0.0
        if par:
            b.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def both(bones):
    """带 # 的骨头左右各一根。"""
    out = []
    for n, par, p in bones:
        for s, side in ((1, "L"), (-1, "R")) if "#" in n else ((1, ""),):
            out.append((n.replace("#", side), par and par.replace("#", side), (p[0] * s, p[1], p[2])))
    return out


# ============================================================================ 卷毛
def scatter(rng, f, h, spacing, keep=None, it=4):
    """在距离场表面均匀撒点，间距约 spacing(P) 米。先密铺候选点，再反复挪到各自地盘的中心，毛团才能不留缝。"""
    V, _ = nets(f, *f.bounds(), h)
    V = f.snap(V + rng.normal(0, h * 0.3, V.shape), 4)
    if keep is not None:
        V = V[keep(V)]
    s = spacing(V)
    V, s = (q[rng.permutation(len(V))] if q is V else q for q in (V, s))
    s = spacing(V)
    area = h * h * 0.80                                              # 一个候选点大约代表的面积
    got = np.empty((0, 3))
    gs = np.empty(0)
    for p, r in zip(V, s):
        if len(got) == 0 or (np.linalg.norm(got - p, axis=1) > 0.80 * r).all():
            got, gs = np.vstack([got, p]), np.append(gs, r)
    for _ in range(it):
        own = np.empty(len(V), int)
        for i in range(0, len(V), 2000):
            own[i:i + 2000] = np.argmin(((V[i:i + 2000, None] - got[None]) ** 2).sum(-1), 1)
        cnt = np.maximum(np.bincount(own, minlength=len(got)), 1)
        got = np.stack([np.bincount(own, V[:, k], len(got)) for k in range(3)], 1) / cnt[:, None]
        got = f.snap(got, 3)
    reach = np.zeros(len(got))
    np.maximum.at(reach, own, np.linalg.norm(V - got[own], axis=1))    # 每团要盖住的半径
    return got, np.clip(reach, 0.45 * gs, 0.95 * gs)


RINGS = {0: ([(0.50, 0.87), (0.86, 0.50), (1.0, -0.05)], 7), 1: ([(0.68, 0.76), (1.0, -0.05)], 7), 2: ([(0.72, 0.72), (1.0, -0.05)], 6)}


def fleece(sk, rng, f, pts, reach, cols, flow, lod=0, fat=1.10, high=0.70, bulk=0.30, sigma=0.05, mat=0, sink=0.20, tilt=0.38, weights=None, shade=None):
    """每个点长一团卷毛：带几个小瓣、顺着 flow 往下搭的扁圆丘。埋在别的毛团里的面剔掉。
    bulk：法线里毛团自己占多少，其余取身体大形，这样亮暗先按大块分，交界线再被毛团啃成扇贝边。"""
    nb = f.grad(pts, 0.02)
    prof, sides = RINGS[lod]
    a0 = np.arange(sides) * TAU / sides
    ctr, fr, rad = [], [], reach * fat * rng.uniform(0.92, 1.12, len(pts))
    hgt = (0.5 * np.median(rad) + 0.5 * rad) * high * rng.uniform(0.72, 1.35, len(pts))
    for p, n, h in zip(pts, nb, hgt):
        t = np.asarray(flow(p), float)
        t = t - n * (t @ n)
        t = unit(t) if np.linalg.norm(t) > 0.15 else unit(np.cross(n, [0.3, 0.9, 0.2]))
        g = tilt * rng.uniform(0.7, 1.3)                                # 下缘翘起、上缘压在上一团底下，像瓦片那样一层搭一层
        x, z = t * math.cos(g) + n * math.sin(g), n * math.cos(g) - t * math.sin(g)
        fr.append(np.stack([x, np.cross(z, x), z], 1))
        ctr.append(p - n * h * sink)
    ctr, fr = np.array(ctr), np.array(fr)
    W = weights(pts) if weights else f.weights(pts, sigma)
    parts, total = [], 0
    for i, (p, r, h) in enumerate(zip(ctr, rad, hgt)):
        ph, a = rng.uniform(0, TAU, 3), a0 + rng.uniform(0, TAU)
        lob = 1 + 0.07 * np.sin(3 * a + ph[0]) + 0.05 * np.sin(2 * a + ph[1])
        L, Nt, Z = [np.array([[0.0, 0, h]])], [np.array([[0, 0, 1.0]])], [np.ones(1)]
        for q, z in prof:
            x, y = q * r * lob * np.cos(a) * 1.20, q * r * lob * np.sin(a) * 1.0      # 顺毛向略长，像一缕而不是一颗球
            L.append(np.stack([x + r * 0.16 * (0.8 - z), y, np.full(sides, z * h)], 1))
            Nt.append(unit(np.stack([x / r ** 2, y / r ** 2, np.full(sides, max(z, 0.05) / h)], 1)))
            Z.append(np.full(sides, z))
        L = np.concatenate(L)
        parts.append((L, p + L @ fr[i].T, np.concatenate(Nt) @ fr[i].T, np.concatenate(Z)))
    F0 = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for q in range(len(prof) - 1):
        o, u = 1 + q * sides, 1 + (q + 1) * sides
        for j in range(sides):
            j2 = (j + 1) % sides
            F0 += [(o + j, u + j, u + j2), (o + j, u + j2, o + j2)]
    F0 = np.array(F0)
    kept = 0
    for i, (L, V, Nt, z) in enumerate(parts):
        hid = f(V) < -0.012
        depth = np.zeros(len(V))                                       # 埋在邻居里多深：用来压暗毛团之间的缝
        for m in np.nonzero(np.linalg.norm(ctr - ctr[i], axis=1) < rad + rad[i])[0]:
            if m != i:
                q = (V - ctr[m]) @ fr[m]
                e = ((q[:, 0] - rad[m] * 0.08) ** 2 + q[:, 1] ** 2) / rad[m] ** 2 + (q[:, 2] / hgt[m]) ** 2
                hid |= (e < 0.80) & (q[:, 2] > -0.1 * hgt[m])
                depth = np.maximum(depth, np.clip((1.25 - e) / 0.5, 0, 1))
        F = F0[~hid[F0].all(1)]
        total += len(F0)
        kept += len(F)
        if len(F) == 0:
            continue
        use, inv = np.unique(F, return_inverse=True)
        big = f.grad(V[use], 0.02)                                     # 大形法线逐点取，毛团之间过渡才连贯
        N = unit(big * (1 - bulk) + bulk * Nt[use])
        occ = 0.16 * depth[use] + 0.12 * np.clip((0.4 - z[use]) / 0.5, 0, 1)
        if shade is not None:
            occ = np.clip(occ + shade(V[use]), 0, 1)
        c = np.broadcast_to(np.asarray(cols(pts[i][None], rng))[0], (len(use), 3))
        g, o = rng.uniform(0, TAU), rng.uniform(0, 3, 2)
        l = L[use]
        uv = np.stack([l[:, 0] * math.cos(g) - l[:, 1] * math.sin(g), l[:, 0] * math.sin(g) + l[:, 1] * math.cos(g)], 1) * 1.15 + o
        sk.put(V[use], inv.reshape(-1, 3), c, {k: np.full(len(use), w[i]) for k, w in W.items() if w[i] > 0.01}, N, occ, 0.0, uv, mat)
    print("  卷毛 %d 团，%d → %d 面" % (len(pts), total, kept), flush=True)


# ============================================================================ 五官与小件
def dome(c, n, up, rx, rz, th, sides=14, rings=3, tilt=0.0):
    """贴在表面上的扁圆凸片（眼睛、鼻头、花斑）。c 位置，n 朝外，up 决定竖直方向。"""
    n = unit(np.asarray(n, float))
    u = unit(np.asarray(up, float) - n * (np.asarray(up, float) @ n))
    s = np.cross(u, n)
    u, s = u * math.cos(tilt) + s * math.sin(tilt), s * math.cos(tilt) - u * math.sin(tilt)
    V, N, F = [np.asarray(c) + n * th], [n], []
    a = np.arange(sides) * TAU / sides
    for i in range(1, rings + 1):
        q = math.sin(i / rings * math.pi / 2)
        z = math.cos(i / rings * math.pi / 2)
        for x in a:
            V.append(np.asarray(c) + s * rx * q * math.cos(x) + u * rz * q * math.sin(x) + n * (th * z - 0.002 * (i == rings)))
            N.append(unit(n * (0.4 + z) + (s * math.cos(x) + u * math.sin(x)) * q))
    F += [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for i in range(rings - 1):
        o, p = 1 + i * sides, 1 + (i + 1) * sides
        F += [(o + j, p + j, p + (j + 1) % sides, o + (j + 1) % sides) for j in range(sides)]
    return np.array(V), F, np.array(N)


def cast(f, p, d, n=60):
    """从 p 沿 d 往外走到身体表面，返回落点和法线。"""
    p, d = np.asarray(p, float), unit(np.asarray(d, float))
    t = np.linspace(0, 0.5, 400)
    P = p + t[:, None] * d
    s = f(P)
    i = int(np.argmax(s > 0))
    q = P[i - 1] + (P[i] - P[i - 1]) * (-s[i - 1] / max(s[i] - s[i - 1], 1e-9))
    return q, f.grad(q[None])[0]


def pen(f, pts, w, lift=0.0016, n=10):
    """画在表面上的一笔（嘴线、鼻线、眉毛）：pts 是大致位置，自动贴到表面，两头收尖。"""
    P = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    P = f.snap(np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1), 5)
    N = f.grad(P)
    P = P + N * lift
    side = unit(np.cross(np.gradient(P, axis=0), N))
    q = np.linspace(0, 1, n)
    ww = w * np.clip(np.minimum(q, 1 - q) * 5 + 0.25, 0, 1)
    V = np.concatenate([P - side * ww[:, None], P + side * ww[:, None]])
    F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    nn = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
    if nn @ N[0] < 0:
        F = [g[::-1] for g in F]
    return V, F, np.concatenate([N, N])


def leaf_ear(root, tip, face, width, cup=0.30, thick=0.007, nu=7, nv=7, base=0.42, point=0.75, tri=False):
    """叶形耳朵：root → tip，face 是耳窝朝向。前后两层有厚度。返回 V, F, N, 是否耳窝面（逐点）。"""
    root, tip = np.asarray(root, float), np.asarray(tip, float)
    ax = tip - root
    L = np.linalg.norm(ax)
    x = ax / L
    z = unit(np.asarray(face, float) - x * (np.asarray(face, float) @ x))
    y = np.cross(z, x)
    V, N, inner = [], [], []
    us, vs = np.linspace(0, 1, nu + 1), np.linspace(-1, 1, nv)
    for lay in (0, 1):
        for u in us:
            hw = width * max(1 - u, 0.0) ** 0.72 if tri else width * (base + (1 - base) * math.sin(min(u / 0.45, 1) * math.pi / 2)) * max(1 - max(0, (u - 0.45) / 0.55) ** (1 / point + 0.9), 0.02)
            for v in vs:
                zz = cup * width * (v * v - 1) * (1 - 0.5 * u) + (0 if lay else -thick * (1 - v * v) - 0.0005)
                V.append(root + x * u * L + y * v * hw + z * zz)
                N.append(unit((z * 1.0 - y * v * cup * 1.6) * (1 if lay else -1) + (0 if lay else 1) * y * v * 0.9))
                inner.append(lay == 1 and abs(v) < 0.8 and u < 0.93)
    F, q = [], len(vs)
    for lay in (0, 1):
        o = lay * (nu + 1) * q
        for i in range(nu):
            for j in range(q - 1):
                g = (o + i * q + j, o + (i + 1) * q + j, o + (i + 1) * q + j + 1, o + i * q + j + 1)
                F.append(g if lay else g[::-1])
    V = np.array(V)
    g = F[nu * (q - 1) + (q - 1) // 2]                      # 朝向自检：耳窝面必须朝 face（取根部中间那块，尖端的面太窄不可靠）
    if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ z < 0:
        F = [h[::-1] for h in F]
    return V, F, np.array(N), np.array(inner)


def ink(c):
    return K.to_lin(c)


class Pal:
    """目标色 → 顶点色倍率（除掉贴图平均色）。"""

    def __init__(self, img):
        self.m = np.maximum(K.to_lin(K.mean_hex(img)), 1e-4)

    def __call__(self, c):
        return (K.to_lin(c) if isinstance(c, str) else np.asarray(c)) / self.m


def dapple(P, amp=0.06, f=9.0, seed=0):
    """毛色里成片的深浅，不是噪点。"""
    n = K.perlin(P[:, 0] * f + seed, P[:, 1] * f + P[:, 2] * f * 0.8, 3 + seed) + 0.5 * K.perlin(P[:, 2] * f * 2, P[:, 0] * f * 2 + seed, 5 + seed)
    return 1 + amp * np.asarray(n)[:, None]


# ============================================================================ 羊与羊羔
SHEEP = dict(
    name="SHEEP", bones=both([
        ("body", None, (0, 0.12, 0.56)), ("chest", "body", (0, -0.08, 0.56)), ("neck", "chest", (0, -0.26, 0.63)), ("head", "neck", (0, -0.47, 0.84)),
        ("jaw", "head", (0, -0.54, 0.785)), ("eye", "head", (0, -0.58, 0.846)), ("glint", "head", (0, -0.58, 0.846)), ("ear#", "head", (0.115, -0.478, 0.870)), ("tail", "body", (0, 0.55, 0.62)),
        ("fa#", "chest", (0.125, -0.25, 0.50)), ("fb#", "fa#", (0.125, -0.262, 0.245)), ("fc#", "fb#", (0.125, -0.25, 0.062)),
        ("ha#", "body", (0.130, 0.35, 0.52)), ("hb#", "ha#", (0.130, 0.415, 0.265)), ("hc#", "hb#", (0.130, 0.385, 0.062))]),
    wool=[("ell", (0, 0.08, 0.565), (0.288, 0.45, 0.276), "body", 0.06), ("ell", (0, 0.31, 0.57), (0.280, 0.25, 0.280), "body", 0.08),
          ("ell", (0, -0.22, 0.555), (0.262, 0.25, 0.285), "chest", 0.08), ("pair", (0.145, -0.25, 0.445), (0.12, 0.15, 0.17), "fa#", 0.06),
          ("pair", (0.150, 0.35, 0.455), (0.125, 0.17, 0.18), "ha#", 0.06), ("cone", (0, -0.27, 0.66), (0, -0.44, 0.81), (0.205, 0.150), "neck", 0.08),
          ("ell", (0, -0.470, 0.915), (0.150, 0.150, 0.105), "head", 0.05), ("ell", (0, 0.585, 0.55), (0.065, 0.06, 0.13), "tail", 0.03)],
    face=lambda P: (P[:, 1] < -0.500) & (P[:, 2] < 0.900) & (P[:, 2] > 0.70), spacing=(0.080, 0.062), head_y=-0.36, grid=0.018,
    head=[("ell", (0, -0.505, 0.845), (0.128, 0.125, 0.118), "head", 0.04), ("cone", (0, -0.55, 0.820), (0, -0.672, 0.752), (0.100, 0.064), "head", 0.05),
          ("pair", (0.062, -0.555, 0.805), (0.050, 0.070, 0.058), "head", 0.05), ("cone", (0, -0.565, 0.765), (0, -0.655, 0.722), (0.060, 0.042), "jaw", 0.03),
          ("ell", (0, -0.720, 0.764), (0.042, 0.026, 0.030), "head", 0.03)],
    legs=dict(f=((0.125, -0.25, 0.46), (0.125, -0.262, 0.245), (0.125, -0.25, 0.075)), h=((0.130, 0.35, 0.46), (0.130, 0.413, 0.265), (0.130, 0.385, 0.075)), r=1.0),
    eye=((0.030, -0.560, 0.846), (1, -0.78, 0.04), 0.0195, 0.0260), ear=((0.112, -0.478, 0.872), (0.272, -0.500, 0.838), 0.044),
    cols=dict(wool=["#F1E8D7", "#EDE2CD"], base="#EDE3D0", face="#74563F", dark="#5B4231", muzzle="#7F6048", leg="#5F4634", hoof="#33261F",
              ear="#6A4E3A", earin="#A67B62", line="#2C1D17", rim="#94735A", nose="#3A2720"))
LAMB = dict(
    name="LAMB", bones=both([
        ("body", None, (0, 0.05, 0.37)), ("chest", "body", (0, -0.03, 0.37)), ("neck", "chest", (0, -0.11, 0.405)), ("head", "neck", (0, -0.205, 0.550)),
        ("jaw", "head", (0, -0.25, 0.525)), ("eye", "head", (0, -0.29, 0.580)), ("glint", "head", (0, -0.29, 0.580)), ("ear#", "head", (0.070, -0.215, 0.592)), ("tail", "body", (0, 0.245, 0.40)),
        ("fa#", "chest", (0.055, -0.11, 0.33)), ("fb#", "fa#", (0.055, -0.118, 0.175)), ("fc#", "fb#", (0.055, -0.11, 0.045)),
        ("ha#", "body", (0.058, 0.145, 0.34)), ("hb#", "ha#", (0.058, 0.185, 0.190)), ("hc#", "hb#", (0.058, 0.165, 0.045))]),
    wool=[("ell", (0, 0.04, 0.360), (0.116, 0.20, 0.112), "body", 0.03), ("ell", (0, 0.145, 0.366), (0.112, 0.11, 0.114), "body", 0.04),
          ("ell", (0, -0.10, 0.366), (0.106, 0.11, 0.120), "chest", 0.04), ("pair", (0.060, -0.110, 0.285), (0.048, 0.060, 0.095), "fa#", 0.03),
          ("pair", (0.062, 0.150, 0.290), (0.050, 0.072, 0.100), "ha#", 0.03), ("cone", (0, -0.125, 0.415), (0, -0.205, 0.530), (0.086, 0.068), "neck", 0.04),
          ("ell", (0, -0.212, 0.612), (0.080, 0.080, 0.052), "head", 0.03), ("ell", (0, 0.258, 0.335), (0.026, 0.026, 0.080), "tail", 0.02)],
    face=lambda P: (P[:, 1] < -0.226) & (P[:, 2] < 0.610) & (P[:, 2] > 0.48), spacing=(0.042, 0.034), head_y=-0.16, grid=0.0095,
    head=[("ell", (0, -0.235, 0.568), (0.080, 0.080, 0.074), "head", 0.025), ("cone", (0, -0.262, 0.553), (0, -0.322, 0.526), (0.060, 0.037), "head", 0.035),
          ("pair", (0.038, -0.262, 0.544), (0.034, 0.044, 0.036), "head", 0.03), ("cone", (0, -0.268, 0.528), (0, -0.314, 0.510), (0.038, 0.026), "jaw", 0.02),
          ("ell", (0, -0.349, 0.532), (0.024, 0.016, 0.018), "head", 0.02)],
    legs=dict(f=((0.055, -0.11, 0.30), (0.055, -0.118, 0.175), (0.055, -0.11, 0.050)), h=((0.058, 0.150, 0.30), (0.058, 0.184, 0.190), (0.058, 0.165, 0.050)), r=0.72),
    eye=((0.018, -0.262, 0.582), (1, -0.70, 0.05), 0.0150, 0.0200), ear=((0.066, -0.212, 0.600), (0.176, -0.226, 0.592), 0.032),
    cols=dict(wool=["#F4ECDD", "#F1E7D6"], base="#F0E6D6", face="#EADCCA", dark="#DDCBB6", muzzle="#EBD5C6", leg="#E8DAC7", hoof="#6B5344",
              ear="#EBDCC9", earin="#E3AE9C", line="#6E463A", rim="#8A6452", nose="#CF9080"))


def body_of(parts):
    f = Body()
    for q in parts:
        kind, k = q[0], q[-1]
        if kind == "ell":
            f.ell(q[1], q[2], q[3], k=k)
        elif kind == "pair":
            f.pair("ell", q[1], q[2], q[3], k=k)
        else:
            f.cone(q[1], q[2], q[3][0], q[3][1], q[4], k=k)
    return f


def leg_body(spec):
    """四条腿：上段、膝、下段、球节、两瓣蹄。"""
    f, r = Body(), spec["r"]
    for key in "fh":
        a, b, c = (np.array(q) for q in spec[key])
        back = 0.008 * r if key == "f" else -0.008 * r
        A, B, C = key + "a#", key + "b#", key + "c#"
        f.pair("cone", a, b, 0.056 * r, 0.037 * r, A, k=0.02 * r)
        f.pair("ell", b - [0, back, 0], np.array([0.038, 0.041, 0.050]) * r, B, k=0.02 * r)
        f.pair("cone", b, c, 0.034 * r, 0.026 * r, B, k=0.015 * r)
        f.pair("ell", c, np.array([0.032, 0.034, 0.032]) * r, C, k=0.02 * r)
        for s in (-1, 1):
            f.pair("cone", c + [0.012 * r * s, -0.010 * r, -0.022 * r], [c[0] + 0.016 * r * s, c[1] - 0.030 * r, 0.018 * r], 0.022 * r, 0.0215 * r, C, k=0.004 * r)
    return f


def put_shell(sk, f, h, tris, col, s=0.03, mat=0, clip0=False, occ=0.0, mask=0.0, it=6, wfn=None, **kw):
    V, F, N = shell(f, h, tris, it=it, **kw)
    if clip0:                                                       # 蹄底、爪底踩平
        V[:, 2] = np.maximum(V[:, 2], 0.0)
    m = mask(V[F].mean(1)) if callable(mask) else mask
    sk.put(V, F, col(V, N), wfn(V) if wfn else f.weights(V, s), N, occ(V) if callable(occ) else occ, m, None, mat)
    return V


def face_parts(sk, P, f, c, pal, mat, lod, scale=1.0):
    """眼、眼圈、眼神光、鼻、嘴、耳。"""
    e0, ed, rx, rz = P["eye"]
    n_side = 14 if lod == 0 else 8
    for s in (1, -1):
        m = np.array([s, 1, 1.0])
        p, n = cast(f, np.array(e0) * m, np.array(ed) * m)
        V, F, N = dome(p - n * 0.0022 * scale, n, (0, 0.25, 1), rx * 1.20, rz * 1.15, 0.0048 * scale, n_side, 2)
        sk.put(V, F, pal(c["rim"]), "eye", N, 0.0, FIXED, mat=mat)
        V, F, N = dome(p - n * 0.001 * scale, n, (0, 0.25, 1), rx, rz, 0.0075 * scale, n_side, 3 if lod == 0 else 2)
        sk.put(V, F, pal("#17100E"), "eye", N, 0.0, EYE, mat=mat)
        if lod < 2:
            side = np.cross([0, 0, 1.0], n)
            for dx, dz, q in ((-0.28 * s * -1, 0.34, 0.42), (0.30 * s * -1, -0.36, 0.18))[:2 - lod]:         # 眼神光：右上大、左下小，两眼同侧
                c0 = p + n * 0.0066 * scale + side * dx * rx * (1 if s > 0 else -1) + np.array([0, 0, 1.0]) * dz * rz
                V, F, N = dome(c0, n, (0, 0, 1), rx * q, rz * q, 0.0016 * scale, 8, 1)
                sk.put(V, F, pal("#FFFFFF" if q > 0.2 else "#8E7D74"), "glint", N, 0.0, EYE, mat=mat)
        a, b, w = P["ear"]
        V, F, N, inner = leaf_ear(np.array(a) * m, np.array(b) * m, np.array([0.25 * s, -1, -0.18]), w, nu=7 if lod == 0 else 3, nv=7 if lod == 0 else 5)
        cc = np.where(inner[:, None], pal(c["earin"]), pal(c["ear"])) * dapple(V, 0.05, 30)
        sk.put(V, F, cc, "ear" + ("L" if s > 0 else "R"), N, np.where(inner, 0.10, 0.0), 0.0, mat=mat)


def sheep_kind(P, coll, mats, wool_img, hide_img, seed):
    c, pw, ph = P["cols"], Pal(wool_img), Pal(hide_img)
    R = rig("RIG_" + P["name"], P["bones"])
    f, g, lg = body_of(P["wool"]), body_of(P["head"]), leg_body(P["legs"])
    lamb = P["name"] == "LAMB"
    sc = 0.6 if lamb else 1.0
    woolc = [pw(q) for q in c["wool"]]
    zlo = f.bounds()[0][2]
    nose = np.array(P["head"][-1][1])

    def wcol(pts, rng):
        n = float(K.perlin(pts[:, 0] * 5 / sc + 9, pts[:, 1] * 5 / sc + pts[:, 2] * 4 / sc, 7)[0])      # 深浅按大片走，不按毛团走，不然像一堆石子
        k = (woolc[0] * (0.5 + n) + woolc[1] * (0.5 - n)) * rng.uniform(0.988, 1.012)
        low = np.clip((zlo + 0.16 * sc - pts[:, 2]) / (0.16 * sc), 0, 1)[:, None]                   # 肚皮、腿根的毛略黄
        return k * (1 - low * np.array([0.03, 0.06, 0.12]))

    def flow(p):
        return np.array([p[0] * 0.8, 0.35 if p[1] > P["head_y"] else -0.55 if p[1] < P["head_y"] - 0.12 * sc else 0.1, -0.8])

    root = np.array(P["ear"][0])

    def keep(V):                                                   # 脸、耳根不长毛
        ear = np.linalg.norm(np.abs(V) * [1, 0, 0] + V * [0, 1, 1] - root - [0.022 * sc, 0, 0], axis=1) < 0.036 * sc
        return ~P["face"](V) & (g(V) > -0.012 * sc) & ~ear

    def hcol(V, N):
        up = np.clip((V[:, 2] - nose[2]) / (0.13 * sc), 0, 1)[:, None]
        near = np.exp(-np.sum((V - nose) ** 2, 1) / (0.055 * sc) ** 2)[:, None]
        k = ph(c["face"]) * (1 - up * 0.5) + ph(c["dark"]) * up * 0.5
        return (k * (1 - near * 0.7) + ph(c["muzzle"]) * near * 0.7) * dapple(V, 0.07, 14 / sc)

    def lcol(V, N):
        hz = 0.050 * P["legs"]["r"]
        t = smooth(hz * 1.15, hz * 0.85, V[:, 2])[:, None]
        k = np.clip((V[:, 2] - hz) / (0.25 * sc), 0, 1)[:, None]
        return ((ph(c["leg"]) * (0.90 + 0.16 * k)) * (1 - t) + ph(c["hoof"]) * t) * dapple(V, 0.08, 18 / sc)

    def wool_w(V):                                                 # 颈部过渡放宽，低头时像一整片毛在弯，不是从一处折断
        a_, b_ = f.weights(V, 0.030 * sc), f.weights(V, 0.095 * sc)
        k = np.exp(-((V[:, 1] - 0.75 * P["head_y"]) / (0.20 * sc)) ** 2) * smooth(nose[2] - 0.25 * sc, nose[2] - 0.08 * sc, V[:, 2])
        return {n: a_[n] * (1 - k) + b_[n] * k for n in a_}

    for lod in (0, 1, 2, 3):
        rng, sk = np.random.default_rng(seed + lod), Skin()
        a, b = P["spacing"]
        q = (1.0, 1.24, 1.95, 1)[lod]
        if lod < 3:
            pts, size = scatter(rng, f, P["grid"], lambda V: np.where((V[:, 1] < P["head_y"]) & (V[:, 2] > nose[2]), b, a) * q * rng.uniform(0.74, 1.30, len(V)), keep)
            nape = np.exp(-((pts[:, 1] - 0.72 * P["head_y"]) / (0.17 * sc)) ** 2) * (pts[:, 2] > f.bounds()[1][2] * 0.66)      # 低头时后颈的毛会被拉开，这里长密长大一点
            fleece(sk, rng, f, pts, size * (1 + 0.30 * nape), wcol, flow, lod, weights=wool_w)
            put_shell(sk, lambda_offset(f, 0.004 * sc), P["grid"] * (2.6, 3.4, 4.2)[lod], (600, 400, 240)[lod], lambda V, N: np.broadcast_to(pw(c["base"]), (len(V), 3)), occ=-0.06,
                      wfn=wool_w)
        else:
            def lump(V, N):
                return np.broadcast_to(woolc[0] * 0.98, (len(V), 3))
            put_shell(sk, lambda_offset(f, -0.026 * sc, 0.018 * sc, 13 / sc), P["grid"] * 3.4, 420, lump, wfn=wool_w)
        put_shell(sk, g, (0.0125, 0.015, 0.020, 0.03)[lod] * sc, (1200, 640, 300, 110)[lod], hcol, s=0.010 * sc, mat=1)
        put_shell(sk, lg, (0.0120, 0.014, 0.018, 0.022)[lod] * sc, (1300, 760, 400, 220)[lod], lcol, s=0.012 * sc, mat=1, clip0=True,
                  mask=lambda C: np.where(C[:, 2] < 0.050 * P["legs"]["r"], FIXED, 0.0))
        if lod < 3:
            face_parts(sk, P, g, c, ph, 1, lod, sc)
        else:
            for s in (1, -1):
                p, n = cast(g, np.array(P["eye"][0]) * [s, 1, 1], np.array(P["eye"][1]) * [s, 1, 1])
                V, F, N = dome(p, n, (0, 0, 1), P["eye"][2] * 1.2, P["eye"][3] * 1.2, 0.006, 6, 1)
                sk.put(V, F, ph("#17100E"), "eye", N, 0.0, EYE, mat=1)
                a_, b_, w = P["ear"]
                V, F, N, inn = leaf_ear(np.array(a_) * [s, 1, 1], np.array(b_) * [s, 1, 1], np.array([0.25 * s, -1, -0.18]), w, nu=2, nv=3)
                sk.put(V, F, ph(c["ear"]), "ear" + ("L" if s > 0 else "R"), N, 0.0, 0.0, mat=1)
        if lod < 2:                                                  # 鼻孔、人中、微微上翘的嘴
            x, y, z = nose
            k = 0.62 if lamb else 1.0
            for s in (1, -1):
                for pts_, w in (([(0.030 * k * s, y + 0.004, z + 0.012 * k), (0.012 * k * s, y - 0.03, z - 0.004 * k), (0.001 * s, y - 0.03, z - 0.012 * k)], 0.0032 * k),
                                ([(0, y - 0.03, z - 0.030 * k), (0.014 * k * s, y - 0.02, z - 0.043 * k), (0.034 * k * s, y + 0.012, z - 0.040 * k), (0.048 * k * s, y + 0.036 * k, z - 0.028 * k)], 0.0024 * k)):
                    V, F, N = pen(g, pts_, w)
                    sk.put(V, F, ph(c["line"]), "head", N, 0.0, FIXED, mat=1)
            V, F, N = pen(g, [(0, y - 0.03, z - 0.010 * k), (0, y - 0.03, z - 0.032 * k)], 0.0022 * k, n=5)
            sk.put(V, F, ph(c["line"]), "head", N, 0.0, FIXED, mat=1)
        sk.build("%s_L%d" % (P["name"], lod), coll, mats, R, bake=0.55 if lod < 2 else 0.35, dist=0.20 * sc)
    sk = Skin()                                                      # 投影专用：略缩进毛里，免得自己给自己画影子
    put_shell(sk, lambda_offset(f, 0.004 * sc), P["grid"] * 3.2, 340, lambda V, N: np.ones((len(V), 3)), wfn=wool_w, mat=1)
    put_shell(sk, g, 0.03 * sc, 90, lambda V, N: np.ones((len(V), 3)), mat=1)
    put_shell(sk, lg, 0.020 * sc, 200, lambda V, N: np.ones((len(V), 3)), s=0.012 * sc, mat=1)
    sk.build(P["name"] + "_S", coll, mats, R)


def lambda_offset(f, d, noise=0.0, freq=10.0):
    """把距离场整体缩小（d>0）或胀大（d<0），可加低频起伏。仍然带 bounds / grad / snap，能直接当 Body 用。"""
    o = Body()
    o.p = f.p
    base = f.__call__

    class Off(Body):
        def __call__(self, P):
            v = base(P) + d
            if noise:
                v = v + noise * np.sin(P[:, 0] * freq * 2.1 + 1) * np.sin(P[:, 1] * freq * 2.0) * np.sin(P[:, 2] * freq * 2.3 + 2)
            return v

        def bounds(self):
            lo, hi = f.bounds()
            return lo - abs(d) - noise, hi + abs(d) + noise
    r = Off()
    r.p = f.p
    return r


def make_sheep():
    coll = K.ensure_coll("AST_Sheep")
    wc, wb = tex_wool()
    hc, hb = tex_hide()
    mats = [K.mat_paint("MAT_AN_Wool", wc, wb, 0.8), K.mat_paint("MAT_AN_Hide", hc, hb, 0.5, box=True)]
    sheep_kind(SHEEP, coll, mats, wc, hc, 100)
    sheep_kind(LAMB, coll, mats, wc, hc, 200)
    X.export("sheep", coll)


# ============================================================================ 毛束、羽片
def locks(sk, rng, f, pts, length, width, flow, cols, W, thick=0.30, lift=0.25, droop=0.0, mat=0, mask=0.0, seg=2, occ=0.0, bulk=0.35):
    """贴着身体长出去的尖毛束（胸毛、尾毛、腿后的饰毛）或羽片：扁的，根部埋进身体，末端收尖。打破光滑轮廓用。"""
    nb = f.grad(pts, 0.01)
    ln = np.broadcast_to(np.asarray(length, float), (len(pts),)) * rng.uniform(0.75, 1.25, len(pts))
    wd = np.broadcast_to(np.asarray(width, float), (len(pts),)) * rng.uniform(0.8, 1.2, len(pts))
    w = W(pts) if callable(W) else W
    for i, (p, n) in enumerate(zip(pts, nb)):
        t = np.asarray(flow(p), float)
        t = unit(t - n * (t @ n) + rng.normal(0, 0.10, 3))
        d = unit(t + n * lift * rng.uniform(0.6, 1.4))
        s = unit(np.cross(n, d))
        u = np.cross(d, s)
        V, N, P0 = [], [], p - d * ln[i] * 0.16 - n * wd[i] * 0.22
        prof = [(0.0, 0.62), (0.38, 1.0), (0.74, 0.66)][:seg + 1] if seg == 2 else [(0.0, 0.7), (0.5, 1.0)]
        for q, k in prof:
            c = P0 + d * ln[i] * q - np.array([0, 0, 1.0]) * droop * ln[i] * q * q
            for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                V.append(c + s * a * wd[i] * k * 0.5 + u * b * wd[i] * k * thick * 0.5)
                N.append(unit(n * (1 - bulk) + bulk * (s * a + u * b)))
        V.append(P0 + d * ln[i] - np.array([0, 0, 1.0]) * droop * ln[i])
        N.append(unit(n + d * 0.3))
        F, m = [], len(prof)
        for q in range(m - 1):
            for j in range(4):
                F.append((q * 4 + j, q * 4 + (j + 1) % 4, q * 4 + 4 + (j + 1) % 4, q * 4 + 4 + j))
        F += [((m - 1) * 4 + j, (m - 1) * 4 + (j + 1) % 4, m * 4) for j in range(4)]
        V = np.array(V)
        g = F[0]                                                    # 朝外自检
        if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ (V[list(g)].mean(0) - V[:4].mean(0) - d * ln[i] * 0.19) < 0:
            F = [h[::-1] for h in F]
        c = np.broadcast_to(np.asarray(cols(p[None] + d * ln[i] * 0.45, n[None]))[0], (len(V), 3)) * rng.uniform(0.93, 1.07)
        oc = np.r_[np.repeat([0.22, 0.08, 0.0][:m], 4), 0.0] + occ
        sk.put(V, F, c, {k: np.full(len(V), float(v[i])) for k, v in w.items() if v[i] > 0.01} if isinstance(w, dict) else w, np.array(N), oc, mask, mat=mat)


def blade(sk, root, tip, side, width, col, bone, thick=0.004, bow=0.0, mat=0, mask=0.0, n=5, point=0.35, up=None, occ=None, line=True):
    """一片大羽毛 / 布条：root → tip，圆头。双面有厚度，中间略拱。"""
    root, tip, side = np.asarray(root, float), np.asarray(tip, float), unit(np.asarray(side, float))
    d = tip - root
    nrm = unit(np.cross(d, side)) if up is None else unit(np.asarray(up, float))
    V, N, F = [], [], []
    for i in range(n + 1):
        q = i / n
        w = width * (0.45 + 0.55 * math.sin(min(q / 0.55, 1) * math.pi / 2)) * (1 - max(0, (q - (1 - point)) / point) ** 2.4 * 0.86) * 0.5
        c = root + d * q + nrm * bow * math.sin(q * math.pi) * np.linalg.norm(d)
        for x, z in ((-1, 0), (0, 1), (1, 0), (0, -1)):
            V.append(c + side * x * w + nrm * z * thick * (1.6 if z > 0 else 0.6))
            N.append(unit(nrm * (z if z else 0.35) + side * x * 0.5))
    for i in range(n):
        for j in range(4):
            F.append((i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j))
    F += [(0, 3, 2, 1), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)]
    V = np.array(V)
    g = F[0]
    if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ nrm < 0:
        F = [h[::-1] for h in F]
    c = np.asarray(col, float)
    if c.ndim == 2:                                                 # 根、尖两个颜色
        q = np.repeat(np.linspace(0, 1, n + 1), 4)[:, None]
        c = c[0] * (1 - q) + c[1] * q
    sk.put(V, F, c, bone, np.array(N), np.repeat(np.linspace(0.25, 0.0, n + 1), 4) if occ is None else occ, mask, mat=mat, line=line)


def blotch(P, seed=0, f=16.0, amp=0.012):
    """花斑边界的手绘抖动（米）。"""
    return amp * (np.asarray(K.perlin(P[:, 0] * f + 3 + seed, P[:, 1] * f + P[:, 2] * f, 11 + seed)) + 0.6 * np.asarray(K.perlin(P[:, 2] * f * 2.3 + seed, (P[:, 0] + P[:, 1]) * f * 2.3, 13 + seed)))


def pick(P, base, *layers):
    """逐层盖色：layers = [(颜色, 有符号距离，>0 处着色)]，边界约 6 mm 软。"""
    c = np.broadcast_to(base, (len(P), 3)).copy()
    for col, d in layers:
        k = smooth(-0.003, 0.003, d)[:, None]
        c = c * (1 - k) + np.asarray(col) * k
    return c


def eyes(sk, pal, f, at, dir_, rx, rz, iris=None, lod=0, lift=0.004, rim="#2A1F1A", glint=0.34, pupil=0.62):
    """一对眼睛。iris 给颜色时画虹膜 + 瞳孔，否则整颗黑眼珠。"""
    for s in (1, -1):
        m = np.array([s, 1, 1.0])
        p, n = cast(f, np.array(at) * m, np.array(dir_) * m)
        k = 14 if lod == 0 else 8
        V, F, N = dome(p - n * lift * 0.4, n, (0, 0.2, 1), rx * 1.18, rz * 1.16, lift * 0.9, k, 2)
        sk.put(V, F, pal(rim), "eye", N, 0.0, FIXED)
        V, F, N = dome(p, n, (0, 0.2, 1), rx, rz, lift, k, 2)
        sk.put(V, F, pal(iris or "#15100E"), "eye", N, 0.0, EYE)
        if iris:
            V, F, N = dome(p + n * lift * 0.35, n, (0, 0.2, 1), rx * pupil, rz * (pupil + 0.12), lift * 0.9, k, 2)
            sk.put(V, F, pal("#15100E"), "eye", N, 0.0, EYE)
        if lod == 0:
            side = np.cross([0, 0, 1.0], n)
            V, F, N = dome(p + n * lift * (1.2 if iris else 0.86) + side * rx * 0.28 + np.array([0, 0, 1.0]) * rz * 0.36, n, (0, 0, 1), rx * glint, rz * glint, lift * 0.35, 8, 1)
            sk.put(V, F, pal("#FFFFFF"), "glint", N, 0.0, EYE)


# ============================================================================ 牧羊犬（黑白边牧）
def make_dog(coll, mats, ph):
    B = both([("body", None, (0, 0.06, 0.44)), ("chest", "body", (0, -0.06, 0.45)), ("neck", "chest", (0, -0.24, 0.50)), ("head", "neck", (0, -0.355, 0.625)),
              ("jaw", "head", (0, -0.41, 0.605)), ("tongue", "jaw", (0, -0.47, 0.602)), ("eye", "head", (0, -0.45, 0.672)), ("glint", "head", (0, -0.45, 0.672)), ("ear#", "head", (0.052, -0.362, 0.715)),
              ("tail1", "body", (0, 0.325, 0.475)), ("tail2", "tail1", (0, 0.445, 0.415)), ("tail3", "tail2", (0, 0.565, 0.380)),
              ("fa#", "chest", (0.072, -0.205, 0.425)), ("fb#", "fa#", (0.072, -0.165, 0.255)), ("fc#", "fb#", (0.072, -0.195, 0.045)),
              ("ha#", "body", (0.072, 0.250, 0.425)), ("hb#", "ha#", (0.072, 0.345, 0.175)), ("hc#", "hb#", (0.072, 0.312, 0.045))])
    R = rig("RIG_DOG", B)
    f = Body()
    f.ell((0, -0.13, 0.425), (0.108, 0.165, 0.130), "chest", k=0.06).ell((0, 0.04, 0.440), (0.098, 0.20, 0.108), "body", k=0.06).ell((0, 0.215, 0.450), (0.095, 0.13, 0.108), "body", k=0.06)
    f.ell((0, -0.250, 0.460), (0.098, 0.090, 0.125), "chest", k=0.06).cone((0, -0.22, 0.51), (0, -0.335, 0.605), 0.095, 0.076, "neck", k=0.05)
    f.pair("ell", (0.068, 0.245, 0.365), (0.046, 0.088, 0.115), "ha#", k=0.04).pair("ell", (0.074, -0.185, 0.355), (0.042, 0.068, 0.110), "fa#", k=0.04)
    f.pair("cone", (0.072, -0.170, 0.27), (0.072, -0.192, 0.055), 0.033, 0.0245, "fb#", k=0.02).pair("ell", (0.072, -0.215, 0.026), (0.030, 0.044, 0.027), "fc#", k=0.015)
    f.pair("cone", (0.070, 0.275, 0.300), (0.072, 0.345, 0.180), 0.046, 0.027, "ha#", k=0.03).pair("cone", (0.072, 0.345, 0.175), (0.072, 0.314, 0.050), 0.0245, 0.0220, "hb#", k=0.015).pair("ell", (0.072, 0.292, 0.026), (0.029, 0.043, 0.027), "hc#", k=0.015)
    f.cone((0, 0.315, 0.475), (0, 0.445, 0.415), 0.034, 0.046, "tail1", k=0.03).cone((0, 0.445, 0.415), (0, 0.565, 0.380), 0.046, 0.046, "tail2", k=0.02).cone((0, 0.565, 0.380), (0, 0.665, 0.392), 0.044, 0.016, "tail3", k=0.02)
    h = Body()
    h.ell((0, -0.385, 0.664), (0.094, 0.090, 0.082), "head", k=0.03).cone((0, -0.435, 0.640), (0, -0.535, 0.618), 0.054, 0.037, "head", k=0.04).pair("ell", (0.050, -0.390, 0.632), (0.046, 0.058, 0.048), "head", k=0.03)
    h.cone((0, -0.430, 0.606), (0, -0.520, 0.594), 0.036, 0.025, "jaw", k=0.012)
    blk, wht, blk2 = ph("#3B3942"), ph("#EFE7D8"), ph("#4A4852")

    def coat(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P)
        front = np.where(y < 0.1, 0.235, 0.115) - z                                    # 前腿白到肘，后腿只白脚
        ring = 0.052 - 0.030 * smooth(0.50, 0.60, z) - np.abs(y + 0.272 - (z - 0.5) * 0.62)                            # 一圈白围脖
        bib = np.minimum(-0.215 - y, 0.60 - z)
        belly = 0.345 - z - (a > 0.10) * 0.1
        c = pick(P, blk * (1 - 0.0) + (blk2 - blk) * np.clip(N[:, 2:3], 0, 1) * 0.6, (wht, front + j), (wht, np.where(y < 0, ring, -1) + j), (wht, bib + j),
                 (wht, np.where(np.abs(y - 0.02) < 0.2, belly, -1) + j), (wht, y - 0.570 + j * 1.6))
        return c * dapple(P, 0.05, 14)

    def mug(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 3, 20, 0.007)
        blaze = 0.014 + np.clip(-0.42 - y, 0, 1) * 0.30 - a                            # 额头一道白，往嘴筒变宽
        muz = -0.475 - y - np.clip(z - 0.630, 0, 1) * 1.2
        c = pick(P, blk + (blk2 - blk) * np.clip(N[:, 2:3], 0, 1) * 0.6, (wht, np.where(y < -0.36, blaze, -1) + j * 0.7), (wht, muz + j), (wht, np.where(z < 0.60, 0.615 - z, -1) + j))
        return c * dapple(P, 0.04, 18)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(300 + lod), Skin()
        put_shell(sk, f, (0.013, 0.022)[lod], (3000, 900)[lod], coat, s=0.018, clip0=True)
        put_shell(sk, h, (0.0085, 0.014)[lod], (1300, 420)[lod], mug, s=0.008)
        eyes(sk, ph, h, (0.018, -0.42, 0.672), (1, -1.25, 0.10), 0.0150, 0.0170, iris="#5E3820", lod=lod, pupil=0.80)
        for s in (1, -1):
            V, F, N, inn = leaf_ear((0.050 * s, -0.366, 0.712), (0.088 * s, -0.352, 0.822), np.array([0.40 * s, -1, 0.0]), 0.040, cup=0.35, thick=0.008, nu=8, nv=5, tri=True)
            tipw = np.clip((V[:, 2] - 0.768) / 0.05, 0, 1)                              # 半立耳：上三分之一往前折
            V = V + np.outer(tipw ** 1.2, [0.016 * s, -0.050, -0.086])
            sk.put(V, F, np.where(inn[:, None], ph("#8A6A5C"), blk), "ear" + ("L" if s > 0 else "R"), N, 0.0, 0.0)
        p, n = cast(h, (0, -0.52, 0.622), (0, -1, 0.10))
        V, F, N = dome(p - n * 0.004, n, (0, 0, 1), 0.0165, 0.0125, 0.012, 10, 3)
        sk.put(V, F, ph("#1F1A1C"), "head", N, 0.0, FIXED)
        if lod == 0:
            for s in (1, -1):
                V, F, N = pen(h, [(0, -0.60, 0.606), (0.013 * s, -0.59, 0.598), (0.030 * s, -0.53, 0.600), (0.044 * s, -0.47, 0.608)], 0.0020)
                sk.put(V, F, ph("#2A1F20"), "head", N, 0.0, FIXED)
            blade(sk, (0, -0.480, 0.606), (0, -0.588, 0.584), (1, 0, 0), 0.030, ph("#DE7F7C"), "tongue", 0.004, 0.06, mask=FIXED, n=5)
            pts, _ = scatter(rng, f, 0.014, lambda V: np.full(len(V), 0.034), None, 2)
            y, z, a = pts[:, 1], pts[:, 2], np.abs(pts[:, 0])
            zone = {"ruff": (y < -0.16) & (z > 0.33) & (z < 0.62), "tail": y > 0.36, "breech": (y > 0.22) & (y < 0.36) & (z > 0.26) & (z < 0.42), "belly": (z < 0.37) & (np.abs(y - 0.05) < 0.16) & (a < 0.09), "back": (z > 0.45) & (y > -0.16) & (y < 0.30)}
            for key, L, wd, lf in (("ruff", 0.080, 0.040, 0.30), ("tail", 0.095, 0.036, 0.42), ("breech", 0.070, 0.032, 0.35), ("belly", 0.050, 0.030, 0.30), ("back", 0.060, 0.034, 0.10)):
                q = pts[zone[key]]
                fl = {"ruff": (0, 0.25, -1), "tail": (0, 0.75, -0.62), "breech": (0, 0.7, -0.8), "belly": (0, 0.4, -1), "back": (0, 1, -0.25)}[key]
                if len(q):
                    locks(sk, rng, f, q, L, wd, lambda p, d=fl: np.array([p[0] * 2, *d[1:]]), coat, lambda P: f.weights(P, 0.02), lift=lf)
            pts, _ = scatter(rng, h, 0.010, lambda V: np.full(len(V), 0.026), lambda V: (V[:, 1] > -0.42) & (V[:, 2] < 0.66) & (np.abs(V[:, 0]) > 0.03), 2)
            locks(sk, rng, h, pts, 0.048, 0.026, lambda p: np.array([p[0] * 3, 1.0, -0.8]), mug, "head", lift=0.35)
        sk.build("DOG_L%d" % lod, coll, mats, R, bake=0.5, dist=0.12)


# ============================================================================ 橘猫
def make_cat(coll, mats, ph):
    B = both([("body", None, (0, 0.05, 0.200)), ("chest", "body", (0, -0.03, 0.205)), ("neck", "chest", (0, -0.130, 0.225)), ("head", "neck", (0, -0.195, 0.285)), ("eye", "head", (0, -0.285, 0.312)), ("glint", "head", (0, -0.285, 0.312)),
              ("ear#", "head", (0.038, -0.222, 0.352)), ("tail1", "body", (0, 0.222, 0.225)), ("tail2", "tail1", (0, 0.300, 0.232)), ("tail3", "tail2", (0, 0.378, 0.238)), ("tail4", "tail3", (0, 0.456, 0.244)),
              ("fa#", "chest", (0.038, -0.108, 0.185)), ("fb#", "fa#", (0.038, -0.088, 0.110)), ("fc#", "fb#", (0.038, -0.104, 0.022)),
              ("ha#", "body", (0.042, 0.140, 0.185)), ("hb#", "ha#", (0.042, 0.196, 0.080)), ("hc#", "hb#", (0.042, 0.172, 0.022))])
    R = rig("RIG_CAT", B)
    f = Body()
    f.ell((0, -0.090, 0.197), (0.060, 0.095, 0.067), "chest", k=0.04).ell((0, 0.045, 0.192), (0.066, 0.125, 0.069), "body", k=0.04).ell((0, 0.150, 0.197), (0.064, 0.085, 0.073), "body", k=0.04).cone((0, -0.125, 0.215), (0, -0.190, 0.272), 0.052, 0.044, "neck", k=0.03)
    f.pair("ell", (0.038, 0.145, 0.150), (0.030, 0.056, 0.060), "ha#", k=0.025).pair("ell", (0.038, -0.100, 0.150), (0.026, 0.036, 0.055), "fa#", k=0.025)
    f.pair("cone", (0.038, -0.090, 0.115), (0.038, -0.103, 0.028), 0.0205, 0.0165, "fb#", k=0.012).pair("ell", (0.038, -0.114, 0.0155), (0.0195, 0.0265, 0.0160), "fc#", k=0.010)
    f.pair("cone", (0.042, 0.165, 0.115), (0.042, 0.194, 0.082), 0.026, 0.0165, "ha#", k=0.015).pair("cone", (0.042, 0.194, 0.080), (0.042, 0.174, 0.026), 0.0160, 0.0150, "hb#", k=0.010).pair("ell", (0.042, 0.160, 0.0155), (0.0195, 0.0275, 0.0160), "hc#", k=0.010)
    t = [(0, 0.205, 0.222), (0, 0.300, 0.232), (0, 0.378, 0.238), (0, 0.456, 0.244), (0, 0.525, 0.249)]
    for i in range(4):
        f.cone(t[i], t[i + 1], (0.021, 0.0185, 0.0180, 0.0175)[i], (0.0185, 0.0180, 0.0175, 0.0135)[i], "tail%d" % (i + 1), k=0.008)
    h = Body()
    h.ell((0, -0.232, 0.304), (0.071, 0.062, 0.060), "head", k=0.02).pair("ell", (0.032, -0.258, 0.286), (0.036, 0.034, 0.030), "head", k=0.02).pair("ell", (0.0125, -0.289, 0.284), (0.0165, 0.0135, 0.0125), "head", k=0.008).ell((0, -0.283, 0.272), (0.016, 0.014, 0.011), "head", k=0.008)
    org, stripe, wht = ph("#E3A052"), ph("#B05E28"), ph("#F7EFE1")

    def coat(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 5, 30, 0.006)
        w = np.sin(y * 105 + (z - 0.2) * 34 + np.sin(z * 60 + y * 22) * 0.9)              # 虎斑：背上一道道，往肚子收窄
        band = (w - 0.12 - np.clip(0.215 - z, 0, 1) * 9) * 0.010
        tail = np.where(y > 0.235, (np.sin((y - 0.235) * 100) - 0.15) * 0.010, -1)
        belly = np.where(y < 0.21, 0.150 - z - np.clip(a - 0.045, 0, 1) * 1.2, -1)
        paw = 0.042 - z
        bib = np.minimum(-0.125 - y, 0.262 - z)
        return pick(P, org, (stripe, np.where(y < 0.235, band, tail)), (stripe, np.where((y < 0.235) & (z > 0.24), 0.010 - a, -1)), (wht, belly + j), (wht, paw + j), (wht, bib + j)) * dapple(P, 0.05, 24)

    def mug(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 7, 34, 0.004)
        m = np.where((z > 0.322) & (y < -0.20), (np.sin(a * 250 + 1.2) - 0.35) * 0.006, -1)      # 额头的“M”
        ck = np.where((a > 0.045) & (z < 0.315), (np.sin(z * 210 + a * 60) - 0.45) * 0.006, -1)
        muz = 0.036 - np.hypot(a * 0.80, (z - 0.276) * 1.1) - np.clip(y + 0.265, 0, 1)
        return pick(P, org, (stripe, m), (stripe, ck), (wht, muz + j), (wht, 0.262 - z + j)) * dapple(P, 0.04, 30)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(400 + lod), Skin()
        put_shell(sk, f, (0.0075, 0.013)[lod], (5200, 1100)[lod], coat, s=0.010, clip0=True)
        put_shell(sk, h, (0.0062, 0.011)[lod], (1300, 420)[lod], mug, s=0.006)
        eyes(sk, ph, h, (0.012, -0.24, 0.312), (0.62, -1, 0.06), 0.0125, 0.0138, iris="#B7B45A", lod=lod, pupil=0.80, lift=0.0032, rim="#4A2C1C")
        for s in (1, -1):
            V, F, N, inn = leaf_ear((0.040 * s, -0.224, 0.345), (0.060 * s, -0.222, 0.412), np.array([0.30 * s, -1, 0.0]), 0.0330, cup=0.30, thick=0.006, nu=6, nv=5, tri=True)
            sk.put(V, F, np.where(inn[:, None], ph("#E9B7A0"), org * 0.94), "ear" + ("L" if s > 0 else "R"), N, 0.0, 0.0)
        p, n = cast(h, (0, -0.27, 0.293), (0, -1, 0.12))
        V, F, N = dome(p - n * 0.001, n, (0, 0, 1), 0.0070, 0.0048, 0.0040, 8, 2)
        sk.put(V, F, ph("#D98A7E"), "head", N, 0.0, FIXED)
        if lod == 0:
            for s in (1, -1):
                V, F, N = pen(h, [(0.0005 * s, -0.31, 0.2865), (0.001 * s, -0.31, 0.2800), (0.0090 * s, -0.31, 0.2745), (0.0190 * s, -0.30, 0.2790)], 0.00105)
                sk.put(V, F, ph("#5A3322"), "head", N, 0.0, FIXED)
                for k in range(3):                                   # 胡须
                    r0, _ = cast(h, (0.010 * s, -0.27, 0.284), (0.8 * s, -1, -0.15 + 0.16 * k))
                    blade(sk, r0, r0 + np.array([0.072 * s, -0.004 + 0.010 * k, -0.010 + 0.012 * k]), (0, 0, 1), 0.0012, ph("#FBF6EC"), "head", 0.0004, 0.06, mask=FIXED, n=3, point=0.9, line=False)
            pts, _ = scatter(rng, h, 0.008, lambda V: np.full(len(V), 0.017), lambda V: (np.abs(V[:, 0]) > 0.052) & (V[:, 2] < 0.300), 2)
            locks(sk, rng, h, pts, 0.024, 0.015, lambda p: np.array([p[0] * 8, 0.6, -0.6]), mug, "head", lift=0.35)
            pts, _ = scatter(rng, f, 0.009, lambda V: np.full(len(V), 0.020), lambda V: ((V[:, 1] < -0.13) & (V[:, 2] < 0.26) & (V[:, 2] > 0.15)) | ((V[:, 2] < 0.150) & (np.abs(V[:, 1] - 0.03) < 0.10)), 2)
            locks(sk, rng, f, pts, 0.034, 0.018, lambda p: np.array([p[0] * 3, 0.3, -1.0]), coat, lambda P: f.weights(P, 0.012), lift=0.25)
        sk.build("CAT_L%d" % lod, coll, mats, R, bake=0.5, dist=0.07)


# ============================================================================ 母鸡
def make_hen(coll, mats, ph):
    B = both([("body", None, (0, 0.01, 0.200)), ("neck", "body", (0, -0.080, 0.245)), ("head", "neck", (0, -0.128, 0.338)), ("eye", "head", (0, -0.150, 0.358)), ("glint", "head", (0, -0.150, 0.358)), ("wing#", "body", (0.066, -0.055, 0.250)), ("tail", "body", (0, 0.105, 0.245)),
              ("la#", "body", (0.032, 0.005, 0.165)), ("lb#", "la#", (0.032, 0.026, 0.088)), ("lc#", "lb#", (0.032, 0.0, 0.012))])
    R = rig("RIG_HEN", B)
    f = Body()
    f.ell((0, 0.020, 0.212), (0.076, 0.112, 0.080), "body", k=0.04).ell((0, -0.050, 0.205), (0.068, 0.070, 0.074), "body", k=0.04).ell((0, 0.095, 0.240), (0.050, 0.060, 0.050), "tail", k=0.04)
    f.cone((0, -0.070, 0.240), (0, -0.126, 0.335), 0.050, 0.0265, "neck", k=0.035).ell((0, -0.138, 0.355), (0.0245, 0.0290, 0.0255), "head", k=0.012).pair("ell", (0.034, 0.008, 0.150), (0.026, 0.033, 0.040), "la#", k=0.02)
    lg = Body()
    lg.pair("cone", (0.032, 0.022, 0.125), (0.032, 0.026, 0.088), 0.0085, 0.0068, "la#", k=0.004).pair("cone", (0.032, 0.026, 0.088), (0.032, 0.0, 0.012), 0.0062, 0.0058, "lb#", k=0.004)
    for a, L in ((-0.55, 0.040), (0.0, 0.046), (0.55, 0.040), (math.pi, 0.024)):
        lg.pair("cone", (0.032, 0.0, 0.009), (0.032 + math.sin(a) * L, -math.cos(a) * L, 0.0048), 0.0060, 0.0038, "lc#", k=0.004)
    base, red, yel = ph("#EFE5D3"), ph("#C8402F"), ph("#E2A544")

    def coat(P, N):
        nk = smooth(0.255, 0.300, P[:, 2])[:, None]
        return base * (1 - 0.16 * nk * (0.5 + 0.5 * np.sin(P[:, 2:3] * 260 + np.abs(P[:, 0:1]) * 200))) * dapple(P, 0.08, 34)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(500 + lod), Skin()
        put_shell(sk, f, (0.0095, 0.016)[lod], (1300, 420)[lod], coat, s=0.012)
        put_shell(sk, lg, (0.0042, 0.0075)[lod], (640, 220)[lod], lambda V, N: np.broadcast_to(yel, (len(V), 3)) * dapple(V, 0.10, 60), s=0.004, clip0=True, mask=FIXED)
        eyes(sk, ph, f, (0.004, -0.146, 0.360), (1, -0.45, 0.10), 0.0048, 0.0052, lod=lod, lift=0.0016, rim="#C05A3A")
        cb = Body()                                                  # 冠、肉垂、喙
        for y, z, r in ((-0.158, 0.381, 0.0085), (-0.146, 0.389, 0.0105), (-0.132, 0.390, 0.0110), (-0.118, 0.384, 0.0095)):
            cb.ell((0, y, z), (0.0042, r * 0.85, r * 1.25), "head", k=0.005)
        cb.pair("ell", (0.0065, -0.162, 0.329), (0.0045, 0.0065, 0.0125), "head", k=0.003)
        put_shell(sk, cb, (0.0032, 0.006)[lod], (420, 130)[lod], lambda V, N: np.broadcast_to(red, (len(V), 3)) * dapple(V, 0.08, 60), s=0.01, mask=FIXED)
        bk = Body()
        bk.cone((0, -0.160, 0.352), (0, -0.189, 0.3445), 0.0092, 0.0022, "head", k=0.004)
        put_shell(sk, bk, (0.0034, 0.006)[lod], (130, 50)[lod], lambda V, N: np.broadcast_to(yel, (len(V), 3)), s=0.01, mask=FIXED)
        n = (7, 5)[lod]
        for i in range(n):                                           # 尾羽扇
            a = (i / (n - 1) - 0.5) * 1.5
            blade(sk, (math.sin(a) * 0.014, 0.110, 0.248), (math.sin(a) * 0.050, 0.196 + 0.012 * math.cos(a * 2), 0.268 + 0.085 * math.cos(a)), (math.cos(a) * 0.55, 0, -math.sin(a) + 0.35), 0.036, np.array([base * 0.88, base * 0.62]), "tail", 0.0032, 0.10)
        for s in (1, -1):                                            # 翅膀：覆羽 + 三层飞羽
            b = "wing" + ("L" if s > 0 else "R")
            w = Body()
            w.ell((0.074 * s, 0.000, 0.232), (0.0135, 0.066, 0.044), b, k=0.01)
            put_shell(sk, w, (0.010, 0.018)[lod], (260, 90)[lod], lambda V, N: np.broadcast_to(base * 0.94, (len(V), 3)) * dapple(V, 0.08, 40), s=0.01)
            for r in range((3, 2)[lod]):
                for i in range(4 if lod == 0 else 3):
                    y, z = -0.012 + 0.020 * r + 0.010 * i, 0.256 - 0.017 * i - 0.004 * r
                    blade(sk, (0.0890 * s - 0.004 * s * r, y, z), (0.080 * s - 0.008 * s * r, y + 0.072 + 0.006 * r, z - 0.018), (0, 0.25, 1), 0.024, np.array([base * (0.98 - 0.10 * r), base * (0.80 - 0.10 * r)]), b, 0.0026, 0.03 * s, n=3)
        if lod == 0:
            pts, _ = scatter(rng, f, 0.012, lambda V: np.where(V[:, 2] > 0.27, 0.017, 0.028), lambda V: (V[:, 2] < 0.335) & (V[:, 2] > 0.13), 2)
            locks(sk, rng, f, pts, 0.040, 0.024, lambda p: np.array([p[0] * 2, 0.9, -1.0 if p[1] < -0.05 else -0.4]), coat, lambda P: f.weights(P, 0.012), lift=0.10, thick=0.22)
        sk.build("HEN_L%d" % lod, coll, mats, R, bake=0.45, dist=0.05)


# ============================================================================ 小鸟（圆滚滚的山雀样子）与蝴蝶
def make_bird(coll, mats, ph):
    B = both([("body", None, (0, 0.0, 0.052)), ("head", "body", (0, -0.030, 0.078)), ("eye", "head", (0, -0.044, 0.090)), ("glint", "head", (0, -0.044, 0.090)), ("tail", "body", (0, 0.040, 0.050)), ("wing#", "body", (0.024, -0.012, 0.066)), ("tip#", "wing#", (0.072, -0.010, 0.066)), ("legs", "body", (0, 0.004, 0.028))])
    R = rig("RIG_BIRD", B)
    f = Body()
    f.ell((0, 0.002, 0.054), (0.0285, 0.0420, 0.0285), "body", k=0.015).ell((0, -0.032, 0.085), (0.0235, 0.0240, 0.0225), "head", k=0.014)
    top, breast, cap, wht = ph("#7E93A6"), ph("#EDC55A"), ph("#2F3440"), ph("#F6F0E4")

    def coat(P, N):
        a, z, y = np.abs(P[:, 0]), P[:, 2], P[:, 1]
        hd = smooth(0.070, 0.076, z - (y + 0.03) * 0.2)
        return pick(P, top, (breast, np.where(z < 0.075, 0.056 - z + np.clip(-y, 0, 1) * 0.42, -1)), (cap, np.where(hd > 0.5, 0.01, -1)), (wht, 0.0115 - np.hypot(y + 0.040, z - 0.083)), (cap, np.where(z < 0.08, 0.0055 - a, -1) * (y < -0.028))) * dapple(P, 0.06, 70)

    for lod in (0, 1):
        sk = Skin()
        put_shell(sk, f, (0.0062, 0.011)[lod], (520, 130)[lod], coat, s=0.004)
        if lod == 0:
            eyes(sk, ph, f, (0.004, -0.042, 0.090), (1, -0.72, 0.10), 0.0034, 0.0037, lod=0, lift=0.0012, rim="#20232B")
        bk = Body()
        bk.cone((0, -0.052, 0.084), (0, -0.068, 0.0815), 0.0044, 0.0010, "head", k=0.002)
        put_shell(sk, bk, (0.0022, 0.004)[lod], (60, 16)[lod], lambda V, N: np.broadcast_to(ph("#4A4440"), (len(V), 3)), s=0.004, mask=FIXED)
        k, w, n = ((1, 1.0, 3), (2, 1.9, 1))[lod]                    # 远处的鸟：羽片减半、加宽
        for s, b in ((1, "L"), (-1, "R")):                           # 翅膀平展建模，收拢由骨头转
            for i in range(0, 4, k):
                y0 = -0.022 + 0.010 * i
                blade(sk, (0.018 * s, y0, 0.0665 - 0.0006 * i), (0.076 * s, y0 + 0.010, 0.0665 - 0.0006 * i), (0, 1, 0), 0.019 * w, np.array([top * 0.95, top * 0.80]), "wing" + b, 0.0011, 0.0, n=n, up=(0, 0, 1))
            for i in range(0, 5, k):
                y0 = -0.020 + 0.0075 * i
                blade(sk, (0.066 * s, y0, 0.0660 - 0.0005 * i), ((0.132 - 0.011 * i) * s, y0 + 0.014 + 0.006 * i, 0.0660 - 0.0005 * i), (0, 1, 0), 0.0155 * w, np.array([top * 0.80, top * 0.50]), "tip" + b, 0.0009, 0.0, n=n, up=(0, 0, 1))
            if lod == 0:
                sk.put(*_stick((0.009 * s, 0.004, 0.032), (0.010 * s, -0.002, 0.002), 0.0016), ph("#5A4C44"), "legs", None, 0.0, FIXED)
                sk.put(*_stick((0.010 * s, 0.006, 0.0015), (0.010 * s, -0.013, 0.0015), 0.0014), ph("#5A4C44"), "legs", None, 0.0, FIXED)
        for i in range(0, 3, k):
            x = (i - 1) * 0.0075
            blade(sk, (x * 0.6, 0.036, 0.052 + 0.001 * (i == 1)), (x * 1.5, 0.094, 0.049 + 0.001 * (i == 1)), (1, 0, 0), 0.013 * w, np.array([top * 0.8, top * 0.5]), "tail", 0.0010, 0.0, n=n, up=(0, 0, 1))
        sk.build("BIRD_L%d" % lod, coll, mats, R, bake=0.3, dist=0.02)


def _stick(a, b, r):
    p = K.tube([a, tuple((np.array(a) + b) / 2), b], r, 4)
    return p.V, p.F


def make_butterfly(coll, mats, ph):
    """翅膀平摊在 z=0，网页里绕身体轴扇动。白底可染色，黑边和白点是固定色。"""
    R = rig("RIG_FLY", [("body", None, (0, 0, 0))])
    sk = Skin()
    for s in (1, -1):
        for hind in (0, 1):
            n, rings = 14, (0.0, 0.42, 0.76, 0.88, 1.0)
            a = np.linspace(-1, 1, n)
            if hind == 0:                                            # 前翅：斜向前外的圆三角
                ax, L = np.array([0.80, -0.60]), 0.036
                rad = L * (0.62 + 0.38 * np.cos(a * 1.35) ** 1.0) * (1 + 0.05 * np.cos(a * 9))
            else:
                ax, L = np.array([0.72, 0.70]), 0.029
                rad = L * (0.72 + 0.28 * np.cos(a * 1.4)) * (1 + 0.05 * np.cos(a * 11))
            th = np.arctan2(ax[1], ax[0]) + a * 0.62
            V, c, m = [], [], []
            for q in rings:
                for t_, r_ in zip(th, rad):
                    V.append((s * (0.0015 + math.cos(t_) * r_ * q), math.sin(t_) * r_ * q + (0.002 if hind else -0.002), -0.0006 * hind))
                    c.append(ph("#F4EDE0") * (1.0 if q < 0.6 else 0.92))
            F, mk, cf = [], [], []
            for i in range(len(rings) - 1):
                for j in range(n - 1):
                    g = (i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1)
                    F.append(g if s > 0 else g[::-1])
            V, c = np.array(V), np.array(c)
            k0 = 3 * n                                               # 外两圈描深边，前翅再点两个白斑
            vv = np.concatenate([V[:k0], V[2 * n:]])
            cc = np.concatenate([c[:k0], np.broadcast_to(ph("#3A2C2A"), (3 * n, 3))])
            F = [g for g in F[:2 * (n - 1)]] + [tuple(i + n for i in g) for g in F[2 * (n - 1):]]
            sk.put(vv, F, cc, "body", np.tile([0, 0, 1.0], (len(vv), 1)), 0.0, [0.0] * (2 * (n - 1)) + [FIXED] * (2 * (n - 1)))
    b = Body()
    b.cone((0, -0.012, 0.0005), (0, 0.014, -0.001), 0.0019, 0.0012, "body", k=0.001).ell((0, -0.014, 0.001), (0.0020, 0.0022, 0.0020), "body", k=0.001)
    put_shell(sk, b, 0.0011, 70, lambda V, N: np.broadcast_to(ph("#33282A"), (len(V), 3)), mask=FIXED)
    sk.build("BUTTERFLY", coll, mats, R)


def make_critters():
    coll = K.ensure_coll("AST_Critters")
    hc, hb = tex_hide()
    mats = [K.mat_paint("MAT_AN_Hide", hc, hb, 0.5, box=True)]
    ph = Pal(hc)
    for fn in (make_dog, make_cat, make_hen, make_bird, make_butterfly):
        fn(coll, mats, ph)
    X.export("critters", coll)


# ============================================================================ 牧羊人：草帽、白胡子、深色长斗篷、弯头长杖的老爷爷
def drape(sk, fn, nu, nv, su, sv, col, inner, W, thick=0.008, mat=0, closed=False, occ_in=0.35):
    """一块有厚度的布：fn(u, v) → 点，v 从上到下。外面 col(P, u, v)，里子 inner 色。W(P, u, v) → 权重。"""
    U, Q = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    u, v, q = U.ravel(), Q.ravel(), nu + 1
    P = fn(u, v)
    e = 1e-3
    N = unit(np.cross(fn(np.minimum(u + e, 1), v) - fn(np.maximum(u - e, 0), v), fn(u, np.minimum(v + e, 1)) - fn(u, np.maximum(v - e, 0))))
    F = [(j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i) for j in range(nv) for i in range(nu)]
    g = F[len(F) // 2]
    out = P.mean(0) * [1, 1, 0]
    if (N * (P - out) * [1, 1, 0]).sum(1).mean() < 0:                  # 法线统一朝外
        N = -N
    if np.cross(P[g[1]] - P[g[0]], P[g[2]] - P[g[0]]) @ N[g[0]] < 0:
        F = [h[::-1] for h in F]
    uv = np.stack([u * su, v * sv], 1)
    w = W(P, u, v)
    hem = 0.10 * smooth(0.86, 1.0, v)
    sk.put(P, F, col(P, u, v), w, N, hem * 0, 0.0, uv, mat)
    sk.put(P - N * thick, [h[::-1] for h in F], np.broadcast_to(inner, (len(P), 3)), w, -N, occ_in, 0.0, uv, mat)
    rim = [[j * q + i for i in range(q)] for j in (0, nv)] + ([] if closed else [[j * q + i for j in range(nv + 1)] for i in (0, nu)])
    for r in rim:                                                    # 布边
        m = len(r)
        V = np.concatenate([P[r], P[r] - N[r] * thick])
        T_ = np.gradient(P[r], axis=0)
        nn = unit(np.cross(T_, N[r]))
        c = P.mean(0)
        if (nn * (P[r] - c)).sum() < 0:
            nn = -nn
        Fr = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
        if np.cross(V[1] - V[0], V[m + 1] - V[0]) @ nn[0] < 0:
            Fr = [h[::-1] for h in Fr]
        sk.put(V, Fr, np.concatenate([col(P[r], u[r], v[r])] * 2) * 1.06, {k: np.concatenate([x[r], x[r]]) for k, x in w.items()}, np.concatenate([nn, nn]), 0.0, 0.0, np.concatenate([uv[r], uv[r] + [0, thick]]), mat)


def ribbon(sk, P, N, width, col, W, uv0=0.0, thick=0.004, mat=0):
    """贴着衣服走的带子（背带、腰绳、帽带）。"""
    P, N = np.asarray(P, float), unit(np.asarray(N, float))
    n = len(P)
    t = unit(np.gradient(P, axis=0))
    s = unit(np.cross(t, N))
    V = np.concatenate([P - s * width / 2, P - s * width * 0.36 + N * thick, P + s * width * 0.36 + N * thick, P + s * width / 2])
    F = [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in range(3) for i in range(n - 1)]
    g = F[(n - 1)]
    if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ N[0] < 0:
        F = [h[::-1] for h in F]
    a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    uv = np.concatenate([np.stack([a, np.full(n, x)], 1) for x in (0, 0.2 * width, 0.8 * width, width)]) + uv0
    sk.put(V, F, col, W(V) if callable(W) else W, np.concatenate([unit(N - s), N, N, unit(N + s)]), 0.0, 0.0, uv, mat)


def make_shepherd():
    coll = K.ensure_coll("AST_Shepherd")
    (hc, hb), (cc, cb), (tc, tb) = tex_hide(), tex_cloth(), T.thatch()
    mats = [K.mat_paint("MAT_AN_Hide", hc, hb, 0.5, box=True), K.mat_paint("MAT_AN_Cloth", cc, cb, 1.0), K.mat_paint("MAT_AN_Straw", tc, tb, 1.0)]
    ph, pc, pt = Pal(hc), Pal(cc), Pal(tc)
    B = [("hips", None, (0, 0, 0.92)), ("chest", "hips", (0, 0.01, 1.10)), ("neck", "chest", (0, -0.005, 1.430)), ("head", "neck", (0, -0.030, 1.505)), ("eye", "head", (0, -0.110, 1.592)), ("glint", "head", (0, -0.110, 1.592)),
         ("brow", "head", (0, -0.110, 1.620)), ("beard", "head", (0, -0.085, 1.520)), ("hat", "head", (0, 0.0, 1.655)),
         ("armL", "chest", (0.185, 0.005, 1.360)), ("foreL", "armL", (0.245, 0.030, 1.130)), ("handL", "foreL", (0.255, -0.045, 0.915)),
         ("armR", "chest", (-0.185, 0.005, 1.360)), ("foreR", "armR", (-0.305, 0.000, 1.135)), ("staff", None, (-0.447, -0.268, 0.0)), ("handR", "staff", (-0.441, -0.250, 1.085)), ("bell", "staff", (-0.447, -0.369, 1.537)),
         ("cape", "chest", (0, 0.03, 1.36)), ("cloakB", "chest", (0, 0.10, 1.12)), ("cloakL", "chest", (0.20, 0.03, 1.12)), ("cloakR", "chest", (-0.20, 0.03, 1.12)), ("hemB", "cloakB", (0, 0.20, 0.62)), ("hemL", "cloakL", (0.29, 0.05, 0.62)), ("hemR", "cloakR", (-0.29, 0.05, 0.62)),
         ("skirt", "hips", (0, 0, 0.80)), ("legL", "hips", (0.085, 0.01, 0.50)), ("legR", "hips", (-0.085, 0.01, 0.50))]
    R = rig("RIG_SHEPHERD", B)
    skin_, cheek, white = ph("#E6B994"), ph("#DB957A"), ph("#F2ECE0")

    head = Body()
    head.ell((0, -0.020, 1.590), (0.098, 0.106, 0.118), "head", k=0.03).pair("ell", (0.046, -0.080, 1.556), (0.044, 0.040, 0.040), "head", k=0.03).ell((0, -0.030, 1.500), (0.062, 0.062, 0.080), "neck", k=0.03)
    head.cone((0, -0.112, 1.592), (0, -0.140, 1.560), 0.0150, 0.0225, "head", k=0.012).pair("ell", (0.101, -0.012, 1.575), (0.013, 0.023, 0.032), "head", k=0.008)
    brd = Body()
    brd.ell((0, -0.082, 1.508), (0.084, 0.056, 0.062), "beard", k=0.03).ell((0, -0.100, 1.445), (0.058, 0.044, 0.062), "beard", k=0.03).cone((0, -0.100, 1.440), (0, -0.108, 1.345), 0.044, 0.014, "beard", k=0.03)
    boots = Body()
    boots.pair("ell", (0.088, -0.060, 0.044), (0.052, 0.118, 0.046), "leg#", k=0.03).pair("cone", (0.086, 0.005, 0.06), (0.086, 0.010, 0.36), 0.054, 0.062, "leg#", k=0.03)
    arms = Body()
    arms.cone((0.180, 0.005, 1.365), (0.245, 0.030, 1.130), 0.064, 0.056, "armL", k=0.03).cone((0.245, 0.030, 1.130), (0.256, -0.034, 0.945), 0.054, 0.066, "foreL", k=0.025)
    arms.cone((-0.180, 0.005, 1.365), (-0.305, 0.000, 1.135), 0.064, 0.056, "armR", k=0.03).cone((-0.305, 0.000, 1.135), (-0.425, -0.205, 1.088), 0.054, 0.064, "foreR", k=0.025)
    hands = Body()
    hands.ell((0.258, -0.052, 0.895), (0.021, 0.034, 0.044), "handL", k=0.012)
    for i in range(4):
        hands.cone((0.258, -0.078 + 0.0165 * i, 0.868), (0.254 - 0.002 * i, -0.084 + 0.0185 * i, 0.822 + 0.006 * abs(i - 1)), 0.0105, 0.0082, "handL", k=0.005)
    hands.cone((0.256, -0.076, 0.905), (0.246, -0.108, 0.872), 0.0110, 0.0085, "handL", k=0.008)
    hands.ell((-0.443, -0.248, 1.092), (0.026, 0.030, 0.043), "handR", k=0.012)
    for i in range(4):
        z = 1.122 - 0.0205 * i
        hands.cone((-0.429, -0.236, z), (-0.421, -0.282, z - 0.004), 0.0115, 0.0105, "handR", k=0.004).cone((-0.421, -0.282, z - 0.004), (-0.453, -0.297, z - 0.006), 0.0105, 0.0085, "handR", k=0.004)
    hands.cone((-0.455, -0.240, 1.118), (-0.473, -0.272, 1.135), 0.0115, 0.0092, "handR", k=0.008)

    def face(P, N):
        c = pick(P, skin_, )
        k = np.exp(-((np.abs(P[:, 0]) - 0.052) ** 2 + (P[:, 2] - 1.560) ** 2) / 0.024 ** 2)[:, None] * (P[:, 1:2] < -0.05)
        n = np.exp(-((P - [0, -0.155, 1.560]) ** 2).sum(1) / 0.030 ** 2)[:, None]
        return (c * (1 - np.maximum(k * 0.75, n * 0.8)) + cheek * np.maximum(k * 0.75, n * 0.8)) * dapple(P, 0.035, 26)

    # 长袍：椭圆筒带竖褶，腰里一束，下摆放开
    def robe(u, v):
        a = u * TAU + math.pi / 2
        z = 1.42 + (0.235 - 1.42) * v
        rx = np.interp(z, [0.235, 0.60, 0.92, 0.98, 1.15, 1.34, 1.42], [0.242, 0.212, 0.172, 0.166, 0.186, 0.180, 0.085])
        ry = np.interp(z, [0.235, 0.60, 0.92, 0.98, 1.15, 1.34, 1.42], [0.212, 0.182, 0.140, 0.134, 0.142, 0.120, 0.075])
        f = smooth(0.42, 1.0, v) * (0.060 * np.sin(a * 9 + 0.6) + 0.035 * np.sin(a * 5 + 2.0)) + 0.012 * np.sin(a * 13 + z * 9)
        return np.stack([rx * (1 + f) * np.cos(a), ry * (1 + f) * np.sin(a), z + 0.010 * np.sin(a * 4) * v ** 3], 1)

    # 斗篷：领口合拢，往下从两侧让开手臂，一直垂到小腿
    def cloak(u, v):
        A = 2.62 - 0.72 * smooth(0.03, 0.34, v) + 0.10 * smooth(0.5, 1.0, v)
        a = (u * 2 - 1) * A                                          # 0 = 正后方
        s = np.clip(v / 0.16, 0, 1)
        shoulder = np.sin(s * math.pi / 2)
        rx = 0.082 + (0.232 - 0.082) * shoulder + 0.150 * np.clip((v - 0.16) / 0.84, 0, 1) ** 1.15
        ry = 0.078 + (0.158 - 0.078) * shoulder + 0.175 * np.clip((v - 0.16) / 0.84, 0, 1) ** 1.10
        z = 1.462 - 0.105 * (1 - np.cos(s * math.pi / 2)) - 1.165 * np.clip((v - 0.16) / 0.84, 0, 1)
        k = smooth(0.12, 1.0, v)
        f = k * (0.085 * np.sin(a * 6.5 + 0.8) + 0.045 * np.sin(a * 11 + 2.2 + v * 1.5)) + 0.012 * np.sin(a * 17) * v
        z = z + (0.030 * np.sin(a * 3 + 1) + 0.014 * np.sin(a * 13)) * v ** 4 + 0.05 * np.abs(a / 2) ** 3 * v ** 3
        return np.stack([rx * (1 + f) * np.sin(a), 0.012 + ry * (1 + f) * np.cos(a), z], 1)

    navy, navy2 = pc("#454C61"), pc("#5B6379")

    def cloak_w(P, u, v):
        top = 1 - smooth(0.14, 0.42, v)
        low = smooth(0.42, 0.88, v)
        a = (u * 2 - 1)
        b = np.clip(1 - np.abs(a) * 1.9, 0, 1)
        L_, R_ = np.clip(a * 1.9, 0, 1), np.clip(-a * 1.9, 0, 1)
        t = np.maximum(b + L_ + R_, 1e-6)
        out = {"chest": top}
        for nme, x in (("B", b / t), ("L", L_ / t), ("R", R_ / t)):
            out["cloak" + nme] = (1 - top) * x * (1 - low)
            out["hem" + nme] = (1 - top) * x * low
        return out

    def cloak_c(P, u, v):
        a = (u * 2 - 1) * (2.62 - 0.72 * smooth(0.03, 0.34, v) + 0.10 * smooth(0.5, 1.0, v))
        fold = np.sin(a * 6.5 + 0.8) + 0.5 * np.sin(a * 11 + 2.2 + v * 1.5)
        k = smooth(0.82, 1.0, v)[:, None] * 0.6
        return (navy * (1 - k) + navy2 * k) * (1 + 0.26 * smooth(0.10, 0.6, v) * fold)[:, None] * dapple(P, 0.09, 9)

    # 双层：肩上再搭一圈短披肩，盖到手肘，手从它底下伸出来
    def mantle(u, v):
        a = (u * 2 - 1) * (2.86 - 0.34 * v)
        s = np.clip(v / 0.34, 0, 1)
        sh = np.sin(s * math.pi / 2)
        d = np.clip((v - 0.34) / 0.66, 0, 1)
        rx, ry = 0.088 + (0.262 - 0.088) * sh + 0.092 * d, 0.086 + (0.176 - 0.086) * sh + 0.070 * d
        z = 1.474 - 0.104 * (1 - np.cos(s * math.pi / 2)) - 0.262 * d
        f = smooth(0.2, 1.0, v) * (0.050 * np.sin(a * 7 + 0.3) + 0.026 * np.sin(a * 12 + 1.0))
        return np.stack([rx * (1 + f) * np.sin(a), 0.006 + ry * (1 + f) * np.cos(a), z + 0.014 * np.sin(a * 4 + 0.7) * v ** 3 + 0.05 * (np.abs(a) / 2.6) ** 4 * v ** 2], 1)

    def mantle_c(P, u, v):
        a = (u * 2 - 1) * (2.86 - 0.34 * v)
        k = smooth(0.84, 0.97, v)[:, None] * 0.75
        return (navy * 1.12 * (1 - k) + navy2 * 1.15 * k) * (1 + 0.24 * smooth(0.25, 0.9, v) * np.sin(a * 7 + 0.3))[:, None] * dapple(P, 0.09, 9)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(700 + lod), Skin()
        n = (1, 0.5)[lod]
        put_shell(sk, head, (0.0095, 0.017)[lod], (1300, 420)[lod], face, s=0.012, mask=SKIN)
        put_shell(sk, hands, (0.0062, 0.012)[lod], (1000, 260)[lod], lambda V, N: np.broadcast_to(skin_ * 0.96, (len(V), 3)) * dapple(V, 0.05, 40), s=0.005, mask=SKIN)
        put_shell(sk, boots, (0.013, 0.024)[lod], (420, 160)[lod], lambda V, N: np.broadcast_to(ph("#5F4535"), (len(V), 3)) * dapple(V, 0.10, 16), s=0.02, clip0=True)
        put_shell(sk, arms, (0.013, 0.024)[lod], (760, 260)[lod], lambda V, N: np.broadcast_to(ph("#A08662"), (len(V), 3)) * dapple(V, 0.08, 14), s=0.03)
        # 眼睛、眉毛、笑纹
        for s in (1, -1):
            p_, n_ = cast(head, (0.012 * s, -0.05, 1.594), (0.42 * s, -1, 0.0))
            V, F, N = dome(p_, n_, (0, 0, 1), 0.0082, 0.0108, 0.0030, 12, 2)
            sk.put(V, F, ph("#231A17"), "eye", N, 0.0, EYE)
            if lod == 0:
                V, F, N = dome(p_ + n_ * 0.0026 + np.array([0.0022, 0, 0.0036]), n_, (0, 0, 1), 0.0026, 0.0030, 0.0010, 8, 1)
                sk.put(V, F, ph("#FFFFFF"), "glint", N, 0.0, EYE)
                for pts_, w_ in (([(0.030 * s, -0.12, 1.608), (0.043 * s, -0.12, 1.611), (0.056 * s, -0.11, 1.604)], 0.0015), ([(0.062 * s, -0.10, 1.594), (0.073 * s, -0.09, 1.599)], 0.0011), ([(0.061 * s, -0.10, 1.587), (0.072 * s, -0.09, 1.584)], 0.0011), ([(0.034 * s, -0.12, 1.578), (0.046 * s, -0.12, 1.573), (0.058 * s, -0.11, 1.576)], 0.0011)):
                    V, F, N = pen(head, pts_, w_, 0.0012)
                    sk.put(V, F, ph("#9A6248"), "head", N, 0.0, FIXED)
            pts = head.snap(np.array([[x * s, -0.125, 1.619 + 0.004 * math.sin(i)] for i, x in enumerate((0.016, 0.027, 0.038, 0.049, 0.060))]))
            locks(sk, rng, head, pts, 0.030, 0.017, lambda p, s=s: np.array([s * 1.0, -0.15, -0.10]), lambda P, N: np.broadcast_to(white, (len(P), 3)), "brow", lift=0.45, thick=0.7, droop=0.25)
            pts = head.snap(np.array([[x * s, -0.150, 1.541 - 0.004 * i] for i, x in enumerate((0.006, 0.018, 0.031))]))      # 八字胡
            locks(sk, rng, head, pts, 0.058, 0.026, lambda p, s=s: np.array([s * 1.0, -0.25, -0.62]), lambda P, N: np.broadcast_to(white * 1.02, (len(P), 3)), "beard", lift=0.40, thick=0.75, droop=0.30)
        put_shell(sk, brd, (0.012, 0.020)[lod], (420, 200)[lod], lambda V, N: np.broadcast_to(white * 0.90, (len(V), 3)), s=0.02, occ=0.12)
        pts, _ = scatter(rng, brd, 0.011, lambda V: np.full(len(V), 0.030 if lod == 0 else 0.050), lambda V: head(V) > -0.004, 2)
        locks(sk, rng, brd, pts, 0.062, (0.034, 0.055)[lod], lambda p: np.array([p[0] * 2.2, -0.10, -1.0]), lambda P, N: np.broadcast_to(white, (len(P), 3)) * (0.94 + 0.06 * (P[:, 2:3] > 1.46)), "beard", lift=0.16, thick=0.42)
        hr = Body()                                                  # 帽檐下露出的白发
        hr.ell((0, 0.005, 1.595), (0.106, 0.112, 0.100), "head", k=0.01)
        pts, _ = scatter(rng, hr, 0.012, lambda V: np.full(len(V), 0.032 if lod == 0 else 0.055), lambda V: (V[:, 1] > -0.02) & (V[:, 2] < 1.645) & (V[:, 2] > 1.52), 2)
        locks(sk, rng, hr, pts, 0.066, (0.038, 0.062)[lod], lambda p: np.array([p[0] * 1.5, 0.5, -1.0]), lambda P, N: np.broadcast_to(white * 0.97, (len(P), 3)), "head", lift=0.16, thick=0.40)
        # 草帽
        def hat(u, v):
            a = u * TAU
            r = np.interp(v, [0, 0.12, 0.26, 0.40, 0.46, 0.52, 0.80, 1.0], [0.003, 0.058, 0.093, 0.106, 0.110, 0.128, 0.215, 0.272])
            z = np.interp(v, [0, 0.12, 0.26, 0.40, 0.46, 0.52, 0.80, 1.0], [0.098, 0.100, 0.086, 0.030, 0.004, -0.002, -0.010, -0.036])
            r = r * (1 + 0.022 * np.sin(a * 3 + 1) * v + 0.012 * np.sin(a * 7) * v)
            z = z + (0.016 * np.sin(a * 2 + 0.4) + 0.008 * np.sin(a * 5)) * np.clip((v - 0.46) / 0.54, 0, 1) - 0.012 * np.exp(-((v - 0.08) / 0.12) ** 2) * np.cos(a)
            P = np.stack([r * np.cos(a), r * np.sin(a) * 1.04, z], 1) @ K.rot(-0.16, 0.03, 0).T
            return P + [0, 0.008, 1.652]
        straw = pt("#DDBB7B")

        def straw_c(P, u, v):
            ring = 0.90 + 0.10 * (np.sin(v * 62) > -0.2)                # 一圈圈编织纹
            return np.outer(ring * (1 - 0.10 * (v > 0.93)), straw) * dapple(P, 0.08, 16)
        drape(sk, hat, int(36 * n), int(14 * n), 1.0, 0.36, straw_c, straw * 0.62, lambda P, u, v: {"hat": np.ones(len(P))}, 0.007, 2, True, 0.30)
        q = np.linspace(0, 1, int(40 * n))
        P_ = hat(q, np.full(len(q), 0.405))
        ribbon(sk, P_ + unit((P_ - P_.mean(0)) * [1, 1, 0]) * 0.002, unit((P_ - P_.mean(0)) * [1, 1, 0.0]), 0.028, pc("#9C4A34"), "hat", mat=1)
        if lod == 0:                                                 # 帽檐毛刺
            for a in rng.uniform(0, 1, 26):
                e = hat(np.array([a, a]), np.array([0.985, 1.0]))
                d = unit(e[1] - e[0]) + rng.normal(0, 0.35, 3)
                blade(sk, e[0], e[0] + d * rng.uniform(0.014, 0.034), np.cross(d, [0, 0, 1.0]), 0.0045, straw * rng.uniform(0.8, 1.05), "hat", 0.0012, 0, mat=2, n=2, line=False)
        # 衣袍
        robe_c = pc("#94795A")
        drape(sk, robe, int(54 * n), int(14 * n), 1.35, 1.2, lambda P, u, v: np.outer((1 - 0.16 * smooth(0.80, 1.0, v)) * (1 + 0.20 * smooth(0.40, 0.95, v) * np.sin((u * TAU + math.pi / 2) * 9 + 0.6)), robe_c) * dapple(P, 0.07, 7), robe_c * 0.5,
              lambda P, u, v: {"chest": smooth(0.96, 1.12, P[:, 2]), "hips": (1 - smooth(0.96, 1.12, P[:, 2])) * smooth(0.55, 0.85, P[:, 2]), "skirt": 1 - smooth(0.55, 0.85, P[:, 2])}, 0.008, 1, True)
        q = np.linspace(0, 1, int(48 * n))
        P_ = robe(q, np.full(len(q), 0.372))
        for dz in (-0.010, 0.010):                                    # 双股腰绳
            ribbon(sk, P_ * [1.035, 1.035, 1] + [0, 0, dz], unit(P_ * [1, 1, 0.0]), 0.019, pc("#D3B27C"), "hips", thick=0.009, mat=1)
        for x0, dx in ((-0.045, -0.012), (-0.030, 0.014)):
            blade(sk, (x0, -0.146, 0.975), (x0 + dx, -0.186, 0.74), (1, 0, 0), 0.017, pc("#D3B27C"), "hips", 0.006, 0.02, mat=1, n=4)
        # 斜挎皮包
        t = np.linspace(0, 1, int(22 * n))                            # 背带从右肩绕身前斜到左胯
        aa = np.linspace(math.pi * 1.10, math.pi * 2.02, len(t))
        zz = 1.40 - 0.50 * t ** 0.9
        rr = robe(((aa - math.pi / 2) / TAU) % 1.0, (1.42 - zz) / (1.42 - 0.235))
        ribbon(sk, rr * [1.05, 1.07, 1], unit(rr * [1, 1, 0.0]), 0.030, pc("#7A5236"), lambda V: {"chest": smooth(0.96, 1.12, V[:, 2]), "hips": 1 - smooth(0.96, 1.12, V[:, 2])}, thick=0.005, mat=1)
        bag = Body()
        bag.ell((0.205, -0.060, 0.835), (0.048, 0.085, 0.085), "hips", k=0.02).ell((0.222, -0.062, 0.868), (0.040, 0.088, 0.050), "hips", k=0.012)
        put_shell(sk, bag, (0.013, 0.024)[lod], (420, 160)[lod], lambda V, N: np.broadcast_to(ph("#8A5D3C"), (len(V), 3)) * (0.86 + 0.14 * (V[:, 2:3] > 0.842)) * dapple(V, 0.10, 18), s=0.02)
        # 斗篷、搭在背上的兜帽、领扣
        drape(sk, cloak, int(64 * n), int(18 * n), 1.7, 1.35, cloak_c, pc("#6D5346"), cloak_w, 0.009, 1)
        drape(sk, mantle, int(60 * n), int(12 * n), 1.7, 0.50, mantle_c, pc("#6D5346"), lambda P, u, v: {"chest": 1 - smooth(0.30, 0.95, v) * 0.75, "cape": smooth(0.30, 0.95, v) * 0.75}, 0.009, 1)
        hood = Body()
        hood.ell((0, 0.098, 1.440), (0.135, 0.062, 0.062), "chest", k=0.05).pair("ell", (0.092, 0.030, 1.455), (0.052, 0.085, 0.040), "chest", k=0.05).ell((0, 0.150, 1.372), (0.090, 0.040, 0.072), "chest", k=0.05)
        put_shell(sk, hood, (0.015, 0.026)[lod], (520, 180)[lod], lambda V, N: np.broadcast_to(ph("#474E63"), (len(V), 3)) * dapple(V, 0.08, 12), s=0.03)
        # 围巾
        sc = Body()
        for i in range(14):
            a = i / 14 * TAU
            b_ = (i + 1) / 14 * TAU
            pt3 = lambda q: (0.098 * math.cos(q), -0.012 + 0.092 * math.sin(q), 1.440 - 0.020 * math.sin(q) * -1 + 0.006 * math.sin(3 * q))
            sc.cone(pt3(a), pt3(b_), 0.029 + 0.004 * math.sin(i * 1.7), 0.029 + 0.004 * math.sin((i + 1) * 1.7), "chest", k=0.012)
        put_shell(sk, sc, (0.0105, 0.020)[lod], (520, 180)[lod], lambda V, N: np.broadcast_to(ph("#B9563A"), (len(V), 3)) * (0.93 + 0.07 * np.sin(np.arctan2(V[:, 1:2] + 0.012, V[:, 0:1]) * 30)), s=0.03)
        blade(sk, (0.055, -0.108, 1.425), (0.078, -0.166, 1.165), (1, 0.1, 0), 0.078, np.array([ph("#B9563A"), ph("#A94B31")]), "chest", 0.010, -0.02, n=7, point=0.12)
        for i in range(6 if lod == 0 else 0):                          # 流苏
            x = 0.050 + 0.011 * i
            blade(sk, (x, -0.164, 1.176), (x + 0.002, -0.170, 1.132), (1, 0, 0), 0.007, ph("#C96A4A"), "chest", 0.004, 0, n=2, point=0.5)
        # 长杖：略弯的木头，顶端弯成钩，挂一只小铜铃
        z = np.linspace(0.0, 1.60, 14)
        st = [(-0.447 + 0.008 * math.sin(q * 4), -0.268 + 0.006 * math.sin(q * 3 + 1), q) for q in z]
        for a in np.linspace(0.25, 4.3, 12):
            st.append((-0.447, -0.268 - 0.072 + 0.072 * math.cos(a), 1.62 + 0.090 * math.sin(a)))
        rad = np.r_[np.linspace(0.0195, 0.0165, 14), np.linspace(0.0165, 0.0115, 12)]
        pc_ = K.tube(st, rad, 8 if lod == 0 else 5, rng, 0.05)
        sk.put(pc_.V, pc_.F, ph("#94704A") * dapple(pc_.V, 0.16, 12), "staff", None, 0.0, 0.0)
        bl = Body()
        bl.cone((-0.447, -0.369, 1.499), (-0.447, -0.369, 1.475), 0.014, 0.024, "bell", k=0.01).ell((-0.447, -0.369, 1.469), (0.029, 0.029, 0.008), "bell", k=0.004).ell((-0.447, -0.369, 1.457), (0.008, 0.008, 0.009), "bell", k=0.002)
        put_shell(sk, bl, (0.0058, 0.011)[lod], (300, 110)[lod], lambda V, N: np.broadcast_to(ph("#D9A648"), (len(V), 3)) * dapple(V, 0.12, 60), s=0.01)
        sk.put(*_stick((-0.447, -0.369, 1.509), (-0.447, -0.369, 1.537), 0.0035), ph("#B9563A"), "bell")
        sk.build("SHEPHERD_L%d" % lod, coll, mats, R, bake=0.75, dist=0.16)
    X.export("shepherd", coll)


MAKE = dict(sheep=make_sheep, critters=make_critters, shepherd=make_shepherd)
if __name__ == "__main__":
    K.stage(floor=None)
    for w in (K.argv() or list(MAKE)):
        MAKE[w]()
