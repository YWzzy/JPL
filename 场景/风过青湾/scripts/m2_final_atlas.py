"""开可移除的展示副本，按固定格位逐个展示可编辑网格。不修改 v002。"""
from pathlib import Path
import bpy, math, sys, json, importlib.util
from mathutils import Vector,Matrix
P=Path(__file__).with_name('m2_final_build.py');sp=importlib.util.spec_from_file_location('bb',P);bb=importlib.util.module_from_spec(sp);sp.loader.exec_module(bb)
OUT=bb.OUT/'05_原型'; OUT.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;assert Path(bpy.data.filepath).resolve()==bb.TARGET
veg=bpy.data.collections['WB_Vegetation'];obs=list(veg.all_objects);registered=set(obs);obs.extend(o for o in bpy.data.objects if o not in registered and o.get('wb_leaf_proto')); candidates=[];seen=set();
for o in sorted(obs,key=lambda o:o.name):
    if o.type!='MESH' or not len(o.data.polygons) or o.data in seen:continue
    if any(w in o.name.lower() for w in ('proto','ast_','prototype')) or o.get('wb_leaf_proto') or o.get('wb_rock'):
        if o.get('wb_rock') and any(x.get('wb_rock') and x.get('wb_proto')==o.get('wb_proto') for x in candidates):continue
        seen.add(o.data);candidates.append(o)
# 场景原物体暂时禁止渲染；建立单独网格对象，摆成竖直原型检查板。保留材质，但冠叶的档位在最终实例上取值，本板专看剪影。
for o in list(s.objects):
    if o.type not in ('LIGHT','CAMERA'):o.hide_render=True
camera=bpy.data.cameras.new('QA_原型相机');co=bpy.data.objects.new('QA_原型相机',camera);s.collection.objects.link(co);co.location=(0,-20,3.5);co.rotation_euler=(Vector((0,0,0))-co.location).to_track_quat('-Z','Y').to_euler();camera.type='ORTHO';camera.ortho_scale=11.;camera.clip_start=.1;camera.clip_end=100
s.world=bpy.data.worlds.new('校样_灰绿环境');s.world.use_nodes=True;bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.48,.54,.46,1);bg.inputs[1].default_value=.8
camera_up=co.rotation_euler.to_matrix()@Vector((0,1,0)); r=Vector((1,0,0));sun=[ob for ob in s.objects if ob.type=='LIGHT' and ob.data.type=='SUN'][0]
s.render.resolution_x=1600;s.render.resolution_y=1000
s.render.film_transparent=False
font=None
for fn in ['/System/Library/Fonts/PingFang.ttc','/System/Library/Fonts/Supplemental/Arial.ttf']:
    if Path(fn).exists():
        try:font=bpy.data.fonts.load(fn);break
        except RuntimeError:pass
ink=bpy.data.materials.new('字墨');ink.use_nodes=True;nt=ink.node_tree;nt.nodes.clear();emit=nt.nodes.new('ShaderNodeEmission');emit.inputs[0].default_value=(.018,.033,.022,1);out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(emit.outputs[0],out.inputs[0]);bucket=[]
def text_obj(name,text,pos,size):
    curve=bpy.data.curves.new(name,'FONT');curve.body=text;curve.size=size;curve.align_x='CENTER';curve.align_y='CENTER';curve.extrude=0
    if font:curve.font=font
    ob=bpy.data.objects.new(name,curve);s.collection.objects.link(ob);ob.rotation_euler=co.rotation_euler;ob.location=pos;curve.materials.append(ink);bucket.append(ob);return ob
manifest=[]
for i0 in range(0,len(candidates),12):
    for x in bucket:x.hide_render=True
    bucket=[];items=candidates[i0:i0+12];page=i0//12+1
    for j,src in enumerate(items):
        o=bpy.data.objects.new('QA_V_'+src.name,src.data);s.collection.objects.link(o);o.rotation_euler.z=.2;pts=[Vector(x) for x in src.bound_box];center=sum(pts,Vector())/8;vmin=pts[0];vmax=pts[6];diag=vmax-vmin;span=max(abs(diag.x),abs(diag.y),abs(diag.z),.001);scale=1.25/span; o.scale=(scale,scale,scale);anchor=r*((j%4-1.5)*2.59)+camera_up*(2.1-(j//4)*1.96);o.location=anchor-(o.rotation_euler.to_matrix()@center)*scale;bucket.append(o)
        label=src.name.replace('AST_Veg_','').replace('VEG_','').replace('AST_','');text_obj('标签',label[:34],anchor+camera_up*(-.73),.135);manifest.append({'页':page,'格':j+1,'物体':src.name,'源网格':src.data.name,'顶点':len(src.data.vertices),'面':len(src.data.polygons),'局部原型尺寸':list(diag)})
    text_obj('标题',f'M2  /  河弯原型    {page:02d}      ·      各格独立归一化，仅对照形状',camera_up*3.1,.22);bb.draw(s,co,OUT/f'原型_{page:02d}.png')
bb.writej(bb.OUT/'数据'/'原型索引.json',manifest);print('原型板',len(manifest),'项')
