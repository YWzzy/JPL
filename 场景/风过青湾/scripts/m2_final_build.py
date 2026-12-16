"""河弯 M2 集成。Blender -b <v001> --python-exit-code 9 --python 此文件 -- white|build。
white 为临时白模，不保存场景；build 仅在全新目标路径保存独立版本。不会重建 M1。
"""
import sys, math, time, json, hashlib, importlib.util
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

HERE=Path(__file__).resolve().parent; BASE=HERE.parent; ART=BASE.parents[1]/'美术参考'; PACK=ART/'M2河弯_美术素材包'; OUT=BASE/'预览'/'M2_交付'; TARGET=BASE/'风过青湾_v002_M2河弯植被.blend'; M1=BASE/'风过青湾_v001_M1地貌.blend'
SIG='c84ae0ef8cfd8f29a1a0da2df51f0f66c37968264cfa19ee0bf0cb5a9fce375a'
VIEWS=['BankDetail','RiverLow','BankReverse','BankDetailShift','SeaBack','TexTrunk','TexStone']
reg=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def load(n):
    s=importlib.util.spec_from_file_location(n,HERE/(n+'.py'));mod=importlib.util.module_from_spec(s);sys.modules[n]=mod;s.loader.exec_module(mod);return mod
def writej(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=lambda v: v.tolist() if hasattr(v,'tolist') else (list(v) if isinstance(v,(set,tuple,Vector)) else str(v)) )+'\n')
def draw(scene,cam,path,pct=100):
    path.parent.mkdir(exist_ok=True,parents=True);scene.camera=cam if not isinstance(cam,str) else bpy.data.objects['CAM_'+cam];scene.render.resolution_percentage=pct;scene.render.filepath=str(path);scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';bpy.context.view_layer.update();t=time.monotonic();bpy.ops.render.render(write_still=True);return round(time.monotonic()-t,3)
def cams(m,st):
    m.setup_cameras(st)
    for cam,s,d,dx,dy,h,dz in [('TexTrunk',1066,13,.6,-6.5,1.6,2.6),('TexStone',1080,1.4,2.6,-2.3,1.15,.35)]:
        p=st.at(s,-1,d)[0];eye=Vector((p.x+dx,p.y+dy,0));eye.z=st.ground(eye.x,eye.y)[0]+h;look=p+Vector((.25 if cam=='TexTrunk' else 0,0,dz));m._aim(m._camera('CAM_'+cam,35),eye,look)
    bpy.context.view_layer.update()
