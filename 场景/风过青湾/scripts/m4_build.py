"""《风过青湾》M4 装配：在 v002 大世界里摆好全部 M4 资产，另存 风过青湾_v004_山谷牧场.blend。

    Blender -b 风过青湾_v002_M2河弯植被.blend --python-exit-code 1 --python scripts/m4_build.py -- [--force] [--shots 目录]
资产从 网页预览/public/assets/m4 的资产包读回（与网页漫游是同一份几何和贴图），位置来自 roam/site.json 和 m4_placed.json（漫游页实际摆出来的结果）。
v001–v003 不改；目标文件已存在时停止，除非加 --force。实体草只有 v002 河弯那一段和主镜头前约 115 米，其余草坡只有地面颜色；动画、互动、云和昼夜只在网页里。
"""
import importlib.util
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
WEB = os.path.join(BASE, "网页预览", "public")
OUT = os.path.join(BASE, "风过青湾_v004_山谷牧场.blend")
spec = importlib.util.spec_from_file_location("m4_kit", os.path.join(HERE, "m4_kit.py"))
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
DT = {"u8": np.uint8, "i8": np.int8, "u16": np.uint16, "u32": np.uint32, "f32": np.float32}


def material(name, sp):
    """网页材质参数 → 同一套手绘节点材质。"""
    old = bpy.data.materials.get(name)
    if old:
        return old
    if sp.get("tex"):
        pair = [load_tex(sp["tex"] + "_col.jpg"), load_tex(sp["tex"] + "_brk.jpg", True)]
        m = K.mat_paint(name, *pair, sp.get("span", 1.0), box=sp.get("box") or None)
    else:                                                       # 没有贴图：纯色 × 顶点色
        m, nt = K.B.new_mat(name)
        c = K.attr(nt, "col", "Color")
        if sp.get("flat"):
            c = K.mul(nt, c, tuple(float(v) for v in K.to_lin(sp["flat"])))
        nt.emit(nt.haze(K.paint_light(nt, c, 0.5), 11000.0))
    m.use_backface_culling = False
    return m


def read_pack(name):
    """资产包 → 集合 AST_M4_<包名>（只当资产库用，不直接渲染）。返回 {物体名: 物体}。"""
    doc = json.load(open(os.path.join(WEB, "assets", "m4", name + ".json"), encoding="utf-8"))
    raw = open(os.path.join(WEB, "assets", "m4", doc["bin"]), "rb").read()
    get = lambda t, off, n: np.frombuffer(raw, DT[t], n, off)
    coll, out = K.ensure_coll("AST_M4_" + name, "WB_M4_Library"), {}
    for o in doc["objects"]:
        V, N, F, UV, C, A, MI, mats, base = [], [], [], [], [], [], [], [], 0
        for p in o["parts"]:
            n = p["v"]
            lo, hi = np.array(p["min"]), np.array(p["max"])
            V.append(lo + get("u16", p["position"], n * 3).reshape(-1, 3) / 65535.0 * (hi - lo))
            N.append(get("i8", p["normal"], n * 4).reshape(-1, 4)[:, :3] / 127.0)
            ulo, uhi = np.array(p["uvmin"]), np.array(p["uvmax"])
            UV.append(ulo + get("u16", p["uv"], n * 2).reshape(-1, 2) / 65535.0 * (uhi - ulo))
            C.append((get("u8", p["col"], n * 4).reshape(-1, 4)[:, :3] / 255.0) ** 2 * 4)
            A.append(get("u8", p["aux"], n * 4).reshape(-1, 4) / 255.0)
            f = get(p["it"], p["index"], p["n"]).reshape(-1, 3).astype(np.int32) + base
            F.append(f)
            MI.append(np.full(len(f), len(mats), np.int32))
            mats.append(material(p["mat"], doc["materials"][p["mat"]]))
            base += n
        V, N, F, UV, C, A = (np.concatenate(q) for q in (V, N, F, UV, C, A))
        V, UV, C = np.round(V * 4096) / 4096, np.round(UV * 1024) / 1024, np.round(C * 256) / 256      # 取整到二进制分数：误差 0.1 毫米，文件好压缩
        MI = np.concatenate(MI)
        # 资产包里平面着色的面各有自己的四个顶点。这里按“位置、颜色、遮蔽相同”合并，磨损改存到面上，文件小一半多
        key = np.column_stack([np.round(V * 5000), np.round(C * 255), np.round(A[:, :1] * 255)]).astype(np.int64)
        _, first, to = np.unique(key, axis=0, return_index=True, return_inverse=True)
        cross = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        flat = (np.einsum("ij,ikj->ik", K.unit(cross), K.unit(N[F])) > 0.985).all(1)
        G = to.ravel()[F]
        ok = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])      # 合点后退化成线的面
        F, G, MI, flat = F[ok], G[ok], MI[ok], flat[ok]
        me = bpy.data.meshes.new(name + "/" + o["name"])
        me.vertices.add(len(first))
        me.vertices.foreach_set("co", V[first].astype(np.float32).ravel())
        me.loops.add(G.size)
        me.loops.foreach_set("vertex_index", G.ravel().astype(np.int32))
        me.polygons.add(len(G))
        me.polygons.foreach_set("loop_start", np.arange(0, G.size, 3, dtype=np.int32))
        me.polygons.foreach_set("material_index", MI)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[F.ravel()].astype(np.float32).ravel())
        me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.column_stack([C[first], np.ones(len(first))]).astype(np.float32).ravel())
        me.attributes.new("occ", "FLOAT", "POINT").data.foreach_set("value", A[first, 0].astype(np.float32))
        me.attributes.new("wear", "FLOAT", "FACE").data.foreach_set("value", A[F[:, 0], 1].astype(np.float32))
        me.polygons.foreach_set("use_smooth", ~flat)
        for m in mats:
            me.materials.append(m)
        me.validate(clean_customdata=False)
        me.update(calc_edges=True)
        if not flat.all():
            me.set_sharp_from_angle(angle=math.radians(50))
        ob = bpy.data.objects.new(name + "/" + o["name"], me)
        coll.objects.link(ob)
        ob.matrix_world = Matrix(np.array(o["matrix"]).reshape(4, 4).T.tolist())
        out[o["name"]] = ob
    return out


