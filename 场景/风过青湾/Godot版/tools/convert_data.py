#!/usr/bin/env python3
"""把网页预览导出的《风过青湾》数据转成 Godot 版直接读取的格式。只用标准库，不联网。

用法：python3 tools/convert_data.py <网页预览/public/assets 目录> <Godot版/data 目录>
产出：world.bin + world.json（地形、河、海、云的顶点、法线、索引）、height.bin（地面和河面高度场），
      并原样复制 plants.bin / plants.json 和用到的贴图。坐标保持原来的 Z 轴朝上，Godot 里由根节点统一转向。
"""
import json, math, os, shutil, struct, sys
from array import array

src, dst = sys.argv[1], sys.argv[2]
man = json.load(open(os.path.join(src, 'world.json')))
raw = open(os.path.join(src, man['geometry']), 'rb').read()
CODE = {'uint8': 'B', 'uint16': 'H', 'uint32': 'I', 'float32': 'f'}
NONE = -1e4
CORE = (1401, 2.0, -1400.0)
OUTER = (521, 20.0, -5200.0)


def view(a):
    out = array(CODE[a['dtype']])
    out.frombytes(raw[a['offset']:a['offset'] + a['count'] * a['dim'] * out.itemsize])
    return out


def raster(grid, spec, pos, idx):
    n, cell, lo = spec
    for t in range(0, len(idx), 3):
        a, b, c = idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3
        ax, ay = (pos[a] - lo) / cell, (pos[a + 1] - lo) / cell
        bx, by = (pos[b] - lo) / cell, (pos[b + 1] - lo) / cell
        cx, cy = (pos[c] - lo) / cell, (pos[c + 1] - lo) / cell
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        x0, x1 = max(0, math.ceil(min(ax, bx, cx) - 1e-3)), min(n - 1, math.floor(max(ax, bx, cx) + 1e-3))
        y0, y1 = max(0, math.ceil(min(ay, by, cy) - 1e-3)), min(n - 1, math.floor(max(ay, by, cy) + 1e-3))
        za, zb, zc = pos[a + 2], pos[b + 2], pos[c + 2]
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                wa = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / den
                wb = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / den
                wc = 1 - wa - wb
                if wa < -2e-3 or wb < -2e-3 or wc < -2e-3:
                    continue
                grid[y * n + x] = wa * za + wb * zb + wc * zc


def bilinear(grid, spec, x, y):
    n, cell, lo = spec
    gx = min(n - 1.001, max(0.0, (x - lo) / cell)); gy = min(n - 1.001, max(0.0, (y - lo) / cell))
    ix, iy = int(gx), int(gy); fx, fy = gx - ix, gy - iy; i = iy * n + ix
    return (grid[i] * (1 - fx) + grid[i + 1] * fx) * (1 - fy) + (grid[i + n] * (1 - fx) + grid[i + n + 1] * fx) * fy


core = array('f', [NONE]) * (CORE[0] ** 2)
river = array('f', [NONE]) * (CORE[0] ** 2)
outer = array('f', [NONE]) * (OUTER[0] ** 2)
out = bytearray()
meshes = []


def put(arr):
    off = len(out); out.extend(arr.tobytes()); return [off, len(arr)]


