"""《风过青湾》M2 离线验收。使用 Blender 自带 python3.13（不导入 bpy）。

默认输入 ../预览/M2_交付；--root 改输入根，--out 改输出根；可安全运行在隔离小样上。
分类图须同机位、同构图、8-bit RGB PNG。锚点.json 为 {机位:{位置:[x,y]}}，左上原点，
也可写 {"pos":[x,y],"box":[x0,y0,x1,y1]}。点不翻转，不按结果重选。
可选 03_诊断/主石ID.png、样区外ID_SeaBack.png：同机位，仅目标为纯白，其余黑。
可选 03_诊断/分类_树冠.png：树冠开关专用机位的相同分类图，不能拿 BankDetail 代替。
输出 数据/验收数据.json 与 05_验收图版/；不改输入，不自动作场景艺术验收。
"""
import argparse
from collections import deque
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import OpenImageIO as oi

VIEWS = {'BankDetail':'低飞贴岸', 'RiverLow':'河道望峰', 'BankReverse':'逆向回看',
         'BankDetailShift':'平移复查', 'SeaBack':'海上回望', 'TexTrunk':'树干近观', 'TexStone':'主石近观'}
ID_VIEWS = ('BankDetail','TexTrunk','TexStone','SeaBack')
COL = {'地形':(240,80,60),'草花':(65,200,75),'冠叶':(185,65,200),'树干':(180,115,35),
       '石':(120,135,165),'水':(55,130,230),'岸土':(215,180,70),'其他':(0,0,0)}
NUM = {n:i for i,n in enumerate(COL,1)}
# 预先固定，单个投影点的默认框在 1600×900 上约 33×19 像素。
HALF = .01
MIN_N = 9
LINEAR = np.arange(256,dtype=np.float32)/255
LINEAR = np.where(LINEAR <= .04045, LINEAR/12.92, ((LINEAR+.055)/1.055)**2.4)
BASE = lambda v:f'00_基线/改前_{v}.png'
AFTER = lambda v:f'02_成图/改后_{v}.png'
MASK = lambda v:f'03_诊断/分类_{v}.png'
DIAG = lambda n:f'03_诊断/{n}.png'
MOTION = lambda d,i:f'04_运动/{d}_{i:02d}.png'
SKEY = '状态'
PEND, PASS, FAIL = '待测','通过','未通过'


def rnd(x):
    return round(float(x),4)


def pending(why):
    return {SKEY:PEND,'原因':why}


def stats(x):
    if not x.size:
        return {'有效像素数':0,'P5':None,'中位':None,'P95':None}
    p = np.percentile(x,[5,50,95]); return dict(zip(('有效像素数','P5','中位','P95'),(int(x.size),*map(rnd,p))))


def light(a):
    y = LINEAR[a[...,0]]*.2126 + LINEAR[a[...,1]]*.7152 + LINEAR[a[...,2]]*.0722
    return np.where(y>(6/29)**3,116*np.cbrt(y)-16,(29/3)**3*y)


def erode(a):
    """5×5 切比雪夫邻域，不回绕，图框最外围也舍弃。"""
    h,w = a.shape; pad = np.pad(a,2); out = a.copy()
    for y in range(5):
        for x in range(5): out &= pad[y:y+h,x:x+w]
    return out


def strict_ids(a):
    # ±1 只容许编码舍入，例如 229 vs 230；不按最近色强行归类混色或天空。
    raw = np.zeros(a.shape[:2],np.uint8); strict = raw.copy()
    for n,c in COL.items():
        ok = np.ones(raw.shape,bool)
        for k,v in enumerate(c): ok &= (a[...,k]>=max(0,v-1)) & (a[...,k]<=min(255,v+1))
        raw[ok] = NUM[n]; strict[erode(ok)] = NUM[n]
    return raw,strict


def delta(a,b,mask=None):
    if a is None or b is None: return pending('缺比较图，或 PNG 格式不可用')
    if a.shape!=b.shape or (mask is not None and mask.shape!=a.shape[:2]):return pending('尺寸不同，不缩放后统计')
    if mask is not None: a,b = a[mask],b[mask]
    if not a.size: return pending('掩模内没有有效像素')
    diff = np.abs(a.astype(np.int16)-b); la,lb = light(a),light(b); d = lb-la
    return {'有效像素数':int(d.size),'前L星':stats(la),'后L星':stats(lb),'逐像素后减前L星':stats(d),
            '两图中位后减前L星':rnd(np.median(lb)-np.median(la)), '逐像素平均绝对L星差':rnd(np.mean(abs(d))),
            '平均绝对RGB差_0至255':rnd(diff.mean()),'各通道平均后减前_RGB码值':[rnd(x) for x in (b.reshape(-1,3).mean(0)-a.reshape(-1,3).mean(0))],
            'RGB任一通道改变像素_pct':rnd(100*np.any(diff,axis=-1).mean()),
            '变暗超过1L星_pct':rnd(100*np.mean(d < -1)),'变亮超过1L星_pct':rnd(100*np.mean(d > 1))}


