"""把打开的风过青湾 M2 场景中的 M1 数据导出到同级 public/assets/。只读 .blend。

Blender -b --factory-startup --disable-autoexec <M2.blend> --python-exit-code 1 --python export_world.py
地形分为相邻的网块，保留河岸原网格；粗细网块共享边界顶点，无需用垂直裙边补缝。
"""
import json
from pathlib import Path
import struct
import zlib

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = Path(__file__).resolve().parent / 'public' / 'assets'
OUT.mkdir(parents=True, exist_ok=True)
F32 = '<f4'
blob = bytearray()
manifest = {'version': 1, 'source': Path(bpy.data.filepath).name, 'axis': 'Z_UP', 'geometry': 'world.bin', 'textures': {}, 'meshes': []}
scene = bpy.context.scene
assert 'WAT_River' in scene.objects and 'VEG_MainTrunk' in scene.objects, '请打开 M2 源文件'


def write_view(arr, dtype, dim):
    arr = np.ascontiguousarray(arr, dtype=dtype).reshape(-1, dim)
    assert len(arr) and np.isfinite(arr).all()
    blob.extend(b'\0' * (-len(blob) % 4))
    at = len(blob)
    blob.extend(arr.tobytes())
    return {'offset': at, 'count': len(arr), 'dim': dim, 'dtype': np.dtype(dtype).name}


def read_attr(data, prop, dim, dtype=F32):
    out = np.empty(len(data) * dim, dtype)
    data.foreach_get(prop, out)
    return out.reshape(-1, dim)


def scalar_attr(ob, key):
    a = ob.data.attributes[key]
    assert a.domain == 'POINT'
    return read_attr(a.data, 'value', 1)


def world_verts(ob):
    m = np.array(ob.matrix_world, dtype=F32)
    return read_attr(ob.data.vertices, 'co', 3) @ m[:3, :3].T + m[:3, 3]


def point_uv(ob):
    me = ob.data
    ids = read_attr(me.loops, 'vertex_index', 1, '<i4').ravel()
    loop = read_attr(me.uv_layers.active.data, 'uv', 2)
    uv = np.empty((len(me.vertices), 2), F32)
    uv[ids] = loop
    assert np.max(np.abs(uv[ids]-loop)) < 1e-5, '该模型出现 UV 接缝，需要拆点'
    return uv


def indices(ob):
    me = ob.data
    me.calc_loop_triangles()
    return read_attr(me.loop_triangles, 'vertices', 3, '<i4')


def add_mesh(name, kind, positions, tri, **attributes):
    positions = np.asarray(positions).reshape(-1, 3)
    assert len(tri) and tri.min() >= 0 and tri.max() < len(positions)
    lo = positions.min(axis=0); hi = positions.max(axis=0)
    # 每块局部量化，JS 恢复为世界坐标；近景地形精度优于 2 毫米。
    quant = np.rint((positions-lo) * 65535.0 / np.maximum(hi-lo, 1e-9)).clip(0, 65535)
    views = {'position': write_view(quant, '<u2', 3)}
    for key, (arr, dtype) in attributes.items():
        assert len(arr) == len(positions)
        views[key] = write_view(arr, dtype, arr.shape[1])
    m = {'name': name, 'kind': kind, 'min': lo.tolist(), 'max': hi.tolist(), 'attributes': views,
         'index': write_view(tri, '<u2' if len(positions) <= 65535 else '<u4', 1)}
    manifest['meshes'].append(m)


def packed(name, file):
    p = bpy.data.images[name].packed_file.data
    assert p.startswith(b'\x89PNG\r\n\x1a\n')
    (OUT / file).write_bytes(p)
    manifest['textures'][name] = file


def gray_png(filename, pixels):
    def chunk(t, p):
        return struct.pack('>I', len(p)) + t + p + struct.pack('>I', zlib.crc32(t+p))
    # PNG 原点在左上；Blender 和 Three.js 使用左下 UV。
    data = b''.join(b'\0' + row.tobytes() for row in pixels[::-1])
    h, w = pixels.shape
    contents = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w,h,8,0,0,0,0)) + chunk(b'IDAT',zlib.compress(data,9)) + chunk(b'IEND', b'')
    (OUT/filename).write_bytes(contents)


for key, fname in [('TEX_Terrain_Core','world-land-core.png'),('TEX_Terrain_Outer','world-land-outer.png'),('TEX_SeaDepth_Core','world-depth-core.png'),('TEX_SeaDepth_Outer','world-depth-outer.png')]:
    packed(key, fname)

