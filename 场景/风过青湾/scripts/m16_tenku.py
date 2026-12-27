"""《风过青湾》M16 天空の鳥居：河口浅間神社の富士山遥拝所（tenku、tenku_far）。

    Blender -b -t 3 --factory-startup --python-exit-code 1 --python m16_tenku.py -- tenku tenku_far
    M16_SHOT=<目录> 出检查图；M16_VIEWS=photo,eye 只出几张；M16_DRAFT=1 不烘遮蔽、不导出，只看形；M16_PART=torii,ground 只建几块（不导出）。

场地坐标：原点在场地中心、z=0 是压平的地面，−Y 是游客来的方向，+Y 正对富士山（山顶仰角约 9°）。
朱漆、旧木、石灯笼、绳、纸垂这些件借 m13_shrines（SR），地面、草、石头、木牌、圆木栏借 m13_waters（WT）；两套材质各管各的物体，都进同一个包。
本文件开头的公用件（setup / blades / rope_line / black_sign / pillar / world / shots / finish）m16_komitake.py 也用。

【查到的】遥拜所 2019 年整备，俗称“天空の鳥居”，离神社本殿直线约 300 m，走山路约 30 分钟（tabi-mag.jp/yn0414、skyticket.jp/guide/467085 的检索摘要）。鸟居尺寸没查到。
【按照片估】鸟居总高 4.6 m、柱脚中距 3.24 m、笠木长 4.15 m、贯心高 3.5 m、每米内倾 11.5 cm：两张正面照的比例（高 : 柱距 : 笠木 = 1.42 : 1 : 1.28），再用照片里约 1.72 m 的人定大小，误差约一成。
【推测】小屋、长凳平台、小祠和石狐的样子和位置；照片只看得到局部。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True


def load(name):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, S + "/" + name + ".py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


SR = load("m13_shrines")
WT = load("m13_waters")
K, PG, X, BA = SR.K, SR.PG, SR.X, WT.BA

import bpy
import numpy as np

pi, cos, sin, TAU = math.pi, math.cos, math.sin, 2 * math.pi
arr, mix, rgb, pick, unit, ss, nz = SR.arr, SR.mix, SR.rgb, SR.pick, K.unit, BA.ss, BA.nz
SHOT, DRAFT = os.environ.get("M16_SHOT", ""), bool(os.environ.get("M16_DRAFT"))
PART = [p for p in os.environ.get("M16_PART", "").split(",") if p]
UP = arr(0, 0, 1)
SIDES = (-1, 1)
COLL = None


# ============================================================================ 公用：开场、收尾
def setup(name):
    """空台子 + 两套材质，返回新集合。"""
    global COLL
    if SR.M is None:
        K.stage(floor=None)
        SR.M = SR.PG.M = SR.SH.M = SR.Mats()
        WT.use_mats()
        for m in SR.M.list:                                                          # 网页只画正面，检查图也照办
            m.use_backface_culling = json.loads(m["wb_web"]).get("side") != "double"
        if SHOT:
            leaf_stage()
    COLL = SR.COLL = K.ensure_coll("AST_M16_" + name)
    SR.FAR = False
    return COLL


def leaf_stage():
    """草叶的背面网页里照正面受光；Blender 会把法线翻过去、画成黑的，检查图里改成一律朝上受光。不影响导出。"""
    m = WT.T.M.list[WT.T.M.idx["plant"]]
    nt = K.B.NT(m.node_tree)
    for n in list(m.node_tree.nodes):
        if n.type != "OUTPUT_MATERIAL":
            m.node_tree.nodes.remove(n)
    c = K.attr(nt, "col", "Color")
    nt.emit(nt.haze(nt.mix(nt.smooth(K.raw_light(nt, up=True), .42, 1.30), K.V2._shade(nt, c), c), 11000.0))


_LINE = {}


def line(a, text, c, h, col="#2B2624", y=0.0, mat="tone", bold=.008):
    """横写的一行字：整行一起排，圆黑体，薄片贴在当前局部系的 y 处，朝 −Y。c =（中心 x, 中心 z），h 是字的全高。"""
    if text not in _LINE:
        import glob
        if "font" not in _LINE:
            _LINE["font"] = bpy.data.fonts.load(glob.glob("/System/Library/Fonts/*ProN W4.ttc")[0])
        cu = bpy.data.curves.new("TMP_line", "FONT")
        cu.body, cu.font, cu.resolution_u, cu.offset, cu.align_x = text, _LINE["font"], 1 if ord(text[0]) > 0x2E80 else 2, bold, "CENTER"
        ob = bpy.data.objects.new("TMP_line", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        V = np.array([v.co[:2] for v in me.vertices])
        _LINE[text] = (V - [(V[:, 0].min() + V[:, 0].max()) / 2, .33], [tuple(q.vertices) for q in me.polygons])
        ev.to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
    V, F = _LINE[text]
    P = np.column_stack([c[0] + V[:, 0] * h, np.full(len(V), y), c[1] + V[:, 1] * h])
    F = [f if np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])[1] < 0 else f[::-1] for f in F]
    a.put(K.Piece(P, F).box_uv(), mat, col, 0, occ=0)
    return float(np.ptp(V[:, 0])) * h


def put(A, name, others=(), occ=.9, strength=.85, **props):
    """SR 装配器收尾：草稿不烘遮蔽。"""
    if not A.g.n:
        return None
    if DRAFT:
        ob = A.g.to_object(name, COLL, SR.M.list, sharp=34)
        bpy.context.view_layer.update()
    else:
        ob = A.put(name, others, occ, strength)
    for k, v in props.items():
        ob[k] = v
    return ob


def close(a, others=(), occ=.9, **props):
    """WT 装配器收尾。"""
    if not a.V:
        return None
    ob = a.close(COLL, 0 if DRAFT else occ, others)
    for k, v in props.items():
        ob[k] = v
    return ob


def tidy_names():
    """没用到的材质槽不导出；坏点拦下。"""
    for o in COLL.objects:
        if o.type == "MESH":
            q = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", q)
            if not np.isfinite(q).all():
                raise SystemExit("%s 有坏点" % o.name)


def finish(n, limit=5e6):
    """导出、去重、报数。"""
    tidy_names()
    obs = [o for o in COLL.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_"))]
    print("【%s】建成 %d 三角，%d 个物体" % (n, sum(K.tris_of(o) for o in obs), len(obs)), flush=True)
    if PART or DRAFT:
        return
    out = X.OUT
    if os.environ.get("M16_OUT"):
        X.OUT = os.environ["M16_OUT"]
        os.makedirs(X.OUT, exist_ok=True)
    X.export(n, COLL, X.OUT)
    st = SR.dedupe(n)
    X.OUT = out
    print("【%s】三角 %d，bin %d 字节" % (n, st["tris"], st["bytes"]), flush=True)
    if st["bytes"] >= limit:
        raise SystemExit("%s 超限" % n)


# ============================================================================ 公用：检查图里的真实地形
def world(n):
    """把开发用的地图（6 米一格）搬到场地坐标：近处照原样，远处抽稀，湖面按水位铺平；只在检查图里，不导出。"""
    G = os.environ.get("M16_MAP", "/private/tmp/claude-503/s/209260745629/scratchpad/fuji1")
    if not os.path.exists(G + "/fuji.json"):
        return
    F = load("m5_fuji")
    D = json.load(open(G + "/fuji.json", encoding="utf-8"))
    H = np.fromfile(G + "/fuji-height.bin", "<u2").reshape(F.N, F.N) / 65535 * (D["zmax"] - D["zmin"]) + D["zmin"]
    s = D["sights"][n.replace("_far", "")]
    c = bpy.context.scene.collection
    mt = PG.mat_vcol("MAT_STAGE_World")
    red = n.startswith("komitake")

    def patch(name, R, st, hole, dz):
        g = np.arange(-R, R + 1, st, float)
        U, V = np.meshgrid(g, g)
        P = F.spot(s, U, V)
        z = F.height_at(H, P[..., 0], P[..., 1])
        zs = z / D.get("zs", 1 / 3.6) if False else z * 3.6
        col = np.zeros((*z.shape, 3))
        n1 = K.perlin(P[..., 0] / 90, P[..., 1] / 90, 5)
        a, b = rgb("#6E9A45") if not red else rgb("#8A6A58"), rgb("#4E7A3C") if not red else rgb("#6F5548")
        k = np.clip(.5 + n1, 0, 1)[..., None]
        col[:] = a * k + b * (1 - k)
        k = np.clip((zs - 1900) / 500, 0, 1)[..., None]
        col = col * (1 - k) + rgb("#7D5F55") * k
        k = np.clip((zs + 500 * n1 - 2700) / 350, 0, 1)[..., None]
        col = col * (1 - k) + rgb("#F2F4F8") * k
        for l in D["lakes"]:
            low = z < l["level"] + .3
            if "ring" in l or "p" in l:
                pass
            m = low & (np.abs(z - l["level"]) < 14) & (l["level"] > 60)
            if "box" in l:
                m &= (P[..., 0] > l["box"][0]) & (P[..., 0] < l["box"][1]) & (P[..., 1] > l["box"][2]) & (P[..., 1] < l["box"][3])
            col[m] = rgb("#7FA6C4")
        keep = np.maximum(np.abs((U[:-1, :-1] + U[1:, 1:]) / 2), np.abs((V[:-1, :-1] + V[1:, 1:]) / 2)) > hole
        m = len(g)
        i = np.arange(m * m).reshape(m, m)
        q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[keep]
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.stack([U.ravel(), V.ravel(), z.ravel() - s["z"] + dz], 1).tolist(), [], q.tolist())
        ca = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        ca.data.foreach_set("color", np.column_stack([K.to_lin(np.clip(col.reshape(-1, 3), 0, 1)), np.ones(m * m)]).astype(np.float32).ravel())
        me.materials.append(mt)
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        c.objects.link(bpy.data.objects.new(name, me))
    patch("STAGE_Near", 150, 3, -1, 0)
    patch("STAGE_Mid", 900, 12, 149, -.2)
    patch("STAGE_Far", 7200, 60, 890, -1)


def stand():
    """MARK_tree、MARK_folk 的替身，看位置和比例用。"""
    a = WT.Asm("STAGE_stand", 9)
    cols = dict(larch="#8C8A4E", spruce="#46704A", sakura="#EFC3CF", oak="#6C9A42", birch="#94B457", linden="#7FA24C")
    for m in [o for o in COLL.objects if o.name.startswith("MARK_")]:
        x, y, z = m.location
        if m.name.startswith("MARK_tree"):
            h, kind = m["h"], m["kind"]
            a.put(K.tube([(x, y, z - .3), (x, y, z + h * .94)], [.012 * h + .06, .02], 7), "bark", "#6E5A4A", 0, smooth=True)
            if kind in ("spruce", "larch"):
                for t in np.linspace(.26, .9, 7 if kind == "spruce" else 5):
                    a.put(K.lathe([(h * (.20 if kind == "spruce" else .22) * (1.05 - t), h * (t - .05)), (.02, h * (t + .08))], 9).move(x, y, z), "plant", cols[kind], .08, smooth=True)
            else:
                for i in range(6):
                    q = i * 2.4
                    BA.puff(a, (x + .17 * h * cos(q) * (i > 0), y + .17 * h * sin(q) * (i > 0), z + h * (.62 + .05 * (i % 3))), (h * .20, h * .20, h * .16), cols.get(kind, "#6C9A42"), 9, 3, .1)
        elif m.name.startswith("MARK_folk"):
            c = ["#E9E2D2", "#5F87A8", "#C98A52", "#4A5A6A"][int(a.rng.integers(4))]
            a.put(K.lathe([(.16, 0), (.18, .5), (.17, .9), (.23, 1.30), (.09, 1.42), (.06, 1.46)], 8).move(x, y, z), "tone", c, 0, smooth=True)
            a.put(K.lathe([(.01, 1.42), (.10, 1.50), (.115, 1.58), (.01, 1.70)], 8).move(x, y, z), "tone", "#4A3A32", 0, smooth=True)
    if a.V:
        a.done(bpy.context.scene.collection, occ=0)


def shots(n, views):
    if not SHOT:
        return
    for ob in COLL.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    world(n)
    if not n.endswith("_far"):
        stand()
    only = [q for q in os.environ.get("M16_VIEWS", "").split(",") if q]
    for v, (eye, look, lens, res) in views.items():
        if not only or v in only:
            K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, v)), eye, look, lens, res, samples=int(os.environ.get("M16_SAMPLES", "10")))
    for o in [o for o in bpy.data.objects if o.name.startswith("STAGE_")]:
        bpy.data.objects.remove(o)


# ============================================================================ 公用小件
def blades(a, P, H, W, C, lean=.35, sway=.05, tall=True, tone=(.62, 1.12)):
    """一批草叶。P (n,3) 根部，H 高，W 宽，C (n,3) 颜色。tall 两节（四边形 + 尖），否则一片一个三角。"""
    g, n = a.rng, len(P)
    if not n:
        return
    P, H, W = np.asarray(P, float), np.broadcast_to(np.asarray(H, float), (n,)), np.broadcast_to(np.asarray(W, float), (n,))
    t = g.uniform(0, TAU, n)
    d = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
    s = np.stack([-d[:, 1], d[:, 0], 0 * t], 1)
    k = (g.uniform(.25, 1.0, n) * lean)[:, None]
    H1, W1 = H[:, None], W[:, None] / 2
    nr = unit(UP * .9 + d * .3)
    if tall:
        V = np.stack([P - s * W1, P + s * W1, P + d * k * H1 * .28 + UP * H1 * .55 + s * W1 * .8, P + d * k * H1 * .28 + UP * H1 * .55 - s * W1 * .8, P + d * k * H1 + UP * H1 * (1 - .35 * k)], 1)
        F = [f for i in range(n) for f in ((5 * i, 5 * i + 1, 5 * i + 2, 5 * i + 3), (5 * i + 3, 5 * i + 2, 5 * i + 4))]
        q, w = arr(tone[0], tone[0], (tone[0] + tone[1]) / 2, (tone[0] + tone[1]) / 2, tone[1]), arr(0, 0, .35, .35, 1)
    else:
        V = np.stack([P - s * W1, P + s * W1, P + d * k * H1 + UP * H1], 1)
        F = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)]
        q, w = arr(tone[0], tone[0], tone[1]), arr(0, 0, 1)
    m = len(q)
    col = np.repeat(np.asarray(C, float), m, 0) * np.tile(q, n)[:, None]
    a.paint(K.Piece(V.reshape(-1, 3), F, None, np.zeros((sum(map(len, F)), 2))), col, "plant", nrm=np.repeat(nr, m, 0), sway=np.tile(w, n) * np.repeat(sway * H / .4, m), occ=.4)


HAY = ["#CDB37C", "#BFA469", "#D9C28F", "#A9905C", "#B99C62"]
OLIVE = ["#8D9A50", "#9FA65C", "#7B8A45", "#A8AC68"]


def shades(g, pal, n, k=.07):
    c = np.array([rgb(q) for q in pal])
    return c[g.integers(0, len(c), n)] * g.normal(1, k, (n, 1))


def stake(A, rng, x, y, z, h, r=.045, lean=(0, 0), col=("#6E5C4C", "#7A6654", "#5F4F43"), n=7):
    """插在地里的圆木桩，顶上削平，沾泥的一截发暗。"""
    P = [(x, y, z - .35), (x + lean[0] * .3, y + lean[1] * .3, z + h * .3), (x + lean[0], y + lean[1], z + h)]
    p = K.tube(P, [r * 1.05, r, r * .94], n, rng, .03)
    c = pick(rng, list(col), .06)
    A.paint(p, np.repeat(np.stack([mix(c, "#4E4036", .6), c, mix(c, "#A8937C", .25)]), n, 0), "wood", False)
    return arr(x + lean[0], y + lean[1], z + h)


def cord(A, rng, p0, p1, sag=.08, r=.011, col="#EFE9DA", n=9, tags=(), s=1.0, mat="cloth"):
    """细绳一段：中间垂下去，挂纸垂。tags 是沿绳的位置 0–1。"""
    p0, p1 = arr(*p0), arr(*p1)
    f = lambda t: p0 + (p1 - p0) * t - UP * 4 * sag * t * (1 - t)
    A.add(K.tube([f(t) for t in np.linspace(0, 1, n)], r, 5, caps=False), pick(rng, col, .02), mat, True)
    yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for t in tags:
        with A.at(tuple(f(t)), yaw=yaw + rng.normal(0, .25)):
            SR.PG.shide(A, rng, arr(.02, 0, -.005), s * rng.uniform(.9, 1.1))
    return f


def black_sign(a, x, y, z, rows, yaw=0.0, h=1.02, w=.62, hh=.30, board="#26231F", ink="#EDE7D8", size=.062, post="#2C2722", tilt=-.08):
    """黑漆小告示牌：一根黑桩、一块黑板、几行白字。rows=[(字, 相对字号)]，横排。"""
    with a.at((x, y, z), yaw=yaw):
        PG_ = WT.PG
        PG_.bar(a, a.rng, (0, .03, -.35), (0, .03, h + .02), .055, .055, [post], "wood", up=(0, -1, 0), lite=False)
        with a.at((0, 0, h), R=K.rot(tilt, 0, 0)):
            PG_.bar(a, a.rng, (-w / 2, 0, 0), (w / 2, 0, 0), .024, hh, [board], "wood", bevel=.006, segs=2)
            tot = sum(q for _, q in rows)
            v = hh * .5 * .86
            for t, q in rows:
                e = hh * .86 * q / tot
                line(a, t, (0, v - e / 2), min(size * q * 1.40, e * 1.0, w * .92 / max(1, sum(1 if ord(c) > 0x2E80 else .52 for c in t))), ink, y=-.0200, bold=.016)
                v -= e


def pillar(A, rng, p, h, w, text, col="#EFEBE0", ink="#241F1E", cap="#3B3230", yaw=0.0, base=True, t=None, size=None, mat="white", small=""):
    """竖写的木柱牌：方柱或板柱，顶上一片小盖。"""
    t = t or w
    with A.at(p, yaw=yaw):
        SR.cube(A, rng, (0, 0, h / 2 - .15), (w, t, h + .3), [col], mat, top=.985)
        for s in SIDES:                                                              # 两侧的木筋阴影，免得一整片平
            SR.rods(A, rng, [(s * (w / 2 - .012), .04, s * (w / 2 - .012), h - .02)], -t / 2, .022, .004, mix(rgb(col), "#7A6E5E", .45), mat)
        if cap:
            SR.cube(A, rng, (0, 0, h + .035), (w + .10, t + .10, .06), [cap], "wood", top=.86)
        k = size or min(w * .74, (h - .35) / len(text) * .90)
        SR.text(A, text, k, (0, -t / 2, h - .16 - k * 1.06 * len(text) / 2), ink, .006, gap=1.06)
        if small:
            SR.text(A, small, k * .42, (0, -t / 2, .30), ink, .006)
        if base:
            for q in range(6):
                u = q * TAU / 6 + rng.uniform(-.3, .3)
                r = w * .62 + .10
                b = K.stone(rng, rng.uniform(.16, .30), rng.uniform(.14, .22), rng.uniform(.12, .20), n=1, corner=.4, rough=.08, cuts=1).turn(0, 0, u).move(r * cos(u), max(t, w) * .5 * sin(u) + .10 * sin(u), .03)
                A.add(b.box_uv(rng), pick(rng, ["#7F7A70", "#8C867A", "#6F6A62"], .06), "rock")
        SR.solid(A, "pil%d" % int(rng.integers(1 << 30)), (0, 0, h / 2), (w + .04, t + .04, h))


def drape(p, z, dz=.02, lo=-1e9):
    """顶点贴到地面函数上。"""
    p.V[:, 2] += z(p.V[:, 0], p.V[:, 1]) + dz
    return p


def ribbon(P, w, n=4, step=.35):
    """沿折线的带状网格（平面）：返回 (顶点 (m*(n+1),2), 面, 里程, 横向 -1..1)。w 是宽或每点的宽。"""
    Q = BA.spline_open(np.asarray(P, float), step)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = unit(np.gradient(Q, axis=0))
    o = np.stack([-t[:, 1], t[:, 0]], 1)
    ww = np.interp(s / s[-1], np.linspace(0, 1, len(w)), w) if np.ndim(w) else np.full(len(Q), float(w))
    u = np.linspace(-1, 1, n + 1)
    V = (Q[:, None] + o[:, None] * u[None, :, None] * ww[:, None, None] / 2).reshape(-1, 2)
    F = [(i * (n + 1) + j + 1, i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1) for i in range(len(Q) - 1) for j in range(n)]
    return V, F, np.repeat(s, n + 1), np.tile(u, len(Q)), Q, o, ww


# ============================================================================ 鸟居
def sky_torii(A, rng, H=4.6, col=("#9E3630", "#94302B", "#A63C34"), n=14, detail=1.0, wrap=.215):
    """照片里那座：细腿、内倾很大，黑色根卷包到大腿高，笠木几乎平、两头微翘斜切，贯和笠木一样长，楔是两块长木骑在贯上。原点两柱正中地面。尺寸按 H=4.6 写，整体缩放。"""
    k = H / 4.6
    with A.at((0, 0, 0), R=np.eye(3) * k):
        x0, lean, zt, r = 1.62, .115, 4.27, .132
        c0 = list(col)
        zs = np.r_[-.4, 0, wrap * 4.6, wrap * 4.6 + .02, 1.35, 1.8, 2.3, 2.8, 3.3, 3.8, zt] if n > 8 else np.r_[-.4, 0, wrap * 4.6, 2.4, zt]
        for s in SIDES:
            P = np.stack([s * (x0 - lean * zs), 0 * zs, zs], 1)
            p = K.tube(P, np.interp(zs, [0, zt], [r, r * .90]), n, rng, .006, caps=False)
            c = np.repeat(np.stack([pick(rng, c0, .02) for _ in zs]), n, 0)
            f = nz(p.V[:, 0] * 3 + p.V[:, 1] * 5, p.V[:, 2], 1.3, 61 + (s > 0))
            c = mix(c, "#C98472", np.clip(.55 * (f - .12) * 2, 0, .45))                       # 晒褪的一块块
            c = mix(c, "#6E2620", np.clip(-1.3 * (f + .10), 0, .5))
            A.paint(p, c, "lacquer", True)
            zw = np.r_[-.4, 0, .28, .62, wrap * 4.6 - .03, wrap * 4.6]                         # 根卷：黑漆铁皮，脚下溅泥
            q = K.tube(np.stack([s * (x0 - lean * zw), 0 * zw, zw], 1), r * arr(1.10, 1.10, 1.085, 1.08, 1.08, 1.02), n, rng, .004, caps=False)
            g = np.repeat(np.stack([mix(rgb("#332C2C"), "#7A6A58", t) for t in (.7, .62, .30, .08, 0, .05)]), n, 0) * (1 + .10 * nz(q.V[:, 0] * 6, q.V[:, 2] * 3, 1.0, 63))[:, None]
            A.paint(q, g, "iron", True)
            if n > 8:
                for z in (wrap * 4.6 - .045, .10):                                           # 箍和铆钉
                    x = s * (x0 - lean * z)
                    A.add(K.lathe([(r * 1.10, -.018), (r * 1.13, -.016), (r * 1.13, .016), (r * 1.09, .018)], n).move(x, 0, z), "#3F3836", "iron", True)
                    for i in range(6):
                        a = i * TAU / 6 + .3
                        A.add(K.lathe([(.011, 0), (.007, .008), (.001, .010)], 5).turn(K.frame(arr(cos(a), sin(a), 0)) @ K.rot(0, pi / 2, 0)).move(x + r * 1.13 * cos(a), r * 1.13 * sin(a), z), "#5A504A", "iron")
        zn = 3.52
        SR.beam(A, rng, (-2.04, 0, zn), (2.04, 0, zn), .115, .175, c0, lite=False)
        for s in SIDES:
            x = s * (x0 - lean * zn)
            for e, L in ((-1, .30), (1, .30)):                                               # 楔：柱子两边各一块，外低里高
                a, b = (x + e * r * .80, 0, zn + .118), (x + e * (r * .80 + L), 0, zn + .102)
                SR.beam(A, rng, a, b, .150, .085, ["#8E3027", "#9A372B"], lite=False)
            for e in SIDES:                                                                  # 贯的端头：漆掉了露出木茬
                pass
            A.add(K.Piece([(s * 2.043, -.050, zn - .078), (s * 2.043, .050, zn - .078), (s * 2.043, .050, zn + .078), (s * 2.043, -.050, zn + .078)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]).box_uv(rng), "#8B5B47", "wood")
        SR.beam(A, rng, (0, 0, zn + .085), (0, 0, zt + .02), .135, .115, c0, up=(0, -1, 0), lite=False)          # 额束
        SR.lintel(A, rng, 1.99, 4.330, .160, .140, c0, "lacquer", .020, .022, n=14, e=4)
        SR.lintel(A, rng, 2.05, 4.455, .225, .120, c0, "lacquer", .024, .030, n=14, e=4)
        SR.lintel(A, rng, 2.075, 4.532, .270, .036, ["#4A2A27", "#432522"], "lacquer", .026, .012, n=14, e=4)
        if n > 8:                                                                             # 笠木接缝、旧铁钉
            for x in (-.72, .74):
                SR.quad(A, x - .004, x + .004, 4.41, 4.53, -.1185, "#5A1F1A", "lacquer", rng)
            for x in (-1.35, 1.35):
                for y, z in ((-.121, 4.47), (-.086, 4.33)):
                    SR.disc(A, (x, y, z), .014, "#3B302C", 6)


# ============================================================================ 场地
BOX = (-15, 15, -14, 12)
TORII = (0.0, 5.6)
MAT = [(-2.3, -8.6), (-1.7, -6.8), (-.7, -4.7), (-.1, -2.7), (0, -1.0), (0, .55)]                        # 绿毡步道
DECK = (-11.6, -7.6, -4.6, -1.6)                                                        # 长凳平台 x0 x1 y0 y1
HUT = (9.9, -8.3)
SHRINE = (5.4, -6.6)
ROPE = [(-10.4, 9.7), (-9.6, 6.4), (-7.9, 4.1), (-5.0, 2.95), (-2.25, 2.35), (2.25, 2.35), (4.9, 2.95), (7.8, 4.1), (9.5, 6.4), (10.3, 9.7)]
FENCE = [(-13.2, 7.4), (-10.6, 9.9), (-6.0, 10.7), (0, 11.0), (6.0, 10.7), (10.6, 9.9), (13.2, 7.4)]
TF = {}


def fields():
    if TF:
        return TF
    B4 = (-15.2, 15.2, -14.2, 12.2, .12)
    P = BA.spline_open(np.array(MAT, float), .3)

    def lot(Q):
        x, y = Q.T
        return y + 7.5 + .7 * nz(x, y, .30, 201) + .3 * nz(x, y, 1.1, 202) + 1.6 * ss(6.5, 9, -x) - 1.3 * ss(6.4, 8.2, x)

    def soil(Q):
        x, y = Q.T
        d = BA.line_dist(Q, P) - 1.25
        d = np.minimum(d, (np.hypot(x / 1.45, (y - .2)) - 2.35))                            # 站人拍照的一片
        d = np.minimum(d, WT.sdf(Q, WT.rect(DECK[0] - .5, DECK[1] + .9, DECK[2] - .9, DECK[3] + .5)))
        d = np.minimum(d, BA.line_dist(Q, np.array([(DECK[1] + .3, -3.6), (-4.6, -3.4), (-1.0, -3.4)], float)) - .62)
        for s in SIDES:                                                                      # 鸟居柱脚一圈秃地
            d = np.minimum(d, np.hypot(x - s * 1.62, y - TORII[1]) - .55)
        d = np.minimum(d, np.hypot((x - 3.6) / 1.5, y - 7.4) - .7)
        return d + .34 * nz(x, y, .8, 203) + .16 * nz(x, y, 2.3, 204)
    TF["lot"], TF["soil"] = BA.Field(lot, *B4), BA.Field(soil, *B4)
    TF["mat"] = BA.Field(lambda Q: BA.line_dist(Q, P) - .75, *B4)
    return TF


def zt(x, y):
    """场地高：停车场平，往前有草坡起伏，鸟居立在一道小土坎上，四边沉到地形下面。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    f = fields()
    open_ = ss(.2, 2.2, f["lot"](x, y)) * ss(-.2, 1.6, f["mat"](x, y))
    z = .045 + .012 * nz(x, y, .7, 205)
    z = z + open_ * (.07 + .10 * nz(x, y, .17, 206) + .045 * nz(x, y, .55, 207))
    z = z + .27 * np.exp(-((x / 4.4) ** 2 + ((y - 6.3) / 2.3) ** 2)) + .40 * open_ * np.exp(-(((x + 8.6) / 3.0) ** 2 + ((y - 2.6) / 2.4) ** 2)) + .22 * open_ * np.exp(-(((x - 9.0) / 3.0) ** 2 + ((y - 1.0) / 3.4) ** 2))
    dk = ss(.0, 1.0, np.maximum(np.maximum(DECK[0] - x, x - DECK[1]), np.maximum(DECK[2] - y, y - DECK[3])))     # 平台底下压平
    z = .05 + (z - .05) * dk
    e = np.minimum(np.minimum(x + 15, 15 - x), np.minimum(y + 15.3, 12 - y)) + 1.1 * nz(x, y, .24, 208) + .4 * nz(x, y, .8, 209)
    return z - .30 * (1 - ss(.25, 2.4, e)) * ss(-20, -10, z * 0)