def connected_local(mask,box,point):
    """只取锁定框内且与锁定锚点四邻连通的内缩像素；不搜索最近石块。"""
    x0,y0,x1,y1 = box; x,y = point; s = mask[y0:y1,x0:x1]; res=np.zeros_like(s)
    if not (x0<=x<x1 and y0<=y<y1 and mask[y,x]):return np.zeros_like(mask)
    q=deque([(y-y0,x-x0)]);res[y-y0,x-x0]=True
    while q:
        y,x=q.popleft()
        for j,i in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0<=j<s.shape[0] and 0<=i<s.shape[1] and s[j,i] and not res[j,i]:
                res[j,i]=True;q.append((j,i))
    out=np.zeros_like(mask);out[y0:y1,x0:x1]=res;return out


def roots(path):
    try: return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    except (ValueError,OSError) as e: raise ValueError(f'无法读取 {path}：{e}') from e


class Inputs:
    def __init__(self,root):
        self.root=root;self.index={};self.anchors=roots(root/'数据/锚点.json');self.world=roots(root/'数据/锚点_世界坐标.json')

    @lru_cache(maxsize=6)
    def image(self,rel):
        p=self.root/rel
        if not p.is_file():self.index[rel]={'状态':'缺失'};return None
        f=oi.ImageInput.open(str(p))
        if not f:self.index[rel]=pending('PNG 无法打开');return None
        try:
            s=f.spec(); rec={'尺寸':[s.width,s.height],'通道':list(s.channelnames),'存储':str(s.format)};self.index[rel]=rec
            with p.open('rb') as fd: rec['SHA256']=hashlib.file_digest(fd,'sha256').hexdigest()
            if f.format_name()!='png' or s.format!=oi.UINT8 or list(s.channelnames[:3])!=['R','G','B']:
                rec.update(pending('需要原始 8-bit RGB(A) PNG，不自动变换')); return None
            a=f.read_image(0,0,0,3,oi.UINT8)
            if a is None: rec.update(pending('无法解码 PNG'));return None
            if s.nchannels==4:
                alpha=f.read_image(0,0,3,4,oi.UINT8)
                if alpha is None or np.any(alpha!=255):rec.update(pending('含非不透明像素，未定义合成背景'));return None
            rec['状态']='已读';return np.ascontiguousarray(a)
        finally:f.close()

    @lru_cache(maxsize=3)
    def ids(self,v):
        a=self.image(MASK(v));return strict_ids(a) if a is not None else (None,None)

    def binary(self,name,shape):
        if not (self.root/name).is_file():return None
        a=self.image(name)
        if a is None or a.shape[:2]!=shape:return None
        return erode(np.all(a==255,axis=2))

    def region(self,v,keys,cat,source=None,unique=False):
        rep={'机位':v,'对象或材质ID':cat,'掩模文件':MASK(v),'成图':source or AFTER(v),'基线':BASE(v)}
        def bad(s):return {**rep,**pending(s)},None
        m=self.anchors.get(v,self.anchors.get('CAM_'+v,{})); key=next((k for k in keys if k in m),None)
        if key is None:return bad('未提供此语义的预锁定锚点')
        entry=m[key];pos=entry.get('pos') if isinstance(entry,dict) else entry;box=entry.get('box') if isinstance(entry,dict) else None
        if not isinstance(pos,(list,tuple)) or len(pos)!=2 or not all(isinstance(x,(float,int)) and math.isfinite(x) for x in pos):return bad('锚点无效')
        u,t=pos;rep.update({'锚点名':key,'PNG点_左上':pos,'世界坐标锚点':self.world.get(key)})
        if not (0<=u<1 and 0<=t<1):return bad('世界锚点投影位于画框外')
        a=self.image(source or AFTER(v)); _,ids=self.ids(v)
        if a is None or ids is None or a.shape[:2]!=ids.shape:return bad('缺同尺寸成图或 ID 图')
        h,w=ids.shape;px,py=int(u*w),int(t*h)
        box=[u-HALF,t-HALF,u+HALF,t+HALF] if box is None else box
        if not isinstance(box,(list,tuple)) or len(box)!=4 or not all(isinstance(x,(float,int)) and math.isfinite(x) for x in box):return bad('锁定框无效')
        x0,y0,x1,y1=map(float,np.clip(box,0,1));bounds=(math.floor(x0*w),math.floor(y0*h),math.ceil(x1*w),math.ceil(y1*h));i,j,k,l=bounds
        rep.update({'框_归一化左上':[rnd(x) for x in (x0,y0,x1,y1)],'框_像素左闭右开':bounds,'锚点像素':[px,py]})
        if not(i<=px<k and j<=py<l):return bad('锁定框未包含锁定锚点')
        if ids[py,px]!=NUM[cat]:return bad('锚点未命中指定类别的去边内部；不平移、不在框内另挑同色对象')
        mask=(ids==NUM[cat]);r=np.zeros_like(mask);r[j:l,i:k]=True
        if unique:mask=connected_local(mask,bounds,(px,py))
        else:mask &= r
        n=int(mask.sum());rep['有效像素数']=n
        if n<MIN_N:return bad('目标内缩后不足 9 个像素')
        rep['实测L星']=stats(light(a[mask]));return rep,mask


