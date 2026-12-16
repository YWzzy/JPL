"""《风过青湾》模块二：河弯植被样区（只做一段可以绕飞的河岸）。

在已打开 M1 地貌（JPL_Windbay）的 Blender 里运行。只新增 WB_Vegetation 下的对象和两台检查相机，
不重建、不修改 M1 的地形、水体、天空与原有相机。
    m = <按路径加载本文件>;  m.setup_cameras();  m.build()
"""
import importlib.util
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


B = _load("build_m1_world")     # 只借用节点、颜色与建网格的小工具，不调用它的 run()
W = B.W

SCENE = "JPL_Windbay"
S0, S1 = 995.0, 1110.0          # 样区沿河弧长范围（河心 (52,-56) 约在 s=1050）
SIDE_SW, SIDE_NE = -1, 1        # 西南岸（近岸，种主树）/ 东北岸（留亮水与远山）


# ----------------------------------------------------------------------------- 落点：一律用 TER_Core 实际表面
class Site:
    def __init__(self):
        self.r = W.River()
        self.ter = bpy.data.objects["TER_Core"]
        self._edge = {}

    def ground(self, x, y):
        ok, loc, nrm, _ = self.ter.ray_cast((x, y, 2000.0), (0.0, 0.0, -1.0))
        if not ok:
            raise RuntimeError("no terrain under (%.1f, %.1f)" % (x, y))
        return loc.z, nrm

    def frame(self, s):
        i = min(int(s / 0.5), len(self.r.s) - 1)
        c, t = self.r.xy[i], self.r.tan[i]
        return c, t, np.array([-t[1], t[0]]), float(self.r.w[i])

    def edge(self, s, side):
        """实际水线：从河心向岸侧步进，找地面升出水面的位置（河带网格外缘延进岸下，不能当水线）。"""
        key = (round(s * 2) / 2, side)
        if key not in self._edge:
            c, t, n, w = self.frame(s)
            off, prev = 0.0, None
            while off < 60.0:
                z, _ = self.ground(c[0] + side * n[0] * off, c[1] + side * n[1] * off)
                if z > w:
                    if prev is not None and z > prev[1]:
                        off = prev[0] + (off - prev[0]) * (w - prev[1]) / (z - prev[1])
                    break
                prev = (off, z)
                off += 0.25
            self._edge[key] = off
        return self._edge[key]

    def at(self, s, side, d):
        """(s, 岸侧, 离水线距离 d) → 世界坐标、地面法线、相对当地水面的高差。"""
        c, t, n, w = self.frame(s)
        off = self.edge(s, side) + d
        x, y = c[0] + side * n[0] * off, c[1] + side * n[1] * off
        z, nrm = self.ground(x, y)
        return Vector((x, y, z)), nrm, z - w


def survey():
    st = Site()
    print("样区弧长 %.0f–%.0f（长 %.0f m）" % (S0, S1, S1 - S0))
    for s in np.arange(S0 - 5, S1 + 6, 10.0):
        c, t, n, w = st.frame(s)
        row = "s=%5.0f 河心(%6.1f,%6.1f) 水面%6.2f" % (s, c[0], c[1], w)
        for side, nm in ((SIDE_SW, "西南"), (SIDE_NE, "东北")):
            e = st.edge(s, side)
            rel = [st.at(s, side, d)[2] for d in (1.0, 4.0, 10.0, 20.0)]
            row += " | %s水线%5.1f 岸高(+1/4/10/20m)=%s" % (nm, e, "/".join("%.1f" % v for v in rel))
        print(row)
    return st


# ----------------------------------------------------------------------------- 检查机位（先于种植固定）
CAM_S, CAM_D, CAM_H = 1088.0, 5.5, 1.8      # 近景机位：西南岸，离水线 5.5 m，离岸面 1.8 m
TREE_S, TREE_D = 1066.0, 13.0               # 主树：西南岸，偏在近景画面左侧


def _aim(ob, pos, look):
    ob.location = pos
    ob.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def _camera(name, lens):
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    B.put(ob, "WB_Cameras")
    ob.data.lens, ob.data.sensor_width = lens, 36.0
    ob.data.clip_start, ob.data.clip_end = 0.1, 80000.0
    return ob


def setup_cameras(st=None):
    st = st or Site()

    def bank_cam(name, s, look_s):
        p, _, _ = st.at(s, SIDE_SW, CAM_D)
        pos = p + Vector((0, 0, CAM_H))
        c, _, _, w = st.frame(look_s)
        aim = Vector((c[0], c[1], w))
        flat = (aim - pos)
        flat.z = 0.0
        look = pos + flat.normalized() * 10.0 + Vector((0, 0, 10.0 * math.tan(math.radians(4.0))))
        _aim(_camera(name, 26.0), pos, look)

    bank_cam("CAM_BankDetail", CAM_S, CAM_S - 48.0)           # 贴岸近景：逆流看双峰
    bank_cam("CAM_BankDetailShift", CAM_S - 25.0, CAM_S - 73.0)   # 沿岸平移 25 m 的同姿态检查
    # 反向低飞：从上游河面上方顺流回看样区
    c0, _, _, w0 = st.frame(S0 + 6.0)
    c1, _, _, w1 = st.frame(S1 - 25.0)
    _aim(_camera("CAM_BankReverse", 35.0), Vector((c0[0], c0[1], w0 + 3.2)), Vector((c1[0], c1[1], w1 + 1.0)))
    return st


def screen_report(names=("CAM_BankDetail", "CAM_RiverLow")):
    """打印关键点在各机位画面里的位置（0–1，左下为原点），用来确认树不挡双峰。"""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.data.scenes[SCENE]
    st = Site()
    tree, _, _ = st.at(TREE_S, SIDE_SW, TREE_D)
    pts = {"主峰顶": Vector((-860, 800, 560)), "副峰顶": Vector((-560, 930, 455)), "树根": tree,
           "树顶": tree + Vector((0, 0, 13))}
    for n in names:
        cam = bpy.data.objects[n]
        row = n + ": "
        for k, p in pts.items():
            v = world_to_camera_view(sc, cam, p)
            row += "%s(%.2f,%.2f,d=%.0f) " % (k, v.x, v.y, v.z)
        print(row)