def put(src, coll, M, name):
    """按矩阵摆一份（共用网格数据）。"""
    ob = bpy.data.objects.new(name, src.data)
    bpy.data.collections[coll].objects.link(ob)
    ob.matrix_world = M @ src.matrix_world
    return ob


def at(x, y, z, yaw=0.0, s=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s, 4)


def ribbon(site, ground):
    """土路：贴地的窄带，边缘参差。"""
    sc, sb = load_tex("TEX_M4_Stone_col.jpg"), load_tex("TEX_M4_Stone_brk.jpg", True)
    mat, rng, g = K.mat_paint("MAT_M4_Path", sc, sb, 5.0), np.random.default_rng(5), K.Geo()
    tint = K.tint_of("#B08A58", K.mean_hex(sc))
    for path in site["paths"]:
        P = np.array(path["p"], float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s = np.arange(0, t[-1], 0.7)
        c = np.stack([np.interp(s, t, P[:, 0]), np.interp(s, t, P[:, 1])], 1)
        for _ in range(6):
            c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
        d = K.unit(np.gradient(c, axis=0))
        nrm, V, off = np.stack([-d[:, 1], d[:, 0]], 1), [], np.linspace(-0.5, 0.5, 5)
        for k in off:
            q = c + nrm * (k * path["w"] * (1 + (rng.normal(0, 0.10, (len(c), 1)) if abs(k) > 0.4 else 0)))
            z, _ = ground.many(q)
            V.append(np.column_stack([q, z + 0.035 * (1 - (2 * abs(k)) ** 4) + 0.012]))
        V, n = np.concatenate(V), len(c)
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(4) for i in range(n - 1)]
        uv = np.concatenate([V[list(f)][:, :2] for f in F])
        F = [f[::-1] for f in F] if np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][3]] - V[F[0][0]])[2] < 0 else F
        g.add(K.Piece(V, F, None, uv), tint, smooth=True)
    return g.to_object("M4_Paths", "WB_M4", [mat])