def class_report(src,v):
    a=src.image(AFTER(v));raw,ids=src.ids(v)
    if raw is None or a is None or a.shape[:2]!=raw.shape:return pending('缺同机位同尺寸的改后图或分类图')
    L=light(a);report={}
    for name,num in NUM.items():
        keep=ids==num;s=stats(L[keep]);n=s['有效像素数']; s.update({'占全图_pct':rnd(100*n/ids.size),'内缩前像素数':int((raw==num).sum())})
        if n:s['中位RGB_分通道']=np.median(a[keep],axis=0).tolist()
        if name=='冠叶' and n:
            x=L[keep];s['冠叶像素L星分布_pct']={k:rnd(100*m.mean()) for k,m in {'低于25':x<25,'25至34':(x>=25)&(x<=34),'大于34小于68':(x>34)&(x<68),'68至80':(x>=68)&(x<=80),'高于80':x>80}.items()}
            s['口径']='只统计可见冠叶类的内缩像素；类别可能含多棵树及灌木。范围占比不是某棵主冠暗部或外叶固定框验收。'
        report[name]=s
    return {'掩模':MASK(v),'成图':AFTER(v),'去边后有效像素数':int((ids!=0).sum()),'未匹配原色像素数':int((raw==0).sum()),'去边与未匹配合计':int((ids==0).sum()),'分布':report}


# 八行对应美术执行版的记录模板；一个组可以有两个独立锚点。
GROUPS=[('向阳草','BankDetail', [('向阳草',('向阳草',),'草花',(55,68))]),
 ('阴草','BankDetail',[('阴草',('阴草',),'草花',(38,48))]),
 ('树冠暗部','BankDetail',[('冠暗部',('冠暗部','树冠暗部'),'冠叶',(25,34))]),
 ('受光外叶','BankDetail',[('冠亮叶',('冠亮叶','受光外叶'),'冠叶',(68,80))]),
 ('树干亮与冠下','TexTrunk',[('树干受光',('树干受光','树干亮部'),'树干',None),('冠下树干',('冠下树干','树干冠下','树干暗部'),'树干',None)]),
 ('主石受光与背光','TexStone',[('主石受光',('主石受光',),'石',(71,87)),('主石背光',('主石背光',),'石',(40,53))]),
 ('树影水与开阔水','BankDetail',[('树影水',('树影水',),'水',None),('开阔水',('开阔水',),'水',None)]),
 ('双峰/河口样区外','SeaBack',[('双峰',('双峰','山峰'),'地形',None),('河口',('河口','河口水'),'水',None)])]


def status_of(entries):
    ss=[e.get(SKEY,PEND) for e in entries];return FAIL if FAIL in ss else PASS if ss and all(s==PASS for s in ss) else PEND


def fixed(src):
    rows=[]; masks={}
    for name,v,specs in GROUPS:
        subs={}
        for key,keys,cat,limits in specs:
            # 水的亮度目标及相对 M1 比较另列，最终图不是“贴片关”诊断图。
            r,m=src.region(v,keys,cat,unique=(cat=='石'));subs[key]=r;masks[key]=m
            if limits:r['中位目标L星']=list(limits)
            if m is None:continue
            if limits:
                r[SKEY]=PASS if limits[0]<=r['实测L星']['中位']<=limits[1] else FAIL
                if r[SKEY]==FAIL:r['原因']='固定区域的实测中位不在目标带内'
            else:r.update(pending('已取固定框；无单独绝对阈值，需要配对或人工检查'))
            if cat=='草花':r['类别限制']='草花共码，内缩不能排除同 ID 花瓣；需核对框。'
            if cat=='石':r['类别限制']='预投射主石锚点命中石类，取框内包含锚点的四邻连通部分；不是物体级 ID。'
            if key in ('开阔水','向阳草','双峰','河口'):
                d=delta(src.image(BASE(v)),src.image(AFTER(v)),m);r['相对M1同屏位置']=d
                if '两图中位后减前L星' in d:
                    change=abs(d['两图中位后减前L星'])
                    if key in ('开阔水','向阳草'):
                        tol=3 if key=='开阔水' else 4;ok=change<=tol;r['相对M1中位差容许']=tol
                        r[SKEY]=FAIL if not ok or r.get(SKEY)==FAIL else PASS
                        r['原因']='两图同屏位置、用改后ID定框；不是 M1 同一叶片。' if key=='向阳草' else '开阔水改后与 M1 同屏固定区域的中位差。'
                    else:
                        r[SKEY]=PASS if d['RGB任一通道改变像素_pct']==0 else PEND;r['原因']='完全相同' if r[SKEY]==PASS else '区域出现差异，须核查采样噪声或场景改色'
                elif r.get(SKEY)!=FAIL:r.update(pending('缺 M1 同尺寸基线'))
        rows.append({'位置':name,'机位':v,'子项':subs,SKEY:status_of(subs.values())})
    return rows,masks