def z1(x, y):
    return float(zt(np.float64(x), np.float64(y)))


def t_ground(others):
    a = WT.Asm("GROUND_tenku", 1601)
    f = fields()
    g = a.rng
    lines = [(P, c) for P, c in f["lot"].contour(.0, .75) + f["soil"].contour(.0, .65)]
    ln = []
    for P, c in lines[len(f["lot"].contour(.0, .75)):]:
        ln += BA.runs(P, f["lot"](*P.T) > .25, c)
    lines = lines[:len(f["lot"].contour(.0, .75))] + ln
    pts = np.vstack([BA.jitter_grid(g, -15, 15, -14, 12, .80), BA.jitter_grid(g, -4, 4, 2.5, 9, .55)])
    P2, tris = WT.plate_mesh(WT.rect(-15, 15, -14, 12, 1.2), (), lines, pts, .10)
    S1, lot_, on1, e1 = WT.snap(P2, tris, f["lot"], relax=2)
    S2, soil_, on2, e2 = WT.snap(S1, tris, f["soil"], lock=f["lot"](*S1.T) < .02, rail=on1, relax=2)
    V = np.column_stack([S2, zt(*S2.T)])
    T_ = np.array(tris)
    up = V[T_][:, :, 2].max(1) > -.015                                                     # 沉到地形下面的不要
    lot_, soil_, T_ = lot_[up], soil_[up] & ~lot_[up], T_[up]
    tris = [tuple(int(i) for i in t) for t in T_]

    def grass(V, N):
        x, y, z = V.T
        n1, n2 = nz(x, y, .22, 211), nz(x, y, 1.0, 212)
        c = mix("#7F8F45", "#A39F58", np.clip(.5 + n1, 0, 1))
        c = mix(c, "#B9A468", np.clip(.48 + .9 * n2 + .6 * n1, 0, .88))                      # 枯草成片
        c = mix(c, "#8A7355", .55 * (1 - ss(0, .45, f["soil"](x, y))))
        return mix(c, "#5DA630", .75 * (1 - ss(.3, 2.2, np.minimum(np.minimum(x + 15, 15 - x), np.minimum(y + 14, 12 - y)))))

    def earth(V, N):
        x, y, z = V.T
        c = mix("#8E7556", "#A78C69", np.clip(.5 + nz(x, y, .5, 213) + .3 * nz(x, y, 1.9, 214), 0, 1))
        c = mix(c, "#6E5940", np.clip(1.2 * (nz(x, y, .9, 215) - .15), 0, .5))
        return mix(c, "#A2985E", .45 * ss(-.5, 0, f["soil"](x, y)))

    def lot(V, N):
        x, y, z = V.T
        c = mix("#A39D90", "#BFB9AB", np.clip(.5 + nz(x, y, .4, 216), 0, 1))
        for q in (-10.2, -11.7):                                                           # 车轮压出来的两道
            c = mix(c, "#8C8475", .45 * np.exp(-((y - q - .3 * np.sin(x * .3)) / .28) ** 2))
        c = mix(c, "#8B8262", .55 * ss(-.7, 0, f["lot"](x, y)))
        return mix(c, "#7C8B4C", .55 * (1 - ss(.2, 1.6, np.minimum(np.minimum(x + 15, 15 - x), y + 14))))
    who = lambda c, n: np.where(lot_, "gravel", np.where(soil_, "earth", "grass"))
    WT.lay(a, V, tris, who, {"grass": grass, "earth": earth, "gravel": lot}, occ=.8, steep=())
    WT.strew(a, V, tris, e1, 1602, 130, 120, side=.30, pal=("#A8A294", "#8F897C", "#BAB4A5", "#7F796D"))
    WT.strew(a, V, tris, e2, 1603, 60, 260, side=.22)
    return close(a, others, 1.1, walk=1.2)


