"""从已保存的 M2 后台副本取证。仅改内存，不回写 blend。
Blender -b 风过青湾_v002_M2河弯植被.blend --python-exit-code 9 --python m2_final_proof.py -- beauty|tests|motion|ids|protos
"""
import sys, math, json, time, importlib.util, hashlib
from pathlib import Path
import bpy
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).with_name('m2_final_build.py');sp=importlib.util.spec_from_file_location('m2integ',P);bb=importlib.util.module_from_spec(sp);sp.loader.exec_module(bb)
D=bb.OUT/'03_诊断'; DATA=bb.OUT/'数据'; writej=bb.writej
COL={'地形':(240,80,60),'草花':(65,200,75),'冠叶':(185,65,200),'树干':(180,115,35),'石':(120,135,165),'水':(55,130,230),'岸土':(215,180,70),'其他':(0,0,0)}
def src():
    sc=bpy.context.scene; assert Path(bpy.data.filepath).resolve()==bb.TARGET and sc.name=='JPL_Windbay';return sc
def rgb(v):return tuple((x/255/12.92 if x/255<=.04045 else ((x/255+.055)/1.055)**2.4) for x in v)
def category(name):
    n=name.lower()
    if 'terrain' in n:return '地形'
    if 'water' in n or 'wat_' in n:return '水'
    if any(x in n for x in ['rock','stone','pebbl','boulder','gravel','卵石','砾','岩','石']):return '石'
    if any(x in n for x in ['soil','bankcut','bankearth','earth','clay','岸坎','湿土','泥']):return '岸土'
    if any(x in n for x in ['bark','trunk','wood','branch','twig','枝干','树皮','枝条','树干']):return '树干'
    if any(x in n for x in ('meadow','carpet','fangrass','sedge','daisy','buttercup','clover')):return '草花'
    if any(x in n for x in ['canopy','shrub','crown','foliage','leafspray','spray','mass','冠','灌木','叶团','暗芯']):return '冠叶'
    if ('leaf' in n and 'grass' not in n) or 'tree' in n:return '冠叶'
    if any(x in n for x in ['veg','grass','flower','clump','meadow','tuft','sedge','herb','bloom','blade','clover','petal','daisy','pollen','花','草']):return '草花'
    return '其他'
def anchors(sc,m,st):
    t=st.at(1066,-1,13)[0];p=st.at(1080,-1,1.4)[0];r=st.at(1064,-1,0)[0];c,_,no,w=st.frame(1064);pos={'向阳草':st.at(1042,1,9)[0],'阴草':st.at(1064,-1,6)[0],'冠暗部':t+Vector((-.4,.4,8.5)),'冠亮叶':t+Vector((-2.6,1.3,11.2)),'树干受光':t+Vector((.03,-.30,2.12)),'主石受光':p+Vector((0,-.04,.28)),'开阔水':Vector((*c,w)),'树影水':Vector((*((c+no*(-1)*(st.edge(1064,-1)-1.1))),w)),'双峰':Vector((-850,800,485))}
    res={};
    for name in bb.VIEWS:
        cam=bpy.data.objects['CAM_'+name];v={};
        for k,p in pos.items():
            uv=world_to_camera_view(sc,cam,p);v[k]=[round(uv.x,6),round(1-uv.y,6)]
        res[name]=v
    writej(DATA/'锚点.json',res);writej(DATA/'锚点_世界坐标.json',{k:list(v) for k,v in pos.items()})
