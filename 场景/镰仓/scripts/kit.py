"""镰仓场景的建模工具：坐标、网格、材质节点。

坐标（米）：原点在道口中心、轨顶高度。+Y 朝海（南），+X 在面海时的右手边（西），+Z 向上。
轨顶海拔 10.2 米（国土地理院 DEM1A），所以海面 z = -10.2。
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SEA = -10.2
WEB = os.environ.get('KAM_WEB') == '1'          # 网页版：植物减密、叶子放大，道砟只留在贴图里
AO = [os.environ.get('KAM_AO', '1') == '1']
R = random.Random(7)
RN = np.random.default_rng(7)


def lin(h):
    """'#rrggbb' → 线性 RGB"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


# ---------- 地形 ----------
PROFILE = [(-120, 14.0), (-95, 11.6), (-70, 8.3), (-45, 4.45), (-32, 3.0), (-24, 2.1), (-16, 1.3), (-8, .5), (-3.4, 0), (3, -.04), (6.5, .06), (10, -.08), (40, -.08)]
_px, _pz = zip(*PROFILE)


def curb_l(y):
    """日坂左侧（东）路沿的 X"""
    return float(np.interp(-y, [0, 3.7, 10.9, 28, 60], [-4.9, -4.6, -3.2, -.2, 4.0]))


def curb_r(y):
    return float(np.interp(-y, [0, 3.1, 4.1, 7.7, 10.8, 28, 60], [3.8, 3.8, 5.5, 7.2, 8.1, 9.6, 12.6]))


def ground(x, y):
    """路面高度：日坂按实测剖面；左上岔路（通往七里浜东）往左抬升"""
    k = max(-7.0, min(7.0, 0))
    z = sum(np.interp(y + o, _px, _pz) for o in (-1.5, 0, 1.5)) / 3
    if y < -15:
        side = max(0., curb_l(y) - .6 - x)
        z += side * .27 * min(1, (-15 - y) / 6) * (1 / (1 + side * .012))
    return float(z)


# ---------- 网格 ----------
def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


CUR = ['场景']


def use(name):
    CUR[0] = name
    return coll(name)


def link(ob):
    coll(CUR[0]).objects.link(ob)
    return ob


def obj(name, me, mats=(), loc=(0, 0, 0), rot=(0, 0, 0), smooth=None):
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(M(m) if isinstance(m, str) else m)
    if smooth is not None:
        me.polygons.foreach_set('use_smooth', [bool(smooth)] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot
    return link(o)


def dup(o, loc, rot=(0, 0, 0), scale=1):
    n = bpy.data.objects.new(o.name, o.data)
    n.location, n.rotation_euler = loc, rot
    n.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return link(n)


def np_mesh(name, V, F, uv=None, smooth=True, mat_idx=None):
    """V: (n,3)；F: (m,k) 同边数的面；uv: (n,2) 按顶点"""
    V, F = np.asarray(V, np.float32), np.asarray(F, np.int32)
    me = bpy.data.meshes.new(name)
    m, k = F.shape
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.ravel())
    me.loops.add(m * k)
    me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(m)
    me.polygons.foreach_set('loop_start', np.arange(0, m * k, k, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.full(m, smooth))
    if mat_idx is not None:
        me.polygons.foreach_set('material_index', np.asarray(mat_idx, np.int32))
    if uv is not None:
        me.uv_layers.new(name='UV').data.foreach_set('uv', np.asarray(uv, np.float32)[F.ravel()].ravel())
    me.update(calc_edges=True)
    return me


def from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    return me


def box(name, size, loc, mat, bevel=.006, rot=(0, 0, 0), seg=2):
    """size 全尺寸，loc 是中心"""
    if WEB:
        seg, bevel = 1, bevel if bevel >= .012 and max(size) < 6 else 0
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * .45), segments=seg, affect='EDGES', profile=.5)
    return obj(name, from_bm(name, bm), mat, loc, rot, smooth=False)