def t_grass():
    """枯草：矮的铺满，高的一丛丛长在坡沿、桩脚、屋脚。踩秃的地方和步道上不长。"""
    a = WT.Asm("GRASS_tenku", 1611)
    g, f = a.rng, fields()

    def sow(n, dens):
        Q = np.column_stack([g.uniform(-14.4, 14.4, n * 4), g.uniform(-13.4, 11.6, n * 4)])
        x, y = Q.T
        ok = (f["lot"](x, y) > .10) & (f["soil"](x, y) > .06) & (zt(x, y) > .0)
        ok &= WT.sdf(Q, WT.rect(HUT[0] - 1.5, HUT[0] + 1.5, HUT[1] - 1.9, HUT[1] + 1.9)) > .02
        ok &= np.hypot(x - SHRINE[0], y - SHRINE[1]) > 1.5
        ok &= g.random(len(Q)) < dens(x, y)
        Q = Q[ok][:n]
        return np.column_stack([Q, zt(*Q.T) - .02])
    B = sow(13000, lambda x, y: np.clip(.75 + .9 * nz(x, y, .5, 221), .08, 1))
    n = len(B)
    c = np.where((g.random(n) < .74)[:, None], shades(g, HAY, n), shades(g, OLIVE, n))
    blades(a, B, g.uniform(.10, .30, n), .024, c, .7, .03, False)
    back = lambda x, y: ss(6.6, 9.5, y) * .9 + .8 * ss(.05, .5, nz(x, y, .8, 222)) * ss(1.0, 4.0, y) + .7 * ss(4.0, 8.0, np.abs(x)) * ss(.1, .4, nz(x, y, .7, 223))
    B = sow(1000, lambda x, y: np.clip(back(x, y), 0, 1) * (np.hypot(x / 2.8, (y - 3.8) / 1.8) > 1))
    m = 9                                                                                    # 每丛九根
    R = np.repeat(B, m, 0) + np.column_stack([g.normal(0, .075, (len(B) * m, 2)), np.zeros(len(B) * m)])
    h = np.repeat(g.uniform(.30, .62, len(B)) * (1 + .35 * ss(7, 10, B[:, 1])), m) * g.uniform(.6, 1.1, len(R))
    c = np.where((np.repeat(g.random(len(B)), m) < .80)[:, None], shades(g, HAY, len(R)), shades(g, OLIVE, len(R)))
    blades(a, R, h, .020, c, .55, .05, True)
    return close(a, (), 0)


