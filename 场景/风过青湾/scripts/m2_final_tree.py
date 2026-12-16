"""M2 主树和灌木。仅 build() 改场景；原型集合不直接挂入场景。
树的本地 +X 临水、+Y 向上游。这里所有长度均以米计，角度以弧度计。
"""
import math
from collections import Counter

import bpy
import numpy as np
from mathutils import Matrix, Vector


TRUNK = [(0,0,-.5,.62),(.03,0,.3,.54),(.12,.02,1.3,.46),(.38,.10,2.6,.41),(.58,.18,3.6,.37)]
A = [(.58,.18,3.5,.30),(.2,.9,5.3,.25),(-.7,1.7,7.2,.18),(-1.4,2.3,9,.12),(-1.6,2.6,10.4,.06)]
B = [(.58,.18,3.5,.27),(1.6,1,5,.22),(3,2.2,6.6,.16),(4.4,3.3,8,.10),(5.3,3.9,8.7,.05)]
C = [(.35,.08,2.4,.19),(1.6,.3,3.3,.16),(3.2,.6,4,.12),(4.6,1,4.4,.08),(5.8,1.3,4.5,.04)]
CROWNS = [(-1.6,2.6,10.8,3.2),(-4.4,.6,9,2.3),(.8,5.4,9,2.6),(1.2,1,12.2,2.6),
          (3.4,2.6,10.4,2.5),(5.4,4,8.8,2.8),(6.6,5.4,7.2,1.7),(-1.4,-2.8,9.2,2.3),
          (5.6,1.2,4.6,1.7),(3.9,.6,5,1.2)]
# 每个块有自己的展开方向和长短比。下部两块横挑，顶团扁阔。
SHAPES = [(1,.87,.2),(.99,.77,-.25),(1,.82,1.1),(1,.86,.4),(.99,.80,-.5),
          (1.03,.78,.62),(1,.65,.72),(1,.79,1.15),(1.04,.69,.05),(.97,.75,-.45)]
UP = np.array([0.,0.,1.])
Z_ROT = math.radians(53.5)

def unit(x):
    return np.asarray(x) / max(1.e-9,np.linalg.norm(x))

def rotation(x, z):
    x = unit(x); y = unit(np.cross(z,x)); z = np.cross(x,y)
    return tuple(Matrix((tuple(x),tuple(y),tuple(z))).transposed().to_euler())

def _collection(name, parent=None):
    c = bpy.data.collections.new(name)
    if parent is not None:
        parent.children.link(c)
    return c

def _attr(me, name, typ, prop, values):
    a = me.attributes.new(name,typ,'POINT')
    a.data.foreach_set(prop,np.asarray(values,np.int32 if typ=='INT' else np.float32).ravel())

