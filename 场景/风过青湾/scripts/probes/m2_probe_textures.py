"""M2 纹理小样（技术验证，不是资产；只渲染，不保存 .blend）。

验证三件事：
  1) 用 numpy 逐笔画出可平铺的笔触贴图（树皮 / 石面 / 地面近景笔触）；
  2) 同一张贴图配一张“破边场”，把明暗交界线打成笔触边，而不是平滑渐变；
  3) 草毯逐簇带色相抖动（实例属性），不再依赖着色器里的程序噪声。
全部用图片贴图、顶点属性和实例属性表达，Blender 与浏览器可以共用。

用法（接在草毯/树冠小样后面，同一个 Blender 进程；后台运行，不保存）：
  TEXPROBE_OUT=<输出目录> TEXPROBE_TAG=<标签> Blender -b 风过青湾_v001_M1地貌.blend \
      --python scripts/probes/m2_probe_carpet_canopy.py --python scripts/probes/m2_probe_textures.py -- <输出目录> <标签>
可选环境变量：
  TEXPROBE_PARTS  默认 bark,rock,ground,carpet；设成 none 可以出“没有纹理”的同机位对照
  TEXPROBE_CAMS   默认 CAM_BankDetail,CAM_TexTrunk,CAM_TexStone
任务方案见 美术参考/M2河弯样区_精细建模任务方案.md 的“纹理与笔触”一节。
"""
import bpy, sys, os, math, time, importlib.util
import numpy as np
from mathutils import Vector

SCRIPTS = os.environ.get("WB_SCRIPTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
if not os.path.exists(os.path.join(SCRIPTS, "build_m2_bank_veg.py")):
    SCRIPTS = "/Users/temptrip/Desktop/test/JPL/场景/风过青湾/scripts"
spec = importlib.util.spec_from_file_location("wb_m2t", os.path.join(SCRIPTS, "build_m2_bank_veg.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
B, W = m.B, m.W
OUT = os.environ["TEXPROBE_OUT"].rstrip("/") + "/"
TAG = os.environ.get("TEXPROBE_TAG", "a")
CAMS = [c for c in os.environ.get("TEXPROBE_CAMS", "CAM_BankDetail,CAM_TexTrunk,CAM_TexStone").split(",") if c]
PARTS = os.environ.get("TEXPROBE_PARTS", "bark,rock,ground,carpet").split(",")
WIND = math.atan2(W.WIND_DIR[1], W.WIND_DIR[0])
st = m.Site()
sc = bpy.data.scenes["JPL_Windbay"]
os.makedirs(OUT, exist_ok=True)


def s3(h):
    return np.array(B.hexc(h), np.float32)


# ============================================================================ 1) 笔触画布
class Canvas:
    """在 sRGB 画面色里逐笔作画。col = 颜色；brk = 每一笔带的破边值（0..1），供着色器扰动明暗阈值。两个方向都可平铺。"""

    def __init__(self, H, Wd, base, brk0=0.5):
        self.H, self.W = H, Wd
        self.col = np.empty((H, Wd, 3), np.float32)
        self.col[:] = base
        self.brk = np.full((H, Wd), brk0, np.float32)
        self.n = 0

    def stroke(self, rng, cx, cy, ang, length, width, color, brk, dry=0.5, taper=0.7, soft=1.2, opacity=1.0, bristle=0.05):
        c, s = math.cos(ang), math.sin(ang)
        hx = int(0.5 * (abs(c) * length + abs(s) * width)) + 3
        hy = int(0.5 * (abs(s) * length + abs(c) * width)) + 3
        if 2 * hx + 1 > self.W or 2 * hy + 1 > self.H:
            return
        xs = np.arange(-hx, hx + 1)
        ys = np.arange(-hy, hy + 1)
        X, Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
        u = X * c + Y * s
        v = -X * s + Y * c
        t = u / length + 0.5
        tc = np.clip(t, 0.0, 1.0)
        head = np.clip(tc / 0.10, 0.0, 1.0) ** 0.5                       # 起笔圆
        tail = 1.0 - taper * np.clip((tc - 0.5) / 0.5, 0.0, 1.0) ** 1.8  # 收笔渐细
        wob = np.interp(tc * 15.0, np.arange(16), rng.random(16).astype(np.float32))   # 笔边轻微起伏
        hw = 0.5 * width * head * tail * (0.86 + 0.28 * wob)
        a = np.clip((hw - np.abs(v)) / soft + 0.5, 0.0, 1.0) * ((t >= 0.0) & (t <= 1.0))
        nb = max(4, int(width / 3.0))                                     # 鬃毛：横向一维噪声
        br = rng.random(nb + 2).astype(np.float32)
        bn = np.interp(np.clip((v / max(width, 1e-3) + 0.5) * nb, 0, nb), np.arange(nb + 2), br)
        a = a * np.where(bn < dry * np.clip((tc - 0.45) / 0.55, 0.0, 1.0) * 0.9, 0.0, 1.0) * opacity   # 干笔：收笔处拉出缝
        val = 1.0 + bristle * (bn - 0.5) * 2.0
        ix = np.ix_((int(round(cy)) + ys) % self.H, (int(round(cx)) + xs) % self.W)
        self.col[ix] = self.col[ix] * (1.0 - a[..., None]) + (np.asarray(color, np.float32)[None, None, :] * val[..., None]) * a[..., None]
        self.brk[ix] = self.brk[ix] * (1.0 - a) + brk * a
        self.n += 1


def blur_wrap(a, sigma):
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy)), s=a.shape).astype(np.float32)


