"""网页版导出：把道口场景按“固有色 / 天光 / 灯光”三层分开烤，运行时再乘上当时的天色，才能跟着时段、天气、季节变。
    KAM_WEB=1 Blender -b --factory-startup -P web_export.py -- <输出目录> [步骤,步骤…]
步骤前先写地点：a 高校前道口，b 七里滨行合桥（各自一套文件，名字带 _a / _b）。
步骤：height 高度和挡路格子；ground 地面贴图（正上方正交渲）；props 建筑和道具、植物（顶点色）；train 电车。
坐标仍是道口本地坐标（+Y 朝海，轨顶 z=0），放进大世界的平移旋转写在 kamakura.json。
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
os.environ['KAM_WEB'], os.environ['KAM_AO'] = '1', '0'                     # 凹角的暗由天光那一层管，固有色里不再带遮蔽
import kit  # noqa
import shot  # noqa
import along  # noqa
import route as rt  # noqa
from mathutils import Matrix, Vector  # noqa
from mathutils.bvhtree import BVHTree  # noqa

GROUND = ('路面', '日坂上段', '岔路', '宅地', '右侧步道', '左侧步道', '海侧步道', '左安全岛', '右安全岛', '盲道砖', '道口板', '板螺栓', '道砟', '枕木', '井盖', '排水格栅', '沙滩', '观海平台', '落叶', '侧沟盖', '标线', '平台', '井盖七')
STAND = GROUND + ('土坡', '坡地', '台阶', '海堤顶', '海堤压顶', '露台板', '左台地', '铁路挡墙')                    # 能踩的
SKIP = ('海面', '远岛', '货轮', '江之岛', '海蜡烛', '小动岬', '箱根', '稻村崎', '三浦', '岸灯')
def mid_site(k):
    """沿线的一段：路面那条细图取车道两边，海滩一直铺过水边线"""
    u0, u1 = along.SEC[k]
    u = np.linspace(u0, u1, 60)
    return dict(mods=['along:' + k], fine=(u0, math.floor(rt.road_c(u).min() - 9), u1, math.ceil(rt.wall_v(u).max() + .5)), wide=(u0, -66., u1, math.ceil(rt.shore_v(u).max() + 6)), mid=((u0 + u1) / 2, 0.), cell=.5, px=(8192, 3584), spp=64)


SITES = {
    'a': dict(mods=['land', 'crossing', 'street', 'houses', 'plants', 'lights'], fine=(-16., -16., 24., 16.), wide=(-84., -66., 94., 66.), mid=(1., -3.)),
    'b': dict(mods=['yukiai'], fine=(-302., -16., -238., 14.), wide=(-338., -62., -186., 66.), mid=(-276., -4.)),
    'h': dict(mods=[], fine=(0, 0, 1, 1), wide=(0, 0, 1, 1), mid=(0., 0.), coarse=3.2),                            # 外圈用的整栋房子原型
    **{k: mid_site(k) for k in along.SEC},
}
SHIFT = (0., 0., 0.)                                                            # 七里滨在自己的坐标里搭和烤，存盘时才搬到真实位置
META = {}


def is_(o, names):
    return any(o.name.startswith(n) for n in names) and '路沿' not in o.name and not o.name.startswith(('平台柱', '平台栏', '台阶扶手')) and not o.name.startswith('134')


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and not is_(o, SKIP) and o.location.z > -50 and not o.name.startswith('遮挡')]


def world_tris(obs):
    V, F, n = [], [], 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in obs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', v)
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get('vertices', t)
        M = np.array(o.matrix_world)
        V.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        F.append(t.reshape(-1, 3) + n)
        n += len(me.vertices)
        e.to_mesh_clear()
    return np.concatenate(V), np.concatenate(F)


def save_bin(name, *arrs):
    with open(os.path.join(OUT, name), 'wb') as f:
        for a in arrs:
            b = a.tobytes()
            f.write(b + b'\0' * (-len(b) % 4))


# ---------- 高度、挡路 ----------
def drop(tree, x, y):
    """往下打三条挨着的射线，取最高的：格点正好落在两块网格的接缝上时，单打一条会从缝里漏下去"""
    hs = [tree.ray_cast(Vector((x + a, y + b, 60.)), Vector((0, 0, -1)))[0] for a, b in ((0, 0), (.011, .013), (-.013, -.011))]
    return max((h for h in hs if h), key=lambda h: h.z, default=None)


def height():
    obs = [o for o in meshes() if is_(o, STAND)]
    V, F = world_tris(obs)
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    c = SITE.get('cell', .25)
    x0, y0, x1, y1 = SITE['wide']
    nx, ny = round((x1 - x0) / c) + 1, round((y1 - y0) / c) + 1
    H = np.full((ny, nx), -90., np.float32)
    for j in range(ny):
        for i in range(nx):
            h = drop(tree, x0 + i * c, y0 + j * c)
            if h:
                H[j, i] = h.z
    # 没有地面的格子：陆地一侧按坡道函数补，海侧往下掉
    for j, i in zip(*np.where(H < -80)):
        x, y = x0 + i * c, y0 + j * c
        H[j, i] = (ALT(x, y) if y < 10 else (-8.4 if y < 14 else -9 - (y - 14) * .08))
    # 只有一格宽的深沟不是沟，是路面和步道之间留给路沿石的缝：按两侧较低的填平，不然人会掉进去
    P = np.pad(H, 1, constant_values=-99.)
    gap = np.zeros(H.shape, bool)
    for side in (np.minimum(P[:-2, 1:-1], P[2:, 1:-1]), np.minimum(P[1:-1, :-2], P[1:-1, 2:])):
        gap |= side - H > .5
        H = np.where(side - H > .5, side, H)
    # 第二张：只看画在贴图里的地面。土坡、挡墙这些另有模型，地面网格在那儿压低，免得盖住它们
    V, F = world_tris([o for o in obs if is_(o, GROUND)])
    flat = BVHTree.FromPolygons(V.tolist(), F.tolist())
    D_ = H.copy()
    for j in range(ny):
        for i in range(nx):
            h = drop(flat, x0 + i * c, y0 + j * c)
            if gap[j, i]:                                                          # 路沿石底下：略低一点就行，压深了两边会露出黑沟
                D_[j, i] = H[j, i] - .04
            elif not h or h.z < H[j, i] - .06:
                D_[j, i] = min(h.z if h else 99., H[j, i] - .5)
    # 画的那张里，两格以内、两边路面都跟它齐平的窄沟也填平（路面板和路沿之间留的缝）
    for ax in (0, 1):
        for back, fwd in ((1, 1), (1, 2), (2, 1)):
            l, r = np.roll(D_, back, ax), np.roll(D_, -fwd, ax)
            slot = (H - D_ > .3) & (abs(H - l) < .2) & (abs(H - r) < .2)
            D_ = np.where(slot, H - .04, D_)
    q16 = lambda a: np.clip((a + 30) / 70 * 65535, 0, 65535).astype('<u2')
    save_bin(f'height_{WHO}.bin', q16(H + SHIFT[2]), q16(D_ + SHIFT[2]))
    META['height'] = dict(x0=x0 + SHIFT[0], y0=y0 + SHIFT[1], cell=c, nx=nx, ny=ny, zmin=-30, zmax=40, pad=(nx * ny) % 2)
    # 挡路：别的东西在膝盖到头顶之间占着的格子
    solid = [o for o in meshes() if not is_(o, STAND) and not any(k in o.name for k in ('电线', '粗电缆', '电缆弯', '草丛', '藤', '小花', '叶', '灌木', '遮断杆', '钢轨', '齿垫', '路沿', '绿篱', '长条'))]
    shut = [o for o in solid if WHO == 'b' and is_(o, yukiai_open())]
    META['boxes'] = blocks([o for o in solid if o not in shut], H, c, x0, y0, x1, y1)
    if shut:
        META['open'] = blocks(shut, H, c, x0, y0, x1, y1)                        # 能走进去的三栋：室内（rooms.js）到位以后这些盒子就撤掉
    print('高度', H.shape, '挡路盒', len(META['boxes']), flush=True)


def yukiai_open():
    import yukiai
    return yukiai.OPEN


def blocks(solid, H, c, x0, y0, x1, y1):
    """占着膝盖到头顶的东西 → 一批方盒子"""
    ny, nx = H.shape
    V, F = world_tris(solid)
    P = V[F]
    L = np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1)
    S = [P.mean(1)]
    for k, lim in ((3, .4), (8, 1.2), (24, 99.)):                              # 大三角多撒点
        m = L > (.15 if k == 3 else .4 if k == 8 else 1.2)
        q = P[m]
        for a in np.linspace(0, 1, k + 1):
            for b in np.linspace(0, 1 - a, max(1, int((1 - a) * k)) + 1):
                S.append(q[:, 0] * (1 - a - b) + q[:, 1] * a + q[:, 2] * b)
    S = np.concatenate(S)
    b = .20
    bx, by = int((x1 - x0) / b), int((y1 - y0) / b)
    i, j = ((S[:, 0] - x0) / b).astype(int), ((S[:, 1] - y0) / b).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < bx) & (j < by)
    S, i, j = S[ok], i[ok], j[ok]
    g = H[np.clip(np.round((S[:, 1] - y0) / c).astype(int), 0, ny - 1), np.clip(np.round((S[:, 0] - x0) / c).astype(int), 0, nx - 1)]
    d = S[:, 2] - g
    top = np.full((by, bx), -99., np.float32)
    low = (d > .38) & (d < 1.75)
    B = np.zeros((by, bx), bool)
    B[j[low], i[low]] = True
    np.maximum.at(top, (j, i), S[:, 2])
    gz = H[np.clip(np.round((np.arange(by) + .5) * b / c).astype(int), 0, ny - 1)][:, np.clip(np.round((np.arange(bx) + .5) * b / c).astype(int), 0, nx - 1)]
    boxes, done = [], np.zeros_like(B)
    for y in range(by):                                                        # 贪心并成长方形，同一块里顶高差不超过 0.4
        for x in range(bx):
            if not B[y, x] or done[y, x]:
                continue
            t = top[y, x]
            w = 1
            while x + w < bx and B[y, x + w] and not done[y, x + w] and abs(top[y, x + w] - t) < .4:
                w += 1
            h = 1
            while y + h < by and all(B[y + h, x + k] and not done[y + h, x + k] and abs(top[y + h, x + k] - t) < .4 for k in range(w)):
                h += 1
            done[y:y + h, x:x + w] = True
            z0 = float(gz[y:y + h, x:x + w].min()) - .3
            z1 = float(top[y:y + h, x:x + w].max())
            boxes.append([round(x0 + (x + w / 2) * b, 2), round(y0 + (y + h / 2) * b, 2), round((z0 + z1) / 2, 2), round(w * b / 2, 2), round(h * b / 2, 2), round((z1 - z0) / 2, 2)])
    return [[round(v + (SHIFT[i] if i < 3 else 0), 2) for i, v in enumerate(q)] for q in boxes]


# ---------- 渲染设置 ----------
def cycles(spp):
    s = shot.setup(1024, spp)
    s.cycles.adaptive_threshold = .02
    return s


def ortho(box, px, exr, passes=False):
    s = bpy.context.scene
    x0, y0, x1, y1 = box
    cd = bpy.data.cameras.new('顶')
    o = bpy.data.objects.new('顶', cd)
    s.collection.objects.link(o)
    cd.type, cd.ortho_scale, cd.clip_end = 'ORTHO', max(x1 - x0, y1 - y0), 200
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, 60)
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = px, round(px * (y1 - y0) / (x1 - x0))
    s.render.film_transparent = False
    f = s.render.image_settings
    if hasattr(f, 'media_type'):
        f.media_type = 'MULTI_LAYER_IMAGE' if passes else 'IMAGE'
    f.file_format = 'OPEN_EXR_MULTILAYER' if passes else 'OPEN_EXR'
    f.color_depth = '16'
    s.render.filepath = exr
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)


def gray_all(v=.42):
    """所有材质换成中灰，只留自己发光的不管；返回还原用的表"""
    g = kit.G('灰底')
    m = g.out(g.bsdf((v, v, v), .9))
    bpy.context.view_layer.material_override = m


def world_only(sky, lamps):
    """sky: 白色天空强度；lamps: 场景灯开不开"""
    w = bpy.data.worlds.new('烤')
    w.use_nodes = True
    n = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND')
    n.inputs[0].default_value, n.inputs[1].default_value = (1, 1, 1, 1), sky
    bpy.context.scene.world = w
    for o in bpy.context.scene.objects:
        if o.type == 'LIGHT':
            o.hide_render = not lamps or o.name.startswith(('红灯', '行人灯'))      # 会闪会变的灯由网页实时算


def save_jpg(a, path, q=92, enc=None):
    """enc=k：按 sqrt(x/k) 存，运行时平方再乘 k"""
    import grade
    a = np.clip(a, 0, None)
    if enc:
        a = np.sqrt(np.clip(a / enc, 0, 1))
    grade.save(a.astype(np.float32), path, q)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055)


def ground():
    import grade
    s = cycles(24)
    vis = {}
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            vis[o] = o.visible_camera
            o.visible_camera = is_(o, GROUND)
    vl = bpy.context.view_layer
    vl.use_pass_diffuse_color = True
    # 漫反射颜色通道就是固有色。另起一趟：把它接到合成输出太绕，直接用“只有白天空 + 除以光照”不准，所以走材质里的底色发光
    emis = base_to_emission()
    world_only(0., False)
    s.cycles.use_denoising = False
    for tag, box, px in (('近', SITE['fine'], SITE.get('px', (4096, 3072))[0]), ('远', SITE['wide'], SITE.get('px', (4096, 3072))[1])):
        f = os.path.join(TMP, f'g_{tag}.exr')
        ortho(box, px, f)
        save_jpg(srgb(grade.load(f)), os.path.join(OUT, f'ground_{"fine" if tag == "近" else "wide"}_{WHO}.jpg'), 90)
    restore(emis)
    gray_all()
    s.cycles.use_denoising = True
    s.cycles.samples = SITE.get('spp', 160)
    for name, sky, lamp in (('sky', 1., False), ('lamp', 0., True)):
        world_only(sky, lamp)
        for tag, box, px in (('fine', SITE['fine'], 1024), ('wide', SITE['wide'], 1024)):
            f = os.path.join(TMP, f'l_{name}_{tag}.exr')
            ortho(box, px, f)
            save_jpg(grade.load(f) / .42, os.path.join(OUT, f'ground_{tag}_{name}_{WHO}.jpg'), 92, 1.6 if name == 'sky' else 4.)
    vl.material_override = None
    for o, v in vis.items():
        o.visible_camera = v
    at = lambda q: [round(v + SHIFT[i % 2], 3) for i, v in enumerate(q)]
    META['ground'] = dict(fine=at(SITE['fine']), wide=at(SITE['wide']), skyK=1.6, lampK=4.)
    print('地面贴图好了', flush=True)


def base_to_emission():
    """每个材质的底色直接当发光输出：烤固有色不受金属度、光照影响"""
    back = []
    for m in bpy.data.materials:
        if not m.node_tree or m.name == '灰底':
            continue
        t = m.node_tree
        out = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not out or not out.inputs[0].links:
            continue
        src = out.inputs[0].links[0].from_socket
        b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        e = t.nodes.new('ShaderNodeEmission')
        if b:
            i = b.inputs[30] if klass(m.name) in (2, 4, 7) and (b.inputs[31].links or b.inputs[31].default_value > 1) else b.inputs[0]   # 会亮的东西存它发的光
            t.links.new(i.links[0].from_socket, e.inputs[0]) if i.links else setattr(e.inputs[0], 'default_value', i.default_value)
        else:
            k = next((n for n in t.nodes if n.type in ('EMISSION', 'BSDF_TRANSPARENT', 'BSDF_DIFFUSE')), None)
            if k and k.inputs[0].links:
                t.links.new(k.inputs[0].links[0].from_socket, e.inputs[0])
            elif k:
                e.inputs[0].default_value = k.inputs[0].default_value
        t.links.new(e.outputs[0], out.inputs[0])
        back.append((m, src, out, e))
    return back


def restore(back):
    for m, src, out, e in back:
        m.node_tree.links.new(src, out.inputs[0])
        m.node_tree.nodes.remove(e)


# ---------- 道具 ----------
# 着色分类：0 粗糙 1 金属、漆面 2 窗玻璃（夜里亮） 3 叶子 4 常亮的灯 5 凸面 / 车窗玻璃 6 线缆 7 夜里才亮的灯
def klass(name):
    n = name.split('.')[0]
    if n in ('暖窗', '冷窗', '窗玻璃暖'): return 2
    if n in ('叶芯', '海桐叶', '暗树叶', '常春藤', '绣球叶', '草', '落叶'): return 3
    if n in ('行人红灯', '绿灯', '红字屏', '红灯亮', '车头字幕', '车尾灯', '灯箱白', '店内灯'): return 4
    if n in ('暖灯', '街灯面', '车内灯管', '车头灯'): return 7
    if n in ('暗窗玻璃', '车窗', '暗镜片', '磨砂板', '店铺玻璃', '窗玻璃暗'): return 5
    if n in ('电缆', '接触线'): return 6
    if n in ('镀锌钢', '旧镀锌', '扶手银', '亮铝', '轨面', '瓷瓶', '牌白', '牌蓝', '牌红', '牌绿', '牌黑', '牌背', '橘漆', '黄漆', '黑漆', '灰漆', '奶白漆', '白漆铁', '茶色钢管', '黑铁', '斑马杆', '遮断杆', '叉形牌', '遮断机箱', '变压器', '车绿', '车奶白', '车金线', '车灰', '车顶灰', '红反光带', '白反光带', '褐铝窗框', '银铝窗框', '蓝漆门框', '锈白栏杆', '招牌橙', '招牌绿', '钢管杆漆', '深褐电杆', '灰蓝铁皮', '标线橙', '标线白'): return 1
    return 0


EDGE = {'奶白漆': .14, '灰漆': .14, '牌蓝': .12, '牌白': .12, '牌红': .12, '斑马杆': .035, '遮断杆': .035, '叉形牌': .035, '遮断机箱': .035, '赭红面砖': .7, '黄石墙': .7, '砖柱': .7, '奶白锈栏杆': .16, '旧黄电杆': .3, '勾缝': .8, '屋面': 1.2, '外墙板': .7, '奶油外墙': .8, '米黄抹灰': .7, '白色外墙板': .6, '米色外墙板': .8, '米色木板': .7, '白木板': .8, '灰蓝木板': .8, '绿瓦': 1.4, '深灰瓦': 1.4, '褐瓦': 1.4, '折板屋面': 1.4, '发黑混凝土': .55, '旧混凝土': .45, '混凝土栏杆': .5, '混凝土横杆': .6, '卷帘门': .8, '土': .5, '草坡': 1.0, '旧雨篷': .5, '旧露台木板': .7, '毛石护坡': 9., '间知石': 9.}


def split_long(o):
    """长边按材质限长细分，顶点色才有地方存花纹"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    lim = [EDGE.get(m.name.split('.')[0], .45) for m in o.data.materials] or [.45]
    wall = {i for i, m in enumerate(o.data.materials) if m.name.split('.')[0] in ('白色外墙板', '米色外墙板', '米黄抹灰', '奶油外墙', '灰砌块', '白木板', '米色木板', '灰蓝木板', '赭红面砖', '灰色外墙板', '藏青外墙板', '米色面砖', '白色抹灰')}
    def far(e):                                                                # 离道口越远分得越粗；大片外墙不能太粗，不然窗边的遮蔽会糊成黑斑
        c = (e.verts[0].co + e.verts[1].co) / 2
        if 'coarse' in SITE:
            return SITE['coarse']
        if 'cell' in SITE:                                                     # 沿线的段：离人行道越远越粗
            k = 1.2 + max(0., abs(c.y - float(rt.road_c(c.x))) - 12) / 11
            return min(k, 2.2) if any(f.material_index in wall for f in e.link_faces) else k
        k = 1 + max(0., math.hypot(c.x - SITE['mid'][0], c.y - SITE['mid'][1]) - 16) / 11
        return min(k, 1.35) if any(f.material_index in wall for f in e.link_faces) else k
    for _ in range(9):
        es = {e for e in bm.edges if e.link_faces and e.calc_length() > far(e) * min(lim[min(f.material_index, len(lim) - 1)] for f in e.link_faces)}
        es = [e for e in es if e.calc_length() > .02]
        if not es or len(bm.verts) > 2.2e6:
            break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
        big = [f for f in bm.faces if len(f.verts) > 4]
        if big:
            bmesh.ops.triangulate(bm, faces=big)
    bm.to_mesh(o.data)
    bm.free()


