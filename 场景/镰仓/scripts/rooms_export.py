"""能走进去的三栋：烘焙导出。每栋一个进程，最后合并。
KAM_WEB=1 KAM_AO=0 Blender -b --factory-startup -P rooms_export.py -- <输出目录> store|cafe|house   （加 看 只出一张预览）
…全部烤完后： -- <输出目录> 合并   → rooms.bin rooms.json"""
import json
import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import kit
import web_export as we
from mathutils import Vector

A = sys.argv[sys.argv.index('--') + 1:]
OUT, WHICH = A[0], A[1]
ALL = ('store', 'cafe', 'house')
TMP = os.path.join(tempfile.gettempdir(), 'kam_rooms')
os.makedirs(TMP, exist_ok=True)
KIND = {'清玻璃': 5, '印刷': 8, '天花灯': 4, '吊灯泡': 4, '室内不锈钢': 1, '室内白漆': 1, '室内灰漆': 1, '室内黑漆': 1, '室内蓝漆': 1, '冲浪板黄': 1, '冲浪板青': 1}
old = we.klass
we.klass = lambda n: KIND.get(n.split('.')[0], old(n))
we.MATID.update({'室内地砖': 30, '木地板': 31, '室内木纹': 33, '室内深木': 33, '吊顶板': 34, '布面': 35, '布面白': 35, '布面蓝': 35, '卫浴砖': 37, '榻榻米': 38})
CAM = {'store': ((3.9, 4.3, 1.75), (-4.5, -3.2, 1.05), 20), 'cafe': ((8.6, 4.0, 1.75), (-3.0, -3.0, 1.2), 20), 'house': ((-.6, -2.0, 2.45), (4.6, 3.6, 1.65), 18)}


def pack(o):
    """同 web_export.pack 的分块；印刷件（k=8）在下标后面多一段 uv（u16×2）"""
    me = o.data
    me.calc_loop_triangles()
    get = lambda s, n, w, t=np.float32: (lambda a: (s.foreach_get(n, a), a.reshape(-1, w))[1])(np.empty(len(s) * w, t))
    V, TL, TV, MI = get(me.vertices, 'co', 3), get(me.loop_triangles, 'loops', 3, np.int32), get(me.loop_triangles, 'vertices', 3, np.int32), get(me.loop_triangles, 'material_index', 1, np.int32)[:, 0]
    CN = get(me.corner_normals, 'vector', 3)
    C = {k: get(me.color_attributes[k].data, 'color', 4)[:, :3] for k in ('alb', 'sky', 'lamp')}
    if 'tint' in me.color_attributes:
        C['alb'] = get(me.color_attributes['tint'].data, 'color', 4)[:, :3]
    UV = get(me.uv_layers[0].data, 'uv', 2) if me.uv_layers else np.zeros((len(CN), 2), np.float32)
    K = np.array([we.klass(m.name) for m in me.materials])[MI]
    ids = np.array([we.MATID.get(m.name.split('.')[0], 0) for m in me.materials], np.uint8)
    parts, buf = [], []
    for k in np.unique(K):
        m = K == k
        lo, ve, mi = TL[m].ravel(), TV[m].ravel(), np.repeat(MI[m], 3)
        key = np.concatenate([ve[:, None], np.round(CN[lo] * 14).astype(np.int32), mi[:, None]], 1)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        vi, li, n = ve[first], lo[first], len(first)
        P = V[vi]
        a, sp = P.min(0), np.maximum(np.ptp(P, 0), 1e-4)
        q = np.zeros((n, 4), '<u2')
        q[:, :3] = np.round((P - a) / sp * 65535)
        nr = np.zeros((n, 4), np.int8)
        nr[:, :3] = np.round(np.clip(CN[li], -1, 1) * 127)
        u8 = lambda x: np.round(np.clip(x, 0, 1) * 255).astype(np.uint8)
        alb = np.concatenate([u8(we.srgb(C['alb'][vi])), u8(np.sqrt(C['sky'][vi].mean(1) / 1.6))[:, None]], 1)
        lam = np.concatenate([u8(np.sqrt(C['lamp'][vi] / 6.)), ids[mi[first]][:, None]], 1)
        wide = n > 65535
        parts.append(dict(k=int(k), nv=n, ni=len(lo), wide=wide, min=[round(float(x), 4) for x in a], size=[round(float(x), 5) for x in sp]))
        buf += [q, nr, alb, lam, inv.reshape(-1).astype('<u4' if wide else '<u2')]
        if k == 8:
            buf.append(np.round(np.clip(UV[li], 0, 1) * 65535).astype('<u2'))
    return parts, buf