def save_img(img, name):
    img.filepath_raw = OUT + name
    img.file_format = "PNG"
    img.save()


def images(prefix, cv, brk_sigma=1.5):
    col = B.to_image(prefix + "_col", np.clip(cv.col, 0, 1), colorspace="sRGB")
    b = np.clip(blur_wrap(cv.brk, brk_sigma), 0, 1)
    brk = B.to_image(prefix + "_brk", np.repeat(b[..., None], 3, 2), colorspace="Non-Color")
    save_img(col, "tex_%s_%s_col.png" % (TAG, prefix))
    save_img(brk, "tex_%s_%s_brk.png" % (TAG, prefix))
    return col, brk


def tex_bark(H=1024, Wd=512, span_u=1.6, seed=11):
    """树皮：纵向宽笔带（u 横向绕干，v 沿干）。存的是“中性光下的固有色”，受光/背光的色相由材质给。"""
    rng = np.random.default_rng(seed)
    px = Wd / span_u
    cv = Canvas(H, Wd, s3("#C3B596"))
    tones = [s3(h) for h in ("#D2C6A6", "#C8BA99", "#BBAE8F", "#B0A486", "#C2B08A", "#B9BBA6")]
    P = [0.20, 0.26, 0.20, 0.10, 0.14, 0.10]
    def run(count, L0, L1, w0, w1, jit, dry, cols, probs, brk_rng, soft=1.6, opacity=1.0):
        for _ in range(count):
            ang = math.pi / 2 * (1 if rng.random() < 0.5 else -1) + rng.normal(0, jit)
            cv.stroke(rng, rng.uniform(0, Wd), rng.uniform(0, H), ang, rng.uniform(L0, L1) * px, rng.uniform(w0, w1) * px,
                      cols[rng.choice(len(cols), p=probs)] * rng.uniform(0.97, 1.03), rng.uniform(*brk_rng), dry=dry, soft=soft, opacity=opacity)
    area = H * Wd / px / px
    zone = [s3(h) for h in ("#D6CAAA", "#B4A98C", "#C9BC9C", "#A99E82")]
    run(int(area * 6), 0.9, 1.45, 0.28, 0.42, 0.05, 0.0, zone, [0.3, 0.25, 0.25, 0.2], (0.3, 0.7), soft=22.0, opacity=0.75)   # 大色区
    run(int(area * 1.8 / (1.1 * 0.17)), 0.7, 1.5, 0.10, 0.24, 0.05, 0.5, tones, P, (0.12, 0.88), opacity=0.8)        # 宽长笔
    run(int(area * 0.35 / (0.5 * 0.07)), 0.3, 0.7, 0.05, 0.09, 0.08, 0.7, tones, P, (0.2, 0.8), opacity=0.8)         # 中笔
    run(int(area * 1.0), 0.25, 0.8, 0.008, 0.016, 0.05, 0.3, [s3("#7A705B"), s3("#877D67")], [0.6, 0.4], (0.0, 0.12))   # 少量断裂暗线
    run(int(area * 0.8), 0.3, 0.9, 0.010, 0.02, 0.05, 0.6, [s3("#E3DAC4"), s3("#DAD6C9")], [0.6, 0.4], (0.85, 1.0))    # 少量亮筋
    return cv