def color_mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;n=m.node_tree.nodes;n.clear();df=n.new('ShaderNodeBsdfDiffuse');df.inputs['Color'].default_value=(*color,1);out=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(df.outputs[0],out.inputs[0]);return m
def whitebox(sc,m,st):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Quaternion
    base=st.at(1066,-1,13)[0]; rot=Matrix.Rotation(math.radians(53.5),3,'Z'); tt=lambda x: base+rot@Vector(x)
    clay=color_mat('W_TEST_植被',(.34,.37,.32));stone=color_mat('W_TEST_岸石',(.41,.39,.35));crown=[]
    def ell(label,p,scale,mt=clay):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=p);o=bpy.context.object;o.name='WO_'+label;o.scale=scale;o.data.materials.append(mt);return o
    def branch(a,b,r0,r1):
        pa,pb=tt(a),tt(b);v=pb-pa;bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=r0,radius2=r1,depth=v.length,location=(pa+pb)*.5);o=bpy.context.object;o.name='WO_主枝';o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(clay)
    for a,b,r0,r1 in [((0,0,-.35),(.58,.18,3.6),.58,.37),((.58,.18,3.5),(-.7,1.7,7.2),.30,.18),((-.7,1.7,7.2),(-1.6,2.6,10.4),.18,.07),((.58,.18,3.5),(3,2.2,6.6),.27,.16),((3,2.2,6.6),(5.3,3.9,8.7),.16,.055),((.35,.08,2.4),(3.2,.6,4),.19,.12),((3.2,.6,4),(5.8,1.3,4.5),.12,.05)]:branch(a,b,r0,r1)
    for i,(x,y,z,r) in enumerate([(-1.6,2.6,10.8,3.2),(-4.4,.6,9,2.3),(.8,5.4,9,2.6),(1.2,1,12.2,2.6),(3.4,2.6,10.4,2.5),(5.4,4,8.8,2.8),(6.6,5.4,7.2,1.7),(-1.4,-2.8,9.2,2.3),(5.6,1.2,4.6,1.7),(3.9,.6,5,1.2)]):crown.append(ell('冠块'+str(i+1),tt((x,y,z)),(r,r*.90,r*.62)))
    for s,side,d,w,h in [(1022,1,7.5,2.6,1.8),(1047,-1,5,2.1,1.5),(1099,-1,11,2.2,1.2)]:
        p=st.at(s,side,d)[0];ell('灌木',p+Vector((0,0,h*.40)),(w*.52,w*.42,h*.58));ell('灌木次团',p+Vector((w*.3,-.15,h*.55)),(w*.29,w*.23,h*.40))
    for s,d,sd,l in [(1080,1.4,-1,1.5),(1082,.1,-1,.8),(1077,-.12,-1,1.1),(1066,4,-1,1.15),(1015,.3,-1,1.0),(1050,1.9,1,.85),(1085,.35,1,.95)]:
        p=st.at(s,sd,d)[0];ell('压岸石',p+Vector((0,0,l*.06)),(l*.53,l*.34,l*.21),stone)
    for sd,a,b in [(-1,1030,1056),(-1,1064,1086),(-1,1090,1108),(1,1047,1057)]:
        vs=[];fs=[]
        for j,s in enumerate(range(a,b+1)):
            for d,h in [(-.15,-.08),(.03,.24),(.39,.015)]:
                p=st.at(s,sd,d)[0];vs.append((p.x,p.y,p.z+h))
            if j:
                for k in (0,1):t=(j-1)*3+k;fs.append((t,t+3,t+4,t+1))
        me=bpy.data.meshes.new('W_岸坎');me.from_pydata(vs,[],fs);o=bpy.data.objects.new('WO_岸坎',me);sc.collection.objects.link(o);me.materials.append(stone)
    bpy.context.view_layer.update();result={}
    for c in ['BankDetail','RiverLow','BankReverse']:
        cam=bpy.data.objects['CAM_'+c]; coords=[world_to_camera_view(sc,cam,o.matrix_world@v.co) for o in crown for v in o.data.vertices];result[c]={'树冠投影范围_左下':[round(f(x[i] for x in coords),4) for i,f in [(0,min),(0,max),(1,min),(1,max)]],'渲染秒':draw(sc,c,OUT/'01_白模'/('白模_'+c+'.png'))}
    writej(OUT/'数据'/'白模实测.json',result)
def shade_understory(m,st):
    # 树下 Z5 的植物本色较冷。使用冠幅在岸面的软色域，保留受光链；不烘叶隙的投影。
    t=st.at(1066,-1,13)[0]; center=(t.x+4.1,t.y+5.9,0.)
    for name in ('MAT_Veg_Carpet','MAT_Veg_MeadowLeaf'):
        mat=bpy.data.materials[name];nt=mat.node_tree;n=nt.nodes;L=nt.links.new;em=next(k for k in n if k.type=='EMISSION');old=em.inputs[0].links[0].from_socket
        pos=n.new('ShaderNodeNewGeometry');xy=n.new('ShaderNodeVectorMath');xy.operation='MULTIPLY';xy.inputs[1].default_value=(1,1,0);L(pos.outputs['Position'],xy.inputs[0]);d=n.new('ShaderNodeVectorMath');d.operation='DISTANCE';L(xy.outputs[0],d.inputs[0]);d.inputs[1].default_value=center
        f=n.new('ShaderNodeMapRange');f.label='Z5 树下阴生草 · 柔和过渡';f.clamp=True;f.interpolation_type='SMOOTHSTEP';f.inputs['From Min'].default_value=4.5;f.inputs['From Max'].default_value=11.;f.inputs['To Min'].default_value=1.;f.inputs['To Max'].default_value=0.;L(d.outputs['Value'],f.inputs['Value']);mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.label='Z5 植被本色（保留真实遮光）';L(f.outputs['Result'],mix.inputs[0]);L(old,mix.inputs[1]);mix.inputs[2].default_value=(.53,.60,.68,1);L(mix.outputs[0],em.inputs[0]);

