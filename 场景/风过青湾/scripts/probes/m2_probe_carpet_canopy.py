"""技术小样（不是成品资产）：验证 M2 方案里的三项关键做法在 Blender 5.3 / EEVEE 可行。
  1) 贴地草毯：实例草簇的颜色按世界坐标取 TEX_Terrain_Core 的地表色，叠顺风色斑，只吃投影不投影；
  2) 草毯随当前相机距离淡出（Active Camera → 距离 → 稳定随机数比较删点 + 缩放过渡），种植点固定在世界坐标；
  3) 枝层叶团树冠：暗芯挡天 + 贴面叠瓦暗叶 + 外缘叶团，叶团明暗档写在实例属性 tier 上，材质用 Instancer 属性取色。
只在后台副本里跑，不保存 .blend：
  Blender -b 风过青湾_v001_M1地貌.blend --python scripts/probes/m2_probe_carpet_canopy.py -- <输出目录> <标签> <相机名...>
方案见 美术参考/M2河弯样区_精细建模任务方案.md。
"""
import importlib.util
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("wb_m2", os.path.join(HERE, "..", "build_m2_bank_veg.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
B, W, L, mixc = m.B, m.W, m.L, m.mixc
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, tag, cams = argv[0].rstrip("/") + "/", argv[1], argv[2:]
WIND = math.atan2(W.WIND_DIR[1], W.WIND_DIR[0])
t0 = time.time()
st = m.setup_cameras()
m.build()
for n in ("VEG_Tree_Bank_Canopy", "VEG_Tree_Bank_Leaves"):
    ob = bpy.data.objects.get(n)
    if ob:
        bpy.data.objects.remove(ob)
print("first pass %.1fs" % (time.time() - t0))

# ---------------------------------------------------------------- 1) 草毯
def mat_carpet():
    mt, nt = B.new_mat("MAT_Probe_Carpet")
    geo = nt.node("ShaderNodeNewGeometry")
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    mp.inputs["Scale"].default_value = (1 / 2800.0, 1 / 2800.0, 0.0)
    nt.link(geo.outputs["Position"], mp.inputs["Vector"])
    tex = nt.node("ShaderNodeTexImage", image=bpy.data.images["TEX_Terrain_Core"], interpolation="Cubic", extension="EXTEND")
    nt.link(mp.outputs[0], tex.inputs["Vector"])
    mp2 = nt.node("ShaderNodeMapping")
    mp2.inputs["Rotation"].default_value = (0, 0, -WIND)
    mp2.inputs["Scale"].default_value = (0.16, 0.6, 0.0)
    nt.link(geo.outputs["Position"], mp2.inputs["Vector"])
    nz = nt.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 1.0
    nt.link(mp2.outputs[0], nz.inputs["Vector"])
    patch = nt.ramp(nz.outputs[0], [(0.42, 0.80), (0.45, 1.0), (0.60, 1.0), (0.63, 1.08)])
    grad = nt.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]
    col = nt.mix(1.0, nt.mix(1.0, tex.outputs["Color"], patch, "MULTIPLY"), grad, "MULTIPLY")
    nt.emit(nt.haze(nt.mix(m._lit(nt, 0.42, 1.3, up=True), m._shade(nt, col), col)))
    return mt

def proto_stroke(i, mat):
    rng = np.random.default_rng(300 + i)
    buf = m.Buf()
    for k in range(int(rng.integers(5, 8))):
        g = rng.uniform(0.92, 1.06)
        cols = (np.array([0.66, 0.76, 0.72]) * g, np.array([0.95, 1.0, 0.92]) * g, np.array([1.12, 1.13, 0.88]) * g)
        r0 = np.array([rng.uniform(-0.05, 0.05), rng.uniform(-0.07, 0.07), 0.0])
        m.blade(buf, r0, rng.normal(0.0, 0.55), rng.uniform(0.10, 0.22), rng.uniform(0.024, 0.036), rng.uniform(0.3, 0.8), 0.3, 1, cols, edge=0.0)
    return buf.to_object("PC%02d_Stroke" % i, "WB_ProbeCarpet", mat)


def scatter_fade(ob, coll, near, far):
    ng = bpy.data.node_groups.new("GN_ProbeFade", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    def ins(n, name):
        c = [x for x in n.inputs if x.enabled and x.name == name]
        if not c:
            raise RuntimeError("%s has no input %s: %s" % (n.bl_idname, name, [(x.name, x.enabled) for x in n.inputs]))
        return c[0]
    def outs(n, name=None):
        c = [x for x in n.outputs if x.enabled and (name is None or x.name == name)]
        if not c:
            raise RuntimeError("%s has no output %s: %s" % (n.bl_idname, name, [(x.name, x.enabled) for x in n.outputs]))
        return c[0]
    n_in, n_out = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    cam = N.new("GeometryNodeInputActiveCamera")
    oi = N.new("GeometryNodeObjectInfo"); oi.transform_space = "RELATIVE"
    ng.links.new(outs(cam), ins(oi, "Object"))
    pos = N.new("GeometryNodeInputPosition")
    dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"
    ng.links.new(outs(pos), dist.inputs[0]); ng.links.new(outs(oi, "Location"), dist.inputs[1])
    keep = N.new("ShaderNodeMapRange")
    ng.links.new(outs(dist, "Value"), ins(keep, "Value"))
    ins(keep, "From Min").default_value = near; ins(keep, "From Max").default_value = far
    ins(keep, "To Min").default_value = 1.0; ins(keep, "To Max").default_value = 0.0
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = "FLOAT"
    cmp_ = N.new("FunctionNodeCompare"); cmp_.data_type = "FLOAT"; cmp_.operation = "GREATER_THAN"
    ng.links.new(outs(rnd), ins(cmp_, "A")); ng.links.new(outs(keep), ins(cmp_, "B"))
    dele = N.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    ng.links.new(n_in.outputs[0], ins(dele, "Geometry")); ng.links.new(outs(cmp_), ins(dele, "Selection"))
    ci = N.new("GeometryNodeCollectionInfo")
    ins(ci, "Collection").default_value = coll
    ins(ci, "Separate Children").default_value = True; ins(ci, "Reset Children").default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); ins(iop, "Pick Instance").default_value = True
    def attr(name, dtype):
        a_ = N.new("GeometryNodeInputNamedAttribute"); a_.data_type = dtype
        ins(a_, "Name").default_value = name
        return outs(a_, "Attribute")
    sc_ = N.new("ShaderNodeMath"); sc_.operation = "MULTIPLY"
    fs = N.new("ShaderNodeMapRange")
    ng.links.new(outs(keep), ins(fs, "Value"))
    ins(fs, "To Min").default_value = 0.55; ins(fs, "To Max").default_value = 1.0
    ng.links.new(attr("scl", "FLOAT"), sc_.inputs[0]); ng.links.new(outs(fs), sc_.inputs[1])
    ng.links.new(outs(dele, "Geometry"), ins(iop, "Points")); ng.links.new(outs(ci), ins(iop, "Instance"))
    ng.links.new(attr("proto", "INT"), ins(iop, "Instance Index")); ng.links.new(attr("rot", "FLOAT_VECTOR"), ins(iop, "Rotation"))
    ng.links.new(outs(sc_), ins(iop, "Scale")); ng.links.new(outs(iop), n_out.inputs[0])
    ob.modifiers.new("VegScatter", "NODES").node_group = ng

m.ensure_coll("WB_ProbeCarpet", "WB_Vegetation")
m.ensure_coll("WB_ProbeSpray", "WB_Vegetation")
mc = mat_carpet()
for i in range(4):
    proto_stroke(i, mc).visible_shadow = False
t0 = time.time()
rng = np.random.default_rng(99)
P_, pr_, rot_, scl_ = [], [], [], []
STEP = 0.18
for side in (m.SIDE_SW, m.SIDE_NE):
    for s in np.arange(m.S0, m.S1, STEP):
        e_s = float(W.smoothstep(m.S0, m.S0 + 8, s) * (1 - W.smoothstep(m.S1 - 8, m.S1, s)))
        stone = m._band(s, m.STONE_BANK) if side == m.SIDE_SW else 0.0
        for d in np.arange(0.9, 20.0, STEP):
            dens = e_s * (1 - float(W.smoothstep(15.0, 20.0, d))) * float(W.smoothstep(0.9, 1.8, d))
            if d < 3.5:
                dens *= 1 - 0.9 * stone
            if rng.random() > dens:
                continue
            p, _, rel = st.at(s + rng.uniform(-0.09, 0.09), side, d + rng.uniform(-0.09, 0.09))
            P_.append((p.x, p.y, p.z - 0.01))
            pr_.append(int(rng.integers(0, 4)))
            rot_.append((rng.normal(0, 0.06), rng.normal(0, 0.06), WIND + rng.normal(0, 0.35)))
            scl_.append(rng.uniform(0.85, 1.35))
ob, me = B.fresh_mesh_object("VEG_Probe_Carpet", "WB_Vegetation")
me.from_pydata(P_, [], [])
me.attributes.new("proto", "INT", "POINT").data.foreach_set("value", np.array(pr_, np.int32))
me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(rot_, np.float32).ravel())
me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.array(scl_, np.float32))
scatter_fade(ob, bpy.data.collections["WB_ProbeCarpet"], 30.0, 60.0)
ob.visible_shadow = False
print("carpet points", len(P_), "%.1fs" % (time.time() - t0))

