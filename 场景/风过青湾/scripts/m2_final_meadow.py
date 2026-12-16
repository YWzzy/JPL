"""风过青湾 M2：WP2/WP3 与 WP7 的植被。仅由集成脚本在干净 M1 上调用 build。
河道坐标只用于遮罩。插值后把根逐一投向 TER_Core；相机从不参与选址。
"""
import math

import bpy
import numpy as np


SW, NE = -1, 1
OWNER = 'M2_FinalMeadow'
DEG = math.pi / 180
CARPET, CLUMP, FAR = 'Carpet', 'Clump', 'Far'
SPEC = {CARPET: (30., 60., 1., 0.), CLUMP: (90., 150., 1., .4), FAR: (40., 70., 0., 1.)}
SINK = .009


def _collection(name, parent):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        parent.children.link(coll)
    elif coll not in list(parent.children):
        raise ValueError('集合不在植被根下：' + name)
    return coll


def _angle(rng, a, b):
    return rng.uniform(a, b) * DEG


def _materials(m):
    B = m.B
    out = {}
    for carpet in (True, False):
        name = 'MAT_Veg_Carpet' if carpet else 'MAT_Veg_MeadowLeaf'
        mat = bpy.data.materials.get(name)
        if mat and mat.get('owner') != OWNER: raise ValueError('不覆盖已有材质：'+name)
        if mat is None: mat=bpy.data.materials.new(name)
        mat['owner']=OWNER; mat.use_nodes=True; nt=B.NT(mat.node_tree)
        col = nt.node('ShaderNodeAttribute', attribute_name='col').outputs['Color']
        d = nt.node('ShaderNodeBsdfDiffuse')
        d.inputs['Color'].default_value = (1., 1., 1., 1.)
        if carpet:
            pos = nt.node('ShaderNodeNewGeometry').outputs['Position']
            xy = nt.node('ShaderNodeVectorMath', operation='MULTIPLY_ADD')
            nt.link(pos, xy.inputs[0]); xy.inputs[1].default_value = (1 / 2800., 1 / 2800., 0.)
            xy.inputs[2].default_value = (.5, .5, 0.)
            tex = nt.node('ShaderNodeTexImage', image=bpy.data.images['TEX_Terrain_Core'], interpolation='Cubic', extension='EXTEND')
            nt.link(xy.outputs[0], tex.inputs['Vector'])
            tint = nt.node('ShaderNodeAttribute', attribute_type='INSTANCER', attribute_name='tint').outputs['Vector']
            col = nt.mix(1., nt.mix(1., tex.outputs['Color'], tint, 'MULTIPLY'), col, 'MULTIPLY')
            up=nt.node('ShaderNodeCombineXYZ'); up.inputs['Z'].default_value=1.; nt.link(up.outputs[0],d.inputs['Normal'])
        else:
            # 英雄对象没有实例属性，缺省为中性；散布簇使用与世界位置绑定的整簇偏色。
            tint=nt.node('ShaderNodeAttribute',attribute_type='INSTANCER',attribute_name='tint').outputs['Vector']
            present=nt.node('ShaderNodeVectorMath',operation='LENGTH');nt.link(tint,present.inputs[0]); valid=nt.math('GREATER_THAN',present.outputs['Value'],.01)
            col=nt.mix(1.,col,nt.mix(valid,(1.,1.,1.,1.),tint),'MULTIPLY')
        srgb = nt.node('ShaderNodeShaderToRGB'); nt.link(d.outputs[0], srgb.inputs[0])
        bw = nt.node('ShaderNodeRGBToBW'); nt.link(srgb.outputs['Color'], bw.inputs['Color'])
        light=nt.smooth(bw.outputs[0],.42,1.30)
        final=nt.haze(nt.mix(light,m._shade(nt,col),col))
        em = nt.node('ShaderNodeEmission'); nt.link(final, em.inputs['Color']); surface = em.outputs[0]
        if carpet:
            # EEVEE 的阴影通路也透明；不要只依赖 Cycles 的 visible_shadow 标志。
            rays = nt.node('ShaderNodeLightPath'); tr = nt.node('ShaderNodeBsdfTransparent'); mx = nt.node('ShaderNodeMixShader')
            nt.link(rays.outputs['Is Shadow Ray'], mx.inputs[0]); nt.link(surface, mx.inputs[1]); nt.link(tr.outputs[0], mx.inputs[2]); surface = mx.outputs[0]
            mat.surface_render_method = 'DITHERED'
            if hasattr(mat, 'use_transparent_shadow'):
                mat.use_transparent_shadow = True
        output = nt.node('ShaderNodeOutputMaterial'); nt.link(surface, output.inputs['Surface'])
        out[carpet] = mat
    return out