def main():
    args = K.argv()
    if os.path.exists(OUT) and "--force" not in args:
        raise SystemExit("已存在：%s（要重做请加 --force）" % OUT)
    assert os.path.basename(bpy.data.filepath).startswith("风过青湾_v002"), "请用 v002 打开后再运行"
    site = json.load(open(os.path.join(WEB, "roam", "site.json"), encoding="utf-8"))
    for c in ("WB_M4", "WB_M4_Library"):
        K.ensure_coll(c)
    ground, done, missing = K.Ground([o.name for o in bpy.data.objects if o.name.startswith("TER_Core")]), {}, []

    def lib(name):
        if name not in done:
            try:
                done[name] = read_pack(name)
            except FileNotFoundError:
                missing.append(name)
                done[name] = {}
        return done[name]

    for b in site["buildings"] + [dict(site["bridge"], z=site["bridge"]["water"])]:
        for n, ob in lib(b["pack"]).items():
            put(ob, "WB_M4", at(b["x"], b["y"], b["z"], b["yaw"]), "M4_%s_%s" % (b["pack"], n))
    ribbon(site, ground)
    trees(site, lib, ground)
    forest(lib)
    meadow(site, ground)
    props(lib, ground)
    flock(site, lib, ground)
    used = {o.data for o in bpy.data.collections["WB_M4"].all_objects} | {o.data for c in bpy.data.collections if c.name.startswith("PROTO_M4_") for o in c.objects}
    for o in [o for o in bpy.data.collections["WB_M4_Library"].all_objects if o.data not in used]:      # 没用到的精度级别、骨架件不留，免得文件翻倍
        bpy.data.objects.remove(o)
    for me in [m for m in bpy.data.meshes if m.users == 0]:
        bpy.data.meshes.remove(me)
    lc = K.V2._layer_coll(bpy.context.view_layer.layer_collection, "WB_M4_Library")
    lc.exclude = True
    sc = bpy.context.scene
    for k, c in site["cams"].items():
        cam = K.camera("CAM_M4_" + k, c["eye"], c["look"])
        cam.data.lens = 18 / math.tan(math.radians(c["fov"]) / 2) / (16 / 9)
    sc.camera = bpy.data.objects["CAM_M4_hero"]
    print("缺少资产包：", missing or "无", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=False)
    print("已存 %s，%.1f MB" % (OUT, os.path.getsize(OUT) / 1e6), flush=True)
    if "--shots" in args:
        d = args[args.index("--shots") + 1]
        for k in site["cams"]:
            K.shoot(os.path.join(d, "v004_%s.png" % k), cam="CAM_M4_" + k, res=(1600, 900), samples=24)


# ============================================================================ 叶卡片与花卡片
def load_tex(file, data=False):
    im = bpy.data.images.get(file) or bpy.data.images.load(os.path.join(WEB, "assets", "m4", "tex", file))
    im.name = file
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    im.filepath = bpy.path.relpath(im.filepath_from_user(), start=BASE)        # 只引用，不打包：和网页用同一份贴图
    return im