def pair_series(src,paths,mask,pairs):
    return {f'{a}→{b}':delta(src.image(paths[a]),src.image(paths[b]),mask) for a,b in pairs}


def water(src,masks,rows):
    paths={s:DIAG('水态_'+s) for s in ('00','10','01','11')}; _,ids=src.ids('BankDetail')
    answer={'机位':'BankDetail','位序':'第一位真实树投影，第二位岸色贴片；00均关，10仅投影，01仅贴片，11均开','掩模':MASK('BankDetail'),'输入':paths}
    pairs=(('00','10'),('00','01'),('10','11'),('01','11'))
    for title,m in [('全水类',None if ids is None else ids==NUM['水']),('固定树影水',masks['树影水']),('固定开阔水',masks['开阔水'])]:
        answer[title]=pending('无对应 ID 或固定位置不可测') if m is None else pair_series(src,paths,m,pairs)
    # 指标 A: 同片水因投影开关的逐像素变化。指标 B: 同一帧里开阔水和树影水的中位差。两者不同。
    r=rows[6]['子项']['树影水'];shade=masks['树影水'];openm=masks['开阔水'];on=src.image(paths['10']);off=src.image(paths['00'])
    if shade is not None and on is not None and on.shape[:2]==shade.shape and off is not None and on.shape==off.shape:
        d=answer['固定树影水']['00→10'];r['同处开投影_后减前L星']=d['逐像素后减前L星'];local=d['逐像素后减前L星']['中位']
        if openm is not None:
            gap=rnd(np.median(light(on[openm]))-np.median(light(on[shade])));r['仅真实影_开阔水减树影水中位L星']=gap
            r[SKEY]=PASS if local<0 and gap>=10 else FAIL;r['原因']='贴片关闭：同处开投影中位应变暗；同帧开阔水与树影水中位差建议至少 10。'
        elif local>=0:r.update({SKEY:FAIL,'原因':'在锁定树影水框内，开投影后未测到中位变暗；开阔水框缺失或无效。'})
    w=answer['全水类'].get('00→10',{});p=answer['全水类'].get('10→11',{})
    if 'RGB任一通道改变像素_pct' in w:
        answer['水类投影开关观测']={'结论':'投影开关未产生任何可见水类差异' if w['RGB任一通道改变像素_pct']==0 else '水类存在差异；结合固定框、差图排除采样噪声',SKEY:FAIL if w['RGB任一通道改变像素_pct']==0 else PEND}
    if 'RGB任一通道改变像素_pct' in p:
        answer['贴片结论']='已开投影时开关贴片，严格水类区域完全相同。' if p['RGB任一通道改变像素_pct']==0 else '已开投影时贴片有可见作用；开阔水是否被染色与双重黑边需看固定框和差图。'
    rows[6][SKEY]=status_of(rows[6]['子项'].values());return answer


def stone(src,local):
    paths={s:DIAG('主石_'+s) for s in ('均色','仅色图','完整')};_,ids=src.ids('TexStone')
    result={'机位':'TexStone','输入':paths,'掩模':MASK('TexStone')}
    if ids is None:return {**result,**pending('没有同机位石类 ID')},None
    path=DIAG('主石ID');obj=src.binary(path,ids.shape)
    if (src.root/path).is_file():
        if obj is None:return {**result,**pending('专属主石 ID 存在但尺寸或格式无效')},None
        m=obj & (ids==NUM['石']);result.update({'对象级掩模':path,'范围':'专属主石 ID 与石类 ID 均内缩 2 px 的交集'})
    elif local is not None:
        m=local;result['范围']='仅主石固定锚点命中的连通局部；未获物体 ID，不能外推到整块主石。'
    else:return {**result,**pending('没有专属主石 ID，主石锚点也未命中；不能用所有石头代替')},None
    if m.sum()<MIN_N:return {**result,**pending('主石交集有效像素不足 9')},None
    pairs=pair_series(src,paths,m,(('均色','仅色图'),('仅色图','完整'),('均色','完整')));result['比较']=pairs
    same=[k for k,d in pairs.items() if 'RGB任一通道改变像素_pct' in d and d['RGB任一通道改变像素_pct']==0]
    result.update({SKEY:FAIL if same else PEND,'原因':'所测主石区域完全相同：'+', '.join(same) if same else '数值差异不证明笔向或法线正确；复查原尺寸三态和主石选区。'})
    return result,m