def main():
    mode=sys.argv[sys.argv.index('--')+1];sc=bpy.context.scene
    if Path(bpy.data.filepath).resolve()!=M1 or reg(M1)!=SIG or sc.name!='JPL_Windbay' or len(bpy.data.collections['WB_Vegetation'].all_objects):raise RuntimeError('输入不同于已核实的空植被 M1；停止')
    if mode not in ('white','build'):raise RuntimeError(mode)
    if mode=='build' and TARGET.exists():raise FileExistsError(TARGET)
    OUT.mkdir(exist_ok=True,parents=True);m=load('build_m2_bank_veg');st=m.Site();cams(m,st);t=time.monotonic();bpy.context.preferences.filepaths.save_version=0
    if mode=='white':
        meta={'M1_SHA256':reg(M1),'曝光':sc.view_settings.exposure,'采样':sc.eevee.taa_render_samples,'色彩':sc.view_settings.view_transform,'引擎':sc.render.engine,'原始分辨率':[sc.render.resolution_x,sc.render.resolution_y],'机位':{},'帧':sc.frame_current}
        for c in VIEWS:
            ob=bpy.data.objects['CAM_'+c];meta['机位'][c]={'世界位置':list(ob.location),'欧拉角':list(ob.rotation_euler),'焦距':ob.data.lens,'渲染秒':draw(sc,c,OUT/'00_基线'/('改前_'+c+'.png'))}
        writej(OUT/'数据'/'基线.json',meta);whitebox(sc,m,st);return
    veg=m.ensure_coll('WB_VegHero','WB_Vegetation');images={}
    for spec in json.loads((PACK/'素材清单.json').read_text())['files']:
        p=PACK/spec['file'];assert reg(p)==spec['sha256'];im=bpy.data.images.load(str(p),check_existing=True);im.colorspace_settings.name=spec['load'];im.pack();images[p.stem]=im
    stats={}
    for name in ['m2_final_banks','m2_final_tree','m2_final_meadow']:
        print('开始装配',name,flush=True);tt=time.monotonic();stats[name]={'结果':load(name).build(m,st,images),'构建秒':round(time.monotonic()-tt,3)};bpy.context.view_layer.update()
    shade_understory(m,st)
    # 打开文件时默认河岸相机。保留版本自带各工作区，开启贴图颜色的实体预览；F12 为正式 EEVEE 渲染。
    sc.camera=bpy.data.objects['CAM_BankDetail'];sc.render.resolution_percentage=100;sc.render.filepath='//预览/M2_交付/02_成图/手动渲染_';sc['M2说明']='F12 查看精确手绘材质。CAM_BankDetail / RiverLow / BankReverse / TexTrunk / TexStone；不含游戏控制器。';sc['M2基线']=SIG
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_end=max(80000,sp.clip_end);sp.overlay.show_overlays=False
                if screen==bpy.context.screen or screen.name=='Layout':
                    sp.shading.type='RENDERED';sp.shading.use_scene_lights_render=True;sp.shading.use_scene_world_render=True
    for o in bpy.context.selected_objects:o.select_set(False)
    bpy.context.view_layer.objects.active=None
    stats['图像']={k:{'尺寸':list(i.size),'色彩':i.colorspace_settings.name,'已打包':bool(i.packed_file)} for k,i in images.items()};stats['M2物体数']=len(bpy.data.collections['WB_Vegetation'].all_objects);stats['全部对象数']=len(sc.objects);stats['核心模块总秒']=round(time.monotonic()-t,2)
    txt=bpy.data.texts.new('M2_使用说明');txt.write('风过青湾｜河弯样区\n默认相机 CAM_BankDetail，F12 可看最终效果。CAM_RiverLow 看坡势；CAM_BankReverse 顺流反看。CAM_TexTrunk、CAM_TexStone 用于检查贴图。\n编辑对象与集合保留在 WB_Vegetation 下；七张原创贴图已打包。\n')
    if TARGET.exists():raise FileExistsError(TARGET)
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True);assert TARGET.is_file() and reg(M1)==SIG
    stats['文件指纹']=reg(TARGET);writej(OUT/'数据'/'构建.json',stats);print('已保存独立工程',TARGET,flush=True)
if __name__=='__main__':main()