# ----------------------------------------------------------------------------- 网格缓冲与材质
def L(h):
    return np.array(B.lin(h)[:3])


def mixc(a, b, t):
    return a * (1.0 - t) + b * t


class Buf:
    """攒顶点、面和逐顶点颜色（线性 RGB），一次性写成网格。"""

    def __init__(self):
        self.v, self.f, self.c, self.extra, self.n = [], [], [], [], 0

    def add(self, verts, faces, cols, extra=None):
        verts = np.asarray(verts, float)
        cols = np.asarray(cols, float)
        if cols.ndim == 1:
            cols = np.repeat(cols[None, :], len(verts), 0)
        self.v.append(verts)
        self.c.append(cols)
        self.extra.append(np.zeros(len(verts)) if extra is None else np.asarray(extra, float))
        self.f += [tuple(int(i) + self.n for i in f) for f in faces]
        self.n += len(verts)

    def to_object(self, name, coll, mat, smooth=True, extra_name=None):
        ob, me = B.fresh_mesh_object(name, coll)
        V = np.vstack(self.v)
        me.from_pydata(V.tolist(), [], self.f)
        me.update()
        ca = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        C = np.concatenate([np.vstack(self.c), np.ones((len(V), 1))], 1)
        ca.data.foreach_set("color", C.astype(np.float32).ravel())
        if extra_name:
            a = me.attributes.new(extra_name, "FLOAT", "POINT")
            a.data.foreach_set("value", np.concatenate(self.extra).astype(np.float32))
        me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth, bool))
        me.materials.append(mat)
        return ob


def _lit(nt, lo, hi, up=False):
    d = nt.node("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    if up:      # 法线固定朝上：只吃云影和树影，叶片不各自闪
        n = nt.node("ShaderNodeCombineXYZ")
        n.inputs[2].default_value = 1.0
        nt.link(n.outputs[0], d.inputs["Normal"])
    s = nt.node("ShaderNodeShaderToRGB")
    nt.link(d.outputs[0], s.inputs[0])
    bw = nt.node("ShaderNodeRGBToBW")
    nt.link(s.outputs[0], bw.inputs[0])
    return bw.outputs[0] if lo is None else nt.smooth(bw.outputs[0], lo, hi)


def _shade(nt, col):
    """与地面同一套背光处理：压暗偏冷，保留本地颜色。"""
    sh = nt.mix(1.0, col, (0.40, 0.42, 0.58, 1.0), "MULTIPLY")
    return nt.mix(1.0, sh, (0.008, 0.011, 0.03, 1.0), "ADD")


def mat_plant():
    m, nt = B.new_mat("MAT_Veg_Plant")
    col = nt.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]
    nt.emit(nt.haze(nt.mix(_lit(nt, 0.42, 1.3, up=True), _shade(nt, col), col)))
    return m


def mat_leaf():
    m, nt = B.new_mat("MAT_Veg_Leaf")
    col = nt.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]
    nt.emit(nt.haze(col))
    return m


