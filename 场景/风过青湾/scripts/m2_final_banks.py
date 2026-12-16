"""M2 / WP6、WP8。只向 M1 的植被集合增加岸坎、岸石和可关闭的水边色形。

build(m, st, images) 不切换场景、不改水材/相机/太阳、不保存文件。单位为米。
水边色形默认关闭，验收时按 wb_wateredge 切换对象 hide_render / hide_viewport。
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix


# (岸侧, 沿河位置, 离水线距离, 长/宽/高, 原型, 埋深比例, 长轴偏离水流角度)
# 可供草模块对齐遮挡：主石与后三块西南大石都在 Z1，另两块留在 Z2。
BIG = (
    (-1, 1080., 1.40, (1.47, .89, .86), 0, .34, -15),
    (-1, 1045., -.10, (1.31, .77, .70), 1, .33, 9),
    (-1, 1053., .32, (1.13, .69, .69), 0, .38, -20),
    (-1, 1094., -.19, (1.43, .82, .76), 1, .32, 17),
    (-1, 1014., -.09, (1.37, .78, .68), 1, .37, -11),
    (-1, 1021.5, 1.62, (1.12, .63, .65), 0, .41, 21),
)
SOIL_SPANS = ((-1, 1030., 1047.), (-1, 1051., 1070.), (-1, 1074.5, 1108.),
              (1, 1000., 1011.), (1, 1048., 1060.), (1, 1085., 1094.))
WATER_SPANS = ((-1, 1040.5, 1046.5, 1.34), (-1, 1077., 1083.5, 1.70))


def _collection(name, parent):
    if bpy.data.collections.get(name):
        raise ValueError('岸线集合已存在，停止以免重复构建：' + name)
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def _object(name, coll, mat, points, faces, uv=None, attrs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(points).tolist(), [], faces)
    me.materials.append(mat)
    me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    if uv is not None:
        layer = me.uv_layers.new(name='UVMap')
        ix = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', ix)
        layer.data.foreach_set('uv', np.asarray(uv, np.float32)[ix].ravel())
    for key, values in (attrs or {}).items():
        a = me.attributes.new(key, 'FLOAT', 'POINT')
        a.data.foreach_set('value', np.asarray(values, np.float32))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def _newmat(m, name, preview):
    if bpy.data.materials.get(name):
        raise ValueError('岸线材质已存在：' + name)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = m.B.lin(preview)
    return mat, m.B.NT(mat.node_tree)


def _raw(nt):
    diffuse = nt.node('ShaderNodeBsdfDiffuse')
    diffuse.inputs['Color'].default_value = (1., 1., 1., 1.)
    rgb = nt.node('ShaderNodeShaderToRGB')
    bw = nt.node('ShaderNodeRGBToBW')
    nt.link(diffuse.outputs[0], rgb.inputs[0]); nt.link(rgb.outputs[0], bw.inputs[0])
    return bw.outputs[0]


def _val(nt, name, value):
    node = nt.node('ShaderNodeValue', name=name, label=name)
    node.outputs[0].default_value = value
    return node.outputs[0]


def _red(nt, socket):
    node = nt.node('ShaderNodeSeparateColor')
    nt.link(socket, node.inputs[0])
    return node.outputs['Red']


def _mul(nt, color, factors):
    return nt.mix(1., color, (*factors, 1.), 'MULTIPLY')


def _attr(nt, key):
    return nt.node('ShaderNodeAttribute', attribute_name=key).outputs['Fac']


def _wet(nt, brk):
    # 顶点只存当地真实水位；片元世界高度来自 Geometry，不依赖石头原点或物体包围盒。
    pos = nt.node('ShaderNodeNewGeometry').outputs['Position']
    xyz = nt.node('ShaderNodeSeparateXYZ'); nt.link(pos, xyz.inputs[0])
    h = nt.math('SUBTRACT', xyz.outputs['Z'], _attr(nt, 'wb_water_z'))
    h = nt.math('ADD', h, nt.math('MULTIPLY', nt.math('SUBTRACT', brk, .5), .035))
    return nt.math('SUBTRACT', 1., nt.smooth(h, .055, .10))


def _surface(m, images, rock):
    stem = 'Rock' if rock else 'Soil'
    mat, nt = _newmat(m, 'MAT_Veg_' + stem, '#C6B487' if rock else '#837A4A')
    coord = nt.node('ShaderNodeTexCoord')
    if rock:
        mapping = nt.node('ShaderNodeVectorMath', operation='SCALE')
        nt.link(coord.outputs['Object'], mapping.inputs[0]); mapping.inputs['Scale'].default_value = 1. / 1.2
        co = mapping.outputs[0]
    else:
        co = coord.outputs['UV']
    tex = []
    for channel in ('col', 'brk'):
        im = images['TEX_Veg_' + stem + '_' + channel]
        n = nt.node('ShaderNodeTexImage', image=im, interpolation='Linear')
        if rock:
            n.projection = 'BOX'; n.projection_blend = .25
        nt.link(co, n.inputs['Vector']); tex.append(n.outputs['Color'])
    col, brk = tex[0], _red(nt, tex[1])
    if rock:
        im = images['TEX_Veg_Rock_col']
        pixels = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(pixels)
        # Blender 5.3.1：8-bit sRGB PNG 的 image.pixels 返回编码值；节点常数必须是场景线性。
        colors = pixels.reshape(-1, 4)[:, :3]
        if not im.is_float and im.colorspace_settings.name == 'sRGB':
            colors = np.where(colors <= .04045, colors / 12.92, ((colors + .055) / 1.055) ** 2.4)
        mean = tuple(map(float, colors.mean(axis=0, dtype=np.float64)))
        col = nt.mix(_val(nt, 'WB_ColorOn', 1.), (*mean, 1.), col)
        brk = nt.math('ADD', .5, nt.math('MULTIPLY', _val(nt, 'WB_BreakOn', 1.), nt.math('SUBTRACT', brk, .5)))
    lit = _raw(nt)
    offset = nt.math('SUBTRACT', brk, .5)
    def band(low, high, amplitude):
        return nt.smooth(nt.math('ADD', lit, nt.math('MULTIPLY', offset, amplitude)), low, high)
    wet = _wet(nt, brk)
    if rock:
        warm = nt.mix(_attr(nt, 'hgt'), _mul(nt, col, (.88, .93, 1.)), _mul(nt, col, (1.05, 1., .93)))
        # 苔片只给两块石的背坡局部。明暗仍由同一个真实受光量决定。
        moss = nt.smooth(nt.math('ADD', _attr(nt, 'moss'), nt.math('MULTIPLY', offset, .35)), .46, .60)
        warm = nt.mix(nt.math('MULTIPLY', moss, .68), warm, '#718958')
        out = nt.mix(band(.52, .80, .30), _mul(nt, warm, (.22, .33, .40)), _mul(nt, warm, (.88, .79, .56)))
        out = nt.mix(band(1.10, 1.40, .50), out, _mul(nt, warm, (1.24, 1.20, 1.15)))
        out = nt.mix(wet, out, _mul(nt, col, (.10, .15, .15)))
    else:
        out = nt.mix(band(.52, .80, .30), _mul(nt, col, (.20, .30, .28)), _mul(nt, col, (.90, .86, .70)))
        out = nt.mix(wet, out, _mul(nt, out, (.70, .70, .70)))
        # 岸肩沿 M1 的世界坐标采样同一张地表固有色图，轻压影色，再退进原网格。
        pos = nt.node('ShaderNodeNewGeometry').outputs['Position']
        sc = nt.node('ShaderNodeVectorMath', operation='SCALE'); nt.link(pos, sc.inputs[0])
        sc.inputs['Scale'].default_value = .5 / m.W.TERRAIN_HALF
        add = nt.node('ShaderNodeVectorMath', operation='ADD'); nt.link(sc.outputs[0], add.inputs[0]); add.inputs[1].default_value = (.5, .5, 0.)
        ground = nt.node('ShaderNodeTexImage', image=bpy.data.images['TEX_Terrain_Core'], extension='EXTEND', interpolation='Cubic')
        nt.link(add.outputs[0], ground.inputs['Vector']); g = ground.outputs['Color']
        shade = nt.mix(1., _mul(nt, g, (.40, .42, .58)), (.008, .011, .03, 1.), 'ADD')
        out = nt.mix(_attr(nt, 'gnd'), out, nt.mix(nt.smooth(lit, .42, 1.3), shade, g))
    nt.emit(nt.haze(out))
    return mat


def _water_mat(m, images):
    mat, nt = _newmat(m, 'MAT_Veg_WaterEdge', '#55968C')
    # 混合透明不另写深度、不投影；原河面的受影和反光从透明支路透出。
    mat.surface_render_method = 'BLENDED'
    if hasattr(mat, 'use_transparency_overlap'):
        mat.use_transparency_overlap = False
    uv = nt.node('ShaderNodeTexCoord'); sep = nt.node('ShaderNodeSeparateXYZ'); nt.link(uv.outputs['UV'], sep.inputs[0])
    co = nt.node('ShaderNodeCombineXYZ'); nt.link(nt.math('FRACT', sep.outputs[0]), co.inputs[0]); nt.link(nt.math('MULTIPLY', sep.outputs[1], 1., clamp=True), co.inputs[1])
    im = nt.node('ShaderNodeTexImage', image=images['TEX_Veg_WaterEdge'], extension='EXTEND'); nt.link(co.outputs[0], im.inputs[0])
    alpha = nt.math('MULTIPLY', _red(nt, im.outputs['Color']), _attr(nt, 'wb_segment'))
    alpha = nt.math('MULTIPLY', alpha, _val(nt, 'WB_WaterEdgeStrength', .18))
    mix = nt.node('ShaderNodeMixShader'); nt.link(alpha, mix.inputs[0]); nt.link(nt.node('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    emit = nt.node('ShaderNodeEmission'); emit.inputs[0].default_value = m.B.lin('#579B91'); nt.link(emit.outputs[0], mix.inputs[2]); nt.link(mix.outputs[0], nt.node('ShaderNodeOutputMaterial').inputs['Surface'])
    return mat


class _Shore:
    def __init__(self, st, side):
        self.st, self.side = st, side
        self.river = bpy.data.objects['WAT_River']  # M1 河面和 TER_Core 均为世界坐标网格
        samples = []
        for s in np.arange(994., 1111., .5):
            c, _, n, _ = st.frame(float(s)); out = np.asarray(n) * side
            xy = c + st.edge(float(s), side) * out
            samples.append((s, *xy, *out))
        q = np.array(samples)
        for _ in range(2):
            a, b = q[:-1], q[1:]; q = np.vstack((q[:1], np.stack((.75*a+.25*b, .25*a+.75*b), 1).reshape(-1, 5), q[-1:]))
        self.q = q
        self.arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(q[:, 1:3], axis=0), axis=1))]

    def cross(self, s):
        i = min(len(self.q)-2, max(0, int(np.searchsorted(self.q[:, 0], s)-1)))
        a, b = self.q[i:i+2]; t = (s-a[0])/(b[0]-a[0]); row = a*(1-t)+b*t
        out = row[3:5] / np.linalg.norm(row[3:5]); arc = self.arc[i]*(1-t)+self.arc[i+1]*t
        return row[1:3], out, arc

    def water(self, xy, s):
        hit, loc, _, _ = self.river.ray_cast((*xy, 500.), (0., 0., -1.))
        if hit:
            return float(loc.z)
        # 仅在实体河带以外回退。采同一横断面的河心水位，不外推入土的水边界。
        c = self.st.frame(s)[0]; hit, loc, _, _ = self.river.ray_cast((*c, 500.), (0., 0., -1.))
        if not hit:
            raise RuntimeError('M1 河心射线未命中：%s' % s)
        return float(loc.z)


def _strip_faces(n, cross, reverse):
    f = []
    for i in range(n-1):
        for j in range(cross-1):
            k = i*cross+j; p = (k, k+cross, k+cross+1, k+1); f.append(p[::-1] if reverse else p)
    return f


def _bank(name, sh, a, b, mat, coll):
    pts, uv, wz, ground = [], [], [], []
    rows = np.linspace(a, b, math.ceil((b-a)/.32)+1)
    for s in rows:
        edge, out, arc = sh.cross(s)
        fade = min(1., (s-a)/1.5, (b-s)/1.5)
        drift = (.13*math.sin(s*.71+sh.side)+.09*math.sin(s*.21))*fade
        lip = .30+.081*math.sin(.8*s)+.039*math.cos(.33*s)
        profile = []
        for j, d in enumerate((-.63, -.16, .06, .48, 1.30)):
            xy = edge+out*(d+drift); w = sh.water(xy, s); soil_z = sh.st.ground(*xy)[0]
            z = (w-.35, w-.05, max(w+lip,soil_z+.025), soil_z+.023, soil_z-.065)[j]
            z = (soil_z-.079)*(1.-fade)+z*fade
            profile.append((*xy, z)); wz.append(w); ground.append((0., 0., .08, .91, 1.)[j])
        dist = np.r_[0., np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))]
        pts.extend(profile); uv.extend((arc/4., v/2.) for v in dist)
    ob = _object(name, coll, mat, pts, _strip_faces(len(rows), 5, sh.side<0), uv, {'wb_water_z':wz, 'gnd':ground})
    ob['wb_bank'] = True; ob['wb_s_range'] = [a,b]; ob['wb_side'] = sh.side
    return ob


def _patch(name, sh, a, b, width, mat, coll):
    pts, uv, weight = [], [], []; rows = np.linspace(a,b,math.ceil((b-a)/.22)+1)
    for s in rows:
        edge, out, arc = sh.cross(s); t = (s-a)/(b-a)
        reach = width*(.82+.13*math.sin(s*.72)+.05*math.cos(s*.3))
        for v in (0., .32, .65, 1.):
            xy = edge-out*(.035+reach*v); z = sh.water(xy, s)
            pts.append((*xy, z+.012)); uv.append((arc/4., v)); weight.append(math.sin(math.pi*t)**1.4)
    ob = _object(name, coll, mat, pts, _strip_faces(len(rows),4,sh.side>0), uv, {'wb_segment':weight})
    ob['wb_wateredge'] = True; ob['wb_s_range'] = [a,b]; ob['wb_side'] = sh.side
    ob.visible_shadow = False; ob.hide_render = True; ob.hide_viewport = True
    return ob


def _unit(subdiv):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.)
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    xyz = np.array([v.co[:] for v in bm.verts]); faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free(); return xyz, faces


def _shape(unit, proto):
    # 两块大石原型与两块扁石原型。偏脊大石与层石的顶面偏向不同，转角保留圆度。
    x,y,z = unit.T; p = unit.copy(); phase = (.8,2.7,4.8,6.0)[proto]
    p *= (1.+.065*np.sin(2.7*x+1.3*y+phase)*np.cos(2.3*z+phase)+.038*np.sin(3.6*y-1.4*z))[:,None]
    p[:,0] += .14*y*z; p[:,2] += .14*x if proto in (0,2) else -.07*x
    planes = (((-.24,-.22,.944),.68), ((.36,.89,.28),.74), ((-.93,.30,.23),.83)) if proto in (0,2) else (((.10,.14,.985),.55), ((-.12,-.95,.29),.70), ((.91,-.24,.34),.78))
    for norm, stop in planes:
        n = np.asarray(norm); n = n/np.linalg.norm(n); p -= np.maximum(p@n-stop,0.)[:,None]*n*.965
    p[:,2] = np.maximum(p[:,2], -.56)+(np.minimum(p[:,2]+.56,0.))*.025
    extent = np.ptp(p,axis=0); p=(p-p.min(axis=0))/extent; p[:, :2] -= .5
    return p


def _stone(name, sh, spec, units, mat, coll, moss):
    side,s,d,sz,proto,bury,angle = spec
    p = np.array(sh.st.at(s,side,d)[0]); tangent = sh.st.frame(s)[1]; az = math.atan2(tangent[1],tangent[0])+math.radians(angle)
    rot = np.array([[math.cos(az),-math.sin(az)],[math.sin(az),math.cos(az)]])
    xyz = units[proto][0]*np.array(sz); world_xy = xyz[:,:2]@rot.T+p[:2]; z0 = p[2]-sz[2]*bury
    water = [sh.water(xy, s) for xy in world_xy]; hgt=xyz[:,2]/sz[2]
    mossmask = np.clip((hgt-.46)*2.0-(xyz[:,1]/sz[1])*.94+(xyz[:,0]/sz[0])*.56,0,1) if moss else np.zeros(len(xyz))
    ob = _object(name, coll, mat, xyz, units[proto][1], attrs={'hgt':hgt,'moss':mossmask,'wb_water_z':water})
    ob.location = (*p[:2],z0); ob.rotation_euler.z = az
    for k,v in {'wb_rock':True, 'wb_side':side, 'wb_s':s, 'wb_d':d, 'wb_burial':bury, 'wb_proto':proto, 'wb_size':sz}.items(): ob[k]=v
    return {'name':name,'side':side,'s':s,'d':d,'ground_xyz':p.tolist(),'base_z':float(z0),'water_z':sh.water(p[:2],s),'size_m':list(sz),'burial':bury,'prototype':proto}


def _medium(rng):
    # 水边扁石埋 55–70%；每处坐标不同，Z2 的 2 大 + 8 中单独可核对。
    anchors = [(-1,1008.8,.4),(-1,1011.0,-.20),(-1,1013.1,1.4),(-1,1016.8,.12),(-1,1018.0,-.12),(-1,1020.1,2.2),(-1,1024.3,.09),(-1,1026.1,.67),
               (-1,1037.5,.18),(-1,1043.8,-.13),(-1,1056.,.66),(-1,1075.3,.48),(-1,1079.3,.52),(-1,1084.,-.12),(-1,1096.,.3),(1,1007.,.16),(1,1055.,.4),(1,1090.5,-.12)]
    for i,(side,s,d) in enumerate(anchors):
        length = float(rng.uniform(.68,1.13)); proto=2+i%2
        yield (side,s,d,(length,length*float(rng.uniform(.54,.69)),float(rng.uniform(.17,.25))),proto,float(rng.uniform(.55,.68)),float(rng.uniform(-22.,22.)))


def _pebbles(m, shores, coll, rng):
    mat,nt=_newmat(m,'MAT_Veg_Pebbles','#98917E')
    pal = tuple(m.B.lin(c) for c in ('#948C7C','#B3A68F','#8F9791','#A6A18E'))
    color=nt.node('ShaderNodeVertexColor',layer_name='wb_pebble_color').outputs['Color']
    nt.emit(nt.haze(nt.mix(nt.smooth(_raw(nt),.46,.91),_mul(nt,color,(.38,.45,.52)),color)))
    base,f=_unit(2); base=_shape(base,2)
    # 66 个放置共享一个八颗卵石的网格。每个簇用八个落地探针拟合实际岸坡，
    # 允许斜率、朝向和尺度变化，保留可编辑实例，避免横跨两块地形三角面时悬空。
    motif=[(-.39,.07,.17),(-.25,-.10,.13),(-.08,.03,.21),(.12,.09,.14),(.25,-.13,.18),(.44,-.02,.09),(.03,-.19,.12),(-.31,.22,.074)]
    vs,fs,colors=[],[],[]
    for j,(x,y,size) in enumerate(motif):
        height=size*.51; rad=j*1.71
        v=base.copy()*np.array((size,size*.68,height))
        v[:,:2]=v[:,:2]@np.array([[math.cos(rad),math.sin(rad)],[-math.sin(rad),math.cos(rad)]])+[x,y]
        v[:,2]-=.45*height; ofs=len(vs); vs.extend(v)
        fs.extend(tuple(idx+ofs for idx in face) for face in f); colors.extend([pal[j%4]]*len(v))
    proto=_object('VEG_PebbleCluster_01',coll,mat,vs,fs); proto.data.name='VEG_PebbleCluster_Shared'
    attr=proto.data.color_attributes.new(name='wb_pebble_color',type='FLOAT_COLOR',domain='POINT'); attr.data.foreach_set('color',np.asarray(colors,np.float32).ravel())
    feet=np.array([(x,y,0.) for x,y,_ in motif]); z2=54; total=z2+12; max_residual=0.
    for i in range(total):
        side=-1 if i<z2+8 else 1; sh=shores[side]
        for _ in range(30):
            if i<z2:
                s=float(rng.uniform(1008.5,1027.5)); d=float(rng.uniform(-.42,2.25))
            else:
                s=float(rng.choice((1038.,1056.,1079.,1094.) if side<0 else (1005.,1054.,1087.))+rng.uniform(-2.2,2.2)); d=float(rng.uniform(-.22,.96))
            where,n,_=sh.st.at(s,side,d); center=np.array(where); normal=np.array(n)
            ang=float(rng.uniform(0.,math.tau)); cs,sn=math.cos(ang),math.sin(ang); scale=float(rng.uniform(.83,1.04))
            for step in range(2):
                along=np.array([cs,sn,-(normal[0]*cs+normal[1]*sn)/normal[2]]); along/=np.linalg.norm(along)
                rot=np.stack([along,np.cross(normal,along),normal],axis=1); support=(feet*scale)@rot.T
                heights=np.array([sh.st.ground(*(center[:2]+delta[:2]))[0] for delta in support])
                if step==0:
                    fit=np.linalg.lstsq(np.column_stack([support[:,:2],np.ones(len(motif))]),heights,rcond=None)[0]
                    normal=np.array([-fit[0],-fit[1],1.]); normal/=np.linalg.norm(normal)
            center[2]=np.mean(heights-support[:,2]); residual=float(np.max(np.abs(center[2]+support[:,2]-heights)))
            if residual<.009: break
        else:
            raise RuntimeError('卵石簇找不到能共同贴地的小平面')
        max_residual=max(max_residual,residual)
        if i==0: ob=proto
        else:
            ob=bpy.data.objects.new('VEG_PebbleCluster_%02d'%(i+1),proto.data); coll.objects.link(ob)
        ob.location=center; ob.rotation_mode='QUATERNION'; ob.rotation_quaternion=Matrix(rot.tolist()).to_quaternion(); ob.scale=(scale,)*3
        ob['wb_pebble_cluster']=True; ob['wb_s']=s; ob['wb_d']=d; ob['wb_side']=side
    return {'clusters':total,'z2_clusters':z2,'stones_per_cluster':len(motif),'pebbles':total*len(motif),'shared_pebble_meshes':1,'max_pebble_seat_error_m':max_residual}


def build(m, st, images):
    root=bpy.data.collections['WB_Vegetation']; hero=bpy.data.collections['WB_VegHero']
    coll=_collection('WB_VegBanks',root); stones=_collection('WB_VegBankStones',coll); gravel=_collection('WB_VegBankGravel',coll); decals=_collection('WB_VegWaterEdge',coll)
    rock=_surface(m,images,True); soil=_surface(m,images,False); water=_water_mat(m,images)
    shores={side:_Shore(st,side) for side in (-1,1)}; rng=np.random.default_rng(503761)
    for i,(side,a,b) in enumerate(SOIL_SPANS): _bank('VEG_BankSoil_%s%02d'%('SW' if side<0 else 'NE',i+1),shores[side],a,b,soil,coll)
    for i,(side,a,b,width) in enumerate(WATER_SPANS): _patch('VEG_WaterEdge_%02d'%(i+1),shores[side],a,b,width,water,decals)
    units=[]
    for i in range(4):
        p,f=_unit(4 if i<2 else 3); units.append((_shape(p,i),f))
    big=[_stone('VEG_HeroStone_A' if i==0 else 'VEG_BankBoulder_%02d'%(i+1),shores[spec[0]],spec,units,rock,hero if i==0 else stones,i in (2,4)) for i,spec in enumerate(BIG)]
    medium=[_stone('VEG_BankSlab_%02d'%(i+1),shores[spec[0]],spec,units,rock,stones,False) for i,spec in enumerate(_medium(rng))]
    gravel_stats=_pebbles(m,shores,gravel,rng)
    return {'soil_segments':len(SOIL_SPANS),'soil_spans':[list(s) for s in SOIL_SPANS],'wateredge_patches':len(WATER_SPANS),'wateredge_spans':[list(s) for s in WATER_SPANS],
            'wateredge_enabled':False,'wateredge_strength':.18,'large_rocks':len(big),'medium_rocks':len(medium),'large_positions':big,'medium_positions':medium,**gravel_stats}