def _carpet_proto(m, seed, i):
    rng = np.random.default_rng(seed); buf = m.Buf()
    rootcol, mid, tip = np.array([.66, .76, .72]), np.array([.94, 1.02, .91]), np.array([1.12, 1.13, .88])
    for _ in range((6, 7, 5, 7, 5, 6)[i]):
        az = rng.normal(0, .57) + (math.pi if i == 5 else 0.)
        forward = np.array([math.cos(az), math.sin(az), 0.]); side = np.array([-forward[1], forward[0], 0.])
        root = np.r_[rng.uniform(-.045, .045, 2), 0.]; width = rng.uniform(.024, .036)
        height = rng.uniform(.105, (.18, .22, .20, .16, .21, .17)[i]); tilt = _angle(rng, 4, 15) if i == 4 else _angle(rng, 17, 46)
        run = height * math.tan(tilt); end = root + forward * run + [0, 0, height]
        ridge = root + forward * (.24 * run + width * .10) + [0, 0, height * .52]
        buf.add([root-side*width/2, ridge, root+side*width/2, end], [(0, 3, 1), (1, 3, 2)],
                [rootcol*.97, mid, rootcol*1.02, tip])
    return buf


def _leaf(m,buf,root,az,length,width,tilt,bend,segments,colors,**kwargs):
    """保留旧弯叶宽度曲线，将 V 脊分成两侧独立的颜色和法线。"""
    mark=len(buf.f); start=buf.n; end,direction=m.blade(buf,root,az,length,width,tilt,bend,segments,colors,**kwargs)
    verts,cols=buf.v[-1],buf.c[-1]; ridge=np.arange(1,segments*3,3); dup={int(j)+start:start+len(verts)+k for k,j in enumerate(ridge)}
    buf.v[-1]=np.concatenate((verts,verts[ridge])); buf.c[-1]=np.concatenate((cols,cols[ridge]*1.10));buf.extra[-1]=np.r_[buf.extra[-1],np.zeros(len(ridge))]
    buf.n+=len(ridge)
    for k in range(mark+1,len(buf.f),2): buf.f[k]=tuple(dup.get(q,q) for q in buf.f[k])
    return end,direction


def _grass_proto(m, kind, i):
    rng=np.random.default_rng({'Blade':330,'Sedge':345,'Fine':358}[kind]+i); buf=m.Buf()
    colors={'Blade':('#2F6B2E','#4F9A2C','#86C23A','#B5CC52'),'Sedge':('#39462D','#3B8346','#6BAC43','#99AD61'),'Fine':('#384C2E','#56863A','#9BBF5B','#B9CC7A')}[kind]
    a,b,c,edge=(m.L(x) for x in colors)
    def paint(j):
        tint=np.array(((.85,.92,.98),(1.,1.,1.),(1.10,1.03,.87),(.92,.99,1.06))[j%4]); return (a*tint,b*tint,c*tint)
    if kind=='Blade':
        lengths=(.78,.34,.64,.24,.75,.43,.53,.31,.45); azimuth=(-1.32,.69,-.33,1.45,.16,-.90,.99,2.39,-2.43)
        for j in range(8+i):
            az=azimuth[j]+rng.uniform(-.035,.035)+(i*-.18); length=lengths[j]*(.91 if i else 1.)
            _leaf(m,buf,np.r_[rng.uniform(-.040,.040,2),0.],az,length,rng.uniform(.053,.078),.08+.035*(j%4),
                  .72 if j in (0,2,4) else .46,6,paint(j),kink=(1.35 if j in (0,2,4) else .95)-.10*i,twist=(-1)**j*(.54 if j in (0,2,4) else .19),warm=edge,edge=.59 if j in (0,4) else .23)
        if i==0:
            end,dv=_leaf(m,buf,[.015,.012,0.],.29,.47,.012,.32,.36,5,(a,b,c));dv=dv/np.linalg.norm(dv); axis=(dv+np.array([.45,.20,-1.08]));axis/=np.linalg.norm(axis)
            m.spindle(buf,end-dv*.008,axis,.12,.012,m.L('#B98F7A'),m.L('#C9A58C'),5)
    elif kind=='Sedge':
        for j in range(11+2*i):
            az=j*2.39996+.17*i; outer=j<4; L=rng.uniform(.52,.69) if outer else rng.uniform(.24,.63)
            _leaf(m,buf,np.r_[rng.uniform(-.040,.040,2),0.],az,L,rng.uniform(.028,.040),rng.uniform(.07,.25),
                  1.13 if outer else .40,5,paint(j),kink=.98 if outer else .16,twist=.16,warm=edge,edge=.25)
        for j in range(1+i):
            az=1.21+j*2.12+i*.45; L=(.716-.12*j-.045*i); p,_=_leaf(m,buf,[.011*j,-.004,0.],az,L,.022,.085,.14,5,paint(1));
            for k in range(4):
                _leaf(m,buf,p,az+1.59*k,.088+.015*(k%2),.014,.94,.68,3,paint(3))
            m.spindle(buf,p,[.46*math.cos(az),.46*math.sin(az),.84],.064,.014,m.L('#6E5230'),m.L('#A8824A'),5)
    else:
        n=12+2*i
        for j in range(n):
            back=j>=n-2; az= (2.72+(j-n+2)*.56) if back else -1.15+j*2.3/(n-3); L=(.13+.022*(j%2)) if back else rng.uniform(.16,.275)
            _leaf(m,buf,np.r_[rng.uniform(-.021,.021,2),0.],az,L,rng.uniform(.014,.022),.23+rng.random()*.19,
                  .45+rng.random()*.65,3,paint(j),warm=edge,edge=.30)
    return buf