# ---------------------------------------------------------------- 2) 枝层叶簇树冠
def leaf(buf, b, d, ll, w, up, tone):
    d = d / np.linalg.norm(d)
    s = np.cross(up, d); s /= np.linalg.norm(s)
    n = np.cross(d, s)
    def Q(u, v, h):
        return b + d * u * ll + s * v * w * 0.5 + n * h * ll
    prof = [(0.2, 0.72), (0.5, 1.0), (0.78, 0.7)]
    cen_ = [b] + [Q(u, 0, -0.04) for u, _ in prof] + [Q(1.0, 0, -0.01)]
    for sg, tn in ((1, tone), (-1, tone * 0.84)):
        edge_ = [Q(u, sg * v, 0.03) for u, v in prof]
        V = cen_ + edge_                      # 0..4 中脊, 5..7 叶缘
        F = [(0, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4)]
        buf.add(V, F, np.ones(3) * tn)

def proto_spray(i, mat):
    """叶团：7–11 片宽圆叶从枝端向外成半球扇面散开，前后叠压。"""
    rng = np.random.default_rng(700 + i)
    buf = m.Buf()
    nl = int(rng.integers(7, 12))
    for k in range(nl):
        az = rng.uniform(-1.25, 1.25)
        el = rng.uniform(-0.35, 0.55)
        dv = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
        ll = rng.uniform(0.22, 0.34)
        b0 = dv * rng.uniform(0.02, 0.22) + np.array([rng.uniform(0, 0.12), 0, 0])
        leaf(buf, b0, dv + np.array([0, 0, -0.12]), ll, ll * rng.uniform(0.52, 0.66), np.array([0, 0, 1.0]) + rng.normal(0, 0.3, 3), rng.uniform(0.92, 1.06))
    return buf.to_object("PS%02d_Spray" % i, "WB_ProbeSpray", mat)