def tex_rock(S=768, span=1.2, seed=21):
    """石面：顺着一个主方向的宽短笔，三四个相近的暖灰，极少暗坑；不刻裂纹。"""
    rng = np.random.default_rng(seed)
    px = S / span
    cv = Canvas(S, S, s3("#D2C8B0"))
    tones = [s3(h) for h in ("#D9CFB7", "#D2C8B0", "#CABFA6", "#D4C8AA", "#CECDBB")]
    P = [0.24, 0.28, 0.2, 0.16, 0.12]
    def run(count, L0, L1, w0, w1, jit, dry, cols, probs, brk_rng, soft=3.0, bristle=0.02):
        for _ in range(count):
            ang = rng.normal(0, jit) + (math.pi if rng.random() < 0.5 else 0.0)
            cv.stroke(rng, rng.uniform(0, S), rng.uniform(0, S), ang, rng.uniform(L0, L1) * px, rng.uniform(w0, w1) * px,
                      cols[rng.choice(len(cols), p=probs)] * rng.uniform(0.98, 1.02), rng.uniform(*brk_rng), dry=dry, taper=0.5, soft=soft, bristle=bristle)
    area = span * span
    run(int(area * 2.6 / (0.55 * 0.22)), 0.35, 0.8, 0.14, 0.30, 0.22, 0.35, tones, P, (0.1, 0.9))
    run(int(area * 0.25 / (0.22 * 0.07)), 0.15, 0.3, 0.05, 0.10, 0.4, 0.5, tones, P, (0.2, 0.8))
    run(int(area * 4), 0.03, 0.08, 0.012, 0.026, 1.2, 0.0, [s3("#9A917C"), s3("#A69E8A")], [0.5, 0.5], (0.0, 0.15), soft=1.2)
    return cv


def tex_ground(S=1024, span=6.0, seed=31):
    """地面近景笔触：顺风的叶形短笔。存的是乘数的一半（0.5 = 不变），均值保持中性，不改整体草色。"""
    rng = np.random.default_rng(seed)
    px = S / span
    cv = Canvas(S, S, np.array([0.5, 0.5, 0.5], np.float32))
    mult = np.array([(1.0, 1.0, 1.0), (1.14, 1.07, 0.78), (0.80, 0.97, 1.10), (1.06, 0.94, 0.70), (0.72, 0.86, 0.84),
                     (1.32, 1.26, 1.40)], np.float32) * 0.5
    P = [0.34, 0.22, 0.16, 0.10, 0.15, 0.03]
    n = int(span * span * 3.0 / (0.29 * 0.06))
    for _ in range(n):
        k = rng.choice(len(P), p=P)
        cv.stroke(rng, rng.uniform(0, S), rng.uniform(0, S), rng.normal(0, 0.22), rng.uniform(0.16, 0.42) * px, rng.uniform(0.035, 0.085) * px,
                  mult[k] * rng.uniform(0.97, 1.03), rng.random(), dry=0.15, taper=0.95, soft=1.0, bristle=0.02)
    mean = cv.col.reshape(-1, 3).mean(0)
    cv.col *= (0.5 / mean)[None, None, :]              # 归一：整体不偏色、不变亮
    return cv