sun_ob = scene.objects['SUN_Main']
sun = sun_ob.matrix_world.to_quaternion() @ Vector((0,0,1))
manifest['sun'] = list(sun)
cloud_objects = sorted((o for o in bpy.data.collections['WB_Sky'].objects if o.type=='MESH'), key=lambda o:o.name)
assert len(cloud_objects) == 23
clouds = [(ob,world_verts(ob),indices(ob),scalar_attr(ob,'hgt')) for ob in cloud_objects]
# 用原网格投影的自遮蔽及云影，避免浏览器远距离阴影图吞掉近景植被的分辨率。
shadow_obs = [(world_verts(scene.objects[n]), indices(scene.objects[n])) for n in ['TER_Core','TER_Outer']]
shadow_obs += [(p,t) for _,p,t,_ in clouds]
coords = []; faces = []; count = 0
for p,t in shadow_obs:
    coords.append(p); faces.append(t+count); count+=len(p)
bvh = BVHTree.FromPolygons(np.concatenate(coords),np.concatenate(faces),all_triangles=True)
del shadow_obs, coords, faces

core = scene.objects['TER_Core']; points = world_verts(core); N = 701
assert len(points) == N*N
pos = points.reshape(N,N,3); stride = float(pos[0,1,0]-pos[0,0,0]); height = pos[:,:,2]
assert np.allclose(pos[:,:,0], pos[0,:,0][None,:]) and np.allclose(pos[:,:,1], pos[:,0,1][:,None]) and stride==4
uv = point_uv(core).reshape(N,N,2)
river = scene.objects['WAT_River']; river_pos = world_verts(river)
# 根据每一行与河面的距离确定满精度范围，不依赖书签或指定摄像机。
S=28; blocks=(N-1)//S
assert S*blocks==N-1
steps = np.ones((blocks,blocks), np.int32)
for j in range(blocks):
    for i in range(blocks):
        patch = pos[j*S:(j+1)*S+1,i*S:(i+1)*S+1]
        mid = patch[S//2,S//2,:2]
        near = np.min(np.max(np.abs(river_pos[:,:2]-mid),axis=1)) < 132
        coast = patch[:,:,2].min() <= 1 and patch[:,:,2].max() >= -1
        if near or coast: continue
        for step in [4,2]:
            k=np.arange(S+1); lower=(k//step)*step; upper=np.minimum(lower+step,S); f=(k%step)/step
            a=patch[:,:,2]; z00=a[np.ix_(lower,lower)]; z10=a[np.ix_(lower,upper)]; z01=a[np.ix_(upper,lower)]; z11=a[np.ix_(upper,upper)]
            interp=z00+(z10-z00)*f[None,:]+(z01-z00)*f[:,None]+(z11+z00-z01-z10)*np.minimum(f[None,:],f[:,None])
            if np.max(np.abs(interp-a)) <= 0.46:
                steps[j,i]=step; break


def core_tile(j,i):
    step=steps[j,i]; row0=j*S; col0=i*S
    verts=[]; lut={}; tris=[]
    def v(y,x):
        key=(y+row0,x+col0)
        if key not in lut: lut[key]=len(verts); verts.append(key)
        return lut[key]
    def side(y,x):
        return int(steps[y,x]) if 0<=y<blocks and 0<=x<blocks else int(step)
    for y in range(0,S,step):
        for x in range(0,S,step):
            s=min(step,side(j-1,i)) if y==0 else step
            e=min(step,side(j,i+1)) if x+step==S else step
            n=min(step,side(j+1,i)) if y+step==S else step
            w=min(step,side(j,i-1)) if x==0 else step
            ring=[v(y,xx) for xx in range(x,x+step,s)]+[v(yy,x+step) for yy in range(y,y+step,e)]
            ring += [v(y+step,xx) for xx in range(x+step,x,-n)]+[v(yy,x) for yy in range(y+step,y,-w)]
            if len(ring)==4:
                tris.extend([(ring[0],ring[1],ring[2]),(ring[0],ring[2],ring[3])])
            else:
                center=v(y+step//2,x+step//2)
                tris.extend((center,k,ring[(p+1)%len(ring)]) for p,k in enumerate(ring))
    ys,xs=np.asarray(verts).T
    return pos[ys,xs],uv[ys,xs],np.asarray(tris)


def u16uv(uvs): return np.rint(uvs*65535).clip(0,65535).astype('<u2')

# 多个相邻网块合并为一笔绘制。小于最细网格的贴图色块没有被简化。
for gj in range(0,blocks,5):
    for gi in range(0,blocks,5):
        pp=[]; uu=[]; tt=[]; off=0
        for j in range(gj,min(gj+5,blocks)):
            for i in range(gi,min(gi+5,blocks)):
                p,u,t=core_tile(j,i); pp.append(p); uu.append(u); tt.append(t+off); off+=len(p)
        add_mesh(f'TER_Core_{gj:02}_{gi:02}','landCore',np.concatenate(pp),np.concatenate(tt),uv=(u16uv(np.concatenate(uu)),'<u2'))
outer = scene.objects['TER_Outer']; outer_pos=world_verts(outer); outer_idx=indices(outer)
# 外圈保留源工程的镂空和山脊轮廓，不再重算高度。
add_mesh('TER_Outer','landOuter',outer_pos,outer_idx,uv=(u16uv(point_uv(outer)),'<u2'))
river_fields = np.column_stack([scalar_attr(river,key) for key in ['edge','steep','seaward']])
add_mesh('WAT_River','river',river_pos,indices(river),uv=(point_uv(river),F32),riverFields=(river_fields,F32))
sea=scene.objects['WAT_Sea']; add_mesh('WAT_Sea','sea',world_verts(sea),indices(sea))
for ob,p,t,h in clouds:
    norm=read_attr(ob.data.vertices,'normal',3) @ np.linalg.inv(np.array(ob.matrix_world.to_3x3(),dtype=F32)); norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-8)
    tone=h.ravel()*.45+((norm@np.array(sun))*.5+.5)*.6
    add_mesh(ob.name,'cloud',p,t,tone=(np.rint(tone.clip(0,1)[:,None]*255),'u1'))

# 阴影按像素中心投射。使用原始完整地形发射光线。阴影图包括云影和远山投影，不包括 M2 植物。
def shadow_map(kind, half, res, xyz):
    dx=half*2/res; axis=np.arange(res)*dx-half+.5*dx
    x,y=np.meshgrid(axis,axis); gridx=np.unique(xyz[:,0]); gridy=np.unique(xyz[:,1]); shape=(len(gridy),len(gridx))
    grid=np.zeros(shape,F32); iy=np.searchsorted(gridy,xyz[:,1]); ix=np.searchsorted(gridx,xyz[:,0]); grid[iy,ix]=xyz[:,2]
    sx=(x-gridx[0])/(gridx[1]-gridx[0]); sy=(y-gridy[0])/(gridy[1]-gridy[0]); ix=np.clip(sx.astype(int),0,shape[1]-2); iy=np.clip(sy.astype(int),0,shape[0]-2)
    fx=(sx-ix).clip(0,1); fy=(sy-iy).clip(0,1)
    z=grid[iy,ix]*(1-fx)*(1-fy)+grid[iy,ix+1]*fx*(1-fy)+grid[iy+1,ix]*(1-fx)*fy+grid[iy+1,ix+1]*fx*fy
    # 海上在水面接云影；内外图交叠处以核心图为准。
    z=np.maximum(z,0)+max(.9,dx*.3)
    hit=np.fromiter((bvh.ray_cast((px,py,pz),sun,20000)[2] is not None for px,py,pz in zip(x.ravel(),y.ravel(),z.ravel())),bool,res*res).reshape(res,res)
    pix=np.asarray(255*(1-hit.astype(F32)),dtype='u1')
    file=f'world-shadow-{kind}.png'; gray_png(file,pix); manifest['textures']['shadow'+kind.title()] = file

shadow_map('core',1400,512,points); shadow_map('outer',5200,384,outer_pos)
(OUT/'world.bin').write_bytes(blob)
stats={'meshes':len(manifest['meshes']), 'vertices':sum(m['attributes']['position']['count'] for m in manifest['meshes']), 'triangles':sum(m['index']['count']//3 for m in manifest['meshes']), 'clouds':len(clouds), 'terrainTiles':25, 'textures':len(manifest['textures']), 'geometryBytes':len(blob)}
manifest['stats']=stats
(OUT/'world.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('M1 网页导出完成：',stats, '地形网格步幅分布',np.unique(steps,return_counts=True),flush=True)