def mat_spray():
    mt, nt = B.new_mat("MAT_Probe_Spray")
    tone = nt.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]
    tier = nt.node("ShaderNodeAttribute", attribute_name="tier", attribute_type="INSTANCER").outputs["Fac"]
    pal = nt.ramp(tier, [(0.0, "#2C4B3B"), (0.25, "#427642"), (0.75, "#8FBF47")], interp="CONSTANT")
    nt.emit(nt.haze(nt.mix(1.0, pal, tone, "MULTIPLY")))
    return mt

def mat_mass():
    mt, nt = B.new_mat("MAT_Probe_Mass")
    hgt = nt.node("ShaderNodeAttribute", attribute_name="hgt").outputs["Fac"]
    nt.emit(nt.haze(nt.ramp(hgt, [(0.0, "#1C322D"), (1.0, "#294836")])))
    return mt

ms = mat_spray()
for i in range(5):
    proto_spray(i, ms)
tp, _, _ = st.at(m.TREE_S, m.SIDE_SW, m.TREE_D)
_, _, nrm2, _ = st.frame(m.TREE_S)
yaw = math.atan2(nrm2[1], nrm2[0])
cy, sy = math.cos(-yaw), math.sin(-yaw)
sun = np.array([W.SUN_TO[0] * cy - W.SUN_TO[1] * sy, W.SUN_TO[0] * sy + W.SUN_TO[1] * cy, W.SUN_TO[2]])
crown = [((-1.5, 2.4, 9.7), 2.6), ((-3.2, 1.0, 8.4), 1.9), ((0.4, 3.5, 8.0), 2.0), ((0.8, 0.5, 10.7), 2.3),
         ((2.7, -0.6, 9.6), 2.1), ((4.5, -2.2, 8.5), 2.4), ((5.9, -3.3, 7.0), 1.5), ((-0.5, -2.4, 8.5), 1.9),
         ((5.3, -4.1, 4.2), 1.45), ((3.8, -3.0, 4.5), 1.0)]
rng = np.random.default_rng(4242)
can = m.Buf()
blobs = []
SQ = 0.62
for c, r in crown:
    pts, sv = m.blob(can, rng, c, r * 0.6, squash=SQ)
    blobs.append((np.array(c), r, pts, sv))