# ============================================================================ 2) 网格
def mesh_obj(name, V, F, uv=None, attrs=None, mat=None, smooth=True, coll="WB_Vegetation"):
    ob, me = B.fresh_mesh_object(name, coll)
    V = np.asarray(V, np.float32)
    me.from_pydata(V.tolist(), [], F)
    me.update()
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        li = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", li)
        lay.data.foreach_set("uv", np.asarray(uv, np.float32)[li].ravel())
    for k, a in (attrs or {}).items():
        me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(a, np.float32))
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth, bool))
    if mat:
        me.materials.append(mat)
    return ob


def resample(pts, radii, k=3):
    pts, radii = np.asarray(pts, float), np.asarray(radii, float)
    t = np.arange(len(pts))
    tt = np.linspace(0, len(pts) - 1, (len(pts) - 1) * k + 1)
    # Catmull-Rom
    def cr(p):
        p = np.asarray(p, float)
        pe = np.concatenate([p[:1] * 2 - p[1:2], p, p[-1:] * 2 - p[-2:-1]])
        out = []
        for x in tt:
            i = min(int(x), len(p) - 2)
            f = x - i
            p0, p1, p2, p3 = pe[i], pe[i + 1], pe[i + 2], pe[i + 3]
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3))
        return np.array(out)
    return cr(pts), np.interp(tt, t, radii)