def beauty(sc,m,st):
    rep={'输入指纹':bb.reg(bb.TARGET),'输入图像':{i.name:{'尺寸':list(i.size),'已打包':bool(i.packed_file),'色彩空间':i.colorspace_settings.name} for i in bpy.data.images if i.name.startswith('TEX_')},'成图耗时':{},'真实物体名':{},'材质':{}}
    for n in bb.VIEWS:rep['成图耗时'][n]=bb.draw(sc,n,bb.OUT/'02_成图'/('改后_'+n+'.png'))
    for o in bpy.data.collections['WB_Vegetation'].all_objects:
        rep['真实物体名'][o.name]=[o.type,[(mat.name if mat else None) for mat in o.data.materials] if o.type=='MESH' else [],[mod.name for mod in o.modifiers]]
    for mtl in bpy.data.materials:
        if mtl.users and mtl.use_nodes and mtl.name.startswith(('MAT_Veg','MAT_M2')):
            rep['材质'][mtl.name]=[n.image.name for n in mtl.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    anchors(sc,m,st);writej(DATA/'重开校验.json',rep)
def tests(sc,m,st):
    sc.camera=bpy.data.objects['CAM_BankDetail']; cast=[o for o in bpy.data.objects if o.get('wb_tree') or (o.get('wb_leaf_proto') and o.get('wb_proto_family')!='shrub')]; edge=[o for o in sc.objects if o.get('wb_wateredge')]; assert cast and edge,(len(cast),len(edge));c0={o:o.visible_shadow for o in cast}; e0={o:o.hide_render for o in edge}; rep={'主树投影开关对象':len(cast),'岸色贴片数':len(edge),'试验不改变存档':True}
    for s,l in [(False,False),(True,False),(False,True),(True,True)]:
        for o in cast:o.visible_shadow=c0[o] if s else False
        for o in edge:o.hide_render=not l
        bb.draw(sc,'BankDetail',D/('水态_'+str(int(s))+str(int(l))+'.png'))
    for o,b in c0.items():o.visible_shadow=b
    for o,b in e0.items():o.hide_render=b
    mat=bpy.data.materials['MAT_Veg_Rock'];C=mat.node_tree.nodes['WB_ColorOn'].outputs[0];K=mat.node_tree.nodes['WB_BreakOn'].outputs[0];orig=(C.default_value,K.default_value)
    for c,k,tag in [(0,0,'均色'),(1,0,'仅色图'),(1,1,'完整')]:
        C.default_value=c;K.default_value=k;bb.draw(sc,'TexStone',D/('主石_'+tag+'.png'))
    C.default_value,K.default_value=orig
    # 无需渲染器特有的“仅投影”设置：遮挡板偏向光源，从相机看在树外上空。
    t=st.at(1066,-1,13)[0];cam=bpy.data.cameras.new('冠影诊断_相机');ob=bpy.data.objects.new('冠影诊断_相机',cam);sc.collection.objects.link(ob);cam.lens=39;cam.clip_end=80000
    m._aim(ob,t+Vector((8.7,-22.0,8.0)),t+Vector((.2,1.3,7.6)));bb.draw(sc,ob,D/'树冠_无遮.png');
    sun=Vector((-.519,-.519,.679)).normalized();pt=t+Vector((.4,.9,7.1))+sun*34;bpy.ops.mesh.primitive_plane_add(size=1,location=pt);board=bpy.context.object;board.name='QA_遮挡板_仅内存';board.rotation_euler=sun.to_track_quat('Z','Y').to_euler();board.scale=(17,17,1);bb.draw(sc,ob,D/'树冠_遮挡.png');rep['遮挡板']={'位置':list(pt),'宽高m':17,'仅用于控制测试':True};writej(DATA/'光影试验.json',rep)
def ids(sc,m,st):
    def setm(mat,cat):
        mat.use_nodes=True; nt=mat.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*rgb(COL[cat]),1);out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],out.inputs[0]);return cat
    for o in sc.objects:
        if o.get('wb_wateredge'):o.hide_render=True
    cats={mt.name:setm(mt,category(mt.name)) for mt in list(bpy.data.materials) if mt.users>0}
    # 世界背景黑；诊断频率与美术图一致，判定时向内收边排除抗锯齿混色。
    w=sc.world; w.use_nodes=True;w.node_tree.nodes.clear();out=w.node_tree.nodes.new('ShaderNodeOutputWorld');bg=w.node_tree.nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(0,0,0,1);w.node_tree.links.new(bg.outputs[0],out.inputs['Surface']);sc.render.dither_intensity=0
    for n in ['BankDetail','TexTrunk','TexStone','SeaBack','RiverLow','BankReverse']:
        bb.draw(sc,n,D/('分类_'+n+'.png'))
    t=st.at(1066,-1,13)[0];ca=m._camera('QA_树冠分类',39);m._aim(ca,t+Vector((8.7,-22.0,8.0)),t+Vector((.2,1.3,7.6)));bb.draw(sc,ca,D/'分类_树冠.png')
    for mt in [mt for mt in bpy.data.materials if mt.users and mt.use_nodes]:
        for node in mt.node_tree.nodes:
            if node.type=='EMISSION':node.inputs[0].default_value=(0,0,0,1)
    hero=bpy.data.objects['VEG_HeroStone_A'];white=bpy.data.materials.new('QA_唯一主石');white.use_nodes=True;nt=white.node_tree;nt.nodes.clear();em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(1,1,1,1);out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(em.outputs[0],out.inputs[0]);hero.material_slots[0].link='OBJECT';hero.material_slots[0].material=white;bb.draw(sc,'TexStone',D/'主石ID.png')
    writej(DATA/'分类图例.json',{'图例':COL,'映射':cats})
def motion(sc,m,st):
    c0=bpy.data.objects['CAM_BankDetail']; c1=bpy.data.objects['CAM_BankDetailShift'];cam=c0.copy();cam.data=c0.data.copy();cam.name='QA_测线_仅内存';sc.collection.objects.link(cam);q0,q1=c0.rotation_euler.to_quaternion(),c1.rotation_euler.to_quaternion();cam.rotation_mode='QUATERNION';inv=Quaternion((0,0,1),math.pi); rec={}
    for direction in ['正向','反向']:
        for i in range(11):
            t=i/10 if direction=='正向' else 1-i/10;rr=q0.slerp(q1,t);p=c0.location.lerp(c1.location,t);cam.location=p;cam.rotation_quaternion=rr if direction=='正向' else inv@rr;key=f'{direction}_{i:02d}';sec=bb.draw(sc,cam,bb.OUT/'04_运动'/(key+'.png'),50);rec[key]={'xyz':list(p),'四元数':list(cam.rotation_quaternion),'耗时s':sec}
    for i in range(3):
        t=i*.5;cam.location=c0.location.lerp(c1.location,t*.18);cam.rotation_quaternion=q0;bb.draw(sc,cam,bb.OUT/'04_运动'/f'恒向横移_{i:02d}.png',50)
    writej(DATA/'运动参数.json',rec)
def main():
    sc=src();m=bb.load('build_m2_bank_veg');st=m.Site();args=sys.argv[sys.argv.index('--')+1:];before=bb.reg(bb.TARGET);mode=args[0];{'beauty':beauty,'tests':tests,'ids':ids,'motion':motion}[mode](sc,m,st);assert bb.reg(bb.TARGET)==before;print('验证阶段完成',mode)
if __name__=='__main__':main()