def t_torii():
    rng = np.random.default_rng(1621)
    A = SR.Asm()
    z = min(z1(-1.62, TORII[1]), z1(1.62, TORII[1]))
    with A.at((TORII[0], TORII[1], z)):
        sky_torii(A, rng)
        for s in SIDES:
            for q in (1.0, 3.0):
                SR.solid(A, "torii%d%d" % (s > 0, q), (s * (1.62 - .115 * q), 0, q + .05), (.30, .30, 2.1))
        SR.solid(A, "torii_n", (0, 0, 3.52), (4.08, .12, .18))
        SR.solid(A, "torii_k", (0, 0, 4.42), (4.2, .28, .32))
    return put(A, "TORII_tenku", occ=.45, strength=.75)


def t_rope():
    """结界：矮木桩拉白绳、挂纸垂，前面两根斜桩牵一道细绿绳；横着的圆木、黑告示牌、赛钱箱。"""
    rng = np.random.default_rng(1631)
    A = SR.Asm()
    top = []
    for i, (x, y) in enumerate(ROPE):
        h = rng.uniform(.88, 1.05)
        top.append(stake(A, rng, x, y, z1(x, y), h, .042, rng.normal(0, .05, 2)))
        if i in (4, 5):                                                                    # 正面两根旁边再绑一根旧竹
            stake(A, rng, x + .10 * (1 if i == 5 else -1), y + .05, z1(x, y), h * .82, .026, rng.normal(0, .05, 2), ("#8C8060", "#9A8D68"))
    tags = {0: (.55,), 1: (.35, .75), 2: (.3, .66), 3: (.22, .60), 4: (.17, .36, .40, .63, .68, .85), 5: (.3, .72), 6: (.35, .7), 7: (.5,), 8: (.45,)}
    for i in range(len(top) - 1):
        cord(A, rng, top[i] - (0, 0, .10), top[i + 1] - (0, 0, .10), .10 + .02 * math.dist(ROPE[i], ROPE[i + 1]), .011, "#EEE8DA", 11, tags[i], 1.0 if i == 4 else .9)
        cord(A, rng, top[i] - (0, 0, .48), top[i + 1] - (0, 0, .48), .07, .005, "#8FA58A", 8, mat="wood")
        for e in (0, 1):                                                                    # 绳结
            A.add(K.lathe([(.050, -.022), (.058, 0), (.050, .022)], 8).move(*(top[i + e] - (0, 0, .10) - arr(0, 0, 0))), "#E6DECB", "cloth", True)
        c = (top[i] + top[i + 1]) / 2
        SR.solid(A, "rope%d" % i, (c[0], c[1], c[2] - .45), (math.dist(ROPE[i], ROPE[i + 1]), .10, 1.0), math.atan2(ROPE[i + 1][1] - ROPE[i][1], ROPE[i + 1][0] - ROPE[i][0]))
    for s, x, y in ((-1, -2.95, 1.05), (1, 2.90, .95)):
        stake(A, rng, x, y, z1(x, y), .74, .040, (-.17 * s, .06))
    B = SR.Asm()
    for (x0, y0), (x1, y1), r in (((-1.75, 1.42), (.42, 1.62), .062), ((.62, 1.66), (1.55, 1.38), .036)):               # 横在地上的圆木
        P = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z1(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) + r * .72) for t in np.linspace(0, 1, 5)]
        p = K.tube(P, r * arr(1.0, .98, 1.03, .96, .90), 9, rng, .05)
        c = mix(np.broadcast_to(rgb("#8A7A68"), (len(p.V), 3)), "#B5A68F", np.clip((p.V[:, 2] - .1) * 6 + .5 * nz(p.V[:, 0] * 4, p.V[:, 1] * 9, 1, 64), 0, .8))
        B.paint(p, c, "wood", True)
    with A.at((1.18, 1.98, z1(1.18, 1.98) + .02), yaw=-.10):                                # 赛钱箱：两根垫木、板箱、斜条
        for x in (-.22, .22):
            SR.beam(A, rng, (x, -.19, .03), (x, .19, .03), .06, .06, PG.TIMBER_OLD, "wood", lite=False)
        SR.cube(A, rng, (0, 0, .27), (.58, .36, .42), ["#7C6049", "#846851"], "wood")
        SR.rods(A, rng, SR.rim4(-.29, .29, .06, .48, .05), -.18, .05, .016, ["#5E4738"], "wood")
        for y in np.linspace(-.14, .14, 5):
            SR.beam(A, rng, (-.27, y, .495), (.27, y, .495), .030, .030, ["#6B5341"], "wood")
        SR.text(A, "賽銭", .13, (0, -.200, .275), "#EFE6D2", .004)
        SR.solid(A, "saisen", (0, 0, .25), (.6, .4, .56))
    a = WT.Asm("ROPE_signs", 1632)
    black_sign(a, -1.62, 2.12, z1(-1.62, 2.12), [("これより先", 1.0), ("立入禁止です", 1.25)], .10, .98)
    black_sign(a, 1.98, 2.22, z1(1.98, 2.22), [("Please do not", 1.0), ("enter beyond", 1.0)], -.12, .90)
    for x, y in ((-1.62, 2.12), (1.98, 2.22)):
        WT.solid(a, COLL, "sign", (x, y, .6), (.5, .12, 1.3))
    b = WT.Asm("STONES_tenku", 1633)
    for x, y, s_ in ((-3.35, 1.55, (.34, .22, .30)), (3.3, 1.75, (.42, .24, .20)), (-.55, 1.02, (.56, .38, .11)), (-4.7, -3.5, (.52, .44, .10)), (-5.35, -3.25, (.46, .50, .10)), (-6.0, -3.45, (.55, .40, .10)), (-6.65, -3.2, (.48, .44, .10)), (-2.2, 3.2, (.5, .4, .3)), (2.9, 4.4, (.6, .42, .34)), (-3.4, 6.7, (.7, .5, .4)), (3.2, 6.2, (.55, .42, .30))):
        WT.stone_at(b, x, y, z1(x, y) - s_[2] * (.35 if s_[2] > .15 else .45), s_, base="#8C8578" if s_[2] < .15 else "#B7AE9D" if x == -3.35 else None, moss=0 if s_[2] < .15 else .2)
    return [put(A, "ROPE_tenku", occ=.4, strength=.7), close(a, (), .5), close(b, (), .5, walk=.8), put(B, "LOGS_tenku", occ=.3, strength=.6, walk=.5)]


def t_path():
    """绿毡步道：一条旧人工草毯，毡边起毛卷起来，两边压着小圆木和木楔；前头铺宽一块站人。"""
    rng = np.random.default_rng(1641)
    A = SR.Asm()
    V, F, s, u, Q, o, ww = ribbon(MAT, [1.45, 1.45, 1.45, 1.5, 1.62, 1.9, 2.3], 6, .28)
    V = V + rng.normal(0, .012, V.shape) * (np.abs(u) > .9)[:, None]
    z = zt(*V.T) + .024 + .010 * (np.abs(u) > .9) * rng.uniform(0, 1.6, len(V))
    c = mix("#8FA548", "#A9B85C", np.clip(.5 + nz(V[:, 0], V[:, 1], .8, 231) + .5 * nz(V[:, 0], V[:, 1], 3.0, 232), 0, 1))
    c = mix(c, "#8C7B55", np.clip(.60 * np.exp(-(u / .45) ** 2) * (.6 + nz(V[:, 0], V[:, 1], 1.5, 233)), 0, .55))                # 中间踩脏
    c = mix(c, "#6B7B3C", .5 * (np.abs(u) > .9))
    p = K.Piece(np.column_stack([V, z]), F, None, None)
    p.uv = np.array([(s[i], u[i]) for f in F for i in f])
    A.paint(p, c, "cloth", True)
    n = len(Q)
    for e in SIDES:                                                                         # 压边的小圆木
        i = 0
        while i < n - 5:
            j = min(i + int(rng.integers(5, 8)), n - 1)
            P = [(Q[k] + o[k] * e * (ww[k] / 2 + .05)) for k in range(i, j + 1)]
            P = [(x, y, z1(x, y) + .035) for x, y in P]
            A.add(K.tube(P[::2] + ([P[-1]] if len(P) % 2 == 0 else []), .034 * rng.uniform(.85, 1.15), 6, rng, .05), pick(rng, ["#7E6A55", "#8C7862", "#6D5B49"], .05), "wood", True)
            x, y = Q[i] + o[i] * e * (ww[i] / 2 + .11)
            stake(A, rng, x, y, z1(x, y), .13, .018, (0, 0), n=5)
            i = j
    return put(A, "PATH_tenku", occ=.35, strength=.6)


def fox(rng, s=1.0):
    """小石狐：蹲坐，尾巴竖在背后。返回一团，高约 0.42，朝 −Y。"""
    e0 = (0, 0, 0)
    b = [((0, .05, .10), (.075, .095, .10), e0), ((0, 0, .19), (.060, .062, .11), (.25, 0, 0)), ((0, -.03, .30), (.050, .056, .048), e0), ((0, -.080, .290), (.024, .042, .021), (.15, 0, 0)), ((0, .115, .20), (.032, .030, .13), (-.18, 0, 0)), ((0, .100, .33), (.030, .028, .055), (.2, 0, 0))]
    for q in SIDES:
        b += SR.PG.limb((q * .032, -.060, .17), (q * .036, -.080, .02), .024, .018, 4) + [((q * .036, -.100, .014), (.022, .036, .014), e0), ((q * .062, .02, .045), (.030, .070, .045), e0), ((q * .032, -.012, .365), (.013, .012, .036), (0, q * .22, 0))]
    p = SR.PG.blob(b, .0125, 620, 1)
    p.V *= s
    return p


def bib(A, rng, p, s=1.0, col="#C23A30"):
    """红布兜：一圈领子，前面垂一片。"""
    with A.at(p, R=np.eye(3) * s):
        A.add(K.lathe([(.056, -.012), (.064, 0), (.054, .012)], 9), col, "cloth", True)
        f = lambda u, v: np.stack([(u - .5) * (.085 + .055 * v), -.058 - .022 * np.sin(v * pi * .6), -.13 * v + .004 * np.sin(u * 9)], 1)
        A.add(K.sheet(f, 4, 3, .12, .12, flip=True), col, "cloth", True)