def face_out(o):
    """封闭的小件法线一律朝外；敞开的面片（护坡、挡墙、雨篷）保持原样"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    seen = set()
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        isl, st = [], [f0]
        seen.add(f0.index)
        while st:
            f = st.pop()
            isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        st.append(g)
        if all(e.is_manifold for f in isl for e in f.edges):
            bmesh.ops.recalc_face_normals(bm, faces=isl)
    bm.to_mesh(o.data)
    bm.free()


def bake_attr(obs, name, kind):
    s = bpy.context.scene
    for o in obs:
        a = o.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
        o.data.color_attributes.active_color = a
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    s.render.bake.target = 'VERTEX_COLORS'
    b = s.render.bake
    t = time.time()
    if kind == 'EMIT':
        bpy.ops.object.bake(type='EMIT')
    else:
        b.use_pass_direct = b.use_pass_indirect = True
        b.use_pass_color = False
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
    print(f'  烤 {name} {time.time() - t:.1f}s', flush=True)


def swap_gray(obs):
    g = kit.G('灰底')
    m = g.out(g.bsdf((.42,) * 3, .9))
    old = {}
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and o.data not in old:
            old[o.data] = list(o.data.materials)
            for i, k in enumerate(o.data.materials):
                if klass(k.name) not in (5,):
                    o.data.materials[i] = m
    return old


def bake_all(obs, spp=160):
    s = cycles(spp)
    bpy.ops.object.select_all(action='DESELECT')
    back = base_to_emission()
    s.cycles.samples = 4
    bake_attr(obs, 'alb', 'EMIT')
    restore(back)
    s.cycles.samples = spp
    old = swap_gray(obs)
    world_only(1., False)
    bake_attr(obs, 'sky', 'L')
    world_only(0., True)
    bake_attr(obs, 'lamp', 'L')
    for d, ms in old.items():
        for i, k in enumerate(ms):
            d.materials[i] = k


def pack(o, name, cell=None, kinds={}):
    """一个对象 → 若干块（按着色分类，再按格子切开方便剔除）。写进 META['parts']"""
    if not len(o.data.polygons):
        META.setdefault('parts', {})[name] = []
        return
    me = o.data
    me.calc_loop_triangles()
    n = len(me.vertices)
    get = lambda col, k, w, t=np.float32: (lambda a: (col.foreach_get(k, a), a.reshape(-1, w))[1])(np.empty(len(col) * w, t))
    V = get(me.vertices, 'co', 3)
    LT = me.loop_triangles
    TL, TV = get(LT, 'loops', 3, np.int32), get(LT, 'vertices', 3, np.int32)
    MI = get(LT, 'material_index', 1, np.int32)[:, 0]
    CN = get(me.corner_normals, 'vector', 3)
    C = {k: get(me.color_attributes[k].data, 'color', 4)[:, :3] for k in ('alb', 'sky', 'lamp')}
    K = np.array([kinds.get(klass(m.name), klass(m.name)) for m in me.materials])[MI]
    cen = V[TV].mean(1)
    ids = np.array([MATID.get(m.name.split('.')[0], 0) for m in me.materials], np.uint8)
    parts = []
    keys = K * 10000
    if cell:
        keys = keys + (np.floor((cen[:, 0] - SITE['wide'][0]) / cell).astype(int) + 9) * 100 + (np.floor((cen[:, 1] - SITE['wide'][1]) / cell).astype(int) + 9)
    for k in np.unique(keys):
        m = keys == k
        lo, ve = TL[m].ravel(), TV[m].ravel()
        nq = np.round(CN[lo] * 14).astype(np.int32)                             # 顶点 + 法线去重
        key = ve.astype(np.int64) * 201 ** 3 + (nq[:, 0] + 100) * 201 ** 2 + (nq[:, 1] + 100) * 201 + nq[:, 2] + 100
        u, first, inv = np.unique(key, return_index=True, return_inverse=True)
        vi, li = ve[first], lo[first]
        P = V[vi]
        a, b = P.min(0), P.max(0)
        sp = np.maximum(b - a, 1e-4)
        q = np.round((P - a) / sp * 65535).astype('<u2')
        nr = np.round(np.clip(CN[li], -1, 1) * 127).astype(np.int8)
        alb = np.round(srgb(C['alb'][vi]) * 255).astype(np.uint8)
        sky = np.round(np.sqrt(np.clip(C['sky'][vi].mean(1) / 1.6, 0, 1)) * 255).astype(np.uint8)
        lamp = np.round(np.sqrt(np.clip(C['lamp'][vi] / 6., 0, 1)) * 255).astype(np.uint8)
        idx = inv.reshape(-1).astype('<u4' if len(u) > 65535 else '<u2')
        if K[m][0] == 3:                                                         # 叶子按 12 个面一块打乱，网页端远处只画前几成，疏密还是匀的
            c = len(idx) // 36
            idx[:c * 36] = idx[:c * 36].reshape(c, 36)[np.random.default_rng(11).permutation(c)].ravel()
        parts.append(dict(k=int(K[m][0]), nv=len(u), ni=len(idx), wide=len(u) > 65535, min=[round(float(x) + s, 4) for x, s in zip(a, SHIFT)], size=[round(float(x), 5) for x in sp]))
        BUF.append((np.concatenate([q, np.zeros((len(u), 1), '<u2')], 1), np.concatenate([nr, np.zeros((len(u), 1), np.int8)], 1), np.concatenate([alb, sky[:, None]], 1), np.concatenate([lamp, ids[vfirst(inv, len(u), np.repeat(MI[m], 3))][:, None]], 1), idx))
    META.setdefault('parts', {})[name] = parts
    META['mixed'] = 1
    print(f'  {name}: {len(parts)} 块，{sum(p["nv"] for p in parts)} 顶点，{sum(p["ni"] for p in parts) // 3} 面', flush=True)


BUF = []
# 细纹编号：运行时按它画砖缝、板缝、瓦楞、模板印、锈水（look.js 的 kmDetail）
MATID = {'灯箱白': 20, '店内灯': 20, '店铺玻璃': 21, '磨砂板': 22, '窗玻璃暗': 23, '窗玻璃暖': 23, '灰色外墙板': 4, '藏青外墙板': 4, '米色面砖': 2, '白色抹灰': 12, '砖柱': 1, '赭红面砖': 2, '黄石墙': 3, '米色木板': 4, '白木板': 4, '灰蓝木板': 4, '白色外墙板': 5, '米色外墙板': 5, '卷帘门': 6, '绿瓦': 7, '深灰瓦': 7, '褐瓦': 7, '折板屋面': 7,
         '旧混凝土': 8, '发黑混凝土': 8, '海堤混凝土': 8, '混凝土栏杆': 9, '混凝土横杆': 9, '旧露台木板': 10, '毛石护坡': 11, '间知石': 11, '米黄抹灰': 12, '奶油外墙': 12, '灰砌块': 13, '旧雨篷': 14, '旧黄电杆': 15, '电杆': 15, '草坡': 16, '土': 16, '路沿石': 9, '海侧步道': 9, '褐木箱': 10, '木杆': 15}


def vfirst(inv, n, mi):
    """每个去重后的顶点取它第一次出现时的材质"""
    o = np.zeros(n, np.int64)
    o[inv.reshape(-1)[::-1]] = mi[::-1]
    return o


def flush_bin(file):
    META.get('lodBase', {}).pop(file, None)                                     # 重新导出就没有简化索引的尾巴了，跑一遍 lod.mjs 再接上
    save_bin(file, *[a for b in BUF for a in b])
    BUF.clear()


def props():
    import crossing
    dyn = {}
    if WHO != 'a':
        crossing.LAMPS, crossing.GATES = [], []
    for i, l in enumerate(crossing.LAMPS):
        dyn[l] = f'lens{i}'
    for i, g_ in enumerate(crossing.GATES):
        dyn[g_] = f'gate{i}'
    men = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.startswith('灯人')]
    kit.use('网页')
    if men:
        dyn[kit.join('行人灯图', men)] = 'pedman'
    META['lens'] = [dict(pos=[round(v + s, 3) for v, s in zip(l.location, SHIFT)], slot=l['slot'], face=-1 if l.rotation_euler[0] > 0 else 1) for l in crossing.LAMPS]
    META['gates'] = [dict(pos=[round(v, 3) for v in g_.matrix_world.translation], sgn=g_['sgn']) for g_ in crossing.GATES]
    for g_ in crossing.GATES:
        crossing.set_gate(g_, 0.)                                               # 静物的光按杆子竖着烤
    st = [o for o in meshes() if not is_(o, GROUND) and o not in dyn]
    soft = [o for o in st if all(klass(m.name) == 3 for m in o.data.materials) and o.data.materials]
    hard = [o for o in st if o not in soft and not o.name.startswith('电线')]
    wires = [o for o in st if o.name.startswith('电线')]
    open_ = [o for o in hard if WHO == 'b' and is_(o, yukiai_open())]
    kit.use('网页')
    D = kit.join('能进的店', open_) if open_ else None
    A = kit.join('道具', [o for o in hard if o not in open_])
    if D:
        face_out(D), split_long(D)
    print('道具合并', len(A.data.vertices), flush=True)
    face_out(A)
    split_long(A)
    print('细分后', len(A.data.vertices), flush=True)
    B = kit.join('植物', soft)
    W = kit.join('线', wires)
    obs = [o for o in (A, B, W, D) if o and len(o.data.polygons)] + list(dyn)          # 沿线的段草木全是枝片，这一类可能是空的
    # 杆和镜片：局部坐标不能动，烤完直接按局部坐标存
    for o in dyn:
        if o.data.users > 1:
            o.data = o.data.copy()
        if dyn[o].startswith('gate'):
            split_long(o)
    bake_all(obs, SITE.get('spp', 160))
    cell = 26. if 'cell' in SITE else 16.
    pack(A, 'props', cell)
    pack(B, 'plants', cell)
    pack(W, 'wires')
    if D:
        pack(D, 'shells')
    for o, n in dyn.items():
        pack(o, n)
    flush_bin(f'props_{WHO}.bin')


def stand_ins():
    """枝片不进场景，烤地面和墙时拿一团团替身来挡光"""
    import green
    kit.use('遮挡')
    for i, (c, r) in enumerate(green.SHADE):
        v = np.array([q for q in np.ndindex(9, 14)], float)
        th, ph = v[:, 0] / 8 * math.pi, v[:, 1] / 14 * 2 * math.pi
        P = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], 1) * r + c
        o = kit.obj(f'遮挡{i}', kit.np_mesh('遮挡', P, [(j * 14 + k, (j + 1) * 14 + k, (j + 1) * 14 + (k + 1) % 14, j * 14 + (k + 1) % 14) for j in range(8) for k in range(14)]), 'leaf_dark')
        o.visible_camera = False


def green_():
    """枝片：在每片中间放一小块朝外的板烤天光和灯光，再存成 green_*.bin"""
    import green
    C = green.collect()
    n = len(C['L'])
    mid = C['root'] + C['d'] * C['L'][:, None] * .55
    f = green.unit(C['puff'] + (0, 0, .25))
    a = green.unit(np.cross(f, (.31, .17, .93))); b = np.cross(f, a)
    P = np.stack([mid + (a * s + b * t) * .012 for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3)
    hide = [o for o in bpy.context.scene.objects if o.name.startswith('遮挡')]
    for o in hide:
        o.hide_render = True
    kit.use('网页')
    pr = kit.obj('探头', kit.np_mesh('探头', P, np.arange(n * 4).reshape(-1, 4)), 'concrete')
    bake_all([pr], 96)
    get = lambda k: (lambda q: (pr.data.color_attributes[k].data.foreach_get('color', q), q.reshape(n, 4, 4)[..., :3].mean(1))[1])(np.empty(n * 16, np.float32))
    sky, lamp = get('sky').mean(1), get('lamp')
    bpy.data.objects.remove(pr)
    for o in hide:
        o.hide_render = False
    sky = sky * (.30 + .70 * C['depth'])
    cell = np.floor(mid[:, 0] / 16) * 1000 + np.floor(mid[:, 1] / 16)
    o = np.lexsort((np.random.default_rng(3).random(n), cell))
    C['root'] = C['root'] + np.array(SHIFT)
    B = green.pack_cards(C, sky, lamp * (.4 + .6 * C['depth'][:, None]), o)
    open(os.path.join(OUT, f'green_{WHO}.bin'), 'wb').write(B.tobytes())
    _, at, k = np.unique(cell[o], return_index=True, return_counts=True)
    META['green'] = [[int(i), int(j)] for i, j in zip(at, k)]
    print('枝片', n, '块', len(at), '天光中位', round(float(np.median(sky)), 2), flush=True)


def homes(far=False):
    """外圈的房子：六种完整的日式住宅，和街区里同一套构件；墙脚往下多做三米，斜坡上不悬空。far 出 170 米外用的省面版"""
    from jhouse import FarHouse, House
    House = FarHouse if far else House
    kit.use('原型')
    kit.slab('垫地', [(-30, -30), (260, -30), (260, 30), (-30, 30)], 0, .1, 'concrete', 0)
    KIND = (('甲', 11.0, 8.6, 'alc', 'sash_silver', None, False, 2), ('乙', 10.4, 8.8, 'clapboard', 'sash_brown', 'roof_brown', False, 2), ('丙', 9.6, 8.4, 'clapboard_blue', 'sash_silver', 'roof_dark', True, 2),
            ('丁', 9.0, 8.0, 'cream_wall', 'sash_brown', 'roof_dark', True, 2), ('戊', 14.5, 9.6, 'beige_alc', 'sash_silver', None, False, 3), ('己', 9.8, 7.8, 'clapboard_white', 'sash_brown', 'roof_brown', True, 2))
    obs = []
    for i, (n, w, d, wall, sash, roof, hip, fl) in enumerate(KIND):
        h = House('原型' + n, w, d, wall, sash)
        H = 2.95 * fl
        h.body(H)
        h.pitched(H, roof, .42, .6, hip) if roof else h.flat_roof(H, rail=i == 4)
        g = lambda k: ('glass_dark', 'win_warm')[(k * 7 + i) % 3 == 0]
        for f in range(fl):
            z = 1.62 + f * 2.95
            for k, t in enumerate((-.29, .24) if fl == 2 else (-.36, -.12, .12, .36)):
                h.win('s', w * t, z, 2.5 if f == 0 else 2.1, 1.9 if f == 0 or fl == 3 else 1.4, g(k + f * 2), 2)
                if k < 2:
                    h.win('n', w * t * .9, z + .25, 1.3, .9, g(k + f + 1), 2)
            h.win('e', d * (.18 - .3 * (f % 2)), z + .15, 1.5, 1.1, g(f + 5), 2), h.win('w', d * (-.2 + .3 * (f % 2)), z + .15, 1.5, 1.1, g(f + 3), 2)
        h.door('n', .3), h.ac('w', d * .2, .15), h.ac('e', -d * .28, .15), h.pipe('s', w / 2 - .22, 0, H - .1), h.pipe('n', -w / 2 + .3, 0, H - .1), h.vent('n', w * .3, H - .7), h.meter('n', -1.6), h.heater('e', d * .32)
        for f in range(1, fl):
            h.balcony('s', w * (0 if fl == 3 else .16 if i % 2 else -.14), 2.95 * f + .02, w * (.92 if fl == 3 else .55), 1.15, (wall, None, 'frosted')[i % 3], sash)
        if i % 2 == 0:
            h.antenna(w * .2, 0, H + (1.6 if roof else .2))
        obs.append(h.done(i * 40., 0, 0))
    bpy.context.view_layer.update()
    for o in obs:
        face_out(o), split_long(o)
        print(o.name, len(o.data.vertices), flush=True)
    bake_all(obs, 96)
    for i, o in enumerate(obs):
        pack(o, f'{"far" if far else "home"}{i}', kinds={1: 0} if far else {})      # 远处金属和粗糙面看不出差别，合成一块少画一次
    flush_bin('homes_far.bin' if far else 'homes.bin')


def homes_far():
    SITE['coarse'] = 6.5
    homes(True)


def train():
    import train as T
    for o in list(bpy.context.scene.objects):
        if o.type in ('MESH', 'LIGHT'):
            bpy.data.objects.remove(o)
    root = T.build(0.)
    for o in list(bpy.context.scene.objects):
        if o.type == 'LIGHT' and o.name.startswith('车头光'):
            bpy.data.objects.remove(o)
    kit.use('网页')
    pl = kit.box('轨床', (60, 5, .1), (0, 0, -.3), 'sleeper', 0)                 # 给车底一点反光和遮挡
    obs = [o for o in root.children if o.type == 'MESH']
    bpy.context.view_layer.update()
    for o in obs:
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    a = kit.join('列车', obs)
    split_long(a)
    print('电车', len(a.data.vertices), flush=True)
    bake_all([a])
    pack(a, 'train')
    flush_bin('train.bin')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    OUT, WHO = a[0], a[1]
    SITE = SITES[WHO]
    TMP = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'kam_bake_' + WHO)
    os.makedirs(OUT, exist_ok=True), os.makedirs(TMP, exist_ok=True)
    steps = a[2].split(',') if len(a) > 2 else ['height', 'ground', 'green', 'props']
    jf = os.path.join(OUT, f'kamakura_{WHO}.json')
    if os.path.exists(jf):
        META.update(json.load(open(jf)))
    shot.scene(SITE['mods'])
    stand_ins()
    if WHO == 'b':
        import yukiai
        ALT, SHIFT = (lambda x, y: yukiai.gz(x - yukiai.X0, y)), rt.B_SHIFT
    elif WHO in along.SEC:
        ALT = lambda x, y: float(along.ground_z(x, y))
    else:
        import town
        ALT = lambda x, y: town.dem(x, y) if (x < -10 or x > 30) and y < -9 else kit.ground(x, y)
    bpy.context.view_layer.update()
    for st in steps:
        t = time.time()
        {'height': height, 'ground': ground, 'green': green_, 'homes': homes, 'homes_far': homes_far, 'props': props, 'train': train}[st]()
        print(f'[{st}] {time.time() - t:.1f}s', flush=True)
        json.dump(META, open(jf, 'w'), ensure_ascii=False, separators=(',', ':'))