def _flower_proto(m,i):
    rng=np.random.default_rng(441+i);buf=m.Buf(); root,middle,top=[m.L(x) for x in ('#39583A','#527E3C','#82A55A')]
    face,back=(('#F6F2E4','#CDD6D2'),('#F8F2D9','#CDD6D2'),('#F2C84A','#CB9E45'),('#D9607A','#AD546C'))[i]; front,shade=m.L(face),m.L(back); centre=m.L('#EFB23C' if i<2 else '#B98639'); n=(3,4,6,3)[i]
    for j in range(n):
        az=.46+j*2.39996+i*.2; h=((.377,.294,.240,.32)[j] if i<2 else (.225-.014*(j%3)) if i==2 else (.293-.029*j))*(1-.05*(i==1));drift=((.055 if i<2 else .047)+.016*(j%3));
        base=np.array([.028*math.cos(az),.028*math.sin(az),0]); k=base+[.32*drift*math.cos(az),.32*drift*math.sin(az),.61*h]; p=base+[drift*math.cos(az),drift*math.sin(az),h]
        sides=3 if i in (2,3) else 4; m.tube(buf,[base,k,p],[.0045,.0038,.0028],sides);buf.c[-1]=np.vstack(([root]*sides,[middle]*sides,[top]*(sides+1)))
        if i==3:
            # 球花与三出复叶共用一根茎；上下两圈小瓣交叠，轮廓与白花、黄花区别明显。
            leafbase=k+[.028*math.cos(az),.028*math.sin(az),.01]; buf.add([k,leafbase+[.0015,0,0],leafbase-[.0015,0,0]],[(0,1,2)],[root,middle,middle]);
            for k0 in range(3):
                ang=az+(-1+k0)*1.14; f=np.array([math.cos(ang),math.sin(ang),.13]);side=np.array([-f[1],f[0],0]);
                buf.add([leafbase,leafbase+.022*f-.014*side,leafbase+.044*f-.008*side,leafbase+.046*f+.006*side,leafbase+.021*f+.014*side],[(0,1,2),(0,2,3),(0,3,4)],[middle,top*.89,top,top,middle])
            for l in range(12):
                z=(l+.5)/12.; theta=l*2.39996; o=np.array([math.cos(theta)*math.sqrt(1-(2*z-1)**2),math.sin(theta)*math.sqrt(1-(2*z-1)**2),2*z-1]);side=np.array([-math.sin(theta),math.cos(theta),0]);mid=p+.022*o
                buf.add([mid-[0,0,.013],mid+side*.008,mid+[0,0,.014]+o*.004,mid-side*.008],[(0,1,2),(0,2,3)],[shade,front*.91,front*(.94+.17*z),front]);
            continue
        for k0 in range(2 if i<2 else 1):
            rr=base+(k-base)*(.35+.52*k0);ang=az+(-1)**k0*.92; _leaf(m,buf,rr,ang,.105+.027*k0 if i<2 else .077,.025 if i<2 else .019,.84,.47,2,(root,middle,top))
        axis=np.array([.78,.12*(-1)**i,.73]) if j==0 else np.array([.53*math.cos(az),.53*math.sin(az),.85]);axis/=np.linalg.norm(axis)
        radius=(.059 if j==0 else .047+.005*(j%2)) if i<2 else .016+.002*(j%3);e=np.cross(axis,[0,0,1]);e/=np.linalg.norm(e);f=np.cross(axis,e);phase=rng.uniform(0,2*math.pi);petals=5 if i else 6
        for l in range(petals):
            a=2*math.pi*l/petals+phase+rng.uniform(-.065,.065);forward=e*math.cos(a)+f*math.sin(a);sidevec=np.cross(axis,forward);R=radius*rng.uniform(.94,1.04);w=R*(.67 if petals==5 else .56);lift=R*rng.uniform(.23,.33)
            def pt(t,s,z):return p+forward*(t*R)+sidevec*(s*w)+axis*(lift*z)
            if i==2:
                buf.add([pt(.13,0,0),pt(.63,-.88,.45),pt(.98,-.73,1.06),pt(1.,.52,1.1),pt(.6,.96,.56)],[(0,1,2),(0,2,3),(0,3,4)],[centre,shade,front,front,front*.96]);
            else:
                buf.add([pt(.13,0,0),pt(.46,-.90,.38),pt(.91,-.79,1.19),pt(1.04,-.03,1.24),pt(.94,.71,1.18),pt(.48,1.,.43)],[(0,1,2),(0,2,3),(0,3,4),(0,4,5)],[front*.78+centre*.22,shade,front*.91+shade*.09,front,front,front*.92+shade*.08]);
        m.spindle(buf,p-axis*radius*.019,axis,radius*.25,radius*.245,centre*.88,centre*1.1,4 if i==2 else 6)
    return buf