def t_shrine():
    """停车场边的小祠：熔岩块垒的座，石祠，前面一座小红鸟居，一对石狐，一排奉纳的小鸟居；步道口另一边一尊系红兜的小石像。"""
    rng = np.random.default_rng(1651)
    A = SR.Asm()
    a = WT.Asm("SHRINE_rocks", 1652)
    x, y = SHRINE
    zg = z1(x, y)
    for i, (dx, dy, w, d, h) in enumerate(((-.75, .30, .8, .6, .62), (0, .62, 1.0, .6, .70), (.80, .34, .8, .62, .56), (-.95, -.25, .5, .4, .32), (.98, -.22, .52, .42, .36), (-.42, .10, .6, .5, .40), (.42, .10, .6, .5, .42), (0, .12, .7, .6, .40))):
        WT.stone_at(a, x + dx, y + dy, zg - .12, (w, d, h), moss=.35, base=["#6B6560", "#746C64", "#615C58"][i % 3], yaw=rng.uniform(-.4, .4))
    WT.solid(a, COLL, "shrine", (x, y + .3, .45), (2.2, 1.1, 1.0))
    with A.at((x, y + .18, zg + .30)):                                                     # 石祠
        SR.stone(A, rng, (0, 0, .05), (.62, .52, .12))
        SR.cube(A, rng, (0, .02, .30), (.40, .34, .40), ["#B4AFA1", "#A9A496"], "step")
        SR.cube(A, rng, (0, -.155, .29), (.20, .02, .26), ["#4A443F"], "step")
        SR.rods(A, rng, SR.rim4(-.12, .12, .14, .44, .03), -.15, .03, .025, ["#BEB9AB"], "step")
        V = [(-.36, -.34, .50), (.36, -.34, .50), (.36, .36, .50), (-.36, .36, .50), (-.36, .02, .76), (.36, .02, .76), (-.36, -.34, .55), (.36, -.34, .55), (.36, .36, .55), (-.36, .36, .55)]
        F = SR.SH.orient(V, [(0, 1, 2, 3), (0, 1, 7, 6), (2, 3, 9, 8), (6, 7, 5, 4), (8, 9, 4, 5), (0, 3, 9, 4, 6), (1, 2, 8, 5, 7)])
        A.add(K.Piece(V, F, [0, .5, .5, .3, .3, .2, .2]).box_uv(rng), "#A5A08F", "step")
        SR.straw_rope(A, rng, (-.24, -.20, .50), (.24, -.20, .50), .05, .020, tags=(.2, .5, .8), n=18, s=.42)
        for q in SIDES:                                                                    # 榊和小酒杯
            A.add(K.lathe([(.022, 0), (.028, .05), (.018, .09), (.022, .11)], 8).move(q * .20, -.30, .11), "#EDEAE0", "white", True)
            for t in range(5):
                an = t * 1.3
                A.add(K.Piece([(q * .20, -.30, .20), (q * .20 + .05 * cos(an), -.30 + .05 * sin(an), .27), (q * .20 + .03 * cos(an + .5), -.30 + .03 * sin(an + .5), .33)], [(0, 1, 2), (2, 1, 0)]).box_uv(), "#4E7A3C", "leaf")
        for q in (-.06, .06):
            A.add(K.lathe([(.012, 0), (.030, .022), (.026, .022), (.010, .006)], 8).move(q, -.29, .11), "#F2EFE6", "white", True)
    with A.at((x, y - .62, zg - .02)):
        sky_torii(A, rng, 1.25, ("#D5412F", "#CC3A29", "#DC4B37"), 10, wrap=.085)
        SR.solid(A, "minitorii", (0, 0, .65), (1.2, .14, 1.3))
    fx = fox(rng)
    for q in SIDES:
        with A.at((x + q * .72, y - .36, zg + .05), yaw=-q * .16):
            SR.stone(A, rng, (0, 0, .06), (.26, .30, .22))
            A.paint(K.Piece(fx.V.copy() * (q, 1, 1), fx.F if q > 0 else [t[::-1] for t in fx.F]).box_uv(rng).move(0, 0, .16), mix(np.broadcast_to(rgb("#C9C4B5"), (len(fx.V), 3)), "#8E9068", np.clip(.5 * nz(fx.V[:, 0] * 9, fx.V[:, 2] * 7, 1, 66 + q), 0, .5)), "step", True)
            bib(A, rng, (0, -.015, .16 + .245))
    for i in range(6):                                                                      # 奉纳的小鸟居，新旧不一
        with A.at((x + 1.45 + .02 * i, y - .55 + .20 * i, zg - .01), yaw=pi / 2 - .15 + rng.normal(0, .05)):
            sky_torii(A, rng, rng.uniform(.42, .52), [("#D5412F", "#CC3A29"), ("#B9472F", "#AE3F2B"), ("#C2563F", "#B54C38")][i % 3], 6, wrap=.09)
    # 步道另一边的小石像
    x, y = -4.9, -7.15
    zg = z1(x, y)
    for dx, dy, w, d, h in ((0, .05, .9, .7, .42), (-.6, .1, .5, .45, .30), (.55, .16, .46, .4, .26), (-.1, .55, .6, .4, .5)):
        WT.stone_at(a, x + dx, y + dy, zg - .10, (w, d, h), moss=.35, base="#6E6862", yaw=rng.uniform(-.4, .4))
    with A.at((x, y, zg + .28), yaw=-.25):
        A.add(K.lathe([(.17, 0), (.18, .10), (.155, .30), (.115, .40), (.075, .44)], 12, rng, .01), "#BDB8A9", "step", True)
        A.add(K.lathe([(.04, .42), (.095, .47), (.108, .54), (.085, .62), (.03, .66), (.002, .665)], 12, rng, .01), "#C5C0B1", "step", True)
        A.add(K.lathe([(.112, .555), (.122, .570), (.118, .60), (.095, .655), (.050, .695), (.020, .715), (.002, .72)], 12, rng, .008), "#C23A30", "cloth", True)
        A.add(K.lathe([(.030, .705), (.034, .725), (.018, .750), (.001, .755)], 7), "#D95A4C", "cloth", True)
        for q in SIDES:                                                                    # 眯着的眼、嘴
            SR.rods(A, rng, [(q * .022, .528, q * .058, .533)], -.098, .008, .006, "#6B675C", "step")
        SR.rods(A, rng, [(-.018, .478, .018, .478)], -.092, .007, .006, "#7A6A60", "step")
        f = lambda u, v: np.stack([(.135 + .045 * v) * np.sin((u - .5) * (2.2 - .3 * v)), -(.135 + .050 * v) * np.cos((u - .5) * (2.2 - .3 * v)), .425 - .22 * v - .03 * (1 - v) * np.cos((u - .5) * 3) + .006 * np.sin(u * 11)], 1)
        A.add(K.sheet(f, 8, 3, .4, .25, flip=True), "#C8402F", "cloth", True)
    WT.solid(a, COLL, "jizo", (x, y + .15, .45), (1.0, .7, 1.0))
    return [put(A, "SHRINE_tenku", occ=.35, strength=.75), close(a, (), .5)]


def wood_rail(A, rng, tag, pts, zf, h=.82, step=1.3, col=PG.TIMBER):
    """平台的木栏：方柱、扶手板、两道横板，带碰撞。pts 平面折线，zf 台面高。"""
    top = zf + h
    for k, ((ax, ay), (bx, by)) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.dist((ax, ay), (bx, by))
        m = max(1, int(round(L / step)))
        for i in range(m + (k == len(pts) - 2)):
            x, y = ax + (bx - ax) * i / m, ay + (by - ay) * i / m
            SR.beam(A, rng, (x, y, zf - .22), (x, y, top), .085, .085, col, "wood", up=(0, -1, 0), lite=False)
        SR.beam(A, rng, (ax, ay, top + .02), (bx, by, top + .02), .13, .045, col, "wood", lite=False)
        for z in (zf + h * .34, zf + h * .67):
            SR.beam(A, rng, (ax, ay, z), (bx, by, z), .04, .085, col, "wood", lite=False)
        SR.solid(A, "%s%d" % (tag, k), ((ax + bx) / 2, (ay + by) / 2, zf + h / 2), (L, .12, h + .2), math.atan2(by - ay, bx - ax))


def t_deck():
    """看山的木平台：防腐木板、三面矮栏、长凳，前沿两级踏步；旁边一根手机架桩子。"""
    rng = np.random.default_rng(1661)
    A = SR.Asm()
    x0, x1, y0, y1 = DECK
    zf = .36
    SR.boards(A, rng, x0, x1, y0, y1, zf, "x", .155, ("#A58B6C", "#97805F", "#B29878", "#8D7658"))
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):          # 围板
        SR.beam(A, rng, (*p, zf - .15), (*q, zf - .15), .045, .17, ["#7E674F", "#88705A"], "wood", lite=False)
    for x in np.linspace(x0 + .12, x1 - .12, 4):
        for y in (y0 + .12, y1 - .12):
            SR.stone(A, rng, (x, y, .04), (.24, .24, .16))
            SR.beam(A, rng, (x, y, .08), (x, y, zf - .06), .10, .10, ["#6E5943"], "wood", up=(0, -1, 0), lite=False)
    wood_rail(A, rng, "dkr", [(x1 - .06, y0 + .06), (x0 + .06, y0 + .06), (x0 + .06, y1 - .06), ((x0 + x1) / 2 - .4, y1 - .06)], zf)                 # 后、左、前一半
    SR.beam(A, rng, (x1 + .17, -4.0, zf / 2 - .03), (x1 + .17, -2.2, zf / 2 - .03), .30, .055, ["#97805F", "#8D7658"], "wood", lite=False)         # 踏步
    for y in (-3.8, -2.4):
        SR.beam(A, rng, (x1 + .17, y, -.1), (x1 + .17, y, zf / 2 - .05), .22, .08, ["#6E5943"], "wood", up=(0, -1, 0), lite=False)
    SR.deck(A, "deck", [[(x0, y0, zf), (x1, y0, zf)], [(x0, y1, zf), (x1, y1, zf)]])
    SR.deck(A, "deck_s", [[(x1 + .02, -4.0, zf / 2), (x1 + .32, -4.0, zf / 2)], [(x1 + .02, -2.2, zf / 2), (x1 + .32, -2.2, zf / 2)]])
    for cx, cy, yaw in ((-10.4, -3.8, pi), (-8.6, -3.8, pi)):                                   # 长凳：坐着正好看山
        SR.graft(A, (cx, cy, zf), yaw)(SR.PG.bench)
        SR.solid(A, "bench%d" % (cx * 10), (cx, cy - .05, zf + .25), (1.7, .56, .5))
        SR.mark(A, "seat", "tk%d" % (-cx * 10), (cx, cy + .04, zf + .455), yaw, n=2, high=.45)
    # 手机架：步道边一根方桩，顶上开槽
    with A.at((1.55, -2.7, z1(1.55, -2.7)), yaw=.1):
        SR.beam(A, rng, (0, 0, -.3), (0, 0, 1.18), .09, .09, PG.TIMBER, "wood", up=(0, -1, 0), lite=False)
        SR.cube(A, rng, (0, 0, 1.20), (.26, .16, .035), PG.TIMBER, "wood")
        SR.cube(A, rng, (0, -.055, 1.235), (.24, .022, .04), PG.TIMBER_OLD, "wood")
        SR.cube(A, rng, (0, .055, 1.255), (.24, .022, .08), PG.TIMBER_OLD, "wood")
        SR.quad(A, -.040, .040, .80, 1.06, -.0465, "#F4EFE0", "white", rng)
        SR.text(A, "撮影台", .062, (0, -.048, .93), "#2A2422", .002)
        SR.solid(A, "phone", (0, 0, .6), (.24, .2, 1.3))
    return put(A, "DECK_tenku", occ=.6)