def tube_uv(acc, pts, radii, sides=10, flare=0.0, phase=0.0, krep=1, tile_v=3.2, v0=0.0):
    """环管：每圈多一列接缝顶点，u = 绕干角度 × krep，v = 弧长 / tile_v。"""
    pts, radii = resample(pts, radii)
    n = len(pts)
    tan = np.gradient(pts, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    nrm = np.cross(tan[0], [0.0, 1.0, 0.0])
    nrm /= np.linalg.norm(nrm)
    seg = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    base = len(acc["V"])
    for i, (p, t, r) in enumerate(zip(pts, tan, radii)):
        nrm = nrm - t * np.dot(nrm, t)
        nrm /= np.linalg.norm(nrm)
        bn = np.cross(t, nrm)
        fl = flare * max(0.0, 1.0 - seg[i] / 0.9)
        for j in range(sides + 1):
            a = 2 * math.pi * j / sides
            rr = r * (1.0 + fl * (0.55 + 0.45 * math.cos(3 * a + phase) + 0.2 * math.cos(5 * a + 1.3)))
            acc["V"].append(p + rr * (math.cos(a) * nrm + math.sin(a) * bn))
            acc["UV"].append((krep * j / sides, v0 + seg[i] / tile_v))
    for i in range(n - 1):
        for j in range(sides):
            a0, a1 = base + i * (sides + 1) + j, base + (i + 1) * (sides + 1) + j
            acc["F"].append((a0, a0 + 1, a1 + 1, a1))


def boulder(name, size, seed, mat, squash=(1.0, 0.8, 0.62), cuts=3):
    """圆砾：细分球 + 低频起伏 + 几刀柔和的切面，平滑着色（不是低面数棱块）。"""
    import bmesh
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    v = np.array([x.co[:] for x in bm.verts])
    f = [[x.index for x in face.verts] for face in bm.faces]
    bm.free()
    o = rng.uniform(0, 50, 3)
    lump = (W.perlin(v[:, 0] * 1.3 + o[0], v[:, 1] * 1.3 + o[1], 5) + W.perlin(v[:, 1] * 1.3 + o[1], v[:, 2] * 1.3 + o[2], 6)
            + W.perlin(v[:, 0] * 1.3 + o[2], v[:, 2] * 1.3 + o[0], 7))
    v = v * (1.0 + 0.14 * lump[:, None])
    for _ in range(cuts):
        nrm = rng.normal(0, 1, 3)
        nrm[2] = abs(nrm[2]) * 0.8 + 0.15
        nrm /= np.linalg.norm(nrm)
        h = rng.uniform(0.62, 0.86)
        v = v - nrm[None, :] * (np.clip(v @ nrm - h, 0, None) * 0.9)[:, None]
    v = v * np.array(squash)
    v[:, 2] = np.where(v[:, 2] < -0.22, -0.22 + (v[:, 2] + 0.22) * 0.3, v[:, 2])
    v = v * (size * 0.5)
    hg = (v[:, 2] - v[:, 2].min()) / (v[:, 2].max() - v[:, 2].min())
    return mesh_obj(name, v, f, attrs={"wet": np.zeros(len(v)), "hgt": hg}, mat=mat)


# ============================================================================ 3) 材质（图片贴图 + 属性，两端可共用）
def raw_lit(nt):
    return m._lit(nt, None, None)      # 白色漫反射亮度，实测 = 0.354 + 1.213 × max(N·L, 0) × 阴影：阴影里 0.354，正对太阳 1.567


def banded(nt, tex, brk, raw, shade_t, mid_t, top_t, b1=(0.52, 0.80, 0.30), b2=(1.20, 1.50, 0.50)):
    """三段明暗：背光 / 受光 / 最亮。阈值先加上（破边值−0.5）×幅度，交界线就跟着笔触走。
    第一档幅度不超过 2×(下限−0.354)，这样完全在阴影里的面不会冒出受光笔触。"""
    d = nt.math("SUBTRACT", brk, 0.5)
    s1 = nt.smooth(nt.math("ADD", raw, nt.math("MULTIPLY", d, b1[2])), b1[0], b1[1])
    s2 = nt.smooth(nt.math("ADD", raw, nt.math("MULTIPLY", d, b2[2])), b2[0], b2[1])
    shade = nt.mix(1.0, tex, shade_t, "MULTIPLY")
    col = nt.mix(s1, shade, nt.mix(1.0, tex, mid_t, "MULTIPLY"))
    return nt.mix(s2, col, nt.mix(1.0, tex, top_t, "MULTIPLY"))


def mat_bark_tex(col, brk):
    mt, nt = B.new_mat("MAT_Probe_BarkTex")
    uv = nt.node("ShaderNodeTexCoord")
    tc = nt.node("ShaderNodeTexImage", image=col, interpolation="Linear", extension="REPEAT")
    tb = nt.node("ShaderNodeTexImage", image=brk, interpolation="Cubic", extension="REPEAT")
    nt.link(uv.outputs["UV"], tc.inputs["Vector"])
    nt.link(uv.outputs["UV"], tb.inputs["Vector"])
    hgt = nt.node("ShaderNodeAttribute", attribute_name="hgt").outputs["Fac"]
    shade_t = nt.mix(hgt, (0.30, 0.50, 0.66, 1.0), (0.21, 0.26, 0.20, 1.0))     # 近地开阔处偏蓝灰，冠下偏橄榄褐
    c = banded(nt, tc.outputs["Color"], tb.outputs["Color"], raw_lit(nt), shade_t, (0.86, 0.835, 0.56, 1.0), (1.44, 1.26, 0.96, 1.0))
    nt.emit(nt.haze(c))
    return mt


def mat_rock_tex(col, brk, tile=1.2):
    mt, nt = B.new_mat("MAT_Probe_RockTex")
    tcn = nt.node("ShaderNodeTexCoord")
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    nt.link(tcn.outputs["Object"], mp.inputs["Vector"])
    tc = nt.node("ShaderNodeTexImage", image=col, interpolation="Linear", projection="BOX", projection_blend=0.25)
    tb = nt.node("ShaderNodeTexImage", image=brk, interpolation="Cubic", projection="BOX", projection_blend=0.25)
    nt.link(mp.outputs[0], tc.inputs["Vector"])
    nt.link(mp.outputs[0], tb.inputs["Vector"])
    hg = nt.node("ShaderNodeAttribute", attribute_name="hgt").outputs["Fac"]
    tex = nt.mix(1.0, tc.outputs["Color"], nt.mix(hg, (0.88, 0.93, 1.0, 1.0), (1.05, 1.0, 0.93, 1.0)), "MULTIPLY")
    c = banded(nt, tex, tb.outputs["Color"], raw_lit(nt), (0.22, 0.33, 0.40, 1.0), (0.88, 0.79, 0.56, 1.0),
               (1.24, 1.20, 1.15, 1.0), b2=(1.10, 1.40, 0.50))
    wet = nt.node("ShaderNodeAttribute", attribute_name="wet").outputs["Fac"]
    c = nt.mix(wet, c, nt.mix(1.0, tc.outputs["Color"], (0.10, 0.15, 0.15, 1.0), "MULTIPLY"))
    nt.emit(nt.haze(c))
    return mt


def ground_detail(img, tile=6.0, near=6.0, far=28.0):
    """给 M1 地表材质叠一层近景笔触（只在这个后台副本里改，不保存）。乘数均值为 1，远处淡出。"""
    mt = bpy.data.materials["MAT_Terrain_Core"]
    tr = mt.node_tree
    tex = next(n for n in tr.nodes if n.bl_idname == "ShaderNodeTexImage")
    targets = [l.to_socket for l in tex.outputs["Color"].links]
    geo = tr.nodes.new("ShaderNodeNewGeometry")
    mp = tr.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, -WIND)
    mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    tr.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    dt = tr.nodes.new("ShaderNodeTexImage")
    dt.image, dt.extension, dt.interpolation = img, "REPEAT", "Linear"
    tr.links.new(mp.outputs[0], dt.inputs["Vector"])
    x2 = tr.nodes.new("ShaderNodeVectorMath")
    x2.operation = "SCALE"
    x2.inputs["Scale"].default_value = 2.0
    tr.links.new(dt.outputs["Color"], x2.inputs[0])
    cam = tr.nodes.new("ShaderNodeCameraData")
    fd = tr.nodes.new("ShaderNodeMapRange")
    fd.interpolation_type = "SMOOTHSTEP"
    fd.inputs["From Min"].default_value, fd.inputs["From Max"].default_value = far, near
    tr.links.new(cam.outputs["View Distance"], fd.inputs["Value"])
    def mix(blend, fac, a, b):
        n = tr.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", blend
        ins = {s.identifier: s for s in n.inputs}
        for key, val in (("Factor_Float", fac), ("A_Color", a), ("B_Color", b)):
            if isinstance(val, bpy.types.NodeSocket):
                tr.links.new(val, ins[key])
            else:
                ins[key].default_value = val
        return next(o for o in n.outputs if o.identifier == "Result_Color")
    det = mix("MIX", fd.outputs[0], (1, 1, 1, 1), x2.outputs[0])
    out = mix("MULTIPLY", 1.0, tex.outputs["Color"], det)
    for t in targets:
        tr.links.new(out, t)