def _far_proto(m,i):
    rng=np.random.default_rng(533+i);buf=m.Buf();col=[m.L(x) for x in ('#528438','#76A144','#98B754')]
    for j in range(9+i):
        az=-1.3+2.62*(j%7)/6+(.93 if j>=7 else 0.)+.10*i;h=rng.uniform(.41,.82);width=rng.uniform(.106,.19)
        f=np.array([math.cos(az),math.sin(az),0]);side=np.array([-f[1],f[0],0]);p=np.r_[rng.uniform(-.17,.17,2),0.];mid=p+f*.31+[0,0,h*.52];end=p+f*rng.uniform(.55,.94)+[0,0,h];
        buf.add([p-side*.5*width,p+side*.5*width,mid-side*.42*width,mid+side*.38*width,end],[(0,1,3,2),(2,3,4)],[col[0],col[0],col[1]*.94,col[1],col[2]])
    return buf


def _library(m, root, mats):
    library = _collection('WB_ProtoMeadow',root); protos={}; groups={}; info={}
    for layer,items in ((CARPET,[('Carpet',6)]),(CLUMP,[('Blade',2),('Sedge',2),('Fine',2),('Flower',4)]),(FAR,[('Far',3)])):
        group=_collection('WB_ProtoMeadow_'+layer,library); groups[layer]=group
        for kind,n in items:
            for i in range(n):
                nm='VEG_Proto_'+kind+'_'+('%02d'%i); ob=bpy.data.objects.get(nm)
                if ob and ob.get('owner') != OWNER: raise ValueError('已有其他模块的原型：'+nm)
                if ob is None:
                    buf=(_carpet_proto(m,203+i,i) if layer==CARPET else _far_proto(m,i) if layer==FAR else _flower_proto(m,i) if kind=='Flower' else _grass_proto(m,kind,i))
                    ob=buf.to_object(nm,group.name,mats[layer==CARPET],smooth=False); ob['owner']=OWNER
                    ob.visible_shadow = layer != CARPET
                ob.data.calc_loop_triangles(); tris=len(ob.data.loop_triangles)
                lim={'Carpet':14,'Blade':320,'Sedge':460,'Fine':180,'Flower':420 if i<2 else 320,'Far':60}[kind]
                if tris>lim: raise ValueError(f'{nm} 超出三角上限：{tris} / {lim}')
                xyz=np.array([v.co[:] for v in ob.data.vertices]); protos[(kind,i)]=ob
                info[nm]={'triangles':tris,'height_m':round(float(np.max(xyz[:,2])-np.min(xyz[:,2])),4)}
    # 隐藏原型原件而不影响 GN 对集合的显式引用。
    lc=m._layer_coll(bpy.context.view_layer.layer_collection,library.name)
    if lc is None: raise ValueError('须先切换至 JPL_Windbay 场景')
    lc.exclude=True
    return protos,groups,info


class _Ground:
    def __init__(self,m,st):
        self.m=m; self.ter=st.ter; self.sgrid=np.arange(m.S0,m.S1+.01,.5); self.frames={}
        for side in (SW,NE):
            data=[st.frame(float(s)) for s in self.sgrid]
            self.frames[side]=(np.array([t[0]+side*t[2]*st.edge(float(s),side) for t,s in zip(data,self.sgrid)]),np.array([side*t[2] for t in data]),np.array([t[3] for t in data]))

    def xy(self,s,d,side):
        # 连续的岸边点和法线；不同 d 不共享沿岸 0.5 m 的切片。
        u=np.clip((np.asarray(s)-self.sgrid[0])*2,0,len(self.sgrid)-1); j=np.minimum(u.astype(int),len(self.sgrid)-2); f=(u-j)[...,None]
        p,n,w=self.frames[side]; normal=n[j]+f*(n[j+1]-n[j]); normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
        return p[j]+f*(p[j+1]-p[j])+np.asarray(d)[...,None]*normal, w[j]+(u-j)*(w[j+1]-w[j])

    def hits(self,xy):
        z=np.empty(len(xy),float); normals=np.empty((len(xy),3),float)
        for i,(x,y) in enumerate(xy):
            ok,p,n,_=self.ter.ray_cast((float(x),float(y),160.),(0.,0.,-1.))
            if not ok: raise ValueError(f'TER_Core 未命中：{x}, {y}')
            z[i]=p.z; normals[i]=n[:]
        return np.column_stack((xy,z-SINK)),normals


def _rotations(n,yaw):
    co,si=np.cos(yaw),np.sin(yaw); lx=n[:,0]*co+n[:,1]*si; ly=-n[:,0]*si+n[:,1]*co
    return np.column_stack((-np.arcsin(np.clip(ly,-1,1)),np.arctan2(lx,n[:,2]),yaw))


def _field(m,xy):
    # 在风坐标内的长缓明区、蓝绿阴区、短横笔共用物理尺度；不在 shader 中撒逐像素噪点。
    wind=np.asarray(m.W.WIND_DIR); cross=np.array([-wind[1],wind[0]]); u,v=xy@wind,xy@cross
    return (m.W.perlin(u*.15,v*.48,seed=614),m.W.perlin(u*.07+31,v*.22,seed=713),m.W.perlin(u*.36,v*1.18+6,seed=727))