def _object(name, coll, vertices, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(vertices,[],faces); me.update()
    ob = bpy.data.objects.new(name,me); coll.objects.link(ob)
    if mat is not None: me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    return ob

def _newmat(m, name, label):
    mt = bpy.data.materials.new(name); mt.use_nodes=True; mt['wb_purpose']=label
    return mt,m.B.NT(mt.node_tree)

def rawlight(nt, horizontal):
    d=nt.node('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value=(1,1,1,1)
    if horizontal: d.inputs['Normal'].default_value=(0,0,1)
    r=nt.node('ShaderNodeShaderToRGB'); bw=nt.node('ShaderNodeRGBToBW')
    nt.link(d.outputs[0],r.inputs[0]); nt.link(r.outputs['Color'],bw.inputs[0]); bw.label='实测照度（含场景投影）'
    return bw.outputs[0]

def _materials(m, images):
    bark,nt = _newmat(m,'MAT_M2_Bark','每根枝独立 UV；叶隙照度由真实投影决定')
    uv=nt.node('ShaderNodeUVMap',uv_map='BarkUV'); tex=[]
    for kind in ('col','brk'):
        im=nt.node('ShaderNodeTexImage',image=images['TEX_Veg_Bark_'+kind],extension='REPEAT',interpolation='Linear'); nt.link(uv.outputs[0],im.inputs[0]); tex.append(im.outputs['Color'])
    sep=nt.node('ShaderNodeSeparateColor'); nt.link(tex[1],sep.inputs[0]); b=nt.math('SUBTRACT',sep.outputs[0],.5)
    raw=rawlight(nt,False); h=nt.node('ShaderNodeAttribute',attribute_name='hgt').outputs['Fac']; contact=nt.node('ShaderNodeAttribute',attribute_name='aboveSoil').outputs['Fac']
    cold=nt.mix(h,(.27,.39,.47,1),(.22,.30,.21,1)); shade=nt.mix(1.,tex[0],cold,'MULTIPLY'); mid=nt.mix(1.,tex[0],(.87,.81,.60,1),'MULTIPLY'); lit=nt.mix(1.,tex[0],(1.27,1.16,.90,1),'MULTIPLY')
    c=nt.mix(nt.smooth(nt.math('ADD',raw,nt.math('MULTIPLY',b,.24)),.52,.80),shade,mid)
    c=nt.mix(nt.smooth(nt.math('ADD',raw,nt.math('MULTIPLY',b,.24)),1.03,1.34),c,lit)
    nt.emit(nt.haze(nt.mix(1.,c,nt.mix(contact,(.78,.81,.85,1),(1,1,1,1)),'MULTIPLY')))
    leaf,nt=_newmat(m,'MAT_M2_CrownLeaf','叶团分档 + 水平照度调制；档位不锁光')
    tier=nt.node('ShaderNodeAttribute',attribute_type='INSTANCER',attribute_name='tier').outputs['Fac']
    ramp=nt.ramp(tier,[(0.,'#2D4939'),(.4,'#588047'),(.75,'#A5CC62'),(.99,'#C1D87A')]); ramp.node.color_ramp.interpolation='CONSTANT'
    vcol=nt.node('ShaderNodeVertexColor',layer_name='brush').outputs['Color']; painted=nt.mix(1.,ramp,vcol,'MULTIPLY'); lit=nt.smooth(rawlight(nt,True),.354,1.178)
    # 已分过明暗的暗层不再乘一次投影；亮层被挡时降低亮度，渐入冷绿。
    shaded=nt.mix(1.,painted,(.49,.64,.60,1),'MULTIPLY'); affected=nt.smooth(tier,.10,.85)
    nt.emit(nt.haze(nt.mix(nt.math('MULTIPLY',nt.math('SUBTRACT',1.,lit),affected),painted,shaded)))
    core,nt=_newmat(m,'MAT_M2_CrownCore','仅作并拢的暗芯，对投影接收不再作二次压暗')
    attr=nt.node('ShaderNodeAttribute',attribute_name='massTone').outputs['Fac']; nt.emit(nt.haze(nt.ramp(attr,[(0.,'#244035'),(1.,'#324A35')])))
    twig,nt=_newmat(m,'MAT_M2_ShootWood','边缘小枝的橄榄褐'); nt.emit(nt.haze(nt.ramp(rawlight(nt,False),[(.35,'#394338'),(.95,'#7C7855')])))
    flower,nt=_newmat(m,'MAT_M2_ShrubPetal','近岸斜探灌木淡粉花'); col=nt.node('ShaderNodeVertexColor',layer_name='brush').outputs['Color']; nt.emit(nt.haze(nt.mix(1.,col,nt.mix(nt.smooth(rawlight(nt,True),.354,1.178),(.59,.66,.67,1),(1,1,1,1)),'MULTIPLY')))
    return bark,leaf,core,twig,flower


class Wood:
    """沿弧长传递截面基向量；逐面的 UV 让纵缝不拉伸，子枝重新起图。"""
    def __init__(self):
        self.v=[]; self.f=[]; self.uv=[]; self.seams=set(); self.strips=0
    def add(self,points,n,rng,trunk=False,collar=True):
        data=np.asarray(points,float); pts=[data[0]]
        for a,b in zip(data,data[1:]):
            count=max(1,round(np.linalg.norm(b[:3]-a[:3])/.46))
            pts.extend((1-t)*a+t*b for t in np.arange(1,count+1)/count)
        start=len(self.v); dist=0.; offset=rng.uniform(0.,4.); side=np.array([.62,-.785,0.]); rings=[]
        for i,p in enumerate(pts):
            t=unit(pts[min(i+1,len(pts)-1)][:3]-pts[max(0,i-1)][:3]); side=unit(side-np.dot(t,side)*t); perp=np.cross(t,side)
            if i: dist+=np.linalg.norm(p[:3]-pts[i-1][:3])
            rings.append(offset+dist/3.2); ring=[]
            for j in range(n):
                a=math.tau*j/n; rad=p[3]*(1.+.035*math.sin(3*a+.25*dist)+.045*math.cos(2*a+.3))
                if trunk:  # 不等距板根，0.9 米以上无额外起伏。
                    fade=max(0.,1.-max(0.,p[2])/.9)**1.5
                    rad*=1.+fade*sum(w*math.exp(-((math.atan2(math.sin(a-ang),math.cos(a-ang)))/.29)**2) for ang,w in ((0,.59),(.99,.38),(2.64,.45),(4.12,.56),(5.35,.32)))
                elif collar and i<2: rad*=1.25 if not i else 1.1
                ring.append(p[:3]+rad*(math.cos(a)*side+math.sin(a)*perp))
            self.v.extend(ring)
        k=2 if trunk else 1
        for i in range(len(pts)-1):
            self.seams.add((start+i*n,start+(i+1)*n))
            for j in range(n):
                a=start+i*n+j; b=start+i*n+(j+1)%n; self.f.append((a,b,b+n,a+n)); u=k*j/n; w=k*(j+1)/n
                self.uv.extend(((u,rings[i]),(w,rings[i]),(w,rings[i+1]),(u,rings[i+1])))
        for i,top in ((0,False),(len(pts)-1,True)):
            ids=list(range(n)) if top else list(reversed(range(n)))
            self.f.append(tuple(start+i*n+j for j in ids)); self.uv.extend((.5+.43*math.cos(math.tau*j/n),.5+.43*math.sin(math.tau*j/n)) for j in ids)
        self.strips+=1
    def make(self,name,coll,mat):
        ob=_object(name,coll,self.v,self.f,mat,True); me=ob.data; uv=me.uv_layers.new(name='BarkUV'); uv.uv.foreach_set('vector',np.asarray(self.uv,np.float32).ravel()); me.edges.foreach_set('use_seam',np.asarray([tuple(sorted(e.vertices)) in self.seams for e in me.edges],bool))
        z=np.array(self.v)[:,2]; _attr(me,'hgt','FLOAT','value',np.clip(z/5,0,1)); _attr(me,'aboveSoil','FLOAT','value',np.clip(z/.3,0,1)); ob['wb_uv_strips']=self.strips; return ob

def _trunk(coll,mat,rng):
    wood=Wood(); wood.add(TRUNK,12,rng,True)
    for skel in (A,B,C): wood.add(skel,8,rng)
    for mother,index,k in ((A,1,1),(A,2,7),(A,3,0),(A,4,3),(B,1,2),(B,2,4),(B,3,6),(C,2,9)):
        src=np.asarray(mother[index]); end=np.asarray(CROWNS[k][:3])-np.array([0,0,.3]); dv=end-src[:3]; r=src[3]*.6
        p=src[:3]-.6*src[3]*unit(dv); elbow=p+dv*.47+np.array([rng.uniform(-.18,.18),rng.uniform(-.24,.24),-.23]); wood.add([(*p,r),(*elbow,max(.05,r*.68)),(*end,.035)],6,rng)
    return wood.make('VEG_MainTrunk',coll,mat)


def _colors(me,colors):
    c=me.color_attributes.new('brush','FLOAT_COLOR','POINT'); c.data.foreach_set('color',np.column_stack((colors,np.ones(len(colors)))).astype(np.float32).ravel())

def _blade(v,f,colors,base,direction,length,width,up,tone):
    d=unit(direction); s=unit(np.cross(up,d)); n=np.cross(d,s)
    def at(t,w,h): return base+t*length*d+w*width*.5*s+h*length*n
    prof=((.2,.72),(.5,1.),(.78,.70)); spine=[base]+[at(t,0,-.04) for t,_ in prof]+[at(1,0,-.01)]
    for sign,bias in ((1,1.),(-1,.84)):
        start=len(v); vs=spine+[at(t,sign*w,.03) for t,w in prof]; v.extend(vs); colors.extend([tone*bias]*len(vs))
        for face in ((0,1,5),(1,2,6,5),(2,3,7,6),(3,4,7)):
            f.append(tuple(start+j for j in (face if sign==1 else reversed(face))))

def _protos(coll,leaf,twig,shrub=False):
    counts=[]; lengths=[]
    for i in range(7):
        rng=np.random.default_rng(7240+i+90*shrub); v=[]; f=[]; colors=[]; tip=i>=5; nl=(4+i%2 if tip else 7+i)
        for j in range(nl):
            az=rng.uniform(-1.25,1.25); el=rng.uniform(-.35,.54); d=np.array([math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)])
            size=rng.uniform(.10,.16) if shrub else rng.uniform(.22,.34); lengths.append(size); k=rng.random(); tint=np.array([1.10,1.04,.80] if k<.1 else [.88,.98,1.06] if k>.9 else [1.,1.,1.])*rng.uniform(.92,1.08)
            root=d*rng.uniform(.02,.16)*(.46 if shrub else 1.) + np.array([rng.uniform(.09,.37) if tip else rng.uniform(0,.11),0,0])*(.46 if shrub else 1.)
            _blade(v,f,colors,root,d,size,size*rng.uniform(.61,.70) if shrub else size*rng.uniform(.52,.66),UP+rng.normal(0,.18,3),tint)
        split=len(f)
        if tip:
            o=len(v); length=.20 if shrub else .44; radius=.0042 if shrub else .009
            for l,rf in ((0,1),(.47,.77),(1,.28)):
                for j in range(4):
                    a=j*math.pi/2; v.append((l*length,radius*rf*math.cos(a)+.009*math.sin(l*math.pi),radius*rf*math.sin(a)+.016*l)); colors.append(np.ones(3))
            for j in range(8): f.append((o+j,o+(j//4)*4+(j+1)%4,o+(j//4+1)*4+(j+1)%4,o+j+4))
        name=('PS_M2_Shrub_' if shrub else 'PS_M2_Main_')+str(i)+('_Shoot' if tip else '_Spray'); ob=_object(name,coll,v,f,leaf); _colors(ob.data,colors)
        if tip:
            ob.data.materials.append(twig)
            for p in list(ob.data.polygons)[split:]: p.material_index=1
        ob['wb_leaf_proto']=True; ob['wb_leaf_count']=nl; ob['wb_proto_family']='shrub' if shrub else 'tree'; ob.data.calc_loop_triangles(); counts.append(len(ob.data.loop_triangles))
    return counts


def _cloud(m,coll,lib,tri,name,origin,yaw,specs,sun,materials,rng,shrub=False):
    """随枝方向拉长的歪斜暗芯。样点绑定木系坐标，明显缺口不补匀。"""
    unitv,faces=m.B._unit_sphere(); centres=[]; matrices=[]
    for x,y,z,r,a,b,turn in specs:
        ct,st=math.cos(turn),math.sin(turn); centres.append(np.array([x,y,z])); matrices.append(np.array([[ct,-st,0],[st,ct,0],[0,0,1]])@np.diag([r*a,r*b,r*(.70 if shrub else .62)]))
    invs=[np.linalg.inv(mat) for mat in matrices]; directions=[]; pos=[]; proto=[]; scales=[]; rot=[]; scores=[]; layers=[]; mids=[]; flowers=[]; obs=[]
    corev=[]; coref=[]; tone=[]
    def normin(i,p): return np.linalg.norm(invs[i]@(p-centres[i]))
    for i,(cen,mat) in enumerate(zip(centres,matrices)):
        radius=specs[i][3]; phi=rng.uniform(0,math.tau); others=[j for j in range(len(specs)) if j!=i]
        # 非同心的扁平冠层：3–4 个偏瓣与手掌形缺口，同形变用于暗叶层以免穿帮。
        def profile(d):
            theta=math.atan2(d[1],d[0]); lob=.10*math.sin(3*theta+phi)+.10*math.sin(2*theta-phi+1.3*d[2])+.07*math.sin(5*theta+phi-.7*d[2]); return 1.+(1.-.65*d[2]**2)*lob
        start=len(corev)
        for d in unitv:
            offset=mat@d; dz=.082*radius*(.64*d[0]-.80*d[1]); corev.append(cen+.66*profile(d)*offset+dz*UP); tone.append(.45+.32*d[2]+.10*math.sin(3*d[1]+phi))
        coref.extend(tuple(start+int(k) for k in face) for face in faces)
        # 均匀球面采样再按邻冠遮蔽剔除；暗叶铺芯，伸向外部的叶先疏后密地成片。
        num_in=(63 if shrub else int(150*(radius/2.)**1.55)); num_out=(51 if shrub else int(130*(radius/2.)**1.65))
        for layer,count in enumerate((num_in,num_out)):
            phase=rng.uniform(0,math.tau)
            for k in range(count):
                z=1-2*(k+rng.uniform(.13,.87))/count; az=k*2.39996323+phase+rng.uniform(-.063,.063); h=math.sqrt(max(0.,1.-z*z)); d=np.array([h*math.cos(az),h*math.sin(az),z]); n=unit(invs[i].T@d); shape=profile(d)
                lobe=math.sin(3*az+phi)+.56*math.cos(2*az-phi-1.3*z)
                if layer and ((lobe<-.56 and rng.random()<.62) or (z<-.38 and rng.random()<.40)): continue
                gap=layer and lobe<-.23; tip=bool(layer and (gap or rng.random()<.14)); outer=(.82+.10*lobe+rng.uniform(-.04,.07)) if layer else .655
                point=cen+outer*shape*(mat@d)+.082*radius*(.64*d[0]-.80*d[1])*UP
                if any(normin(j,point)<(.70 if layer else .67) for j in others): continue
                e=np.dot(n,sun); occluded=False
                for j in others:
                    v=invs[j]@(point-centres[j]); slope=invs[j]@sun; t=-np.dot(v,slope)/np.dot(slope,slope)
                    if t>.04 and np.linalg.norm(v+t*slope)<.73: occluded=True; break
                if layer:
                    axis=n+.44*rng.normal(0,.58,3)-.12*UP; axis[2]*=.59; head=UP*.76+n*.47
                    scale=rng.uniform(.90,1.22) if shrub else rng.uniform(1.0,1.52)*(radius/2.)**.3; pi=int(rng.integers(5,7) if tip else rng.integers(0,5))
                else:
                    tangent=rng.normal(0,1,3); tangent=unit(tangent-np.dot(tangent,n)*n); axis=.78*tangent+.42*n-.24*UP; head=n; scale=rng.uniform(.97,1.25) if shrub else rng.uniform(1.25,1.70); pi=int(rng.integers(0,5))
                score=(.72*e+.36*z+.29*layer-.73*occluded+rng.uniform(-.24,.24)); score-=.65 if not layer else 0.
                if layer and e<-.12 and not occluded and rng.random()<.12: score+=.68
                pos.append(point); proto.append(pi); scales.append(scale); rot.append(rotation(axis,head)); scores.append(score); layers.append(layer); mids.append(i); directions.append(n)
                if shrub and layer and not occluded and z>.05 and e>.04: flowers.append((score,point+unit(axis)*.115*scale,n))
    core=_object(name+'_DarkCore',coll,corev,coref,materials[2],True); _attr(core.data,'massTone','FLOAT','value',tone); obs.append(core)
    # 分位数仅控制覆盖比例。分档次序来源为太阳方向、枝层和相邻冠块的遮挡，而非相机。
    score=np.asarray(scores); a,b,c=np.quantile(score,(.545,.845,.986)); tiers=np.select([score>=c,score>=b,score>=a],[1.,.86,.5],default=0.)
    carrier=_object(name+'_Leaves',coll,pos,[]); me=carrier.data
    for at,typ,field,vs in [('proto','INT','value',proto),('rot','FLOAT_VECTOR','vector',rot),('scl','FLOAT','value',scales),('tier','FLOAT','value',tiers),('wb_layer','INT','value',layers),('wb_crown','INT','value',mids)]: _attr(me,at,typ,field,vs)
    m.scatter_modifier(carrier,lib); carrier.modifiers[0].node_group.name='GN_'+name+'_Leaves'; obs.append(carrier)
    for ob in obs: ob.location=origin; ob.rotation_euler.z=yaw; ob['wb_tree']=not shrub; ob['wb_tree_part']='层叠暗叶与枝梢' if ob==carrier else '冠块暗芯'
    stats={'冠块数':len(specs),'叶团总数':len(pos),'暗层':len(pos)-sum(layers),'外层':sum(layers),'枝梢叶团':sum(p>=5 for p in proto),'暗中亮高光':[int(np.sum(tiers==t)) for t in (0,.5,.86,1.)], '叶实例三角':sum(tri[p] for p in proto),'原型三角':tri,'叶承载物':carrier.name,'暗芯':core.name}
    return stats,flowers


def _flowers(coll,mat,candidates,rng):
    # 一簇一簇落在斜探结构的朝光叶面上，花冠轴各异，不是朝镜头的片。
    v=[]; f=[]; cols=[]; pool=sorted(candidates,key=lambda p:-p[0]); centers=[]
    for _,p,n in pool:
        if all(np.linalg.norm(p-q)>.09 for q in centers):
            centers.append(p); u=unit(np.cross(n,[.09,1,.15])); v2=unit(np.cross(n,u)); size=rng.uniform(.043,.059); phase=rng.uniform(0,math.tau)
            for k in range(5):
                a=k*math.tau/5+phase; d=math.cos(a)*u+math.sin(a)*v2; s=unit(np.cross(n,d)); j=len(v)
                v.extend([p,p+size*(.40*d-.23*s+.12*n),p+size*(.91*d-.22*s+.28*n),p+size*(d+.24*n),p+size*(.84*d+.27*s+.24*n),p+size*(.40*d+.23*s+.1*n)]); f.append(tuple(range(j,j+6))); cols.extend([(.60,.20,.23),(.80,.32,.40),(.86,.41,.50),(.92,.48,.53),(.83,.36,.43),(.74,.26,.36)])
            j=len(v); v.extend(p+size*(.13*math.cos(a)*u+.13*math.sin(a)*v2+.125*n) for a in np.arange(6)*math.tau/6); f.append(tuple(range(j,j+6))); cols.extend([(.84,.59,.25)]*6)
            if len(centers)==21: break
    ob=_object('VEG_S2_Flowers',coll,v,f,mat); _colors(ob.data,cols); return ob,len(centers)


def build(m,st,images):
    if bpy.data.objects.get('VEG_MainTrunk') or bpy.data.collections.get('WB_M2_MainTree'):
        raise RuntimeError('主树已存在，请使用独立的干净 M1 副本。')
    parent=bpy.data.collections['WB_VegHero']; main=_collection('WB_M2_MainTree',parent); bushes=_collection('WB_M2_Shrubs',parent)
    lib=_collection('WB_M2_MainLeafPrototypes'); small=_collection('WB_M2_ShrubLeafPrototypes'); mats=_materials(m,images); tri=_protos(lib,mats[1],mats[3]); stri=_protos(small,mats[1],mats[3],True)
    root,_,_=st.at(1066.,m.SIDE_SW,13.); rng=np.random.default_rng(126610); trunk=_trunk(main,mats[0],rng); trunk.location=root; trunk.rotation_euler.z=Z_ROT; trunk['wb_tree']=True; trunk['wb_tree_part']='主干、根颈及偏心分枝'
    sun=bpy.data.objects['SUN_Main'].matrix_world.to_quaternion()@Vector((0,0,1))
    def local_sun(a): return unit(Matrix.Rotation(-a,3,'Z')@sun)
    stats,_=_cloud(m,main,lib,tri,'VEG_MainCanopy',root,Z_ROT,[(*p,*s) for p,s in zip(CROWNS,SHAPES)],local_sun(Z_ROT),mats,rng)
    stats.update({'主干':trunk.name,'主干根世界坐标':list(root),'主树绕Z_度':53.5,'独立UV枝段数':trunk['wb_uv_strips'],'树皮UV':'BarkUV','贴图':[images['TEX_Veg_Bark_'+k].name for k in ('col','brk')],'水平白漫反射标定':{'无遮挡':1.177734375,'全遮挡':.35400390625}})
    data=[('S1',1022.,m.SIDE_NE,7.5,'圆厚',[(0,.07,1.18,.70),(-.57,-.11,.85,.64),(.62,.05,.88,.69),(.17,-.41,.74,.54)]),('S2',1047.,m.SIDE_SW,5.,'临水斜探',[(0,0,.66,.58),(.48,.08,.91,.75),(1.06,.22,1.05,.60),(-.37,.06,.46,.51)]),('S3',1099.,m.SIDE_SW,11.,'矮宽',[(-.60,0,.52,.54),(-.12,.14,.71,.63),(.45,-.11,.56,.57),(.69,.20,.44,.50)])]
    shrubstats={}
    for idx,(name,s,side,d,kind,cs) in enumerate(data):
        p,_,_=st.at(s,side,d); yaw=Z_ROT if side==m.SIDE_SW else Z_ROT+math.pi; rss=np.random.default_rng(5181+idx); cc=_collection('WB_M2_Shrub_'+name,bushes); sk=Wood()
        for j,(x,y,z,r) in enumerate(cs):
            start=(x*.18-.11,y*.25-.03,-.075); mid=(x*.47-.05,y*.59+.06,(z-.08)*.48); target=(x,y,z-.08); sk.add([(*start,rss.uniform(.037,.05)),(*mid,.032),(*target,.016)],6,rss,collar=False)
        sh=sk.make('VEG_'+name+'_Branches',cc,mats[0]); sh.location=p; sh.rotation_euler.z=yaw
        arr=[(*row,1.,(.75 if idx else .85),j*.34+idx*.15) for j,row in enumerate(cs)]
        stat,flowerpos=_cloud(m,cc,small,stri,'VEG_'+name,p,yaw,arr,local_sun(yaw),mats,rss,True); stat.update({'轮廓':kind,'位置':[s,side,d],'根世界坐标':list(p),'可见主枝':len(cs),'粉花数':0})
        if name=='S2':
            fl,n=_flowers(cc,mats[4],flowerpos,rss); fl.location=p; fl.rotation_euler.z=yaw; stat['粉花数']=n
        shrubstats[name]=stat
    return {'主树':stats,'灌木':shrubstats,'原型集合':[lib.name,small.name]}