def seascape(src):
    a,b=src.image(BASE('SeaBack')),src.image(AFTER('SeaBack'));_,ids=src.ids('SeaBack');ans={'输入':[BASE('SeaBack'),AFTER('SeaBack')],'掩模':MASK('SeaBack'),'全帧含天空':delta(a,b)}
    if ids is None:return {**ans,**pending('缺 SeaBack 分类图')},None
    nonveg=np.isin(ids,[NUM[n] for n in ('地形','石','水','岸土','其他')]);solid=nonveg & (ids!=NUM['其他'])
    ans['去边排除可见新增植被_含其他黑类']=delta(a,b,nonveg);ans['去植被且去未知与天空_仅地形石水岸土']=delta(a,b,solid)
    ans['限制']='草花、冠叶、树干的内缩内外边界均不计；余下仍可能有新增石土、树影，故不能称为精确样区外。黑色其他不等于天空。'
    name=DIAG('样区外ID_SeaBack');outside=src.binary(name,ids.shape)
    ans['精确样区外']=pending('未提供有效的预锁定样区外白色二值 ID；另报双峰/河口固定框') if outside is None else {'掩模':name,'统计':delta(a,b,outside & (ids!=0))}
    return ans,nonveg


def canopy(src):
    pa,pb=DIAG('树冠_无遮'),DIAG('树冠_遮挡');a,b=src.image(pa),src.image(pb);v='树冠'
    ans={'机位':'遮挡板专用相机','输入':[pa,pb],'全帧_含天空地面':delta(a,b)}
    if not (src.root/MASK(v)).is_file():return {**ans,**pending('缺同专用机位的分类_树冠.png。全帧差不能证明冠叶受影，主机位冠色另列。')}
    _,ids=src.ids(v);ans['掩模']=MASK(v)
    if ids is None:return {**ans,**pending('专用机位分类图无法读取')}
    for n in ('冠叶','草花','地形'):ans[n]=delta(a,b,ids==NUM[n])
    c=ans['冠叶'];ok='RGB任一通道改变像素_pct' in c
    ans[SKEY]=FAIL if ok and c['变暗超过1L星_pct']==0 and c['逐像素平均绝对L星差']==0 else PEND
    ans['原因']='还需核对同一外缘和地面的同期变化及遮挡板是否入镜；不能仅凭全冠均值判断。';return ans


# 系统 AppKit 一次性排版所有图版；程序与字体不安装到项目，按像素而非屏幕缩放输出。
SWIFT = r'''
import AppKit
import Foundation
struct Tile:Decodable {let path:String?;let label:String}
struct Sheet:Decodable {let title:String;let note:String;let out:String;let columns:Int;let width:Int;let height:Int;let tiles:[Tile]}
func color(_ r:CGFloat,_ g:CGFloat,_ b:CGFloat)->NSColor {NSColor(srgbRed:r/255,green:g/255,blue:b/255,alpha:1)}
func label(_ s:String,_ x:Int,_ y:Int,_ w:Int,_ h:Int,_ fontSize:CGFloat,_ ink:NSColor,_ bold:Bool=false){
 let font=NSFont(name:bold ? "PingFangSC-Semibold":"PingFangSC-Regular",size:fontSize) ?? NSFont.systemFont(ofSize:fontSize)
 let attrs:[NSAttributedString.Key:Any]=[.font:font,.foregroundColor:ink];(s as NSString).draw(in:NSRect(x:x,y:y,width:w,height:h),withAttributes:attrs)
}
func run(_ s:Sheet)throws {
 let gap=16,margin=26,rows=(s.tiles.count+s.columns-1)/s.columns,step=s.height+39
 let w=margin*2+s.columns*s.width+(s.columns-1)*gap, h=100+rows*step+(rows-1)*gap+margin
 guard let rep=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:w,pixelsHigh:h,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0),let g=NSGraphicsContext(bitmapImageRep:rep) else {throw NSError(domain:"图版画布",code:1)}
 NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current=g;g.imageInterpolation = .high
 color(24,34,37).setFill();NSBezierPath(rect:NSRect(x:0,y:0,width:w,height:h)).fill()
 label(s.title,margin,h-55,w-margin*2,38,27,.white,true);label(s.note,margin,h-86,w-margin*2,24,15,color(184,203,202))
 for (i,t) in s.tiles.enumerated(){
  let x=margin+(i%s.columns)*(s.width+gap),y=h-100-(i/s.columns)*(step+gap)-step
  color(35,48,52).setFill();NSBezierPath(rect:NSRect(x:x,y:y,width:s.width,height:step)).fill()
  label(t.label,x+9,y+4,s.width-16,27,17,color(225,237,227),true)
  if let p=t.path,let img=NSImage(contentsOfFile:p),img.size.width>0,img.size.height>0 {
   let f=min(CGFloat(s.width)/img.size.width,CGFloat(s.height)/img.size.height);let dw=f*img.size.width,dh=f*img.size.height
   img.draw(in:NSRect(x:CGFloat(x)+(CGFloat(s.width)-dw)/2,y:CGFloat(y+39)+(CGFloat(s.height)-dh)/2,width:dw,height:dh),from:.zero,operation:.copy,fraction:1)
  } else {label("缺图 / 不可测",x+18,y+39+s.height/2,s.width-36,30,19,color(238,190,140))}
 }
 NSGraphicsContext.restoreGraphicsState()
 guard let data=rep.representation(using:.jpeg,properties:[.compressionFactor:0.92]) else{throw NSError(domain:"图版编码",code:2)}
 try data.write(to:URL(fileURLWithPath:s.out),options:.atomic)
}
let data=try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[1]));for s in try JSONDecoder().decode([Sheet].self,from:data){try autoreleasepool{try run(s)}}
'''