def _poisson(xy, r=.11001):
    """随机顺序硬核采样；哈希格仅用于邻域查找，不控制落点位置。"""
    cells={}; out=[]; rr=r*r; inv=1./r
    for k,(x,y) in enumerate(xy):
        x,y=float(x),float(y);ix,iy=math.floor(x*inv),math.floor(y*inv)
        if any((x-qx)**2+(y-qy)**2<rr for dx in (-1,0,1) for dy in (-1,0,1) for qx,qy in cells.get((ix+dx,iy+dy),())):continue
        out.append(k);cells.setdefault((ix,iy),[]).append((x,y))
    return np.asarray(out,dtype=int)


def _carpet_points(m,g,rng):
    chunks=[]; wind=math.atan2(m.W.WIND_DIR[1],m.W.WIND_DIR[0])
    for side in (SW,NE):
        n=205000; s=rng.uniform(m.S0,m.S1,n); d=rng.uniform(.9,20.,n); xy,_=g.xy(s,d,side); a,b,c=_field(m,xy)
        t=(s-m.S0)/(m.S1-m.S0); envelope=m.W.smoothstep(0.,8./(m.S1-m.S0),t)*m.W.smoothstep(0.,8./(m.S1-m.S0),1.-t)
        tin=m.W.smoothstep(.9,1.8,d)*m.W.smoothstep(0.,5.,20.-d); p=(.80+.24*a+.08*c)*envelope*tin
        # 水面测高会二次过滤。Z2 裸砾岸不长成地毯，Z5 避免把阴影填满。
        quiet=(side==SW)&(s>=1000)&(s<=1040)&(d>=6.)
        p=np.where((side==SW)&(s>=1008)&(s<=1028)&(d<3.5),p*.09,p)
        p=np.where((side==SW)&(s>=1056)&(s<=1076)&(d>=2)&(d<=18),p*.70,p)
        # 主石足部不冒草；英雄簇负责边缘的遮挡。
        if side==SW:
            rock,_=g.xy(1080.,1.4,SW); p[np.linalg.norm(xy-rock,axis=1)<.78]=0
        take=rng.random(n)<np.clip(p,0,1); s,d,xy,a,b,c,quiet=[val[take] for val in (s,d,xy,a,b,c,quiet)]
        ids=_poisson(xy); s,d,xy,a,b,c,quiet=[val[ids] for val in (s,d,xy,a,b,c,quiet)]
        xyz,normal=g.hits(xy); _,water=g.xy(s,d,side); dry=xyz[:,2]+SINK-water>.09
        xyz,normal,s,d,a,b,c,quiet=[val[dry] for val in (xyz,normal,s,d,a,b,c,quiet)]; n=len(s)
        tint=np.ones((n,3)); dark=a+.45*b < -.16; warm=(a+.35*c>.17)&~dark
        tint[dark]=(.72,.88,.86); tint[warm]=(1.12,1.05,.80); tint[(b>.15)&~dark]*=(1.05,.98,.85)
        tint[(b<-.20)&~dark]*=(.86,.98,1.08); little=(c>.18)&(rng.random(n)<.075)&~dark; tint[little]=(1.30,1.24,1.38)
        tint=1+(tint-1)*np.where(quiet,.5,1.)[:,None]; tint*=rng.uniform(.98,1.02,(n,1))
        alt=rng.random(n)<.143; idx=np.where(alt,rng.integers(4,6,n),rng.integers(0,4,n)); yaw=wind+rng.uniform(-.35,.35,n)+.16*a
        scale=np.where(rng.random(n)<.2,rng.uniform(1.20,1.60,n),rng.uniform(.85,1.20,n)); chunks.append((xyz,idx,_rotations(normal,yaw),scale,tint,rng.random(n),s,d,np.full(n,side)))
    return [np.concatenate(t) for t in zip(*chunks)]