def slab(name, pts, z, h, mat, bevel=.012, zf=None):
    """平面多边形挤出；z 是顶面高度，或给 zf(x,y) 让顶面贴坡"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    bm.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = {v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)}
    for v in bm.verts:
        base = zf(v.co.x, v.co.y) if zf else z
        v.co.z = base if v in top else base - h
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        es = [e for e in bm.edges if e.verts[0] in top and e.verts[1] in top]
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=2, affect='EDGES', profile=.6)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return obj(name, from_bm(name, bm), mat, smooth=False)


def lathe(name, prof, mat, loc=(0, 0, 0), rot=(0, 0, 0), n=24, smooth=True):
    """prof: [(半径, z)…]，绕 z 旋转"""
    if WEB:
        n = max(7, int(n * .55)) if n > 7 else n
    P = np.array(prof, float)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = np.stack([np.outer(P[:, 0], np.cos(a)), np.outer(P[:, 0], np.sin(a)), np.repeat(P[:, 1:2], n, 1)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(n), indexing='ij')
    q = lambda a_, b_: a_ * n + b_ % n
    F = np.stack([q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)], -1).reshape(-1, 4)
    o = obj(name, np_mesh(name, V, F, smooth=smooth), mat, loc, rot)
    if smooth:
        o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


def cyl(name, r, h, loc, mat, rot=(0, 0, 0), n=20, r2=None, bevel=.0):
    """底面中心在 loc，沿局部 z 往上；r2 是顶端半径"""
    r2 = r if r2 is None else r2
    b = min(bevel, r * .4)
    p = [(0, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (0, h)] if b else [(0, 0), (r, 0), (r2, h), (0, h)]
    return lathe(name, p, mat, loc, rot, n)


def tube_mesh(name, paths, r, n=8):
    """一批折线 → 圆管，合成一个网格。paths: [ndarray(k,3)…]，r 单值或每条一个"""
    if WEB:
        n = max(4, int(n * .6))
    VV, FF, off = [], [], 0
    rs = r if hasattr(r, '__len__') else [r] * len(paths)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for P, rr in zip(paths, rs):
        P = np.asarray(P, float)
        rr = rr if np.ndim(rr) == 0 else np.asarray(rr)[:, None, None]           # 一条管子可以沿途变细
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        up = np.where(np.abs(T[:, 2:3]) > .95, [[1., 0, 0]], [[0, 0, 1.]])
        A = np.cross(T, up)
        A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
        for i in range(1, len(A)):
            if A[i] @ A[i - 1] < 0:
                A[i] = -A[i]
        B = np.cross(T, A)
        V = P[:, None] + rr * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])
        k = len(P)
        i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij')
        q = lambda s, t: off + s * n + t % n
        FF.append(np.stack([q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)], -1).reshape(-1, 4))
        VV.append(V.reshape(-1, 3))
        off += k * n
    return np_mesh(name, np.concatenate(VV), np.concatenate(FF))


def tube(name, pts, r, mat, n=8, smooth_pts=0):
    P = np.array(pts, float)
    if smooth_pts:
        P = spline(P, smooth_pts)
    return obj(name, tube_mesh(name, [P], r, n), mat)


def spline(P, k):
    """Catmull-Rom 加密"""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, k, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [P[-1:]])


def sag(a, b, s, n=28):
    """两点间的悬链（抛物线近似），s 是垂度"""
    t = np.linspace(0, 1, n)[:, None]
    P = np.array(a, float) * (1 - t) + np.array(b, float) * t
    P[:, 2] -= 4 * s * (t * (1 - t))[:, 0]
    return P


def join(name, obs):
    """合并一组对象（材质按名字归并）"""
    mats, bm = [], bmesh.new()
    for o in obs:
        me = o.data.copy()
        me.transform(o.matrix_basis)
        idx = []
        for m in o.data.materials:
            if m not in mats:
                mats.append(m)
            idx.append(mats.index(m))
        if idx:
            a = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get('material_index', a)
            me.polygons.foreach_set('material_index', np.array(idx, np.int32)[np.minimum(a, len(idx) - 1)])
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in obs:
        d = o.data
        bpy.data.objects.remove(o)
        if d.users == 0:
            bpy.data.meshes.remove(d)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    return link(o)


def group(fn, name, *a, **k):
    """跑 fn，把它新建的对象并成一个"""
    c = coll(CUR[0])
    had = set(c.objects)
    fn(*a, **k)
    return join(name, [o for o in c.objects if o not in had])


def text(name, s, size, loc, mat, rot=(math.pi / 2, 0, 0), ext=.0008, font=None, align='CENTER', vertical=False, sx=1.0, space=1.0):
    """文字做成很薄的网格贴在牌面上"""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = '\n'.join(s) if vertical else s
    cu.size, cu.extrude, cu.align_x, cu.align_y = size, ext, align, 'CENTER'
    cu.space_line = .92 * space if vertical else 1
    cu.resolution_u = 3
    cu.font = FONT(font)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(cu)
    if sx != 1:
        me.transform(Matrix.Diagonal((sx, 1, 1, 1)))
    me.materials.clear()
    return obj(name, me, mat, loc, rot, smooth=False)


_F = {}


def FONT(path=None):
    path = path or '/System/Library/Fonts/Hiragino Sans GB.ttc'
    if path not in _F:
        _F[path] = bpy.data.fonts.load(path)
    return _F[path]


# ---------- 材质 ----------
class G:
    """节点小语言：每个方法返回输出口，数值、颜色、输出口可以混着传"""

    def __init__(s, name, coord='world'):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.cache = {}
        s.P = s.geo('Position') if coord == 'world' else s.n('ShaderNodeTexCoord').outputs[{'object': 3, 'uv': 2, 'gen': 0}[coord]]

    def n(s, typ, ins=None, **props):
        x = s.t.nodes.new(typ)
        for k, v in props.items():
            setattr(x, k, v)
        for k, v in (ins or {}).items():
            s.put(x.inputs[k], v)
        return x

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = (*lin(v), 1)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA':
            sock.default_value = (*v, 1)
        elif v is not None:
            sock.default_value = v

    def geo(s, out):
        if 'geo' not in s.cache:
            s.cache['geo'] = s.t.nodes.new('ShaderNodeNewGeometry')
        return s.cache['geo'].outputs[out]

    def xyz(s, v=None):
        k = ('xyz', id(v))
        if k not in s.cache:
            s.cache[k] = s.n('ShaderNodeSeparateXYZ', {0: v or s.P}).outputs
        return s.cache[k]

    def vec(s, x, y, z):
        return s.n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z}).outputs[0]

    def scale(s, v, sc):
        return s.n('ShaderNodeMapping', {0: v or s.P, 3: sc if hasattr(sc, '__len__') else (sc,) * 3}).outputs[0]

    def noise(s, sc, det=4, ro=.55, v=None, dist=0, color=False):
        return s.n('ShaderNodeTexNoise', {0: v or s.P, 2: sc, 3: det, 4: ro, 8: dist}).outputs[1 if color else 0]

    def vor(s, sc, v=None, feature='F1', out=0, rand=1):
        return s.n('ShaderNodeTexVoronoi', {0: v or s.P, 2: sc, 8: rand} if feature != 'DISTANCE_TO_EDGE' else {0: v or s.P, 2: sc}, feature=feature).outputs[out]

    def m2(s, op, a, b=None, c=None, clamp=False):
        x = s.t.nodes.new('ShaderNodeMath')
        x.operation, x.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(x.inputs[i], v)
        return x.outputs[0]

    def mul(s, a, b, clamp=False): return s.m2('MULTIPLY', a, b, clamp=clamp)
    def add(s, a, b, clamp=False): return s.m2('ADD', a, b, clamp=clamp)
    def sub(s, a, b, clamp=False): return s.m2('SUBTRACT', a, b, clamp=clamp)
    def inv(s, a): return s.sub(1.0, a)

    def ss(s, x, a, b, lo=0., hi=1.):
        """平滑阶梯"""
        return s.n('ShaderNodeMapRange', {0: x, 1: a, 2: b, 3: lo, 4: hi}, interpolation_type='SMOOTHSTEP').outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        x = s.t.nodes.new('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', mode
        s.put(x.inputs[0], f), s.put(x.inputs[6], a), s.put(x.inputs[7], b)
        return x.outputs[2]

    def mf(s, f, a, b):
        return s.n('ShaderNodeMix', {0: f, 2: a, 3: b}).outputs[0]

    def ramp(s, f, stops):
        x = s.n('ShaderNodeValToRGB', {0: f})
        e = x.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position, el.color = p, (*lin(c), 1) if isinstance(c, str) else (c, c, c, 1)
        return x.outputs[0]

    def img(s, path, v, nc=True, ext='EXTEND'):
        im = bpy.data.images.load(path, check_existing=True)
        if nc:
            im.colorspace_settings.name = 'Non-Color'
        x = s.n('ShaderNodeTexImage', {0: v}, extension=ext)
        x.image = im
        return x.outputs

    def bump(s, h, dist, strength=1., nrm=None):
        d = {0: strength, 1: dist, 3: h}
        if nrm is not None:
            d[4] = nrm
        return s.n('ShaderNodeBump', d).outputs[0]

    def ao(s, dist):
        if not AO[0]:
            return s.n('ShaderNodeValue').outputs[0] if False else s.m2('ADD', 1., 0.)
        return s.n('ShaderNodeAmbientOcclusion', {1: dist}, samples=4, only_local=False).outputs[1]

    def rnd(s):
        return s.n('ShaderNodeObjectInfo').outputs[5]

    def isl(s):
        return s.geo('Random Per Island')

    def bsdf(s, base, rough=.6, metal=0., nrm=None, **kw):
        ids = dict(alpha=4, ior=3, sss=9, sssr=10, spec=14, trans=19, coat=22, coatr=23, em=30, ems=31, sheen=27, thin=5)
        d = {0: base, 2: rough, 1: metal}
        if nrm is not None:
            d[6] = nrm
        for k, v in kw.items():
            d[ids[k]] = v
        return s.n('ShaderNodeBsdfPrincipled', d).outputs[0]

    def out(s, sh):
        s.n('ShaderNodeOutputMaterial', {0: sh})
        return s.m


MATS, _M = {}, {}


def mat(fn):
    MATS[fn.__name__] = fn
    return fn


def M(name):
    if name not in _M:
        _M[name] = MATS[name]()
    return _M[name]


def reset():
    _M.clear()
    _F.clear()