def cutout(name, image, tones, channel, vary=None, cut=0.5):
    """平涂的镂空卡片：明暗由顶点法线（叶团、花云的朝向）决定，分成几档色块；形状取自贴图的某个通道。"""
    m, nt = K.B.new_mat(name)
    uv = nt.node("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
    im = nt.node("ShaderNodeTexImage", image=image, interpolation="Linear")
    nt.link(uv, im.inputs["Vector"])
    sep = nt.node("ShaderNodeSeparateColor")
    nt.link(im.outputs["Color"], sep.inputs[0])
    raw = nt.math("SUBTRACT", K.raw_light(nt), nt.math("MULTIPLY", K.attr(nt, "occ"), 0.45))
    if vary is not None:
        v = nt.node("ShaderNodeTexImage", image=vary, interpolation="Linear")
        nt.link(uv, v.inputs["Vector"])
        raw = nt.math("ADD", raw, nt.math("MULTIPLY", nt.math("SUBTRACT", K.red(nt, v.outputs["Color"]), 0.5), 0.45))
    col = nt.ramp(nt.math("DIVIDE", raw, 1.3), [q for k, (at, c) in enumerate(tones) for q in ([(at, c)] if k == 0 else [(at - 0.015, tones[k - 1][1]), (at + 0.015, c)])])
    em = nt.node("ShaderNodeEmission")
    nt.put(em.inputs["Color"], nt.haze(col))
    mix = nt.node("ShaderNodeMixShader")
    nt.link(nt.math("GREATER_THAN", sep.outputs[channel], cut), mix.inputs[0])
    nt.link(nt.node("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    nt.link(em.outputs[0], mix.inputs[2])
    nt.link(mix.outputs[0], nt.node("ShaderNodeOutputMaterial").inputs["Surface"])
    m.surface_render_method = "DITHERED"
    return m


def cards(name, coll, C, T, B, half, uv, N, occ, mat):
    """n 张卡片：中心 C、两根轴 T/B、半宽高 half(n,2)、贴图格 uv(n,4)、法线 N。"""
    n, q = len(C), np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
    V = C[:, None] + T[:, None] * (q[None, :, :1] * half[:, None, :1]) + B[:, None] * (q[None, :, 1:] * half[:, None, 1:])
    U = np.stack([np.where(q[None, :, 0] < 0, uv[:, None, 0], uv[:, None, 2]), np.where(q[None, :, 1] < 0, uv[:, None, 1], uv[:, None, 3])], -1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n * 4)
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(n * 4)
    me.loops.foreach_set("vertex_index", np.arange(n * 4, dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4, dtype=np.int32))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(np.float32).ravel())
    me.attributes.new("occ", "FLOAT", "POINT").data.foreach_set("value", np.repeat(occ, 4).astype(np.float32))
    me.materials.append(mat)
    me.validate(clean_customdata=False)
    me.update(calc_edges=True)
    me.normals_split_custom_set_from_vertices(np.repeat(K.unit(N), 4, 0).tolist())
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def trees(site, lib, ground):
    """樱花：树干来自资产包，花冠由网页用的花簇数据还原。位置取网页里实际摆出来的矩阵。"""
    sak = lib("sakura")
    d = json.load(open(os.path.join(WEB, "assets", "m4", "sakura_bloom.json"), encoding="utf-8"))
    raw = np.fromfile(os.path.join(WEB, "assets", "m4", d["bin"]), np.uint8)
    mat = cutout("MAT_M4_SakuraBloom", load_tex("TEX_M4_Sakura_Bloom_msk.png", True), [(0.0, "#A9709B"), (0.36, "#CC90B4"), (0.52, "#F5BFD0"), (0.78, "#FFEAEE")], 0, vary=load_tex("TEX_M4_Sakura_Bloom_col.jpg"))
    coll, protos = bpy.data.collections["AST_M4_sakura"], {}
    for k in d["kinds"]:
        b = raw[k["offset"]:k["offset"] + k["count"] * d["stride"]].reshape(-1, d["stride"])
        f, i8 = b[:, :16].copy().view(np.float32), b[:, 16:24].view(np.int8) / 127.0
        F, roll = K.unit(i8[:, 4:7]), i8[:, 3] * math.pi
        up = np.where(np.abs(F[:, 2:3]) < 0.8, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]])
        t0 = K.unit(np.cross(up, F))
        b0 = np.cross(F, t0)
        c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
        cell = b[:, 24].astype(int)
        u, v = (cell % 4) * 0.25, (cell // 4) * 0.25
        ob = cards("sakura/BLOOM_%d" % k["kind"], coll, f[:, :3], t0 * c + b0 * s, b0 * c - t0 * s, np.repeat(f[:, 3:4] / 2, 2, 1), np.stack([u, v, u + 0.25, v + 0.25], 1), i8[:, :3], b[:, 25] / 255.0, mat)
        protos[k["kind"]] = [sak["WOOD_%d_L0" % k["kind"]], ob]
    for i, (kind, m) in enumerate(PLACED["sakura"]):
        for ob in protos[kind]:
            put(ob, "WB_M4", Matrix(np.array(m).reshape(4, 4).T.tolist()), "M4_Sakura_%02d_%s" % (i, ob.name.split("/")[-1]))


def forest(lib):
    """树林：两千多棵用点实例化，枝叶取中景那一级；近处要更细可把原型换成 _leaf0。"""
    pal = {"needle": ["#17342F", "#214A3F", "#37694A", "#6F9A4F"], "broad": ["#2A4C36", "#366945", "#578A3B", "#A6C84F"], "light": ["#2A4A2E", "#3C6E3E", "#6C9C3C", "#B9D257"]}
    group = lambda k: "needle" if k in ("spruce", "spruce2", "pine", "larch") else "light" if k in ("poplar", "birch", "leaner", "fern", "broadgrass") else "broad"
    sdf, idm = load_tex("TEX_M4_Woods_Leaf_sdf.png", True), load_tex("TEX_M4_Woods_Leaf_id.png", True)
    mats = {g: cutout("MAT_M4_Leaf_" + g, sdf, [(0.0, c[0]), (0.34, c[1]), (0.52, c[2]), (0.76, c[3])], 0, vary=idm) for g, c in pal.items()}
    woods, by = lib("woods"), {}
    for p in PLACED["plants"]:
        by.setdefault(p[0], []).append(p[1:])
    for kind, rows in sorted(by.items()):
        a = np.array(rows)
        for part in ("_wood", "_leaf1"):
            ob = woods.get(kind + part) or woods.get(kind + "_leaf0" if "leaf" in part else kind + "_wood")
            if ob is None:
                continue
            if "leaf" in part:
                ob.data.materials.clear()
                ob.data.materials.append(mats[group(kind)])
            c = K.ensure_coll("PROTO_M4_%s%s" % (kind, part), "WB_M4_Library")
            if ob.name not in c.objects:
                c.objects.link(ob)
            K.scatter("M4_Woods_%s%s" % (kind, part), "WB_M4", c, a[:, :3], np.zeros(len(a), int), np.column_stack([np.zeros((len(a), 2)), a[:, 4]]), a[:, 3])


def props(lib, ground):
    """小件：主件按网页里的矩阵摆，附属件（桶、钟、门扇、布……）跟着主件走。"""
    objs = lib("props")
    doc = json.load(open(os.path.join(WEB, "assets", "m4", "props.json"), encoding="utf-8"))
    kids = {}
    for o in doc["objects"]:
        if o["props"].get("of"):
            kids.setdefault(o["props"]["of"], []).append(o["name"])
    for i, (name, m) in enumerate(PLACED["props"]):
        M = Matrix(np.array(m).reshape(4, 4).T.tolist())
        for n in [name] + kids.get(name, []):
            put(objs[n], "WB_M4", M, "M4_Prop_%03d_%s" % (i, n))


def meadow(site, ground):
    """主镜头前的实体草：沿用 M2 的草毯、草丛和花。近密远疏，避开路、房子和水；更远的草坡只有地面颜色。"""
    rng, c = np.random.default_rng(44), site["cams"]["hero"]
    eye, look = np.array(c["eye"][:2]), np.array(c["look"][:2])
    a0 = math.atan2(*(look - eye)[::-1])
    segs = [(np.array(p["p"][i], float), np.array(p["p"][i + 1], float), p["w"]) for p in site["paths"] for i in range(len(p["p"]) - 1)]

    def ring(r0, r1, density, size, coll, idx, name):
        n = int(math.radians(130) / 2 * (r1 * r1 - r0 * r0) * density)
        r, a = np.sqrt(rng.uniform(r0 * r0, r1 * r1, n)), a0 + rng.uniform(-math.radians(65), math.radians(65), n)
        xy = eye + np.stack([r * np.cos(a), r * np.sin(a)], 1)
        ok = np.ones(n, bool)
        for p, q, w in segs:
            d = q - p
            t = np.clip(((xy - p) @ d) / (d @ d), 0, 1)
            ok &= np.linalg.norm(xy - p - t[:, None] * d, axis=1) > w / 2 + 0.25
        for b in site["buildings"]:
            ok &= np.hypot(xy[:, 0] - b["x"], xy[:, 1] - b["y"]) > max(b["w"], b["d"]) * 0.62
        xy = xy[ok]
        z, nrm = ground.many(xy)
        good = (z > SITE_WATER(xy)) & (nrm[:, 2] > 0.7)
        xy, z, nrm, m = xy[good], z[good], nrm[good], int(good.sum())
        K.scatter(name, "WB_M4", coll, np.column_stack([xy, z]), rng.choice(idx, m), K.stand(nrm, 0.67 + rng.normal(0, 0.5, m)), rng.uniform(*size, m), tint=rng.uniform(0.92, 1.08, (m, 1)) * np.ones((m, 3)), shadow=False)

    C, D = "WB_ProtoMeadow_Carpet", "WB_ProtoMeadow_Clump"
    order = sorted(o.name for o in bpy.data.collections[D].objects)
    pick = lambda k: [i for i, n in enumerate(order) if k in n]
    ring(0.6, 13, 26, (0.9, 1.6), C, range(6), "M4_Grass_near")
    ring(13, 42, 5.5, (1.8, 3.0), C, range(6), "M4_Grass_mid")
    ring(42, 115, 0.9, (4.0, 6.5), C, range(6), "M4_Grass_far")
    ring(2, 40, 0.35, (0.8, 1.3), D, pick("Blade") + pick("Fine"), "M4_Tufts")
    ring(3, 60, 0.7, (0.8, 1.25), D, pick("Flower"), "M4_Flowers")


def SITE_WATER(xy):
    """水面高度（没有水的地方为很低的值）。"""
    S = K.load("m4_site")
    return S.water(xy[:, 0], xy[:, 1])


def flock(site, lib, ground):
    """羊群、牧羊人、牧羊犬：站姿。"""
    objs = {**lib("sheep"), **lib("shepherd"), **lib("critters")}
    for i, (name, x, y, z, s, yaw) in enumerate(PLACED["animals"]):
        put(objs[name], "WB_M4", at(x, y, z, yaw + math.pi / 2, s), "M4_Animal_%02d_%s" % (i, name))


PLACED = json.load(open(os.path.join(HERE, "m4_placed.json"), encoding="utf-8"))      # 网页里实际摆出来的位置（由漫游页导出）

if __name__ == "__main__":
    main()