def _near_far_points(m,g,rng,protos,groups):
    # 先在连续河岸坐标上产生不规则小群，再按世界 XY 检查最小距。
    wind=math.atan2(m.W.WIND_DIR[1],m.W.WIND_DIR[0]); acc={CLUMP:[],FAR:[]}; grids={CLUMP:{},FAR:{}}; counts={}; keys={}
    for layer in (CLUMP,FAR):
        # GeometryNodeCollectionInfo / Separate Children 的索引是对象名排序，不是创建顺序。
        keys[layer]={ob.name:i for i,ob in enumerate(sorted(groups[layer].objects,key=lambda x:x.name))}
    rock,_=g.xy(1080.,1.4,SW); flowers=[(SW,1081.5,4.6,2.6),(SW,1071.,7.,3.2),(NE,1054.,5.2,2.)]
    def add(layer,kind,i,s,d,side,tag,scale=None,yaw=None):
        if not(m.S0+.4<s<m.S1-.4 and .26<d<20.): return
        if side==SW and 1000<=s<=1040 and d>=6: return
        if side==SW and 1008<=s<=1028 and d<3.5 and tag!='Z2': return
        if side==SW and 1058<s<1074 and d<1.65: return
        xy,water=g.xy(s,d,side)
        if side==SW and np.linalg.norm(xy-rock)<.86: return
        near=layer==CLUMP; sep=(.33 if kind in ('Sedge','Flower') else .38) if near else .59
        key=tuple(np.floor(xy/sep).astype(int)); grid=grids[layer].setdefault(sep,{})
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                for p in grid.get((key[0]+dx,key[1]+dy),()):
                    if np.dot(xy-p,xy-p)<sep*sep: return
        xyz,norm=g.hits(xy[None,:]);
        if xyz[0,2]+SINK-water < (.018 if kind=='Sedge' else .06): return
        grid.setdefault(key,[]).append(xy)
        if scale is None: scale=rng.uniform(.79,1.29) if near else rng.uniform(.9,1.38)
        if yaw is None: yaw=rng.uniform(-math.pi,math.pi) if kind in ('Sedge','Flower') else wind+rng.uniform(-.40,.40)*(1 if near else .64)
        tone=.95+.10*(.5+.5*math.sin(xy[1]*.88+xy[0]*.64)); hue=.025*math.sin(xy[1]*1.27-xy[0]*.61); tint=(tone+hue,tone,tone-hue)
        idx=keys[layer][protos[(kind,i)].name]; acc[layer].append((xyz[0],idx,_rotations(norm,np.array([yaw]))[0],scale,tint,rng.random(),s,d,side))
        counts[tag]=counts.get(tag,0)+1
    # SW 近景坡：地块中心不排等距，扩散椭圆有弯曲、旋转、断开的端部。
    centers=[]
    for _ in range(238):
        s=rng.uniform(m.S0+1,m.S1-1); d=rng.uniform(2.0,19.5)
        if (1000<s<1040 and d>5.1) or (1008<s<1028 and d<4.5): continue
        if (s-1066)**2+(d-13)**2<2.1**2: continue
        if any(((s-ss)/2.8)**2+((d-dd)/1.5)**2<1.0 for ss,dd in centers): continue
        centers.append((s,d))
    centers.extend([(1067.,10.5),(1066.,16.7),(1069.4,13.2),(1062.,13.9),(1064.4,9.4),(1078.7,4.8),(1083.4,5.7)])
    def patch(s0,d0,side,rx,ry,angle,number,tag,wet=False,far=True):
        phase=rng.uniform(0,2*math.pi); ca,sa=math.cos(angle),math.sin(angle)
        for layer,n in ((CLUMP,number),(FAR,max(1,round(number*.12)) if far else 0)):
            for _ in range(n):
                t=rng.random()*2*math.pi; r=math.sqrt(rng.random())*(.89+.12*math.sin(t*3+phase)+.10*math.cos(t*2-phase))
                a,b=r*rx*math.cos(t),r*ry*math.sin(t); s=s0+a*ca-b*sa; d=d0+a*sa+b*ca
                if wet and ((side==NE and d>2.45) or (side==SW and d>3.52)): continue
                if wet and not any(lo<=s<=hi for lo,hi in ([(1036,1058),(1074,1106)] if side==SW else [(998,1014),(1046,1062),(1082,1098)])):continue
                if layer==FAR: kind,i='Far',int(rng.integers(3))
                else:
                    kind=('Sedge' if d<1.64 else ('Blade' if rng.random()<.70 else 'Fine')) if wet else ('Blade' if side==NE or rng.random()<.58 else 'Fine')
                    if not wet and d<2.85: continue
                    i=int(rng.integers(2))
                add(layer,kind,i,s,d,side,tag+('_far' if layer==FAR else ''))
    for s,d in centers: patch(s,d,SW,rng.uniform(1.45,3.1),rng.uniform(.72,1.65),rng.uniform(-.72,.72),int(rng.integers(17,34)),'Z5' if 1056<s<1076 else 'SW_slope')
    for side,ranges in ((SW,[(1036,1058),(1074,1106)]),(NE,[(998,1014),(1046,1062),(1082,1098)])):
        for lo,hi in ranges:
            stations=rng.uniform(lo+.4,hi-.4,12 if side==SW else 5)
            for s in stations: patch(s,rng.uniform(.72,1.9),side,rng.uniform(1.3,3.2),rng.uniform(.36,.91),rng.uniform(-.13,.13),int(rng.integers(13,24)),'Z1' if side==SW else 'Z1_NE',wet=True)
    for s,d in ((1002.5,9.3),(1024.6,13.),(1048.4,7.4),(1076.4,10.6),(1096.2,13.7)):
        patch(s,d,NE,2.2,1.16,.33,10,'Z4')
    for j,(s,d) in enumerate(((1015.6,2.7),(1019.4,3.1),(1024.2,2.6))): add(CLUMP,'Blade',j%2,s,d,SW,'Z2',.91+.08*j)
    # F1/F2 由一个主瓣簇与两个不等大小的子岛构成；F3 的白、粉各自成团。
    for f,(side,ss,dd,rr) in enumerate(flowers):
        for island,(ds,dn,rad,num) in enumerate(((-.25,.18,.70,9),(.88,-.46,.55,6),(-1.03,-.55,.45,4))):
            if f==2: ds*=.81; dn*=.74; rad*=.85; num-=1
            for j in range(num):
                a=rng.uniform(0,2*math.pi); r=math.sqrt(rng.random())*rad
                s=ss+ds+math.cos(a)*r; d=dd+dn+math.sin(a)*r*.81
                idx=(j%2 if f==0 else 2 if f==1 else (3 if island==1 else j%2))
                add(CLUMP,'Flower',idx,s,d,side,'F'+str(f+1),rng.uniform(.78,1.18))
    return {layer:[np.array(c) for c in zip(*rows)] for layer,rows in acc.items()}, counts