def raw(buf):
    return b''.join(b + b'\0' * (-len(b) % 4) for b in (np.ascontiguousarray(a).tobytes() for a in buf))


def look(which, spp=40):
    s = bpy.context.scene
    p, t, f = CAM[which]
    cd = bpy.data.cameras.new('看')
    cd.lens, cd.clip_start = f, .05
    c = bpy.data.objects.new('看', cd)
    s.collection.objects.link(c)
    c.location, c.rotation_euler = p, (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    s.camera = c
    we.world_only(1.6, True)
    w = next(n for n in s.world.node_tree.nodes if n.type == 'BACKGROUND')
    w.inputs[0].default_value = (.62, .80, 1., 1)
    sun = bpy.data.lights.new('日', 'SUN')
    sun.energy, sun.angle = 5., .01
    o = bpy.data.objects.new('日', sun)
    o.rotation_euler = (-.95, .35, 0)
    s.collection.objects.link(o)
    s.cycles.samples, s.cycles.use_denoising = spp, True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 960, 540, 100
    s.view_settings.view_transform = 'AgX'
    s.view_settings.exposure = .5
    s.render.image_settings.file_format = 'JPEG'
    s.render.filepath = os.path.join(A[3] if len(A) > 3 else TMP, f'room_{which}.jpg')
    bpy.ops.render.render(write_still=True)


def one(which):
    import rooms
    we.WHO, we.TMP, we.OUT, we.SITE = 'rooms', os.path.join(TMP, which), OUT, dict(mid=(0, 0), coarse=.42 if which == 'house' else 1.0)      # 民房窗多，墙面格子粗了窗边会糊成黑斑
    os.makedirs(we.TMP, exist_ok=True)
    P = rooms.build(which)
    kit.use('垫底')
    kit.box('垫底', (60, 60, .1), (0, 0, -.12 if which != 'cafe' else -.72), 'concrete', 0)
    we.cycles(48)
    bpy.context.view_layer.update()
    if '看' in A:
        return look(which)
    obs, G = [], []
    for g in ['shell', 'inside', 'pane', *sorted(c.name for c in bpy.data.collections if c.name.startswith('leaf')), 'goods']:
        L = [o for o in kit.coll(g).objects if o.type == 'MESH']
        if not L:
            continue
        o = L[0] if g == 'goods' else kit.join(g, L)
        if g in ('shell', 'inside'):
            we.split_long(o)
        obs.append(o), G.append(g)
    we.bake_all(obs, 48)
    P.m['parts'], data = {}, b''
    for g, o in zip(G, obs):
        P.m['parts'][g], b = pack(o)
        data += raw(b)
        print(' ', which, g, sum(q['nv'] for q in P.m['parts'][g]), '顶点', sum(q['ni'] for q in P.m['parts'][g]) // 3, '面', flush=True)
    open(os.path.join(TMP, which + '.bin'), 'wb').write(data)
    json.dump(P.m, open(os.path.join(TMP, which + '.json'), 'w'), ensure_ascii=False)


def merge():
    M, data = [], b''
    for w in ALL:
        m, b = json.load(open(os.path.join(TMP, w + '.json'))), open(os.path.join(TMP, w + '.bin'), 'rb').read()
        m['at'] = len(data)
        data += b
        M.append(m)
    open(os.path.join(OUT, 'rooms.bin'), 'wb').write(data)
    json.dump(dict(houses=M), open(os.path.join(OUT, 'rooms.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('合并', len(data), flush=True)


merge() if WHICH == '合并' else one(WHICH)