def carpet_tint():
    """草毯逐簇色相：成片的冷暗斑 + 偏黄区 + 逐簇抖动 + 少量淡色高光。写成点属性，实例化后材质按实例读取。"""
    ob = bpy.data.objects["VEG_Probe_Carpet"]
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    c, s = math.cos(WIND), math.sin(WIND)
    u, v = co[:, 0] * c + co[:, 1] * s, -co[:, 0] * s + co[:, 1] * c
    rank = lambda a: np.argsort(np.argsort(a)) / max(len(a) - 1, 1)
    q1 = rank(W.perlin(u / 3.4, v / 0.95, 5) + 0.5 * W.perlin(u / 1.3 + 9.1, v / 0.4 + 3.3, 6))
    q2 = rank(W.perlin(u / 5.0 + 31.7, v / 1.6 + 12.9, 9))
    rng = np.random.default_rng(7)
    tint = np.ones((n, 3), np.float32)
    dark = q1 < 0.24
    tint[(q2 > 0.68) & ~dark] = (1.12, 1.05, 0.80)
    tint[dark] = (0.72, 0.88, 0.86)
    k = rng.random(n)
    tint[(k < 0.15) & ~dark] *= np.array((0.86, 0.98, 1.08), np.float32)
    tint[k > 0.90] *= np.array((1.06, 0.96, 0.74), np.float32)
    tint[rng.random(n) < 0.03] = (1.30, 1.24, 1.38)
    tint *= rng.uniform(0.94, 1.06, (n, 1)).astype(np.float32)
    a = me.attributes.get("tint") or me.attributes.new("tint", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", tint.ravel())
    # 材质原地重建：地表色 × 实例色相 × 根到尖渐变，不再用程序噪声
    mt = bpy.data.materials["MAT_Probe_Carpet"]
    nt = B.NT(mt.node_tree)
    geo = nt.node("ShaderNodeNewGeometry")
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    mp.inputs["Scale"].default_value = (1 / 2800.0, 1 / 2800.0, 0.0)
    nt.link(geo.outputs["Position"], mp.inputs["Vector"])
    tex = nt.node("ShaderNodeTexImage", image=bpy.data.images["TEX_Terrain_Core"], interpolation="Cubic", extension="EXTEND")
    nt.link(mp.outputs[0], tex.inputs["Vector"])
    ti = nt.node("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="tint").outputs["Vector"]
    grad = nt.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]
    col = nt.mix(1.0, nt.mix(1.0, tex.outputs["Color"], ti, "MULTIPLY"), grad, "MULTIPLY")
    nt.emit(nt.haze(nt.mix(m._lit(nt, 0.42, 1.3, up=True), m._shade(nt, col), col)))


# ============================================================================ 4) 组装
t0 = time.time()
if "bark" in PARTS:
    bc, bb = images("TEX_Probe_Bark", tex_bark())
    old = bpy.data.objects["VEG_Tree_Bank_Trunk"]
    acc = {"V": [], "F": [], "UV": []}
    tube_uv(acc, [(0, 0, -0.5), (0.02, 0, 0.25), (0.1, 0.0, 1.2), (0.33, 0.08, 2.4), (0.5, 0.15, 3.4)], [0.62, 0.52, 0.44, 0.38, 0.34],
            sides=14, flare=0.55, phase=0.7, krep=2)
    tube_uv(acc, [(0.5, 0.15, 3.3), (0.25, 0.6, 4.8), (-0.45, 1.35, 6.4), (-1.15, 1.95, 8.0), (-1.6, 2.3, 9.4)], [0.29, 0.24, 0.17, 0.11, 0.05], v0=0.37)
    tube_uv(acc, [(0.5, 0.15, 3.3), (1.4, -0.3, 4.4), (2.6, -0.9, 5.6), (3.6, -1.6, 6.9), (4.3, -2.0, 8.0)], [0.26, 0.21, 0.14, 0.09, 0.045], v0=0.11)
    tube_uv(acc, [(0.3, 0.06, 2.3), (1.25, -0.85, 3.15), (2.6, -2.0, 3.65), (4.0, -3.1, 3.85), (5.2, -4.0, 3.7)], [0.19, 0.16, 0.12, 0.08, 0.04], v0=0.63)
    for pts_ in ([(-0.45, 1.35, 6.4), (-1.8, 0.9, 7.2), (-2.9, 0.9, 8.0)], [(2.6, -0.9, 5.6), (2.5, -0.4, 7.4), (2.6, -0.5, 9.0)],
                 [(0.25, 0.6, 4.8), (0.5, 1.9, 6.0), (0.4, 3.1, 7.3)], [(1.4, -0.3, 4.4), (0.4, -1.5, 6.2), (-0.4, -2.2, 7.8)]):
        tube_uv(acc, pts_, [0.11, 0.075, 0.04], sides=8, v0=float(len(acc["V"]) % 7) / 7)
    V = np.array(acc["V"])
    hgt = W.smoothstep(0.8, 4.5, V[:, 2])
    tr = mesh_obj("VEG_Probe_TrunkUV", V, acc["F"], uv=np.array(acc["UV"]), attrs={"hgt": hgt}, mat=mat_bark_tex(bc, bb))
    tr.location, tr.rotation_euler = old.location, old.rotation_euler
    old.hide_render = True
    print("bark: strokes ok, trunk verts", len(V), "%.1fs" % (time.time() - t0))

if "rock" in PARTS:
    t1 = time.time()
    rc, rb = images("TEX_Probe_Rock", tex_rock())
    mr = mat_rock_tex(rc, rb)
    for o in list(bpy.data.objects):
        if o.name.startswith("VEG_Stone_"):
            o.hide_render = True
    rocks = [("A", 1080.0, 1.4, 1.5, 0.36, 3, (1.0, 0.8, 0.62), 0.6), ("B", 1066.0, 4.0, 1.15, 0.40, 5, (1.0, 0.85, 0.7), 2.2),
             ("C", 1077.2, -0.15, 1.1, 0.62, 8, (1.0, 0.7, 0.3), 1.2), ("D", 1082.6, 3.2, 0.7, 0.38, 13, (1.0, 0.8, 0.66), 4.0)]
    for nm, s_, d_, size, sink, seed, sq, yaw in rocks:
        ob = boulder("VEG_Probe_Rock_" + nm, size, seed, mr, squash=sq)
        p, _, _ = st.at(s_, m.SIDE_SW, d_)
        _, _, _, wl = st.frame(s_)
        zs = np.array([v.co.z for v in ob.data.vertices])
        hz = zs.max() - zs.min()
        base = max(p.z, wl - 0.25) if d_ < 0.3 else p.z
        ob.location = (p.x, p.y, base - zs.min() - sink * hz)
        ob.rotation_euler = (0.0, 0.0, yaw)
        wetline = (max(wl, base) + 0.08) - ob.location.z            # 水线或地面以上 8 cm 内是湿带
        ob.data.attributes["wet"].data.foreach_set("value", (1.0 - W.smoothstep(wetline - 0.03, wetline + 0.05, zs)).astype(np.float32))
        print("rock", nm, "at (%.1f, %.1f, %.2f) size %.2f" % (p.x, p.y, ob.location.z, size))
    print("rock: %.1fs" % (time.time() - t1))

if "ground" in PARTS:
    t1 = time.time()
    cvg = tex_ground()
    gimg = B.to_image("TEX_Probe_GroundStroke", np.clip(cvg.col, 0, 1), colorspace="Non-Color")
    save_img(gimg, "tex_%s_TEX_Probe_GroundStroke.png" % TAG)
    ground_detail(gimg)
    print("ground: strokes", cvg.n, "%.1fs" % (time.time() - t1))

if "carpet" in PARTS:
    carpet_tint()

# 近看机位
tree = bpy.data.objects["VEG_Tree_Bank_Trunk"].location
p = Vector((tree.x + 0.6, tree.y - 6.5, 0.0))
p.z = st.ground(p.x, p.y)[0] + 1.6
m._aim(m._camera("CAM_TexTrunk", 35.0), p, Vector((tree.x + 0.25, tree.y, tree.z + 2.6)))
pa, _, _ = st.at(1080.0, m.SIDE_SW, 1.4)            # 大石 A 的落点；没有建石头时机位也在同一处
q = Vector((pa.x + 2.6, pa.y - 2.3, 0.0))
q.z = st.ground(q.x, q.y)[0] + 1.15
m._aim(m._camera("CAM_TexStone", 35.0), q, Vector((pa.x, pa.y, pa.z + 0.35)))

for c in CAMS:
    if c not in bpy.data.objects:
        print("skip camera", c)
        continue
    sc.camera = bpy.data.objects[c]
    sc.render.filepath = OUT + "tex_%s_%s.png" % (TAG, c)
    t1 = time.time()
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print("rendered", c, "%.1fs" % (time.time() - t1))
print("texture probe done %.1fs" % (time.time() - t0))