def tin_sheet(a, x0, x1, y0, y1, z0, z1, col="#7F8B86", pitch=.076, amp=.011):
    """波形铁皮单坡顶：波顺坡走，下沿参差，带锈。z0 是 y0 处的高，z1 是 y1 处。"""
    n = int((x1 - x0) / pitch * 4)
    x = np.linspace(x0, x1, n + 1)
    ys = np.linspace(y0, y1, 6)
    V = np.array([(p, q, z0 + (z1 - z0) * (q - y0) / (y1 - y0) + amp * math.sin((p - x0) / pitch * TAU)) for q in ys for p in x])
    m = n + 1
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(5) for i in range(n)]
    k = np.clip(.30 + 1.1 * nz(V[:, 0], V[:, 1] * .5, 1.1, 241) + .5 * (V[:, 1] < y0 + .3), 0, .8)
    c = mix(np.broadcast_to(rgb(col), (len(V), 3)), "#8E5A3C", k)
    uv = np.array([(V[i][0], V[i][1]) for f in F for i in f])
    a.paint(K.Piece(V, F, None, uv), c, "iron", smooth=False, occ=.6)
    B = V.copy()
    B[:, 2] -= .012
    a.paint(K.Piece(B, [f[::-1] for f in F], None, uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)), c * .55, "iron", occ=.5)


def t_hut():
    """值守小屋：旧木板墙、铁皮单坡顶，朝步道开一扇支起来的木窗当柜台；里面亮一盏灯。墙边扫帚、红消防桶、木箱。"""
    a = WT.Asm("HUT_tenku", 1671)
    r = a.rng
    hx, hy, zl, zh = 1.35, 1.05, 2.30, 2.78
    W = ["#8F7558", "#9A7F60", "#836A4F", "#A4896A"]
    x, y = HUT
    bar = WT.PG.bar
    with a.at((x, y, z1(x - 1.2, y) - .02), yaw=-pi / 2):
        for u in (-hx + .1, 0, hx - .1):                                                 # 垫石、地梁
            for v in (-hy + .1, hy - .1):
                a.put(WT.stub(r, .26, .26, .26).move(u, v, .03), "step", "#A29D90", .05)
        for s in SIDES:
            bar(a, r, (-hx, s * (hy - .05), .20), (hx, s * (hy - .05), .20), .10, .12, ["#6B5643"], "wood", lite=False)
            bar(a, r, (s * (hx - .05), -hy, .20), (s * (hx - .05), hy, .20), .10, .12, ["#6B5643"], "wood", lite=False)
        zf = .27
        top = lambda k: (zh if k == 0 else zl) if k % 2 == 0 else None
        # 前：柜台窗 u −.95…+.45，v 1.0…2.0
        w0, w1, v0, v1 = -.98, .52, 1.02, 2.02
        with a.at((0, -hy, 0)):                                                            # boards 的侧面一直伸到局部原点，所以先移到墙面上
            WT.boards(a, r, -hx, w0, zf, zh - .10, .0, W)
            WT.boards(a, r, w1, hx, zf, zh - .10, .0, W)
            WT.boards(a, r, w0, w1, zf, v0, .0, W, .15, vertical=False)
            WT.boards(a, r, w0, w1, v1, zh - .10, .0, W, .15, vertical=False)
        for k in (1, 2, 3):
            b, d = (hy, hx) if k % 2 else (hx, hy)
            with a.at(yaw=k * pi / 2):
                if k == 2:
                    with a.at((0, -d, 0)):
                        WT.boards(a, r, -b, b, zf, zl - .10, .0, W)
                else:                                                                    # 侧墙：上沿跟着坡
                    n = 9
                    for i in range(n):
                        u0, u1 = -b + 2 * b * i / n, -b + 2 * b * (i + 1) / n
                        t = ((u0 + u1) / 2 + b) / (2 * b)
                        z = (zh + (zl - zh) * t if k == 1 else zl + (zh - zl) * t) - .10
                        bar(a, r, ((u0 + u1) / 2, -d + .0, zf), ((u0 + u1) / 2, -d, z), u1 - u0 - .008, .03, W, "wood", up=(0, -1, 0), lite=True)
        for sx in SIDES:                                                                  # 角柱
            for sy, z in ((-1, zh - .06), (1, zl - .06)):
                bar(a, r, (sx * hx, sy * hy, .12), (sx * hx, sy * hy, z), .10, .10, ["#6B5643", "#75604B"], "wood", up=(0, -1, 0), lite=False)
        # 里面：四壁、地板、天花、货架、灯
        i_ = .06
        Q = lambda P, c, m="wood", k=1.0: a.put(K.Piece(P, [(0, 1, 2, 3)]).box_uv(r), m, c, 0, k=np.full(4, k), occ=.5)
        hx1, hy1 = hx - i_, hy - i_
        Q([(-hx1, hy1, zf), (hx1, hy1, zf), (hx1, hy1, zl), (-hx1, hy1, zl)], "#B99B74", k=.9)
        Q([(-hx1, -hy1, zf), (-hx1, hy1, zf), (-hx1, hy1, zh), (-hx1, -hy1, zh)], "#A88C68", k=.8)
        Q([(hx1, hy1, zf), (hx1, -hy1, zf), (hx1, -hy1, zh), (hx1, hy1, zh)], "#A88C68", k=.8)
        Q([(-hx1, -hy1, zf), (hx1, -hy1, zf), (hx1, hy1, zf), (-hx1, hy1, zf)], "#8C7356", k=.7)
        Q([(-hx1, hy1, zl - .02), (hx1, hy1, zl - .02), (hx1, -hy1, zh - .10), (-hx1, -hy1, zh - .10)], "#7D6750", k=.7)
        for u0, u1, w in ((-hx1, w0, 0), (w1, hx1, 0)):                                    # 窗两侧墙的背面
            Q([(u1, -hy1, zf), (u0, -hy1, zf), (u0, -hy1, zh - .1), (u1, -hy1, zh - .1)], "#8C7356", k=.6)
        for z in (1.25, 1.62):
            bar(a, r, (-.9, hy1 - .13, z), (.9, hy1 - .13, z), .24, .03, ["#8A6F52"], "wood", lite=True)
            u = -.82
            while u < .8:
                w, h = r.uniform(.05, .11), r.uniform(.12, .26)
                a.put(WT.stub(r, w, .16, h, .006, 0).move(u + w / 2, hy1 - .14, z + .016 + h / 2), "paper", ["#B5533F", "#E9DDC2", "#4F6E86", "#CFA453", "#86986A", "#EFE7D4"][int(r.integers(6))], .04)
                u += w + r.uniform(.004, .05)
        a.put(K.tube([(-.2, -.1, 2.42), (-.2, -.1, 2.16)], .006, 4, caps=False), "iron", "#2E2A27", 0)
        a.put(K.lathe([(.03, 2.16), (.13, 2.07), (.135, 2.055), (.02, 2.13)], 10).move(-.2, -.1, 0), "iron", "#4A5A50", 0, smooth=True)
        a.put(K.lathe([(.004, 1.99), (.036, 2.02), (.040, 2.06), (.024, 2.10)], 8).move(-.2, -.1, 0), "lamp", "#FFF0CC", 0, smooth=True)
        WT.mark(a, COLL, "window", (-.2, -hy - .35, 1.75), 0, r=5.0)
        # 窗框、柜台板、支起来的木窗扇
        for p, q in (((w0, v0), (w1, v0)), ((w0, v1), (w1, v1)), ((w0, v0), (w0, v1)), ((w1, v0), (w1, v1))):
            bar(a, r, (p[0], -hy - .02, p[1]), (q[0], -hy - .02, q[1]), .07, .07, ["#5F4B3A"], "wood", up=(0, -1, 0) if p[0] == q[0] else (0, 0, 1), lite=False)
        bar(a, r, (w0 - .10, -hy - .17, v0 - .02), (w1 + .10, -hy - .17, v0 - .02), .42, .045, ["#A98D6A"], "wood", lite=False)
        for u in (w0 + .12, w1 - .12):
            bar(a, r, (u, -hy - .02, v0 - .30), (u, -hy - .32, v0 - .05), .04, .05, ["#6B5643"], "wood", lite=False)
        with a.at(((w0 + w1) / 2, -hy - .05, v1 + .04), R=K.rot(-1.22, 0, 0)):               # 窗扇往外掀
            L = w1 - w0
            for i in range(6):
                u = -L / 2 + L * (i + .5) / 6
                bar(a, r, (u, 0, -.96), (u, 0, 0), L / 6 - .008, .026, W, "wood", up=(0, -1, 0), lite=False)
            for z in (-.14, -.82):
                bar(a, r, (-L / 2, .03, z), (L / 2, .03, z), .035, .07, ["#6B5643"], "wood", lite=False)
        for u in (w0 + .06, w1 - .06):
            bar(a, r, (u, -hy - .04, v0 + .25), (u, -hy - .84, v1 + .33), .022, .022, ["#5F4B3A"], "wood", lite=True)
        # 柜台上：登记簿、铃、收款木盒、小花、传单
        zc = v0 + .005
        T_ = lambda u, v, w, d, h, c, m="paper", yaw=0.0: a.put(WT.stub(r, w, d, h, .004, 0).turn(0, 0, yaw).move(u, -hy - .18 + v, zc + h / 2), m, c, .02)
        T_(-.72, 0, .30, .22, .018, "#F1EBDB", yaw=.12), T_(-.72, 0, .32, .24, .010, "#4F6E86", yaw=.12)
        T_(-.18, .02, .20, .15, .12, "#8E6F4E", "wood"), T_(-.18, .02, .10, .02, .125, "#3A2F28", "wood")
        T_(.12, .02, .11, .15, .05, "#CFE0DC"), T_(.28, .03, .11, .15, .06, "#EBD9B0")
        a.put(K.lathe([(.040, 0), (.040, .012), (.030, .030), (.008, .044), (.010, .056), (.001, .062)], 9).move(-.44, -hy - .20, zc), "iron", "#C2A255", 0, smooth=True)
        a.put(K.lathe([(.035, 0), (.048, .09), (.042, .09)], 8).move(.44, -hy - .16, zc), "glaze", "#5E7F86", 0, smooth=True)
        g = a.rng
        t = g.uniform(0, TAU, 26)
        BA.leaves(a, np.tile([.44, -hy - .16, zc + .09], (26, 1)), np.stack([np.cos(t) * .6, np.sin(t) * .6, g.uniform(.5, 1.2, 26)], 1), .11, .035, BA.shades_of(g, ("#6F9B47", "#8DB860", "#E9C46A", "#F2EFE2"), 26, .06), sway=.01, fold=.2)
        # 招牌和告示
        bar(a, r, (-.72, -hy - .06, 2.44), (.26, -hy - .06, 2.44), .035, .24, ["#EDE4CF"], "wood", lite=False)
        line(a, "遥拝所受付", (-.23, 2.44), .165, "#2B2624", y=-hy - .090, bold=.016)
        with a.at((.93, -hy - .035, 1.55), R=K.rot(0, .02, 0)):
            bar(a, r, (-.26, 0, 0), (.26, 0, 0), .024, .74, ["#F2EBDA"], "wood", lite=True)
            for i, (s, h, c) in enumerate((("お願い", .080, "#A5382B"), ("撮影はゆずりあって", .044, "#2B2624"), ("鳥居に触れないで", .044, "#2B2624"), ("ドローン飛行禁止", .044, "#2B2624"), ("火気厳禁", .044, "#2B2624"), ("ごみは持ち帰り", .044, "#2B2624"))):
                line(a, s, (0, .29 - .115 * i), h * 1.12, c, y=-.022)
        with a.at((-1.17, -hy - .035, 1.60)):
            bar(a, r, (-.11, 0, 0), (.11, 0, 0), .020, .54, ["#26231F"], "wood", lite=True)
            WT.words(a, "協力金百円", (0, 0), .078, "#F1E9D6", y=-.020, vert=True, gap=1.18)
        # 屋顶
        ov = .34
        tin_sheet(a, -hx - .22, hx + .22, -hy - ov, hy + .22, zh + .05 + (zh - zl) / (2 * hy) * ov, zl + .05 - (zh - zl) / (2 * hy) * .22)
        sl = (zh - zl) / (2 * hy)
        for u in np.linspace(-hx - .12, hx + .12, 5):
            bar(a, r, (u, -hy - ov + .04, zh - .02 + sl * (ov - .04)), (u, hy + .18, zl - .02 - sl * .18), .05, .08, ["#6B5643"], "wood", lite=True)
        for u, z in ((-hx - .20, 0), (hx + .20, 0)):
            bar(a, r, (u, -hy - ov, zh + .01 + sl * ov), (u, hy + .22, zl + .01 - sl * .22), .03, .12, ["#75604B"], "wood", lite=False)
        bar(a, r, (-hx - .22, -hy - ov, zh + .01 + sl * ov), (hx + .22, -hy - ov, zh + .01 + sl * ov), .03, .12, ["#75604B"], "wood", lite=False)
        # 侧面：板门、消防桶、扫帚
        with a.at(yaw=pi / 2):
            bar(a, r, (-.42, -hx - .045, zf + .92), (.42, -hx - .045, zf + .92), .03, 1.84, ["#7D6750"], "wood", lite=False)
            for z in (.62, 1.12, 1.72):
                bar(a, r, (-.40, -hx - .070, z), (.40, -hx - .070, z), .02, .08, ["#5F4B3A"], "wood", lite=True)
            a.put(K.lathe([(.022, 0), (.026, .03), (.012, .05)], 8).turn(pi / 2, 0, 0).move(.30, -hx - .08, 1.16), "iron", "#B4A98C", 0, smooth=True)
            a.put(WT.stub(r, .9, .36, .16).move(0, -hx - .26, .08), "step", "#A29D90", .04)
        SHOP = K.load("m8_shop")
        SHOP.broom(a, 1.05, -hy - .22, .03, (.02, .17), 1.35)
        for i, u in enumerate((1.36, 1.66)):
            SHOP.bucket(a, u, -hy + .25 + .1 * i, .02, .13, .25, "#C2392C", "metal")
        WT.crate(a, 1.62, .55, .02, .56, .40, .26, n=0) if False else a.put(WT.stub(r, .56, .42, .34, .01, .004).move(1.64, .55, .19), "wood", "#A88C68", .04)
        bar(a, r, (-hx - .05, hy + .30, .02), (-hx - .05, hy + .30, 1.9), .03, .03, ["#8E9290"], "iron", up=(0, -1, 0), lite=True)       # 落水管旁的旗杆
        WT.solid(a, COLL, "hut", (0, 0, 1.3), (2 * hx + .1, 2 * hy + .1, 2.7))
        WT.solid(a, COLL, "hut", ((w0 + w1) / 2, -hy - .17, .95), (w1 - w0 + .2, .42, .5))
        SR_top = [[(-hx - .22, -hy - ov, zh + .06 + sl * ov), (hx + .22, -hy - ov, zh + .06 + sl * ov)], [(-hx - .22, hy + .22, zl + .06 - sl * .22), (hx + .22, hy + .22, zl + .06 - sl * .22)]]
        WT.deck(a, COLL, "hutroof", SR_top)
    return close(a, (), .8)