for m in man['meshes']:
    q = view(m['attributes']['position']); lo, hi = m['min'], m['max']
    sc = [(hi[i] - lo[i]) / 65535 for i in range(3)]
    pos = array('f', bytes(4 * len(q)))
    for i in range(0, len(q), 3):
        pos[i] = lo[0] + q[i] * sc[0]; pos[i + 1] = lo[1] + q[i + 1] * sc[1]; pos[i + 2] = lo[2] + q[i + 2] * sc[2]
    idx = view(m['index'])
    # 顶点法线：各面按面积加权累加（云是平涂的，用不到法线）
    nor = array('f', bytes(4 * len(pos)))
    for t in range(0, len(idx) if m['kind'] != 'cloud' else 0, 3):
        a, b, c = idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3
        ux, uy, uz = pos[b] - pos[a], pos[b + 1] - pos[a + 1], pos[b + 2] - pos[a + 2]
        vx, vy, vz = pos[c] - pos[a], pos[c + 1] - pos[a + 1], pos[c + 2] - pos[a + 2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        for k in (a, b, c):
            nor[k] += nx; nor[k + 1] += ny; nor[k + 2] += nz
    for i in range(0, len(nor), 3):
        l = math.sqrt(nor[i] ** 2 + nor[i + 1] ** 2 + nor[i + 2] ** 2) or 1.0
        nor[i] /= l; nor[i + 1] /= l; nor[i + 2] /= l
    if m['kind'] == 'sea':
        nor = array('f', [0.0, 0.0, 1.0] * (len(pos) // 3))
    entry = {'name': m['name'], 'kind': m['kind'], 'min': lo, 'max': hi, 'position': put(pos), 'normal': put(nor)}
    if 'uv' in m['attributes']:
        u = view(m['attributes']['uv'])
        entry['uv'] = put(array('f', [v / 65535 for v in u]) if m['attributes']['uv']['dtype'] == 'uint16' else array('f', u))
    if 'tone' in m['attributes']:
        entry['tone'] = put(array('f', [v / 255 for v in view(m['attributes']['tone'])]))
    if 'riverFields' in m['attributes']:
        f = view(m['attributes']['riverFields']); four = array('f')
        for i in range(0, len(f), 3):
            four.extend((f[i], f[i + 1], f[i + 2], 0.0))
        entry['fields'] = put(four)
    # Godot 以顺时针为正面，交换每个三角形的后两个顶点
    flipped = array('I', idx)
    for t in range(0, len(flipped), 3):
        flipped[t + 1], flipped[t + 2] = flipped[t + 2], flipped[t + 1]
    entry['index'] = put(flipped)
    meshes.append(entry)
    if m['name'].startswith('TER_Core'): raster(core, CORE, pos, idx)
    elif m['name'] == 'TER_Outer': raster(outer, OUTER, pos, idx)
    elif m['name'] == 'WAT_River': raster(river, CORE, pos, idx)
    print('  ', m['name'], len(pos) // 3, 'verts', flush=True)

for i in range(len(outer)):
    if outer[i] == NONE: outer[i] = -38.0
n, cell, lo = CORE
for y in range(n):
    for x in range(n):
        i = y * n + x
        if core[i] == NONE: core[i] = bilinear(outer, OUTER, lo + x * cell, lo + y * cell)

os.makedirs(dst, exist_ok=True)
open(os.path.join(dst, 'world.bin'), 'wb').write(out)
with open(os.path.join(dst, 'height.bin'), 'wb') as f:
    f.write(core.tobytes()); f.write(river.tobytes()); f.write(outer.tobytes())
    rg = array('f', bytes(8 * len(core)))  # 给显卡用：R 地面高度，G 水面高度（海平面以下的地方水面至少为 0）
    for i in range(len(core)):
        rg[i * 2] = core[i]; rg[i * 2 + 1] = max(river[i], 0.0) if core[i] < 0 else river[i]
    f.write(rg.tobytes())
json.dump({'source': man['source'], 'sun': man['sun'], 'meshes': meshes,
           'height': {'core': list(CORE), 'outer': list(OUTER), 'none': NONE, 'order': ['core', 'river', 'outer', 'core+water']},
           'bytes': len(out)}, open(os.path.join(dst, 'world.json'), 'w'), ensure_ascii=False)
keep = ['plants.bin', 'plants.json', 'plants-bark.png', 'plants-rock.png', 'plants-soil.png', 'world-land-core.png', 'world-land-outer.png',
        'world-depth-core.png', 'world-depth-outer.png', 'world-shadow-core.png', 'world-shadow-outer.png', '../cameras.json', 'paint/atlas.json', 'paint/CARD_Flowers.png', 'paint/TEX_Bark.png',
        'paint/TEX_Ground_Meadow.png', 'paint/TEX_Cliff.png']
for k in keep:
    shutil.copyfile(os.path.join(src, k), os.path.join(dst, os.path.basename(k)))
print('完成：', len(meshes), '个网格（其中云', sum(m['kind'] == 'cloud' for m in meshes), '朵），world.bin', len(out), '字节')
