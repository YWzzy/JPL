"""从只读打开的 M2 导出河岸资产。运行：Blender -b <v002.blend> --python-exit-code 1 --python export_plants.py
不保存场景，不调用原生成脚本；仅写当前脚本旁 public/assets/plants*。
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler

OUT = Path(__file__).resolve().parent / 'public' / 'assets'
SOURCE = '风过青湾_v002_M2河弯植被.blend'
MATS = {'MAT_M2_Bark':'bark', 'MAT_M2_CrownLeaf':'leaf', 'MAT_M2_CrownCore':'core',
        'MAT_M2_ShrubPetal':'petal', 'MAT_M2_ShootWood':'twig', 'MAT_Veg_Carpet':'carpet',
        'MAT_Veg_MeadowLeaf':'meadow', 'MAT_Veg_Rock':'rock', 'MAT_Veg_Pebbles':'pebbles', 'MAT_Veg_Soil':'soil'}
blob = bytearray()
geometries, geom_cache, triangle_count = [], {}, {}
buckets = defaultdict(list)

def raw(data, key, width, dtype=np.float32):
    arr = np.empty((len(data),width), dtype=dtype)
    data.foreach_get(key, arr.ravel())
    return arr

def attr(mesh, key, prop='value', dim=1):
    a = mesh.attributes[key]
    assert a.domain == 'POINT', (key,a.domain)
    return raw(a.data, prop, dim)

def store(values, dtype='<f4'):
    arr = np.ascontiguousarray(values,dtype=dtype)
    assert arr.size and np.isfinite(arr).all()
    blob.extend(b'\0' * ((-len(blob)) % 4))
    start = len(blob); blob.extend(arr.tobytes())
    return [start, arr.size]

def srgb(c):
    c = np.asarray(c)
    return np.where(c <= .04045,c / 12.92, ((c+.055)/1.055)**2.4)

def hexcolor(s):
    return srgb([int(s[i:i+2],16)/255 for i in (0,2,4)])

PALETTE = np.array([hexcolor(s) for s in ('2D4939','588047','A5CC62','C1D87A')])

def sample_ground(xy):
    # 地图以 Blender 的左下角为 UV 原点，原节点的 XY/2800 + .5；线性空间双线性取样。
    wh = np.asarray(ground_image.size); uv = np.clip((xy / 2800 + .5) * wh - .5, 0, wh - 1.0001)
    lo = uv.astype(int); t = (uv-lo)[...,None]; x,y = lo.T; tx,ty=t[:,0],t[:,1]
    return (srgb(ground_pixels[y,x,:3])*(1-tx) + srgb(ground_pixels[y,x+1,:3])*tx)*(1-ty) + (srgb(ground_pixels[y+1,x,:3])*(1-tx) + srgb(ground_pixels[y+1,x+1,:3])*tx)*ty

def material_channels(mesh, mat, pos, vert, loops, world):
    n = len(vert)
    result={}
    name={'leaf':'brush','petal':'brush','meadow':'col','carpet':'col','pebbles':'wb_pebble_color'}.get(mat)
    if name and mesh.color_attributes.get(name):
        ca=mesh.color_attributes[name]; ix=vert if ca.domain=='POINT' else loops
        color=raw(ca.data,'color',4)[ix,:3]
    elif mat=='core':
        tone=attr(mesh,'massTone')[vert]; color=hexcolor('244035')*(1-tone)+hexcolor('324A35')*tone
    elif mat=='twig': color=np.broadcast_to(hexcolor('716C50'),(n,3))
    else: color=np.ones((n,3),np.float32)
    if mat=='bark':
        c=attr(mesh,'contact')[vert] if mesh.attributes.get('contact') else 1.
        color=color*((1-np.array([.78,.81,.85]))*c+np.array([.78,.81,.85]))
    if mat in ('bark','soil'):
        uv=mesh.uv_layers.active
        assert uv, mesh.name
        result['uv']=raw(uv.data,'uv',2)[loops]
    if mat in ('rock','soil'):
        wp=pos[vert] @ world[:3,:3].T + world[:3,3]
        h=wp[:,2,None]-attr(mesh,'wb_water_z')[vert]
        if mat=='rock':
            result['surface']=np.concatenate((h,attr(mesh,'hgt')[vert],attr(mesh,'moss')[vert]),axis=1)
        else:
            result['surface']=np.column_stack((h[:,0],attr(mesh,'gnd')[vert,0],np.zeros(n)))
            result['ground']=sample_ground(wp[:,:2])
    result['color']=color
    return result

def register(obj, material, matid):
    mesh=obj.data; key=(mesh.name,material)
    if key in geom_cache: return geom_cache[key]
    pos=raw(mesh.vertices,'co',3); mesh.calc_loop_triangles()
    tris=mesh.loop_triangles
    ix=raw(tris,'material_index',1,np.int32)[:,0]==matid
    li=raw(tris,'loops',3,np.int32)[ix].ravel(); li,indices=np.unique(li,return_inverse=True)
    vi=raw(mesh.loops,'vertex_index',1,np.int32)[li,0]
    assert len(vi) and len(mesh.corner_normals)==len(mesh.loops),obj.name
    chan={'position':pos[vi], 'normal':raw(mesh.corner_normals,'vector',3)[li]}
    chan.update(material_channels(mesh,material,pos,vi,li,np.asarray(obj.matrix_world)))
    # 只合并所有逐角属性一致的顶点，保留硬边、色边和树皮 UV 接缝。
    packed=np.column_stack(list(chan.values())).astype('<f4'); _,sel,remap=np.unique(packed,axis=0,return_index=True,return_inverse=True)
    index=remap[indices]; assert index.max()<65536
    geo={'name':mesh.name,'material':material,'attrs':{},'indices':store(index,'<u2')}
    for name,v in chan.items():
        geo['attrs'][name]=store(v[sel])
    k=len(geometries); geometries.append(geo); geom_cache[key]=k; triangle_count[k]=len(index)//3
    return k

def instance(obj, layer, matrix, tint):
    matrix=np.asarray(matrix); tint=np.asarray(tint); assert (tint>=0).all()
    for j,material in enumerate(obj.data.materials):
        kind=MATS[material.name]
        g=register(obj,kind,j)
        # 带枝梢的原型有两种材质；原叶团 tier 只控制叶，不给细枝染绿。
        buckets[(layer,g)].append(np.concatenate((matrix[:3,:4].ravel(),[1,1,1] if kind=='twig' else tint)))

def texture(key,name):
    image=bpy.data.images['TEX_Veg_'+name+'.png']; data=image.packed_file.data
    assert data.startswith(b'\x89PNG') and len(data)>256
    filename='plants-'+key+'.png'; (OUT/filename).write_bytes(data)
    return filename

def main():
    global ground_image,ground_pixels
    assert Path(bpy.data.filepath).name==SOURCE
    OUT.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene; veg=bpy.data.collections['WB_Vegetation']
    grounds={o.name.removeprefix('VEG_Scatter_'):o for o in veg.all_objects if o.name.startswith('VEG_Scatter_')}
    ground_image=bpy.data.images['TEX_Terrain_Core']; w,h=ground_image.size
    assert ground_image.colorspace_settings.name=='sRGB' and not ground_image.is_float
    ground_pixels=np.empty((h,w,4),np.float32);ground_image.pixels.foreach_get(ground_pixels.ravel())
    # 记录存档默认相机实际求值的实例。草簇会按相机距离被删点，因此以坐标对回原载体的 inst_idx。
    lookup={o.name:{tuple(v.co):v.index for v in o.data.vertices} for o in grounds.values()}
    mapping=defaultdict(dict); evaluated=Counter();tiers={}; layers=Counter(); distance_audit={}; proto_counts=Counter()
    graph=bpy.context.evaluated_depsgraph_get()
    for inst in graph.object_instances:
        if not inst.is_instance or not inst.parent: continue
        parent=inst.parent.original; name=parent.name; obj=inst.object.original
        if not (name in lookup or name in ('VEG_MainCanopy_Leaves','VEG_S1_Leaves','VEG_S2_Leaves','VEG_S3_Leaves')):continue
        evaluated[name]+=1
        if name in lookup:
            row=lookup[name][tuple(inst.matrix_world.translation)]; idx=parent.data.attributes['inst_idx'].data[row].value
            assert mapping[name].setdefault(idx,obj.name)==obj.name
        else:
            row=inst.persistent_id[0]; assert ((parent.matrix_world@parent.data.vertices[row].co)-inst.matrix_world.translation).length<.0001
            if name not in tiers: tiers[name]=attr(parent.data,'tier').ravel()
            tier=tiers[name][row]; color=PALETTE[int(np.searchsorted([.4,.75,.99],tier,side='right'))]
            instance(obj,name,inst.matrix_world,color);layers[name]+=1;proto_counts[obj.name]+=1
    # 在源工程所有近岸书签旁保留较多随机根，在书签外保留底层；与页面当前相机无关，绕看时不会抖动。
    anchors=np.array([o.matrix_world.translation[:] for o in scene.objects if o.type=='CAMERA' and any(x in o.name for x in ('BankDetail','BankReverse','RiverLow','TexTrunk','TexStone'))]); assert len(anchors)>=4
    for layer,carrier in sorted(grounds.items()):
        mesh=carrier.data; xyz=raw(mesh.vertices,'co',3); ids=attr(mesh,'inst_idx').ravel().astype(int);rot=attr(mesh,'rot','vector',3);scales=attr(mesh,'sz').ravel(); tints=attr(mesh,'tint','vector',3)
        assert set(ids)==set(mapping[carrier.name]), (layer,mapping[carrier.name].keys())
        assert np.allclose(np.array(carrier.matrix_world),np.eye(4))
        dist=np.min(np.linalg.norm(xyz[:,None,:]-anchors,axis=2),axis=1)
        edges=[12.,25.,45.,75.]; zones=np.digitize(dist,edges)
        keep=np.ones(len(xyz),bool)
        if layer=='Carpet':
            u=np.random.Generator(np.random.PCG64(93027)).random(len(xyz));keep=u<np.array([1.,.59,.29,.20,.12])[zones]
            tints=tints*sample_ground(xyz[:,:2])
            distance_audit={str(k):[int(np.sum(zones==i)),int(np.sum((zones==i)&keep))] for i,k in enumerate(['0-12','12-25','25-45','45-75','75+'])}
        for row in np.flatnonzero(keep):
            obj=bpy.data.objects[mapping[carrier.name][ids[row]]]; matrix=np.eye(4);matrix[:3,:3]=np.asarray(Euler(rot[row],'XYZ').to_matrix())*scales[row];matrix[:3,3]=xyz[row]
            instance(obj,layer,matrix,tints[row]); layers[layer]+=1;proto_counts[obj.name]+=1
    # 所有可见且可渲的独立对象。原型库和默认隐藏的水边色形不写入；相同数据块仅存一份。
    objects=[]
    for obj in sorted(veg.all_objects,key=lambda x:x.name):
        if obj.type!='MESH' or not obj.visible_get() or obj.hide_render or not len(obj.data.polygons): continue
        if obj.modifiers: raise ValueError('未处理的表面修改器：'+obj.name)
        kind=MATS[obj.data.materials[0].name]; instance(obj,kind,obj.matrix_world,[1,1,1]);objects.append(obj.name);layers[kind]+=1
    draws=[];triangles=0
    for (layer,g),values in sorted(buckets.items()):
        draws.append({'layer':layer,'geometry':g,'count':len(values),'instances':store(values)})
        triangles+=len(values)*triangle_count[g]
    f1=[n for n in objects if bpy.data.objects[n].get('meadow_role')=='F1']; assert len(f1)==3
    stats={'f1HeroFlowers':f1,'instances':sum(layers.values()),'draws':len(draws),'geometries':len(geometries),'triangles':triangles,'layers':dict(layers),
           'sourcePoints':{k:len(o.data.vertices) for k,o in grounds.items()},'sourceEvaluated':dict(evaluated),'carpetByDistance':distance_audit,'prototypes':dict(proto_counts),'binaryBytes':len(blob)}
    assert stats['sourcePoints']['Carpet']==107415 and layers['Carpet']>25000 and layers['VEG_MainCanopy_Leaves']==3048
    assert all(layers.get(k,0)>0 for k in ('VEG_S1_Leaves','VEG_S2_Leaves','VEG_S3_Leaves','Clump','Far','core','pebbles','rock','soil','bark'))
    assert 'VEG_HeroStone_A' in objects and proto_counts['VEG_Proto_Flower_00'] and proto_counts['VEG_Proto_Sedge_00']
    textures={kind:texture(kind, stem+'_col') for kind,stem in [('bark','Bark'),('rock','Rock'),('soil','Soil')]}
    doc={'format':1,'source':SOURCE,'coordinates':'Blender world Z-up; positions in metres','textures':textures,'geometries':geometries,'draws':draws,'objects':objects,'stats':stats}
    (OUT/'plants.bin').write_bytes(blob)
    (OUT/'plants.json').write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print('PLANTS_STATS', json.dumps(stats,ensure_ascii=False))

if __name__=='__main__':main()