def t_yard():
    """停车场和路口的小件：车挡、排水沟盖、案内板、指路木桩、木柱“富士山遥拝所”、自行车、三角锥、地灯、草坡边的圆木栏和灌木。"""
    rng = np.random.default_rng(1681)
    A = SR.Asm()
    a = WT.Asm("YARD_props", 1682)
    r = a.rng
    pillar(A, rng, (-3.75, -6.55, z1(-3.75, -6.55)), 2.35, .24, "富士山遥拝所", "#E9E2D0", yaw=.06)
    for i, x in enumerate((-12.6, -10.1, 1.9)):                                              # 车挡
        for q in SIDES:
            SR.stone(A, rng, (x + q * .62, -8.95 - .05 * i, z1(x, -9) + .05), (.62, .17, .15), ["#B9B4A6", "#ADA899"])
            SR.quad(A, x + q * .62 - .12, x + q * .62 + .12, z1(x, -9) + .02, z1(x, -9) + .10, -9.04 - .05 * i - .012 + .0, "#D9A73C", "white", rng)
        SR.solid(A, "stop%d" % i, (x, -8.98, .1), (1.9, .2, .2))
    for x0, x1, y in ((-12.7, -9.4, -9.9), (-12.7, -9.4, -12.3)):                               # 虎纹绳划的车位
        n = 22
        for j in range(n):
            u0, u1 = x0 + (x1 - x0) * j / n, x0 + (x1 - x0) * (j + 1) / n
            P = [(u, y + .02 * sin(u * 3), z1(u, y) + .014) for u in (u0, u1)]
            A.add(K.tube(P, .012, 5, caps=False), ["#E0B23C", "#35302C"][j % 2], "cloth", True)
    # 案内板：两柱、小顶、板面画山和路
    with a.at((-8.4, -8.0, z1(-8.4, -8.0)), yaw=.22):
        bar = WT.PG.bar
        for s in SIDES:
            bar(a, r, (s * .95, 0, -.3), (s * .95, 0, 2.05), .11, .11, ["#6E5946"], "wood", up=(0, -1, 0), lite=False)
        bar(a, r, (-1.02, -.01, 1.28), (1.02, -.01, 1.28), .04, 1.08, ["#EFE7D2"], "wood", lite=False)
        for z in (.72, 1.84):
            bar(a, r, (-1.0, -.03, z), (1.0, -.03, z), .06, .07, ["#7D6650"], "wood", lite=False)
        for s in SIDES:
            V = [(-1.25, 0, 2.30), (1.25, 0, 2.30), (1.25, s * .36, 2.05), (-1.25, s * .36, 2.05)]
            V += [(x, y, z - .035) for x, y, z in V]
            a.put(K.Piece(V, SR.SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)])).box_uv(r), "wood", "#6B5643", .03)
        m = lambda P, c, y: a.put(K.Piece([(u, y, v) for u, v in P], [tuple(range(len(P)))]).box_uv(), "tone", c, 0, occ=0)
        m([(-.92, .82), (.10, .82), (.10, 1.58), (-.92, 1.58)], "#CFE2EA", -.046)
        m([(-.92, .98), (-.62, 1.10), (-.40, 1.40), (-.34, 1.40), (-.12, 1.10), (.10, 1.00), (.10, .82), (-.92, .82)], "#7E9CB4", -.053)
        m([(-.48, 1.29), (-.42, 1.26), (-.37, 1.30), (-.32, 1.26), (-.27, 1.30), (-.34, 1.40), (-.40, 1.40)], "#FBF8F0", -.060)
        m([(-.92, .82), (.10, .82), (.10, .98), (-.30, .92), (-.92, 1.00)], "#7F9E5C", -.067)
        for P in ([(-.60, .88), (-.56, .88), (-.50, 1.14), (-.54, 1.14)], [(-.24, .88), (-.20, .88), (-.26, 1.14), (-.30, 1.14)], [(-.66, 1.13), (-.14, 1.13), (-.12, 1.17), (-.68, 1.17)], [(-.62, 1.06), (-.18, 1.06), (-.18, 1.085), (-.62, 1.085)]):
            m(P, "#B5382C", -.074)
        line(a, "富士山遥拝所のご案内", (0, 1.70), .125, "#2B2624", y=-.048, bold=.014)
        for i, s in enumerate(("河口浅間神社の奥宮へ続く", "山道の途中にある遥拝の場", "鳥居の正面に富士を仰ぐ", "開門 日の出より日の入", "ここより先は神域です")):
            line(a, s, (.52, 1.52 - .135 * i), .058, "#3A322C", y=-.048)
        WT.solid(a, COLL, "board", (0, 0, 1.1), (2.1, .2, 2.3))
    WT.signpost(a, COLL, 2.9, -7.7, z1(2.9, -7.7), [("河口浅間神社", -1), ("母の白滝", 1), ("河口湖", -1)], .10, 2.15)
    with a.at((-1.95, -4.1, z1(-1.95, -4.1)), yaw=.12):                                        # 排队牌
        WT.PG.bar(a, r, (0, 0, -.3), (0, 0, 1.05), .05, .05, ["#7D6650"], "wood", up=(0, -1, 0), lite=False)
        WT.PG.bar(a, r, (-.25, -.04, .92), (.25, -.04, .92), .022, .34, ["#F0E9D7"], "wood", lite=False)
        line(a, "撮影の方は", (0, 1.00), .088, "#2B2624", y=-.062, bold=.014)
        line(a, "こちらに一列", (0, .865), .078, "#A5382B", y=-.062, bold=.014)
        WT.solid(a, COLL, "queue", (0, 0, .5), (.5, .14, 1.1))
    SHOP = K.load("m8_shop")
    with a.at((0, 0, .045)):
        SHOP.bike(a, 7.5, -10.2, -.5, "#5F8F8C", lite=True)
        SHOP.bike(a, 8.15, -10.45, -.62, "#B5533F", lite=True)
    WT.solid(a, COLL, "bike", (7.85, -10.3, .5), (1.2, 1.7, 1.0), -.55)
    for x, y in ((3.9, -11.9), (-7.6, -11.7), (1.2, -12.2)):                                      # 三角锥
        z = z1(x, y)
        a.put(WT.stub(r, .34, .34, .035, .008, 0).move(x, y, z + .02), "paint", "#C95A2C", .03)
        for q, (r0, z0, r1, z1_) in enumerate(((.125, .03, .095, .22), (.095, .22, .075, .36), (.075, .36, .045, .55), (.045, .55, .022, .66))):
            a.put(K.lathe([(r0, z0), (r1, z1_)] + ([(.001, .665)] if q == 3 else []), 10).move(x, y, z), "paint", "#EDE8DC" if q == 1 else "#D2622E", .02, smooth=True)
        WT.solid(a, COLL, "cone", (x, y, .35), (.3, .3, .8))
    for x, y in ((-3.05, -5.6), (1.05, -4.1), (-1.55, -.9), (1.75, .1)):                            # 步道旁的矮木灯
        z = z1(x, y)
        with a.at((x, y, z), yaw=r.uniform(-.2, .2)):
            WT.PG.bar(a, r, (0, 0, -.2), (0, 0, .34), .13, .13, ["#5F4B3A"], "wood", up=(0, -1, 0), lite=False)
            a.put(WT.stub(r, .105, .105, .17, .002, 0).move(0, 0, .43), "lamp", "#FFF0CC", 0)
            for sx in SIDES:
                for sy in SIDES:
                    WT.PG.bar(a, r, (sx * .055, sy * .055, .33), (sx * .055, sy * .055, .53), .022, .022, ["#5F4B3A"], "wood", up=(0, -1, 0), lite=True)
            a.put(WT.stub(r, .20, .20, .045, .015, .002).move(0, 0, .545), "wood", "#4F4034", .03)
            WT.mark(a, COLL, "lantern", (0, 0, .43), 0, reach=4.5)
            WT.solid(a, COLL, "low", (0, 0, .25), (.18, .18, .6))
    for s in SIDES:                                                                             # 打亮鸟居的地灯
        x, y = s * 2.75, 4.05
        with a.at((x, y, z1(x, y)), yaw=s * .55):
            WT.PG.bar(a, r, (0, 0, -.2), (0, 0, .10), .03, .03, ["#4A4C46"], "iron", up=(0, -1, 0), lite=True)
            with a.at((0, 0, .15), R=K.rot(.75, 0, 0)):                                      # 圆筒灯头仰着照上去
                a.put(K.lathe([(.040, -.09), (.062, -.075), (.068, .055), (.076, .060), (.076, .075), (.062, .072)], 10).turn(-pi / 2, 0, 0), "iron", "#5A5E56", .02, smooth=True)
                a.put(K.lathe([(.064, .066), (.001, .070)], 10).turn(-pi / 2, 0, 0), "lamp", "#FFF1CF", 0, occ=.1)
            WT.mark(a, COLL, "lantern", (0, .8, 1.4), 0, reach=9.0)
    WT.logs(a, COLL, "edge", FENCE, zt, .62, 1.9, r=.055)
    pal = [("#7C8A4A", "#94995A", "#6A7A40"), ("#878A4C", "#979556", "#747A40"), ("#5E7D3C", "#6F9045", "#4F6D36")]
    for i, (x, y, rx, ry, h) in enumerate(((-7.6, 10.1, .7, .5, .55), (-4.4, 10.9, .55, .45, .42), (-2.9, 10.2, .5, .4, .36), (2.3, 11.1, .6, .45, .40), (4.6, 10.3, .75, .5, .52), (7.8, 10.6, .8, .6, .66), (-9.8, 7.9, .7, .6, .75), (10.6, 8.1, .8, .65, .80), (-12.6, 5.0, .8, .7, .85), (12.4, 4.8, .75, .7, .75), (12.2, -5.9, .7, .6, .70), (-13.0, -5.9, .8, .7, .80), (-6.4, -.6, .5, .45, .42), (6.6, -4.6, .5, .45, .45))):
        WT.shrub(a, x, y, z1(x, y) - .05, rx, ry, h, pal[i % 3])
    # 秃枝灌木：照片右边那种
    for x, y, h in ((-6.9, 8.6, 1.5), (6.9, 8.4, 1.7), (11.4, 6.0, 1.9), (-11.6, 6.3, 1.7), (3.9, 9.6, 1.1)):
        z = z1(x, y)
        for i in range(7):
            t = i * 2.4 + r.uniform(0, 1)
            e = arr(cos(t), sin(t), 0)
            L = h * r.uniform(.7, 1.05)
            P = [arr(x, y, z - .05), arr(x, y, z) + e * L * .16 + UP * L * .45, arr(x, y, z) + e * L * .36 + UP * L * .85]
            a.put(K.tube(P, [.016, .011, .004], 4, caps=False), "bark", "#8A7058", .05, smooth=True)
            for j in range(3):
                q = P[1] + (P[2] - P[1]) * r.uniform(.1, .8)
                d = e * r.uniform(-.3, .8) + arr(-e[1], e[0], 0) * r.uniform(-.8, .8) + UP * .9
                a.put(K.tube([q, q + unit(d) * L * .30], [.007, .002], 3, caps=False), "bark", "#957A60", .05, smooth=True)
    return [put(A, "YARD_tenku", occ=.5), close(a, (), .6)]