ob_m = can.to_object("VEG_Probe_Mass", "WB_Vegetation", mat_mass(), extra_name="hgt")
cen = np.array([b[0] for b in blobs]); rad = np.array([b[1] for b in blobs])
P_, pr_, rot_, scl_, tier_ = [], [], [], [], []
for bi, (c, r, pts, sv) in enumerate(blobs):
    rel = (pts[:, None, :] - cen[None]) / (0.6 * rad[None, :, None] * np.array([1, 1, SQ]))
    dist = np.linalg.norm(rel, axis=2)
    dist[:, bi] = 9.0
    outside = dist.min(1) > 0.92
    for i in np.nonzero(outside)[0]:
        n = sv[i]
        if rng.random() > (0.78 if n[2] > -0.25 else 0.4):
            continue
        tw = n + 0.55 * rng.normal(0, 1, 3) * (1 - np.abs(n)) + np.array([0, 0, -0.15])
        tw[2] *= 0.6
        X = tw / np.linalg.norm(tw)
        Z = np.array([0, 0, 0.7]) + 0.5 * n
        Z = Z - X * np.dot(Z, X); Z /= np.linalg.norm(Z)
        Y = np.cross(Z, X)
        e = float(np.dot(n, sun))
        o = pts[i] + sun * 0.3
        t_ = np.clip(((cen - o) @ sun), 0, None)
        occ = (np.linalg.norm(cen - (o[None] + t_[:, None] * sun[None]), axis=1) < rad * 0.75) & (t_ > 0.5)
        occ[bi] = False
        lit_ok = not occ.any()
        if e > 0.3 and lit_ok:
            tr = 1.0 if (e > 0.6 or rng.random() < 0.35) else 0.5
        elif n[2] > 0.45:
            tr = 0.5 if (lit_ok or rng.random() < 0.6) else 0.0
            if lit_ok and rng.random() < 0.3:
                tr = 1.0
        elif e > -0.15 and lit_ok:
            tr = 0.5
        else:
            u_ = rng.random()
            tr = 1.0 if u_ < 0.05 else (0.5 if u_ < 0.25 else 0.0)
        P_.append(tuple(pts[i] + n * 0.05))
        pr_.append(int(rng.integers(0, 5)))
        rot_.append(tuple(Matrix(np.array([X, Y, Z]).T.tolist()).to_euler()))
        scl_.append(rng.uniform(1.0, 1.5) * (r / 2.0) ** 0.3)
        tier_.append(tr)
    for i in np.nonzero(outside)[0]:          # 叠瓦层：暗叶贴着暗团表面铺，盖住光滑轮廓
        n = sv[i]
        if rng.random() > 0.8:
            continue
        tg = np.cross(n, rng.normal(0, 1, 3)); tg /= np.linalg.norm(tg)
        X = tg * 0.8 + n * 0.45 + np.array([0, 0, -0.25]); X /= np.linalg.norm(X)
        Z = n - X * np.dot(n, X); Z /= np.linalg.norm(Z)
        Y = np.cross(Z, X)
        P_.append(tuple(pts[i] - n * 0.05))
        pr_.append(int(rng.integers(0, 5)))
        rot_.append(tuple(Matrix(np.array([X, Y, Z]).T.tolist()).to_euler()))
        scl_.append(rng.uniform(1.2, 1.7) * (r / 2.0) ** 0.3)
        tier_.append(0.5 if (np.dot(n, sun) > 0.5 and rng.random() < 0.5) else 0.0)
ob_s, me = B.fresh_mesh_object("VEG_Probe_Sprays", "WB_Vegetation")
me.from_pydata(P_, [], [])
me.attributes.new("proto", "INT", "POINT").data.foreach_set("value", np.array(pr_, np.int32))
me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(rot_, np.float32).ravel())
me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.array(scl_, np.float32))
me.attributes.new("tier", "FLOAT", "POINT").data.foreach_set("value", np.array(tier_, np.float32))
m.scatter_modifier(ob_s, bpy.data.collections["WB_ProbeSpray"])
for o in (ob_m, ob_s):
    o.location = tp - Vector((0, 0, 0.05)); o.rotation_euler = (0, 0, yaw)
tr = np.array(tier_)
print("sprays", len(P_), "tier share shade/mid/light = %.2f/%.2f/%.2f" % ((tr == 0).mean(), (tr == 0.5).mean(), (tr == 1).mean()))
sc = bpy.data.scenes["JPL_Windbay"]
for name in ("WB_ProbeCarpet", "WB_ProbeSpray"):
    lc = m._layer_coll(sc.view_layers[0].layer_collection, name)
    lc.exclude = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
def count():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    inst = 0; tris = 0; per = {}
    for oi in dg.object_instances:
        if oi.object.type == "MESH" and oi.is_instance:
            inst += 1; tris += len(oi.object.data.polygons) * 2
            k = oi.parent.name if oi.parent else "?"
            per[k] = per.get(k, 0) + 1
    return inst, tris, per
for c in cams:
    sc.camera = bpy.data.objects[c]
    bpy.context.view_layer.update()
    print(c, "instances/tris/per-object", count())
    sc.render.filepath = OUT + "p_%s_%s.png" % (tag, c)
    t = time.time(); bpy.ops.render.render(write_still=True, scene=sc.name)
    print("rendered", c, "%.1fs" % (time.time() - t))
