"""读取交付 PNG 样本（8-bit），检查整套尺寸、网格留白、alpha 与纹理边界。"""
import hashlib,json,html,struct,sys,math
from pathlib import Path
import numpy as np
import OpenImageIO as oi
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'预览与说明';OUT.mkdir(exist_ok=True); ORIGINAL=ROOT.parents[1]/'场景/风过青湾/预览/M2_交付/02_成图'
LIST=[('TARGET_BankDetail','贴岸望峰',(1600,900),None),('TARGET_BankReverse','顺流回看',(1600,900),None),('TARGET_TexStone','岸石近观',(1600,900),None),('CARD_LeafCluster_A','树冠 · 向光叶团',(1536,1536),(2,2)),('CARD_LeafCluster_B','树冠 · 阴面叶团',(1536,1536),(2,2)),('CARD_LeafCluster_C','树冠 · 枝端稀叶',(1536,1536),(2,2)),('CARD_GrassTuft_A','近草 · 细草、阔叶与莎草',(1536,1024),(4,2)),('CARD_GrassTuft_B','中草 · 宽笔和柔软草丘',(1536,1024),(4,2)),('CARD_Flowers','四种野花 · 花头与花苞',(1536,1536),(4,4)),('CARD_Clouds_A','云 · 晴日高耸积云',(1536,1024),(2,2)),('CARD_Clouds_B','云 · 平展与松散云块',(1536,1024),(2,2)),('CARD_Moss','苔 · 碎边苔片',(1536,1536),(2,2)),('TEX_Ground_Meadow','草坡 · 顺风的短笔',(1536,1536),None),('TEX_Bark','树皮 · 纵向宽笔',(1024,1536),None),('TEX_Rock','岸石 · 横向暖灰',(1536,1536),None),('TEX_Cliff','山岩 · 斜向断面',(1536,1536),None)]
def chunks(p):
 b=p.read_bytes();assert b[:8]==b'\x89PNG\r\n\x1a\n'; i=8;d={}
 while i<len(b):
  n,t=struct.unpack('>I4s',b[i:i+8]);d[t]=b[i+8:i+8+n] if t not in (b'IDAT',) else b'';i+=12+n
 return d,hashlib.sha256(b).hexdigest()
def read(p):
 conf=oi.ImageSpec();conf.attribute('oiio:UnassociatedAlpha',1);io=oi.ImageInput.open(str(p),conf);assert io,p;a=io.read_image(format=oi.UINT8);sp=io.spec();cs=sp.get_string_attribute('oiio:ColorSpace','');io.close();return a,cs
def seam(a,ax):
 z=a.astype('f');s=np.abs(np.take(z,0,axis=ax)-np.take(z,-1,axis=ax)).mean();d=np.abs(np.diff(z,axis=ax));typ=d.mean();scores=d.mean(axis=tuple(i for i in (0,1,2) if i!=ax));return {'跨边平均差_8bit':round(float(s),3),'内部平均邻差':round(float(typ),3),'内部线差P99':round(float(np.percentile(scores,99)),3),'通过':bool(s<=max(1.5,float(np.percentile(scores,99))*1.4))}