def tenku():
    todo = dict(torii=t_torii, rope=t_rope, path=t_path, shrine=t_shrine, deck=t_deck, hut=t_hut, yard=t_yard, grass=t_grass)
    obs = []
    for k, fn in todo.items():
        if not PART or k in PART:
            q = fn()
            obs += [o for o in (q if isinstance(q, list) else [q]) if o and k != "grass"]
    if not PART or "ground" in PART:
        t_ground([o for o in obs])
    if PART and "marks" not in PART:
        return
    rng = np.random.default_rng(1691)
    T = [(11.6, 5.6, "sakura", 5.0), (-12.4, 1.6, "oak", 6.5), (13.4, .6, "spruce", 9.0), (13.0, -3.4, "spruce", 8.0), (12.6, -12.2, "larch", 8.5), (-13.6, -3.8, "larch", 8.0), (-13.4, -7.6, "birch", 7.0), (-13.8, 8.6, "spruce", 6.0), (-1.2, -13.2, "larch", 8.0), (6.0, -13.0, "birch", 7.0)]
    A = SR.Asm()
    for i, (x, y, kind, h) in enumerate(T):
        SR.mark(A, "tree", "tk%d" % i, (x, y, max(0.0, z1(x, y))), rng.uniform(0, TAU), kind=kind, h=h)
    SR.folk([(-3.0, -.7, z1(-3.0, -.7), .5, "photo"), (-2.6, -4.9, z1(-2.6, -4.9), pi - .3, "visitor"), (-3.9, -4.7, z1(-3.9, -4.7), pi - .5, "visitor"), (4.4, -8.9, z1(4.4, -8.9), pi - .4, "visitor"), (6.9, -8.2, z1(6.9, -8.2), pi / 2 + .1, "visitor"), (3.4, .4, z1(3.4, .4), pi + .4, "photo")], "tk")


def tenku_far():
    """远景剪影：鸟居、小屋、平台。"""
    rng = np.random.default_rng(1699)
    A = SR.Asm()
    B = lambda c, s, col, yaw=0.0: SR.cube(A, rng, c, s, [col], "iron", yaw, jit=0)
    z = z1(1.62, TORII[1])
    for s in SIDES:
        A.add(K.tube([(s * 1.62, TORII[1], 0), (s * 1.51, TORII[1], z + .98)], .14, 5, caps=False), "#3A3231", "iron", True)
        A.add(K.tube([(s * 1.51, TORII[1], z + .98), (s * 1.13, TORII[1], z + 4.27)], .125, 5, caps=False), "#9C3529", "iron", True)
    B((0, TORII[1], z + 3.52), (4.08, .12, .20), "#9C3529"), B((0, TORII[1], z + 3.9), (.14, .12, .7), "#9C3529"), B((0, TORII[1], z + 4.42), (4.12, .24, .30), "#983329")
    B((HUT[0], HUT[1], 1.12), (2.0, 2.6, 2.2), "#8F7558")
    V = [(HUT[0] - 1.45, HUT[1] - 1.6, 3.0), (HUT[0] + 1.3, HUT[1] - 1.6, 2.35), (HUT[0] + 1.3, HUT[1] + 1.6, 2.35), (HUT[0] - 1.45, HUT[1] + 1.6, 3.0)]
    A.add(K.Piece(V + [(x, y, q - .1) for x, y, q in V], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]).box_uv(), "#7C7A70", "iron")
    B(((DECK[0] + DECK[1]) / 2, (DECK[2] + DECK[3]) / 2, .2), (4, 3, .36), "#97805F")
    B((-8.4, -8.0, 1.3), (2.0, .1, 1.1), "#D9CFB8", .22), B((-3.75, -6.55, 1.2), (.24, .24, 2.4), "#E0D8C6"), B((SHRINE[0], SHRINE[1] + .25, .4), (2.0, 1.0, .9), "#6E6862")
    # 停车场、枯草坡的底色：不规则的一片，免得远处看见一个方块
    for cx, cy, rx, ry, c, zz in ((0, 1.6, 13.0, 8.6, "#98A052", .04), (0, -10.0, 13.2, 2.5, "#B0AA9C", .06)):
        t = np.arange(18) * TAU / 18
        k = 1 + .07 * np.sin(t * 5 + cx + cy) + .05 * np.cos(t * 3)
        P = np.column_stack([cx + rx * k * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .7, cy + ry * k * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .7, np.full(18, zz)])
        A.add(K.Piece(P, [tuple(range(18))]).box_uv(), c, "iron")
    A.add(K.lathe([(4.6, .0), (3.0, .20), (.01, .34)], 12).size(1, .55, 1).move(0, 6.2, .02), "#A8995E", "iron", True)
    ob = A.g.to_object("Tenku_far", COLL, SR.M.list, sharp=34)
    bpy.context.view_layer.update()
    SR.shade(ob, 1.0, .35, False, [])


VIEWS = {
    "photo": ((.15, -3.2, 1.62), (0, 5.6, 2.75), 27, (900, 1200)), "wide": ((-1.2, -11.6, 1.7), (.2, 6, 2.6), 26, (1300, 860)), "eye": ((-.5, -1.2, 1.6), (.3, 4.4, 1.0), 26, (1200, 860)), "leg": ((-3.0, 2.9, 1.6), (-1.4, 5.7, 1.5), 30, (900, 1000)),
    "top": ((0, -1, 44), (0, -.9, 0), 36, (1200, 1100)), "back": ((5, 17, 5), (0, 0, 1), 26, (1200, 800)), "hut": ((6.0, -9.6, 1.65), (9.6, -8.0, 1.45), 26, (1100, 850)), "desk": ((7.2, -8.0, 1.62), (9.9, -8.1, 1.45), 28, (1000, 800)), "jizo": ((-4.6, -8.9, 1.2), (-4.9, -7.1, .55), 40, (900, 800)), "shrine": ((4.7, -8.9, 1.5), (5.5, -6.5, .7), 32, (1000, 850)), "deck": ((-5.2, -6.0, 1.7), (-9.6, -3.0, .7), 26, (1200, 800)),
    "yard": ((-4.6, -11.4, 1.7), (-6.2, -7.0, 1.1), 24, (1200, 800)), "torii": ((-2.6, -.2, 1.6), (.3, 5.6, 3.2), 26, (1000, 1000)), "side": ((22, -16, 9), (0, 0, 1), 32, (1200, 800)),
}
ROUTES = [("步道", 0.1, [(-6, -12), (-3, -10), (-1.9, -7.6), (-1.2, -5.8), (-.1, -2.7), (0, .4)]), ("平台", 0.1, [(-1.0, -3.4), (-4.6, -3.4), (-7.0, -3.2), (-7.9, -3.0), (-9.6, -2.6)]), ("柜台", 0.1, [(-3, -10), (4, -10.4), (6.6, -9.4), (7.6, -8.2)]), ("小祠", 0.1, [(4, -10.4), (5.2, -8.6), (5.4, -7.9)])]


def check(n, routes):
    """沿主要路线走一遍，照页面的规矩查可站面、碰撞盒、头顶（m13_waters.verify）。"""
    WT.ROUTES[n] = routes
    if not PART:
        WT.verify(n, COLL)


def main():
    for n in K.argv() or ["tenku", "tenku_far"]:
        setup(n)
        globals()[n]()
        bpy.context.view_layer.update()
        finish(n, 70000 if n.endswith("_far") else 5e6)
        if not n.endswith("_far"):
            check(n, ROUTES)
        shots(n, VIEWS if not n.endswith("_far") else {k: VIEWS[k] for k in ("wide", "side")})
        for o in list(COLL.objects):
            bpy.data.objects.remove(o)


if __name__ == "__main__":
    main()