def _point_attr(mesh,name,typ,field,v):
    a=mesh.attributes.new(name,typ,'POINT'); a.data.foreach_set(field,np.asarray(v,np.int32 if typ=='INT' else np.float32).ravel())


def _scatter(root,col,layer,arrays):
    xyz,indices,rot,scale,tint,randk,s,d,side=arrays; name='VEG_Scatter_'+layer
    if bpy.data.objects.get(name): raise ValueError('散布对象不为空，请使用干净 M1：'+name)
    mesh=bpy.data.meshes.new(name); mesh.vertices.add(len(xyz)); mesh.vertices.foreach_set('co',np.asarray(xyz,np.float32).ravel()); mesh.update()
    for n,t,f,v in (('inst_idx','INT','value',indices),('rot','FLOAT_VECTOR','vector',rot),('sz','FLOAT','value',scale),('randk','FLOAT','value',randk),('tint','FLOAT_VECTOR','vector',tint),('bank_s','FLOAT','value',s),('bank_d','FLOAT','value',d),('bank_side','INT','value',side)):
        _point_attr(mesh,n,t,f,v)
    ob=bpy.data.objects.new(name,mesh); root.objects.link(ob); ob['owner']=OWNER; ob.visible_shadow=layer!=CARPET
    ng=bpy.data.node_groups.new('GN_M2_MeadowLOD_'+layer,'GeometryNodeTree'); ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    new=ng.nodes.new; link=ng.links.new; inp=new('NodeGroupInput'); out=new('NodeGroupOutput')
    active=new('GeometryNodeInputActiveCamera'); oi=new('GeometryNodeObjectInfo'); oi.transform_space='RELATIVE'; link(active.outputs[0],oi.inputs['Object']); pos=new('GeometryNodeInputPosition')
    dist=new('ShaderNodeVectorMath');dist.operation='DISTANCE';link(pos.outputs[0],dist.inputs[0]);link(oi.outputs['Location'],dist.inputs[1]);lo,hi,beg,end=SPEC[layer]
    p=new('ShaderNodeMapRange');p.clamp=True;p.interpolation_type='SMOOTHSTEP';link(dist.outputs['Value'],p.inputs['Value']);
    for k,v in zip(('From Min','From Max','To Min','To Max'),(lo,hi,beg,end)): p.inputs[k].default_value=v
    def attr(n,t):
        a=new('GeometryNodeInputNamedAttribute');a.data_type=t;a.inputs['Name'].default_value=n;return a.outputs['Attribute']
    def op(kind,a,b):
        node=new('ShaderNodeMath');node.operation=kind
        for j,val in enumerate((a,b)):
            if isinstance(val,bpy.types.NodeSocket):link(val,node.inputs[j])
            else:node.inputs[j].default_value=val
        return node.outputs[0]
    r=attr('randk','FLOAT'); keep=op('LESS_THAN',r,p.outputs['Result']); delta=op('SUBTRACT',p.outputs['Result'],r)
    # 每个根在它自己的随机阈值附近长入/缩小，另终点 40% 的近簇始终保持全尺寸。
    if end==.4: stable=op('LESS_THAN',r,.4)
    else: stable=None
    width=op('MAXIMUM',.00001,op('MINIMUM',.12,op('SUBTRACT',1.,r))); fade=op('MINIMUM',1.,op('MAXIMUM',0.,op('DIVIDE',delta,width)))
    if stable is not None: fade=op('MAXIMUM',fade,stable)
    if layer==CARPET: fade=op('ADD',.55,op('MULTIPLY',.45,fade))
    scale_out=op('MULTIPLY',attr('sz','FLOAT'),fade)
    ci=new('GeometryNodeCollectionInfo');ci.inputs['Collection'].default_value=col;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    ins=new('GeometryNodeInstanceOnPoints');link(inp.outputs[0],ins.inputs['Points']);link(keep,ins.inputs['Selection']);link(ci.outputs['Instances'],ins.inputs['Instance']);ins.inputs['Pick Instance'].default_value=True
    link(attr('inst_idx','INT'),ins.inputs['Instance Index']);link(attr('rot','FLOAT_VECTOR'),ins.inputs['Rotation']);link(scale_out,ins.inputs['Scale']);link(ins.outputs['Instances'],out.inputs[0])
    mod=ob.modifiers.new('世界点 · 活动相机淡出','NODES');mod.node_group=ng
    return ob