rec=[];errors=[];tiles=[]
for key,title,(w,h),grid in LIST:
 p=ROOT/(key+'.png');assert p.exists(),p;a,cs=read(p);d,sha=chunks(p);rh,rw,c=a.shape;rc={'文件':p.name,'用途':title,'宽高':[rw,rh],'通道':c,'颜色标签':('sRGB' if b'sRGB' in d else ('ICC' if b'iCCP' in d else cs or '未声明')),'SHA256':sha};assert (rw,rh)==(w,h),(key,rw,rh);assert d[b'IHDR'][8]==8,(key,'非8位');alpha=a[:,:,3] if c==4 else None
 if grid:
  assert c==4,(key,'不是透明 RGBA');gx,gy=grid;cw=w//gx;ch=h//gy;cells=[]
  for j in range(gy):
   for i in range(gx):
    am=alpha[j*ch:(j+1)*ch,i*cw:(i+1)*cw];ys,xs=np.where(am>0);assert xs.size>0,(key,'空格');edges=[int(xs.min()),int(ys.min()),int(cw-1-xs.max()),int(ch-1-ys.max())];margins=[edges[k]/[cw,ch,cw,ch][k] for k in range(4)];cells.append({'行列_从1':[j+1,i+1],'四边空白像素_左上右下':edges,'最小留白比':round(min(margins),4),'不透明主体占比':round(float((am>=128).mean()),4),'半透明像素':int(((am>0)&(am<255)).sum())});
    if min(margins)<.06:errors.append(f'{key} 第{j+1}行第{i+1}列的透明留白不足6%')
  if np.any((a[:,:,0]>240)&(a[:,:,2]>240)&(a[:,:,1]<20)&(alpha>1)):errors.append(key+' 有可见品红像素')
  rc.update({'网格':list(grid),'格数':len(cells),'最小留白比':min(q['最小留白比'] for q in cells),'格内统计':cells})
 elif key.startswith('TEX_'):
  assert alpha is None or np.all(alpha==255);rc['U接缝']=seam(a[:,:,:3],1);rc['V接缝']=seam(a[:,:,:3],0)
  if not rc['U接缝']['通过'] or not rc['V接缝']['通过']:errors.append(key+' 接缝异常')
 else:
  src=ORIGINAL/('改后_'+key[7:]+'.png');b,_=read(src);assert a.shape[:2]==b.shape[:2];rc['对应原渲染']=src.name;rc['原渲染SHA256']=hashlib.sha256(src.read_bytes()).hexdigest();diff=np.abs(a[:,:,:3].astype('i')-b[:,:,:3].astype('i'));rc['画面对底稿RGB平均绝对差_8bit']=round(diff.mean(),3);assert diff.mean()>1
 rec.append(rc)
 entry=f'<figure><a href="{key}.png"><div class="img"><img src="{key}.png" loading="lazy" alt="{html.escape(title)}"></div></a><figcaption><b>{title}</b><span>{w} × {h}'+(f' · {grid[0]} × {grid[1]} 图集' if grid else '')+f'</span><code>{key}.png</code></figcaption></figure>';tiles.append(entry)
assert len(rec)==16 and sum(r.get('格数',0) for r in rec)==56
(OUT/'文件与验收.json').write_text(json.dumps({'生成方式':'本机确定性程序笔触绘制；目标图原位重绘；没有外部生成服务','格序':'从上到下、从左到右。alpha>0 计入图格占用。','PNG数':len(rec),'图集格数':56,'自动检查问题':errors,'文件':rec},ensure_ascii=False,indent=2)+'\n');
style='*{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;color:#e9e8d9;background:#182320;margin:0 auto;padding:32px max(18px,4vw);max-width:1700px}h1,h2,p{margin:.4em 0}h1{letter-spacing:.07em}p,figcaption span,code{color:#c3cebc}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:14px;margin:14px 0 28px}figure{border:1px solid #455348;background:#28352f;border-radius:8px;margin:0;overflow:hidden}a{color:#dcebcf} .img{height:255px;background-color:#90988b;background-image:conic-gradient(#a6ad9e 25%,transparent 0 50%,#a6ad9e 0 75%,transparent 0);background-size:20px 20px}.img img{width:100%;height:100%;object-fit:contain;display:block}figcaption{padding:10px 14px}figcaption span,code{display:block;font-size:13px}code{color:#adbea5}h2{font-size:20px;font-weight:600}'
body='<h1>风过青湾 · 河弯手绘素材</h1><p>16 张原尺寸 PNG · 3 张目标图 / 9 张透明图集 / 4 张可平铺纹理。点击画面看原图。灰绿棋盘只用来检查透明，不在 PNG 内。</p>'
for heading,first,last in [('01　画风目标 · 只供美术对照',0,3),('02　透明图集 · 56 个可独立裁切的格子',3,12),('03　表面纹理 · 双轴可重复',12,16)]:
 body+='<h2>'+heading+'</h2>'
 if first==0:body+='<p><a href="预览与说明/三机位原渲染与目标图.jpg">查看三个机位的原渲染 / 笔触重绘并排对照</a></p>'
 body+='<section>'+''.join(tiles[first:last])+'</section>'
(ROOT/'素材总览.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>风过青湾 M2｜手绘素材</title><style>'+style+'</style>'+body+'</html>');print('16 张，56 格；检查问题：',errors);sys.exit(1 if errors else 0)