def emit_png(path,arr):
    path.parent.mkdir(parents=True,exist_ok=True);buf=oi.ImageBuf(np.ascontiguousarray(arr,dtype=np.uint8))
    # 原始值已是显示编码，OIIO 在此不做二次变换。
    buf.specmod().attribute('oiio:ColorSpace','sRGB')
    if not buf.write(str(path)):raise OSError(f'{path}：{buf.geterror()}')


def resize(a,w):
    h=max(1,round(w*a.shape[0]/a.shape[1]));buf=oi.ImageBuf(np.ascontiguousarray(a));dst=oi.ImageBufAlgo.resize(buf,'lanczos3',roi=oi.ROI(0,w,0,h,0,1,0,a.shape[2]))
    if dst.has_error:raise OSError(dst.geterror())
    return dst.get_pixels(oi.UINT8)


def heat(a,b,m=None):
    if a is None or b is None or a.shape!=b.shape or (m is not None and m.shape!=a.shape[:2]):return None
    d=np.max(np.abs(a.astype(np.int16)-b),axis=2); val=np.clip(d*6,0,255)
    out=np.stack([val,val*.73,val*.25],axis=2).astype(np.uint8)
    if m is not None:out[~m]=(24,40,51)
    return out


def review_map(a,m):
    if a is None or m is None or m.shape!=a.shape[:2]:return None
    z=(a*.22).astype(np.uint8);z[m]=a[m];edge=m & ~erode(m);z[edge]=(53,255,184);return z


def gray(a):
    y=LINEAR[a[...,0]]*.2126+LINEAR[a[...,1]]*.7152+LINEAR[a[...,2]]*.0722
    c=np.round(255*np.where(y<=.0031308,12.92*y,1.055*y**(1/2.4)-.055)).clip(0,255).astype(np.uint8)
    return np.repeat(c[...,None],3,axis=2)