def _hero(m,g,root,protos):
    root=bpy.data.collections['WB_VegHero']; wind=math.atan2(m.W.WIND_DIR[1],m.W.WIND_DIR[0]); cam=bpy.data.objects['CAM_BankDetail']; camxy=np.array(cam.matrix_world.translation[:2]); items=[]
    # 主石远缘两簇、近缘一簇。其余草在不同高程交替，留出静的岸面。
    layout=[(1079.35,1.06,'Sedge',1,.84,-1.1),(1079.42,1.74,'Blade',0,1.10,.2),(1080.70,1.71,'Blade',1,.99,2.50),
            (1077.03,1.04,'Sedge',0,.91,1.7),(1076.47,2.35,'Blade',1,1.06,.51),(1077.62,3.86,'Fine',0,1.29,.68),
            (1078.18,3.13,'Blade',0,1.10,.87),(1080.21,3.91,'Blade',1,1.13,.57),(1082.65,4.18,'Fine',1,1.09,.82),
            (1082.12,4.69,'Flower',0,1.12,None),(1081.44,5.03,'Flower',1,1.02,None),(1081.81,4.13,'Flower',0,.89,None),
            (1083.81,2.90,'Blade',0,1.11,.56),(1083.35,1.16,'Sedge',1,.83,2.04),(1082.70,2.70,'Fine',1,1.16,.90),
            (1083.90,5.41,'Blade',1,1.01,wind-.24),(1077.93,5.43,'Fine',0,1.19,wind+.22)]
    for j,(s,d,k,i,scale,yaw) in enumerate(layout):
        nm=f'VEG_Hero_Meadow_{j+1:02d}_{k}'; ob=bpy.data.objects.get(nm)
        if ob is not None and ob.get('owner')!=OWNER: raise ValueError('英雄簇归属不符：'+nm)
        if ob is None:
            xy,_=g.xy(s,d,SW); xyz,n=g.hits(xy[None,:]); yaw=math.atan2((camxy-xy)[1],(camxy-xy)[0]) if yaw is None else yaw
            ob=bpy.data.objects.new(nm,protos[k,i].data); root.objects.link(ob);ob['owner']=OWNER;ob['bank_s']=s;ob['bank_d']=d
            ob['meadow_role']='石后' if j in (0,1) else '石前' if j==2 else 'F1' if k=='Flower' else '草簇'
            ob.location=xyz[0];ob.rotation_euler=_rotations(n,np.array([yaw]))[0];ob.scale=(scale,)*3
        items.append({'name':nm,'role':ob['meadow_role'],'distance_detail_m':round((ob.location-cam.matrix_world.translation).length,3),'xyz':[round(v,4) for v in ob.location]})
    return items


def _measure(st,arr,heroes):
    # 独立读回散布网格的 float32 坐标，不用生成时缓存的 z 冒充实测。
    n=0; lo=float('inf'); hi=-float('inf'); miss=0; worst=0.
    for items in [v for v in arr.values()]+[np.array([bpy.data.objects[h['name']].location[:] for h in heroes])]:
        for x,y,z in items:
            ok,p,normal,_=st.ter.ray_cast((float(x),float(y),130.),(0.,0.,-1.))
            if not ok: miss+=1; continue
            delta=z-p.z; n+=1; lo=min(lo,delta);hi=max(hi,delta);worst=max(worst,abs(delta))
    return {'tested_roots':n,'ray_misses':miss,'signed_min_m':round(float(lo),6),'signed_max_m':round(float(hi),6),'max_abs_m':round(float(worst),6),'terrain':st.ter.name}


def build(m, st, images):
    """在集成场景中追加本模块资产，返回可直接写入 JSON 的实测统计。"""
    root=bpy.data.collections['WB_Vegetation'];
    if any(bpy.data.objects.get('VEG_Scatter_'+layer) for layer in SPEC): raise ValueError('已存在植被点网格；拒绝覆盖，请以干净 M1 为入口')
    camera=bpy.data.objects.get('CAM_BankDetail')
    if camera is None: raise ValueError('须先创建固定机位 CAM_BankDetail')
    bpy.context.view_layer.update();g=_Ground(m,st);protos,groups,info=_library(m,root,_materials(m));arr,clcounts=_near_far_points(m,g,np.random.default_rng(110247),protos,groups)
    arr[CARPET]=_carpet_points(m,g,np.random.default_rng(941170));heroes=_hero(m,g,root,protos);coords={};points={};lod={}
    for layer in SPEC:
        arrays=arr[layer]; ob=_scatter(root,groups[layer],layer,arrays); count=len(ob.data.vertices); points[ob.name]=count
        flat=np.empty(count*3,np.float32);ob.data.vertices.foreach_get('co',flat);coords[layer]=flat.reshape(-1,3)
        # 以写入节点的同一世界坐标和固定阈值计算各机位的实例数（不含视锥裁切）。
        for cam in bpy.context.scene.objects:
            if cam.type!='CAMERA' or not cam.name.startswith('CAM_'): continue
            lo,hi,start,end=SPEC[layer]; dist=np.linalg.norm(coords[layer]-np.array(cam.matrix_world.translation),axis=1);t=np.clip((dist-lo)/(hi-lo),0,1);p=start+(end-start)*t*t*(3-2*t)
            lod.setdefault(cam.name,{})[layer]=int(np.count_nonzero(arrays[5]<p))
    bpy.context.view_layer.update();measure=_measure(st,coords,heroes)
    if measure['ray_misses'] or measure['max_abs_m']>.03: raise ValueError(f'植被贴地未通过：{measure}')
    return {'prototypes':info,'prototype_count':len(info),'points':points,'groups':clcounts,'hero_count':len(heroes),'heroes':heroes,'grounding':measure,'camera_lod_instances_before_frustum':lod,'seed':{'patch':110247,'carpet':941170},'shadow':{'carpet_receives':True,'carpet_casts':False}}