def mat_canopy():
    m, nt = B.new_mat("MAT_Veg_Canopy")
    hgt = nt.node("ShaderNodeAttribute", attribute_name="hgt").outputs["Fac"]
    geo = nt.node("ShaderNodeNewGeometry")
    dot = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.link(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = tuple(W.SUN_TO)
    nl = nt.math("ADD", nt.math("MULTIPLY", dot.outputs["Value"], 0.5), 0.5)
    v = nt.math("ADD", nt.math("MULTIPLY", nl, 0.62), nt.math("MULTIPLY", hgt, 0.38))
    # 冠内冷暗大面 → 中绿 → 受光黄绿；两道窄边界，读成色块
    c = nt.ramp(v, [(0.0, "#234E40"), (0.36, "#2D6646"), (0.41, "#3C8040"), (0.60, "#4C9438"), (0.65, "#6FAD37"),
                    (1.0, "#9BC648")])
    nt.emit(nt.haze(c))
    return m


def mat_bark():
    m, nt = B.new_mat("MAT_Veg_Bark")
    lum = _lit(nt, None, None)
    c = nt.ramp(lum, [(0.18, "#3A3742"), (0.42, "#574739"), (0.50, "#6A553F"), (0.85, "#8E7250"), (0.92, "#B09062")])
    tc = nt.node("ShaderNodeTexCoord")
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (5.0, 5.0, 0.45)       # 纹路沿树干
    nt.link(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nt.link(mp.outputs[0], nz.inputs["Vector"])
    c = nt.mix(1.0, c, nt.ramp(nz.outputs[0], [(0.4, 0.82), (0.47, 1.0), (0.6, 1.0), (0.66, 1.12)]), "MULTIPLY")
    nt.emit(nt.haze(c))
    return m


def mat_stone():
    m, nt = B.new_mat("MAT_Veg_Stone")
    lum = _lit(nt, None, None)
    c = nt.ramp(lum, [(0.40, "#56626C"), (0.47, "#868985"), (0.92, "#8E8F88"), (0.99, "#BFB9A6")])
    oi = nt.node("ShaderNodeObjectInfo")
    c = nt.mix(nt.math("MULTIPLY", oi.outputs["Random"], 0.35), c, "#9C8F78")       # 个别石头偏暖
    tc = nt.node("ShaderNodeTexCoord")
    sx = nt.node("ShaderNodeSeparateXYZ")
    nt.link(tc.outputs["Object"], sx.inputs[0])
    wet = nt.smooth(sx.outputs[2], 0.10, -0.02)                # 原点以下是湿石
    c = nt.mix(nt.math("MULTIPLY", wet, 0.6), c, "#3E4A50")
    nt.emit(nt.haze(c))
    return m


# ----------------------------------------------------------------------------- 草叶、穗、花
def blade(buf, root, az, length, w0, tilt, bend, nseg, cols, kink=0.0, twist=0.0, warm=None, edge=0.22):
    """一片有中脊、根宽尖窄、带弯的叶。cols = (根, 中, 尖) 线性色。"""
    root = np.asarray(root, float)
    u = np.linspace(0.0, 1.0, nseg + 1)
    th = tilt + bend * u ** 1.6 + kink * W.smoothstep(0.42, 0.6, u)
    pts = [root]
    for i in range(nseg):
        t = 0.5 * (th[i] + th[i + 1])
        pts.append(pts[-1] + length / nseg * np.array([math.sin(t) * math.cos(az), math.sin(t) * math.sin(az),
                                                        math.cos(t)]))
    pts = np.array(pts)
    side0 = np.array([-math.sin(az), math.cos(az), 0.0])
    warm = cols[2] if warm is None else warm
    V, C = [], []
    for i in range(nseg):
        d = pts[i + 1] - pts[i]
        d /= np.linalg.norm(d)
        a = twist * u[i]
        s = side0 * math.cos(a) + np.cross(d, side0) * math.sin(a)
        nrm = np.cross(s, d)
        wd = w0 * (0.7 + 0.3 * min(u[i] / 0.12, 1.0)) * (1.0 - u[i] ** 1.7)
        c = mixc(cols[0], cols[1], u[i] / 0.45) if u[i] < 0.45 else mixc(cols[1], cols[2], (u[i] - 0.45) / 0.55)
        V += [pts[i] - s * wd * 0.5, pts[i] - nrm * wd * 0.2, pts[i] + s * wd * 0.5]
        C += [c * 0.9, c * 0.8, mixc(c, warm, edge)]
    V.append(pts[-1])
    C.append(mixc(cols[2], warm, 0.5))
    F = []
    for i in range(nseg - 1):
        b = 3 * i
        F += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
    b = 3 * (nseg - 1)
    F += [(b, b + 1, b + 3), (b + 1, b + 2, b + 3)]
    buf.add(V, F, C)
    return pts[-1], pts[-1] - pts[-2]


def spindle(buf, base, axis, length, rad, col_a, col_b, sides=5):
    """穗头 / 花苞：两头尖的小纺锤。"""
    axis = np.asarray(axis, float)
    axis /= np.linalg.norm(axis)
    e1 = np.cross(axis, [0.3, 0.2, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)
    V, C = [base], [col_a]
    for k, (h, r) in enumerate(((0.3, 1.0), (0.68, 0.72))):
        for j in range(sides):
            a = 2 * math.pi * (j + 0.5 * k) / sides
            V.append(base + axis * length * h + rad * r * (math.cos(a) * e1 + math.sin(a) * e2))
            C.append(mixc(col_a, col_b, h))
    V.append(base + axis * length)
    C.append(col_b)
    F = []
    for j in range(sides):
        j2 = (j + 1) % sides
        F += [(0, 1 + j2, 1 + j), (1 + j, 1 + j2, 1 + sides + j2, 1 + sides + j), (1 + sides + j, 1 + sides + j2, 1 + 2 * sides)]
    buf.add(V, F, C)


def flower_head(buf, rng, p, axis, petal_len, petals, col_petal, col_petal_dark, col_center, lift=0.35):
    """花冠：一圈上翘的花瓣 + 凸起的花心。近看能认出花冠，远看并成色点。"""
    axis = np.asarray(axis, float)
    axis /= np.linalg.norm(axis)
    e1 = np.cross(axis, [0.2, 0.3, 1.0])
    if np.linalg.norm(e1) < 1e-3:
        e1 = np.array([1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)
    a0 = rng.uniform(0, 6.28)
    for k in range(petals):
        a = a0 + 2 * math.pi * k / petals + rng.uniform(-0.12, 0.12)
        e = math.cos(a) * e1 + math.sin(a) * e2
        sd = np.cross(axis, e)
        el = lift + rng.uniform(-0.12, 0.12)
        d = e * math.cos(el) + axis * math.sin(el)
        ln = petal_len * rng.uniform(0.85, 1.1)
        base = p + e * petal_len * 0.16
        c = mixc(col_petal, col_petal_dark, rng.uniform(0, 1) ** 2 * 0.8)
        buf.add([base, base + d * ln * 0.55 - sd * ln * 0.27, base + d * ln, base + d * ln * 0.55 + sd * ln * 0.27],
                [(0, 1, 2, 3)], [mixc(c, col_center, 0.25), c, c, c])
    r = petal_len * 0.24
    V = [p + axis * r * 0.9] + [p + axis * r * 0.2 + r * (math.cos(2 * math.pi * j / 6) * e1 + math.sin(2 * math.pi * j / 6) * e2)
                                for j in range(6)]
    buf.add(V, [(0, 1 + j, 1 + (j + 1) % 6) for j in range(6)], [col_center * 1.12] + [col_center] * 6)


GRASS = {   # 根 / 中 / 尖 / 暖边
    "A": ("#3A7C30", "#5CA02C", "#8AC43A", "#B9CC4E"),     # 低矮扇形细草
    "B": ("#35722F", "#62A22E", "#9EC544", "#C8D25A"),     # 弯折宽叶 / 穗草
    "C": ("#2B6541", "#3E8C48", "#70B443", "#A5C850"),     # 湿岸莎草
}


def proto_grass(kind, pose, mat):
    rng = np.random.default_rng({"A": 11, "B": 23, "C": 37}[kind] + pose * 100)
    root, mid, tip, warm = (L(c) for c in GRASS[kind])
    buf = Buf()
    lean = rng.uniform(0, 6.28) if pose == 2 else None       # 第二种姿态：整簇倒向一侧
    if kind == "A":
        for i in range(int(rng.integers(12, 16))):
            az = rng.uniform(0, 6.28) if lean is None else lean + rng.normal(0, 0.9)
            tilt = rng.uniform(0.15, 0.95) if lean is None else rng.uniform(0.35, 1.1)
            ln = rng.uniform(0.12, 0.25)
            r0 = np.array([math.cos(az), math.sin(az), 0.0]) * rng.uniform(0.0, 0.03)
            blade(buf, r0, az, ln, rng.uniform(0.016, 0.026), tilt, rng.uniform(0.2, 0.9), 3,
                  (root, mid * rng.uniform(0.9, 1.08), tip), warm=warm, edge=0.3 if rng.random() < 0.35 else 0.08)
    elif kind == "B":
        for i in range(int(rng.integers(7, 10))):
            az = rng.uniform(0, 6.28) if lean is None else lean + rng.normal(0, 1.0)
            ln = rng.uniform(0.30, 0.55)
            r0 = np.array([math.cos(az), math.sin(az), 0.0]) * rng.uniform(0.0, 0.04)
            blade(buf, r0, az, ln, rng.uniform(0.04, 0.062), rng.uniform(0.15, 0.6), rng.uniform(0.3, 0.8), 5,
                  (root, mid * rng.uniform(0.9, 1.08), tip), kink=rng.uniform(0.5, 1.2), twist=rng.uniform(-0.6, 0.6),
                  warm=warm, edge=0.35 if rng.random() < 0.4 else 0.1)
        for i in range(2 if pose == 1 else 3):                 # 穗
            az = rng.uniform(0, 6.28)
            end, d = blade(buf, (0, 0, 0), az, rng.uniform(0.42, 0.62), 0.011, rng.uniform(0.05, 0.25),
                           rng.uniform(0.1, 0.35), 4, (mid, L("#8FA548"), L("#B5B466")))
            spindle(buf, end, d, rng.uniform(0.08, 0.12), rng.uniform(0.014, 0.02), L("#BDB36A"), L("#E3D896"))
    else:
        for i in range(int(rng.integers(9, 13))):
            az = rng.uniform(0, 6.28) if lean is None else lean + rng.normal(0, 0.8)
            ln = rng.uniform(0.45, 0.80)
            r0 = np.array([math.cos(az), math.sin(az), 0.0]) * rng.uniform(0.0, 0.05)
            blade(buf, r0, az, ln, rng.uniform(0.022, 0.034), rng.uniform(0.04, 0.3) + (0.25 if lean is not None else 0),
                  rng.uniform(0.5, 1.5), 6, (root, mid * rng.uniform(0.9, 1.1), tip), twist=rng.uniform(-0.4, 0.4),
                  warm=warm, edge=0.3 if rng.random() < 0.3 else 0.06)
        for i in range(2):                                     # 褐色的莎草穗
            az = rng.uniform(0, 6.28)
            end, d = blade(buf, (0, 0, 0), az, rng.uniform(0.6, 0.85), 0.012, rng.uniform(0.03, 0.15), 0.25, 4,
                           (root, mid, L("#7E8A40")))
            for k in range(3):
                a2 = az + 2.1 * k
                spindle(buf, end, d + 0.9 * np.array([math.cos(a2), math.sin(a2), 0.2]), rng.uniform(0.05, 0.08), 0.012,
                        L("#6E5230"), L("#A8824A"))
    return buf.to_object("VP%02d_Grass%s%d" % ("ABC".index(kind) * 2 + pose - 1, kind, pose), "WB_VegProto", mat)


def proto_flower(kind, pose, mat, index):
    rng = np.random.default_rng(500 + index)
    root, mid, tip, warm = (L(c) for c in GRASS["A"])
    buf = Buf()
    if kind == "Daisy":        # 白花黄心
        n, stem, petal, petals = int(rng.integers(4, 7)), (0.22, 0.40), 0.065, 8
        cp, cd, cc = L("#F6F3E6"), L("#C9D3D6"), L("#E9B437")
    else:                      # 暖黄小花
        n, stem, petal, petals = int(rng.integers(6, 10)), (0.14, 0.28), 0.034, 5
        cp, cd, cc = L("#F4CB3E"), L("#E0A72E"), L("#D9822B")
    for i in range(n):
        az = rng.uniform(0, 6.28)
        r0 = np.array([math.cos(az), math.sin(az), 0.0]) * rng.uniform(0.02, 0.11 if kind == "Daisy" else 0.14)
        end, d = blade(buf, r0, az, rng.uniform(*stem), 0.011, rng.uniform(0.03, 0.3), rng.uniform(0.0, 0.5), 4,
                       (root, mid, L("#7FB03A")))
        axis = d / np.linalg.norm(d) + np.array([0, 0, 0.8]) + rng.normal(0, 0.25, 3)
        flower_head(buf, rng, end, axis, petal * rng.uniform(0.85, 1.15), petals, cp, cd, cc)
        if kind == "Daisy" and rng.random() < 0.3:             # 个别还是花苞
            spindle(buf, end + r0 * 0.6 - np.array([0, 0, 0.08]), axis, 0.035, 0.012, mid, cp)
    for i in range(int(rng.integers(5, 8))):                   # 基部的叶
        az = rng.uniform(0, 6.28)
        blade(buf, (0, 0, 0), az, rng.uniform(0.1, 0.2), rng.uniform(0.022, 0.034), rng.uniform(0.4, 1.1),
              rng.uniform(0.2, 0.7), 3, (root, mid, tip), warm=warm)
    return buf.to_object("VP%02d_%s%d" % (index, kind, pose), "WB_VegProto", mat)


def proto_stone(i, mat):
    rng = np.random.default_rng(900 + i)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    v = np.array([x.co[:] for x in bm.verts])
    f = [[x.index for x in face.verts] for face in bm.faces]
    bm.free()
    v = v * (1.0 + rng.uniform(-0.16, 0.16, (len(v), 1)))        # 棱面，不是圆球
    v[:, 2] = np.where(v[:, 2] > 0.45, 0.45 + (v[:, 2] - 0.45) * 0.35, v[:, 2])   # 顶面压平
    v = v * np.array([1.0, rng.uniform(0.6, 0.85), rng.uniform(0.36, 0.5)])
    buf = Buf()
    buf.add(v, f, L("#8E8F88"))
    return buf.to_object("VPS%d_Stone" % i, "WB_VegProto", mat, smooth=False)


# ----------------------------------------------------------------------------- 树与灌木
def tube(buf, pts, radii, sides=8, flare=0.0, phase=0.0):
    pts = np.asarray(pts, float)
    tan = np.gradient(pts, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    nrm = np.cross(tan[0], [0.0, 1.0, 0.0])
    nrm /= np.linalg.norm(nrm)
    V = []
    for i, (p, t, r) in enumerate(zip(pts, tan, radii)):
        nrm = nrm - t * np.dot(nrm, t)
        nrm /= np.linalg.norm(nrm)
        bn = np.cross(t, nrm)
        fl = flare * max(0.0, 1.0 - i / 2.0)
        for j in range(sides):
            a = 2 * math.pi * j / sides
            rr = r * (1.0 + fl * (0.6 + 0.5 * math.cos(3 * a + phase)))      # 根颈外张、有板根感
            V.append(p + rr * (math.cos(a) * nrm + math.sin(a) * bn))
    V.append(pts[-1] + tan[-1] * radii[-1])
    F = []
    n = len(pts)
    for i in range(n - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            F.append((i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j))
    F += [((n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides, n * sides) for j in range(sides)]
    buf.add(V, F, L("#6A553F"))


_SPH = None


def blob(buf, rng, center, r, squash=0.82):
    global _SPH
    if _SPH is None:
        _SPH = B._unit_sphere()
    sv, sf = _SPH
    o = rng.uniform(0, 50, 3)
    lump = (W.perlin(sv[:, 0] * 2.1 + o[0], sv[:, 1] * 2.1 + o[1], 5) + W.perlin(sv[:, 1] * 2.1 + o[1], sv[:, 2] * 2.1 + o[2], 6)
            + W.perlin(sv[:, 0] * 2.1 + o[2], sv[:, 2] * 2.1 + o[0], 7))
    v = sv * (1.0 + 0.2 * lump[:, None]) * np.array([r, r, r * squash])
    v[:, 2] = np.where(v[:, 2] < -0.3 * r, -0.3 * r + (v[:, 2] + 0.3 * r) * 0.45, v[:, 2])
    hgt = (v[:, 2] - v[:, 2].min()) / (v[:, 2].max() - v[:, 2].min())
    buf.add(v + np.asarray(center, float), sf, L("#3C8040"), extra=hgt)
    return v + np.asarray(center, float), sv


LEAF_LIGHT = ["#A6CD4C", "#8DC141", "#74B238"]
LEAF_MID = ["#5A9E38", "#4A8F3C"]
LEAF_DARK = ["#2F6B45", "#3A7A44", "#285A44"]


def tufts(buf, rng, blobs, sun_local, leaf, density=1.0):
    """只在外缘、受光面和透光孔边补叶簇；冠内的冷暗大面不动。"""
    centers = np.array([b[0] for b in blobs])
    radii = np.array([b[1] for b in blobs])
    count = 0
    for bi, (c, r, pts, nrmls) in enumerate(blobs):
        dist = np.linalg.norm(pts[:, None, :] - centers[None, :, :], axis=2) / radii[None, :]
        dist[:, bi] = 9.0
        outside = dist.min(1) > 0.92
        nl = nrmls @ sun_local
        p_sel = (0.035 + 0.26 * np.clip(nl, 0, 1) + 0.07 * (nrmls[:, 2] > 0.2)) * density * outside
        for i in np.nonzero(rng.random(len(pts)) < p_sel)[0]:
            n = nrmls[i]
            for k in range(int(rng.integers(4, 7))):
                d = n + rng.normal(0, 0.75, 3) + np.array([0, 0, -0.25])
                d /= np.linalg.norm(d)
                ln = leaf * rng.uniform(0.75, 1.25)
                sd = np.cross(d, n + rng.normal(0, 0.3, 3))
                sd /= np.linalg.norm(sd) + 1e-9
                up = np.cross(sd, d)
                b0 = pts[i] + n * 0.04 * leaf + rng.normal(0, 0.12 * leaf, 3)
                tone = nl[i] + rng.uniform(-0.3, 0.3)
                pal = LEAF_LIGHT if tone > 0.42 else (LEAF_MID if tone > 0.05 else LEAF_DARK)
                col = L(pal[int(rng.integers(0, len(pal)))])
                buf.add([b0, b0 + d * ln * 0.45 - sd * ln * 0.23, b0 + d * ln * 0.45 + sd * ln * 0.23,
                         b0 + d * ln * 0.42 - up * ln * 0.07, b0 + d * ln],
                        [(0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 4, 2)], [col * 0.85, col, col, col * 0.9, col * 1.1])
                count += 1
    return count


def build_tree(name, loc, yaw, mats):
    """主树：有根颈、偏心分叉，冠块大小不等并留透光缺口。本地 +X 朝水面，+Y 朝上游。"""
    rng = np.random.default_rng(4242)
    cy, sy = math.cos(-yaw), math.sin(-yaw)
    s = W.SUN_TO
    sun_local = np.array([s[0] * cy - s[1] * sy, s[0] * sy + s[1] * cy, s[2]])
    bark = Buf()
    tube(bark, [(0, 0, -0.5), (0.02, 0, 0.25), (0.1, 0.0, 1.2), (0.33, 0.08, 2.4), (0.5, 0.15, 3.4)],
         [0.6, 0.5, 0.42, 0.36, 0.32], sides=10, flare=0.55, phase=0.7)
    tube(bark, [(0.5, 0.15, 3.3), (0.25, 0.6, 4.8), (-0.45, 1.35, 6.4), (-1.15, 1.95, 8.0), (-1.6, 2.3, 9.4)],
         [0.27, 0.22, 0.15, 0.1, 0.05])
    tube(bark, [(0.5, 0.15, 3.3), (1.4, -0.3, 4.4), (2.6, -0.9, 5.6), (3.6, -1.6, 6.9), (4.3, -2.0, 8.0)],
         [0.24, 0.19, 0.13, 0.08, 0.045])
    tube(bark, [(0.3, 0.06, 2.3), (1.25, -0.85, 3.15), (2.6, -2.0, 3.65), (4.0, -3.1, 3.85), (5.2, -4.0, 3.7)],
         [0.17, 0.14, 0.1, 0.07, 0.035])                      # 伸向水面一侧的长侧枝
    tube(bark, [(-0.45, 1.35, 6.4), (-1.8, 0.9, 7.2), (-2.9, 0.9, 8.0)], [0.1, 0.07, 0.035], sides=6)
    tube(bark, [(2.6, -0.9, 5.6), (2.5, -0.4, 7.4), (2.6, -0.5, 9.0)], [0.1, 0.07, 0.035], sides=6)
    tube(bark, [(0.25, 0.6, 4.8), (0.5, 1.9, 6.0), (0.4, 3.1, 7.3)], [0.1, 0.07, 0.035], sides=6)
    tube(bark, [(1.4, -0.3, 4.4), (0.4, -1.5, 6.2), (-0.4, -2.2, 7.8)], [0.1, 0.07, 0.035], sides=6)
    ob_bark = bark.to_object(name + "_Trunk", "WB_Vegetation", mats["bark"])
    crown = [((-1.5, 2.4, 9.7), 2.6), ((-3.2, 1.0, 8.4), 1.9), ((0.4, 3.5, 8.0), 2.0), ((0.8, 0.5, 10.7), 2.3),
             ((2.7, -0.6, 9.6), 2.1), ((4.5, -2.2, 8.5), 2.4), ((5.9, -3.3, 7.0), 1.5), ((-0.5, -2.4, 8.5), 1.9),
             ((5.3, -4.1, 4.2), 1.45), ((3.8, -3.0, 4.5), 1.0)]
    can = Buf()
    blobs = []
    for c, r in crown:
        pts, sv = blob(can, rng, c, r)
        blobs.append((np.array(c), r, pts, sv))
    ob_can = can.to_object(name + "_Canopy", "WB_Vegetation", mats["canopy"], extra_name="hgt")
    lv = Buf()
    n_leaf = tufts(lv, rng, blobs, sun_local, 0.42)
    ob_lv = lv.to_object(name + "_Leaves", "WB_Vegetation", mats["leaf"])
    for ob in (ob_bark, ob_can, ob_lv):
        ob.location = loc
        ob.rotation_euler = (0.0, 0.0, yaw)
    return n_leaf


def build_shrub(name, loc, yaw, size, seed, mats, blossom=None):
    rng = np.random.default_rng(seed)
    cy, sy = math.cos(-yaw), math.sin(-yaw)
    s = W.SUN_TO
    sun_local = np.array([s[0] * cy - s[1] * sy, s[0] * sy + s[1] * cy, s[2]])
    bark = Buf()
    can = Buf()
    blobs = []
    for i in range(int(rng.integers(4, 7))):
        a = rng.uniform(0, 6.28)
        d = rng.uniform(0.15, 0.85) * size
        r = rng.uniform(0.42, 0.8) * size * (1.0 - 0.35 * d / size)
        c = (d * math.cos(a), d * math.sin(a) * 0.8, r * 0.75 + rng.uniform(0.0, 0.45) * size)
        tube(bark, [(0, 0, -0.1), (c[0] * 0.5, c[1] * 0.5, c[2] * 0.55), c], [0.05 * size, 0.035 * size, 0.015 * size],
             sides=5)
        pts, sv = blob(can, rng, c, r, squash=0.78)
        blobs.append((np.array(c), r, pts, sv))
    obs = [bark.to_object(name + "_Stems", "WB_Vegetation", mats["bark"]),
           can.to_object(name + "_Canopy", "WB_Vegetation", mats["canopy"], extra_name="hgt")]
    lv = Buf()
    n_leaf = tufts(lv, rng, blobs, sun_local, 0.24, density=1.3)
    if blossom:      # 少量花点，聚在受光一侧
        cp, cc = L(blossom), L("#E9B437")
        for c, r, pts, sv in blobs:
            for i in np.nonzero((rng.random(len(pts)) < 0.035) & ((sv @ sun_local) > 0.1))[0]:
                flower_head(lv, rng, pts[i] + sv[i] * 0.12, sv[i] + np.array([0, 0, 0.5]), 0.07, 5, cp, cp * 0.85, cc)
    obs.append(lv.to_object(name + "_Leaves", "WB_Vegetation", mats["leaf"]))
    for ob in obs:
        ob.location = loc
        ob.rotation_euler = (0.0, 0.0, yaw)
    return n_leaf


# ----------------------------------------------------------------------------- 分布与散布
def ensure_coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = bpy.data.collections[parent]
    if name not in p.children:
        p.children.link(c)
    return c


def _layer_coll(lc, name):
    if lc.collection.name == name:
        return lc
    for ch in lc.children:
        r = _layer_coll(ch, name)
        if r:
            return r


def clear_previous():
    root = bpy.data.collections["WB_Vegetation"]
    for ob in list(root.all_objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    ng = bpy.data.node_groups.get("GN_VegScatter")
    if ng:
        bpy.data.node_groups.remove(ng)


def scatter_modifier(ob, coll):
    """点 → 实例：原型取自集合，按点上的 proto / rot / scl 属性摆放。位置写死在点上，换机位不会重洗。"""
    ng = bpy.data.node_groups.new("GN_VegScatter", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    n_in, n_out = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints")
    iop.inputs["Pick Instance"].default_value = True

    def attr(name, dtype):
        a = N.new("GeometryNodeInputNamedAttribute")
        a.data_type = dtype
        a.inputs["Name"].default_value = name
        return next(o for o in a.outputs if o.enabled and o.name == "Attribute")

    ng.links.new(n_in.outputs[0], iop.inputs["Points"])
    ng.links.new(ci.outputs[0], iop.inputs["Instance"])
    ng.links.new(attr("proto", "INT"), iop.inputs["Instance Index"])
    ng.links.new(attr("rot", "FLOAT_VECTOR"), iop.inputs["Rotation"])
    ng.links.new(attr("scl", "FLOAT"), iop.inputs["Scale"])
    ng.links.new(iop.outputs[0], n_out.inputs[0])
    for i, n in enumerate((n_in, ci, iop, n_out)):
        n.location = (i * 220, 0)
    mod = ob.modifiers.new("VegScatter", "NODES")
    mod.node_group = ng


WET_SW = [(1036.0, 1058.0), (1074.0, 1106.0)]        # 湿岸群（莎草成段，段间留空）
WET_NE = [(998.0, 1014.0), (1046.0, 1062.0), (1082.0, 1098.0)]
STONE_BANK = [(1008.0, 1028.0)]                      # 西南岸留一段裸露石岸
PATCHES = [  # 花只聚成几处：(s, 岸侧, 离水线, 半径, 种类)
    (1081.5, SIDE_SW, 4.6, 2.6, "daisy"), (1071.0, SIDE_SW, 7.0, 3.2, "yellow"),
    (1052.0, SIDE_NE, 4.0, 3.0, "daisy"), (1056.0, SIDE_NE, 6.5, 2.5, "yellow"),
]


def _band(s, spans, soft=3.0):
    return max(float(W.smoothstep(a - soft, a + soft, s) * (1.0 - W.smoothstep(b - soft, b + soft, s))) for a, b in spans)


def scatter(st, tree_xy):
    rng = np.random.default_rng(20261216)
    shadow_c = tree_xy + 9.0 * np.array([0.7071, 0.7071])      # 树影落点：光从西南来
    cand = []
    for side in (SIDE_SW, SIDE_NE):
        for s in np.arange(S0, S1, 0.6):
            for d in np.arange(-0.4, 20.0, 0.6):
                ss, dd = s + rng.uniform(-0.3, 0.3), d + rng.uniform(-0.3, 0.3)
                p, _, rel = st.at(ss, side, dd)
                cand.append((side, ss, dd, p.x, p.y, p.z, rel))
    cand = np.array(cand)
    clump = np.clip(W.fbm(cand[:, 3] / 9.0, cand[:, 4] / 9.0, 2, seed=81) * 1.6, 0.0, 1.0)
    P, proto, rot, scl = [], [], [], []
    stats = {"A": 0, "B": 0, "C": 0, "daisy": 0, "yellow": 0}
    for (side, ss, dd, x, y, z, rel), cl in zip(cand, clump):
        wet = _band(ss, WET_SW if side == SIDE_SW else WET_NE)
        stone = _band(ss, STONE_BANK) if side == SIDE_SW else 0.0
        xy = np.array([x, y])
        shade = 1.0 if side == SIDE_SW and (np.linalg.norm(xy - shadow_c) < 7.0 or np.linalg.norm(xy - tree_xy) < 5.5) else 0.0
        pr = {"A": 0.0, "B": 0.0, "C": 0.0, "daisy": 0.0, "yellow": 0.0}
        if dd < 1.6:
            if rel >= -0.15:
                pr["C"] = 0.6 * wet * (1 - stone)
            if dd > 0.6:
                pr["B"] = 0.15 * wet * (1 - stone)
            if dd > 0.3:
                pr["A"] = 0.10 * (1 - wet) * (1 - stone)
        elif dd < 3.5:
            pr["C"], pr["B"], pr["A"] = 0.12 * wet, 0.26 * wet + 0.3 * shade, 0.12 + 0.22 * cl
        elif dd < 8.0:
            pr["A"], pr["B"] = 0.06 + 0.3 * cl, 0.05 * cl + 0.28 * shade
        else:
            pr["A"], pr["B"] = 0.02 + 0.22 * cl * cl, 0.03 * cl
        if side == SIDE_NE and dd > 3.0:          # 对岸是开阔亮坡：留出水面和远山
            pr["A"] *= 0.6
            pr["B"] *= 0.5
        if side == SIDE_SW and 1000.0 < ss < 1040.0 and dd > 6.0:   # 一块安静草色
            pr["A"] *= 0.2
            pr["B"] *= 0.1
        if rel < 0.02:
            pr["A"] = pr["B"] = 0.0
        else:
            for ps, pside, pd, R, kind in PATCHES:
                r = math.hypot(ss - ps, dd - pd)
                if pside == side and r < R:
                    pr[kind] = 0.42 * (1.0 - (r / R) ** 2)
        taper = float(W.smoothstep(S0, S0 + 10.0, ss) * (1 - W.smoothstep(S1 - 10.0, S1, ss)) * (1 - W.smoothstep(14.0, 20.0, dd)))
        u, acc, pick = rng.random(), 0.0, None
        for k, v in pr.items():
            acc += v * taper
            if u < acc:
                pick = k
                break
        pose2 = rng.random() < 0.4
        yaw, tx, ty, sc = rng.uniform(0, 6.283), rng.normal(0, 0.08), rng.normal(0, 0.08), rng.uniform(0.0, 1.0)
        if pick is None:
            continue
        stats[pick] += 1
        idx = {"A": 0, "B": 2, "C": 4, "daisy": 6, "yellow": 8}[pick] + (1 if pose2 and pick != "yellow" else 0)
        lo, hi = {"A": (0.9, 1.5), "B": (0.8, 1.25), "C": (0.8, 1.3), "daisy": (0.9, 1.3), "yellow": (0.9, 1.3)}[pick]
        P.append((x, y, z - 0.01))
        proto.append(idx)
        rot.append((tx, ty, yaw))
        scl.append(lo + (hi - lo) * sc)
    ob, me = B.fresh_mesh_object("VEG_Scatter_Bank", "WB_Vegetation")
    me.from_pydata(P, [], [])
    me.update()
    me.attributes.new("proto", "INT", "POINT").data.foreach_set("value", np.array(proto, np.int32))
    me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(rot, np.float32).ravel())
    me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.array(scl, np.float32))
    scatter_modifier(ob, bpy.data.collections["WB_VegProto"])
    ob.visible_shadow = False
    return stats


HEROES = [  # 近景机位前可手摆的重点簇：(原型, s, 离水线 d, 缩放, 朝向)
    ("VP04_GrassC1", 1080.2, 0.45, 1.25, 0.4), ("VP05_GrassC2", 1078.3, 1.1, 1.15, 2.1), ("VP04_GrassC1", 1075.6, 0.15, 1.3, 4.0),
    ("VP05_GrassC2", 1081.6, 1.6, 1.0, 5.2), ("VP02_GrassB1", 1083.3, 5.3, 1.25, 1.0), ("VP03_GrassB2", 1082.6, 3.1, 1.2, 3.3),
    ("VP02_GrassB1", 1079.4, 2.6, 1.1, 0.2), ("VP06_Daisy1", 1082.2, 4.3, 1.3, 0.8), ("VP07_Daisy2", 1080.6, 6.0, 1.2, 2.6),
    ("VP06_Daisy1", 1083.4, 3.6, 1.15, 4.4), ("VP08_Yellow1", 1077.2, 3.4, 1.2, 1.7), ("VP00_GrassA1", 1081.2, 3.6, 1.5, 0.0),
    ("VP01_GrassA2", 1079.8, 4.9, 1.5, 2.0),
]
STONES = [  # (原型号, s, 岸侧, 离水线 d, 大小, 朝向)；d<0.3 的石头穿过水线
    (0, 1079.0, SIDE_SW, -0.25, 0.62, 0.3), (1, 1076.6, SIDE_SW, 0.55, 0.45, 1.9), (2, 1081.4, SIDE_SW, 0.9, 0.36, 4.1),
    (1, 1073.2, SIDE_SW, -0.7, 0.5, 2.7), (0, 1070.8, SIDE_SW, 0.2, 0.85, 5.0), (2, 1068.0, SIDE_SW, 1.3, 0.4, 0.9),
    (2, 1084.0, SIDE_SW, 2.2, 0.3, 3.0),
    (0, 1060.0, SIDE_NE, -0.2, 0.7, 1.2), (1, 1044.0, SIDE_NE, 0.4, 0.5, 3.6), (2, 1090.0, SIDE_NE, 0.1, 0.55, 2.2),
    (1, 1101.0, SIDE_SW, -0.3, 0.6, 0.5),
]
SHRUBS = [  # (s, 岸侧, 离水线 d, 大小, 随机种子, 花色)
    (1022.0, SIDE_NE, 7.5, 1.5, 71, "#F3ECE6"), (1047.0, SIDE_SW, 5.0, 1.3, 72, "#E9A6B4"), (1099.0, SIDE_SW, 11.0, 1.25, 73, None),
]


def build():
    st = Site()
    clear_previous()
    ensure_coll("WB_VegProto", "WB_Vegetation")
    ensure_coll("WB_VegProtoStone", "WB_Vegetation")
    ensure_coll("WB_VegHero", "WB_Vegetation")
    mats = {"plant": mat_plant(), "leaf": mat_leaf(), "canopy": mat_canopy(), "bark": mat_bark(), "stone": mat_stone()}
    protos = [proto_grass(k, p, mats["plant"]) for k in "ABC" for p in (1, 2)]
    protos += [proto_flower("Daisy", 1, mats["plant"], 6), proto_flower("Daisy", 2, mats["plant"], 7),
               proto_flower("Yellow", 1, mats["plant"], 8)]
    stones = [proto_stone(i, mats["stone"]) for i in range(3)]
    for s_ob in stones:
        B.put(s_ob, "WB_VegProtoStone")
    for i, ob in enumerate(protos + stones):      # 原型排成一排，方便单独打开检查
        ob.location = (i * 1.5, -400.0, 0.0)

    # 主树与次级灌木
    tp, _, _ = st.at(TREE_S, SIDE_SW, TREE_D)
    _, _, n, _ = st.frame(TREE_S)
    yaw = math.atan2(n[1], n[0])
    leaves = build_tree("VEG_Tree_Bank", tp - Vector((0, 0, 0.05)), yaw, mats)
    for i, (s, side, d, size, seed, blossom) in enumerate(SHRUBS):
        p, _, _ = st.at(s, side, d)
        leaves += build_shrub("VEG_Shrub_%d" % i, p, seed * 1.3, size, seed, mats, blossom)

    # 石头：石岸一段随机摆，其余手摆
    rng = np.random.default_rng(77)
    placed = list(STONES)
    for _ in range(13):
        placed.append((int(rng.integers(0, 3)), rng.uniform(1009.0, 1027.0), SIDE_SW, rng.uniform(-0.8, 2.4),
                       rng.uniform(0.35, 1.0), rng.uniform(0, 6.28)))
    for i, (pi, s, side, d, size, ang) in enumerate(placed):
        p, _, rel = st.at(s, side, d)
        _, _, _, w = st.frame(s)
        ob = bpy.data.objects.new("VEG_Stone_%02d" % i, stones[pi].data)
        B.put(ob, "WB_Vegetation")
        ob.location = (p.x, p.y, (w - 0.02) if d < 0.3 else p.z + 0.06 * size)
        ob.rotation_euler = (rng.normal(0, 0.07), rng.normal(0, 0.07), ang)
        ob.scale = (size, size, size)

    stats = scatter(st, np.array([tp.x, tp.y]))
    for i, (name, s, d, size, ang) in enumerate(HEROES):
        p, _, _ = st.at(s, SIDE_SW, d)
        ob = bpy.data.objects.new("VEG_Hero_%02d_%s" % (i, name[5:]), bpy.data.objects[name].data)
        B.put(ob, "WB_VegHero")
        ob.location = (p.x, p.y, p.z - 0.01)
        ob.rotation_euler = (0.0, 0.0, ang)
        ob.scale = (size, size, size)
        ob.visible_shadow = False

    sc = bpy.data.scenes[SCENE]
    for name in ("WB_VegProto", "WB_VegProtoStone"):      # 原型只作实例来源，不直接出现在画面里
        lc = _layer_coll(sc.view_layers[0].layer_collection, name)
        if lc:
            lc.exclude = True
    stats.update(stones=len(placed), heroes=len(HEROES), shrubs=len(SHRUBS), tree_leaves=leaves, prototypes=len(protos) + 3)
    print("M2 植被样区:", stats, "散布实例合计", sum(stats[k] for k in ("A", "B", "C", "daisy", "yellow")))
    return stats