def plates(src,out,rows,stone_mask,sea_mask):
    folder=out/'05_验收图版';folder.mkdir(parents=True,exist_ok=True);sheets=[];produced=[]
    def tile(path,caption):return {'path':str(path) if path and path.is_file() else None,'label':caption}
    def orig(rel,caption):return tile(src.root/rel if src.image(rel) is not None else None,caption)
    def sheet(file,title,note,cols,w,h,cards):
        p=folder/(file+'.jpg');sheets.append(dict(out=str(p),title=title,note=note,columns=cols,width=w,height=h,tiles=cards));produced.append(str(p.relative_to(out)))
    def save(p,a,registered=False):
        if a is None:return None
        emit_png(p,a)
        if registered:produced.append(str(p.relative_to(out)))
        return p
    def diff(name,first,second,m=None,require=False):
        if require and m is None:return None
        return save(folder/'差异图'/(name+'.png'),heat(src.image(first),src.image(second),m),True)
    for idx,part in enumerate((('BankDetail','RiverLow','BankReverse','BankDetailShift'),('SeaBack','TexTrunk','TexStone')),1):
        cards=[]
        for v in part:cards.extend((orig(BASE(v),'改前 · '+VIEWS[v]),orig(AFTER(v),'改后 · '+VIEWS[v])))
        sheet(f'0{idx}_改前改后',f'河弯样区   /   同机位对照  {idx}', '左列为 M1 基线，右列为 M2 成图。近观纹理不能代替飞行距离验收。',2,680,383,cards)
    cards=[]
    for v,label in VIEWS.items():
        a=src.image(AFTER(v));small=g=None
        if a is not None:
            gr=gray(a);save(folder/'灰度'/f'灰度_{v}.png',gr,True)
            small=save(folder/'320'/f'彩色_{v}.png',resize(a,320),True);g=save(folder/'320'/f'灰度_{v}.png',resize(gr,320),True)
        cards.extend((tile(small,label+' · 彩色'),tile(g,label+' · 灰度')))
    sheet('03_灰度与320','飞行距离   /   320 像素阅读','原宽 320 px；比较河道、主树与双峰的明度层次。',2,320,180,cards)
    for i,d in enumerate(('正向','反向'),4):
        cards=[orig(MOTION(d,n),f'{d}   {n:02d} / 10') for n in range(11)]
        sheet(f'0{i}_{d}11帧',d+'航线   /   11 帧接触表','按航线播放顺序从左向右、从上向下阅读。空位不补帧。',3,384,216,cards)
    sglobal=diff('海上回望_全帧',BASE('SeaBack'),AFTER('SeaBack'));sother=diff('海上回望_去可见植被',BASE('SeaBack'),AFTER('SeaBack'),sea_mask,True)
    sheet('06_海上回望差异','海上回望   /   M1 基线差异','金色 = 最大 RGB 通道绝对差 ×6；黑 = 相同，蓝灰 = 掩模排除。非植被像素不等于样区外。',2,620,349,[orig(BASE('SeaBack'),'M1 · 海上回望'),orig(AFTER('SeaBack'),'M2 · 海上回望'),tile(sglobal,'全帧差异 · 含天空'),tile(sother,'去可见植被 · 含石土与其他')])
    pairs=(('00','10','仅开投影'),('00','01','仅开贴片'),('10','11','投影上叠贴片'),('01','11','贴片上加投影'));_,wid=src.ids('BankDetail');wm=None if wid is None else wid==NUM['水']
    cards=[orig(DIAG('水态_'+s),'水态 '+s+' · '+t) for s,t in zip(('00','10','01','11'),('两者皆关','仅真实投影','仅岸色贴片','两者皆开'))]
    for s,t,cap in pairs:cards.append(tile(diff('水_'+s+'至'+t,DIAG('水态_'+s),DIAG('水态_'+t),wm,True),f'{s} → {t} · {cap}'))
    sheet('07_水态分离','岸边水面   /   四态分离','上半为四个开关状态，下半为严格水类差异。差异 ×6；真实投影和岸色贴片分别比较。',2,560,315,cards)
    cards=[orig(DIAG('主石_'+k),'主石 · '+k) for k in ('均色','仅色图','完整')];cards.append(tile(save(folder/'差异图'/'主石_取样范围.png',review_map(src.image(DIAG('主石_完整')),stone_mask),True),'有效区域 · 绿色描边'))
    for s,t in [('均色','仅色图'),('仅色图','完整')]:cards.append(tile(diff('主石_'+s+'至'+t,DIAG('主石_'+s),DIAG('主石_'+t),stone_mask,True),s+' → '+t+' · 仅有效主石区域'))
    sheet('08_主石三态','主石材质   /   同构图三态','点位不能确定时不画差图。严格掩模有差异，仍需看亮面、断笔和石边。',2,560,315,cards)
    cards=[orig(DIAG('树冠_'+k),'遮挡板 · '+k) for k in ('无遮','遮挡')];pc=DIAG('树冠_无遮');qc=DIAG('树冠_遮挡');cards.append(tile(diff('树冠_全帧',pc,qc),'全画面开关差 · 不等于叶团响应'))
    _,cid=src.ids('树冠') if (src.root/MASK('树冠')).is_file() else (None,None)
    cards.append(tile(diff('树冠_仅冠叶',pc,qc,None if cid is None else cid==NUM['冠叶'],True),'专用机位 · 仅冠叶响应'))
    sheet('09_树冠遮挡','主冠受影   /   遮挡板试验','查看外缘叶团和地面是否同步变暗。右下仅在有同一机位分类图时生成。',2,560,315,cards)
    # 固定框均按 JSON 锁定坐标；黄=可用，红=无效；亮度没有参与定位。
    cards=[]
    for v in ID_VIEWS:
        a=src.image(AFTER(v));ann=a.copy() if a is not None else None
        if ann is not None:
            for row in rows:
                if row['机位']!=v:continue
                for r in row['子项'].values():
                    if '框_像素左闭右开' not in r:continue
                    x,y,k,l=r['框_像素左闭右开']; col=(255,207,53) if '实测L星' in r else (255,76,68);b=2
                    ann[y:min(l,y+b),x:k]=ann[max(y,l-b):l,x:k]=col;ann[y:l,x:min(k,x+b)]=ann[y:l,max(x,k-b):k]=col
        mark=save(folder/'固定框'/f'锚点_{v}.png',ann,True);cards.extend((tile(mark,VIEWS[v]+' · 锁定框'),orig(MASK(v),VIEWS[v]+' · 分类原图')))
    sheet('10_固定框与分类','量化位置   /   固定框与分类','黄框 = 有足够目标内部像素，红框 = 未命中或无效。框色不代表艺术指标是否达标。',2,560,315,cards)
    with tempfile.TemporaryDirectory(prefix='m2-sheet-') as temp:
        script=Path(temp)/'plates.swift';job=Path(temp)/'plates.json';script.write_text(SWIFT,encoding='utf-8');job.write_text(json.dumps(sheets,ensure_ascii=False),encoding='utf-8')
        swift=shutil.which('swift')
        if not swift:raise OSError('生成中文图版需要 macOS 系统 swift 和 AppKit')
        subprocess.run([swift,str(script),str(job)],check=True)
    return produced


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]/'预览'/'M2_交付',help='交付输入根目录')
    parser.add_argument('--out',type=Path,help='输出根目录，默认与输入相同')
    parser.add_argument('--strict-inputs',action='store_true',help='缺必需图或 1600×900 验收图不合规时，在写出如实报告后返回 2')
    args=parser.parse_args();root=args.root.resolve();out=(args.out or root).resolve()
    if not root.is_dir():parser.error('输入目录不存在：'+str(root))
    src=Inputs(root); required=[p(v) for v in VIEWS for p in (BASE,AFTER)]+[MASK(v) for v in ID_VIEWS]+[DIAG('水态_'+k) for k in ('00','10','01','11')]+[DIAG('主石_'+k) for k in ('均色','仅色图','完整')]+[DIAG('树冠_'+k) for k in ('无遮','遮挡')]+[MOTION(d,i) for d in ('正向','反向') for i in range(11)]
    rows,masks=fixed(src);sea,sea_mask=seascape(src);stone_result,stone_mask=stone(src,masks['主石受光']);w=water(src,masks,rows);c=canopy(src)
    views=[v for v in VIEWS if v in ID_VIEWS or (root/MASK(v)).is_file()];dist={v:class_report(src,v) for v in views}
    out.mkdir(parents=True,exist_ok=True);files=plates(src,out,rows,stone_mask,sea_mask)
    for rel in required:
        if rel not in src.index:src.image(rel)
    missing=[p for p in required if src.index[p]['状态']!='已读'];badres=[p for p in required if not p.startswith('04_运动/') and src.index[p].get('尺寸') not in ([1600,900],None)]
    checks=[(r['位置'],r[SKEY]) for r in rows]+[('主石三态',stone_result[SKEY]),('专机位冠遮挡',c[SKEY]),('水类投影开关',w.get('水类投影开关观测',{}).get(SKEY,PEND))]
    fails=[n for n,s in checks if s==FAIL];todo=[n for n,s in checks if s==PEND]
    report={'标题':'风过青湾 · M2 河弯样区验收数据','样区总判定':FAIL if fails or badres else PEND,'原因':'存在未通过的图像指标或验收图尺寸不符。' if fails or badres else '图像量化不代替场景和运行视角人工验收。',
      '输入检查':{'输入根目录':str(root),'约定图数':len(required),'缺失或不可用':missing,'非1600×900验收图':badres,'固定点来源':'数据/锚点.json' if src.anchors else None,'世界锚点来源':'数据/锚点_世界坐标.json' if src.world else None},
      '待处理':{'未通过':fails,'尚待判断':todo,'人工复核':['全局光照、相机与随机采样是否匹配。','材质开关差图与原尺寸纹理方向；专用机位同一叶团、树干冠下斑块。','正反各 11 帧与恒定朝向横移的时序连续性、河面通道、双峰轮廓。','检查固定框是否对应目标对象且未混花；冠叶占比不是树冠实例分布。']},
      '方法':{'图像':'8-bit 显示 sRGB；统计在原 PNG，不用缩图或差异图。只解码一次，D65 Y=0.2126R+0.7152G+0.0722B → CIELAB L*。',
       '参照':'美术参考/M2河弯样区_精细建模任务方案_美术执行版.md §6 与 美术参考/M2河弯_美术素材包/验收记录模板.json。',
       'ID图例_RGB8':COL,'ID规则':'RGB 每通道至多 ±1 码，5×5 邻域全部同类且图内，拒绝混色与孤立像素；其他黑类仅代表其他。',
       '固定框':'归一化左上原点，点不翻转，默认横纵半宽各为画幅 1%，可在锚点文件显式写 box。中心必须命中经内缩的目标类且有效像素≥9；固定点不按亮度重选。',
       '判定':'通过仅指该栏有数值门槛的图像检查。组内任一未通过则组未通过，缺锚点或需艺术判断则待测。RGB 差以 0–255 码值计。不从全帧平均差证明某类目标不变。'},
      '各类别可见像素总体分布':dist,'固定区域':rows,'海上回望M1比较':sea,'水影与贴片四态':w,'主石材质三态':stone_result,'树冠遮挡板':c,
      '输入图像清单':src.index,'图版和派生图':files,'相关现场记录':[str(p.relative_to(root)) for p in sorted((root/'数据').glob('*.json')) if p.name!='验收数据.json']}
    dest=out/'数据'/'验收数据.json';dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=dest.parent,delete=False,encoding='utf-8',suffix='.tmp') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n');tmp=Path(f.name)
    tmp.replace(dest);print(f'{dest}\n图版与派生图：{len(files)}；缺失或不可用：{len(missing)}；尺寸不合规：{len(badres)}；未通过项：{fails}；样区总判定：{report["样区总判定"]}')
    return 2 if args.strict_inputs and (missing or badres) else 0


if __name__=='__main__':sys.exit(main())
