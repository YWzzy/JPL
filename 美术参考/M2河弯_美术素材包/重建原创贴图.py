"""重建 M2 原创笔触 PNG。使用带 NumPy 的 Python，显式传入输出目录；同名不同内容会停止，不读参考图或 .blend。"""
from pathlib import Path
import sys, math, zlib, struct, binascii, hashlib, json
import numpy as np
if len(sys.argv)!=2: raise SystemExit('用法：python 重建原创贴图.py <新的素材输出目录>')
bundled=Path(sys.argv[1]).expanduser().resolve()
out=bundled/'可用贴图'; out.mkdir(exist_ok=True,parents=True)
def safe(p,data):
    if p.exists():
        if p.read_bytes()!=data: raise RuntimeError(f'已有不同内容：{p}')
    else: p.write_bytes(data)
def png(a,role):
    a=np.ascontiguousarray(a,dtype=np.uint8);h,w=a.shape[:2];rgb=a.ndim==3
    def ch(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',binascii.crc32(k+d)&0xffffffff)
    s=a.reshape(h,-1); filtered=s.copy();step=3 if rgb else 1; filtered[:,step:]=s[:,step:]-s[:,:-step]; raw=b''.join(b'\1'+r.tobytes() for r in filtered)
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2 if rgb else 0,0,0,0))+(ch(b'sRGB',b'\0') if role=='sRGB' else b'')+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b'')
def rgb(s):return np.array(list(bytes.fromhex(s.lstrip('#'))),dtype='f')
def soften(a,n=2):
    for _ in range(n):
        for axis in [0,1]: a=(np.roll(a,1,axis)+2*a+np.roll(a,-1,axis))*.25
    return a
files=[]
def emit(name,a,role,usage,span,axis,tiling):
    a=np.uint8(np.clip(a,0,255).round()); b=png(a,role); p=out/(name+'.png');safe(p,b)
    files.append(dict(file='可用贴图/'+p.name,usage=usage,load=role,sample_channel='RGB' if a.ndim==3 else 'R',dimensions=[a.shape[1],a.shape[0]],physical_tile_m=span,orientation=axis,tiling=tiling,sha256=hashlib.sha256(b).hexdigest()))
# 每层：(笔数、长宽范围 m、方向抖动弧度、最低/最高不透明度、湿边或软边比例、颜色档位)。
recipes={
 'Bark':((512,1024),(1.6,3.2),557,math.pi/2,'C3B596',[(27,(.85,1.42),(.22,.39),.07,(.43,.69),.16,['CBBFA0','B8AE95','B5B39C','D1C4A6']),(49,(.58,1.34),(.075,.19),.10,(.5,.89),.08,['C1B391','B4AC93','CBBFA2','B8B8A3','CDBDA0']),(54,(.2,.63),(.035,.085),.13,(.44,.78),.12,['B5AA8B','C6B797','C7BEA5','BBBBA5']),(7,(.19,.54),(.008,.015),.1,(.56,.76),.14,['867E69','928670']),(4,(.18,.52),(.009,.02),.12,(.47,.72),.14,['DDD0AF','D5C8A9'])]),
 'Rock':((768,768),(1.2,1.2),229,0,'D2C8B0',[(18,(.35,.74),(.17,.29),.16,(.47,.78),.25,['C7C4AD','D8CEB5','CDC3AB','D7CBB0']),(24,(.26,.62),(.08,.17),.24,(.45,.82),.18,['DBCDB0','CDC0A8','D1CFBC','C8BEA6','DBCFB7']),(11,(.09,.25),(.03,.075),.32,(.45,.70),.22,['C3BDA9','D6CBB4','C8C6B3']),(4,(.028,.056),(.011,.026),.38,(.33,.61),.2,['A99E87','ACA28A'])]),
 'Soil':((2048,1024),(4.,2.),883,0,'8A8358',[(42,(.55,1.14),(.11,.26),.065,(.44,.75),.18,['92895D','7C7D56','89835C','96895D']),(80,(.27,.82),(.05,.13),.13,(.42,.80),.12,['8E8454','777954','8C8B63','93895D','8C8156']),(65,(.12,.43),(.024,.074),.17,(.46,.72),.14,['7D7750','89845C','969067','85835D']),(17,(.13,.36),(.008,.017),.19,(.45,.69),.16,['A99E70','A89E76','6F7153']),(22,(.016,.055),(.012,.027),.42,(.42,.66),.23,['9D9677','8B8B74','74745C'])])}
words={'Bark':('树皮，无定向投光','U 绕干、V 沿主干或各自主枝'),'Rock':('岸石，中性固有色','U 沿石材长轴（或等效物体空间三向投影）'),'Soil':('岸土，不含水线黑带','U 顺岸、V 沿岸坎截面')}
for name,(size,span,seed,axis,base,layers) in recipes.items():
    w,h=size; px=w/span[0]; rng=np.random.default_rng(seed); col=np.zeros((h,w,3),'f')+rgb(base);br=np.full((h,w),.5,'f')
    for count,lr,wr,jit,ar,soft,pal in layers:
        for _ in range(count):
            length=rng.uniform(*lr)*px; width=rng.uniform(*wr)*px; ang=axis+rng.normal(0,jit)+(math.pi if rng.random()<.5 else 0.); c,s=math.cos(ang),math.sin(ang); bend=rng.uniform(-.24,.24)*width; oh=int(abs(c)*length*.52+abs(s)*width*.85+4); ov=int(abs(s)*length*.52+abs(c)*width*.85+4);x=np.arange(-oh,oh+1);y=np.arange(-ov,ov+1); X=x[None,:];Y=y[:,None]; a=(X*c+Y*s)/length+.5;t=np.clip(a,0,1);v=-X*s+Y*c-bend*np.sin(t*2*math.pi+ .3)*(np.sin(np.pi*t)); envelope=(np.sin(np.pi*t)**.55)*(.98-.33*t); irregular=.94+.06*np.sin(13*t+rng.uniform(0,6))+.035*np.sin(29*t); half=.5*width*envelope*irregular; edge=max(1,soft*width); m=np.clip((half-abs(v))/edge+.5,0,1)*((a>0)&(a<1));m*=np.clip(envelope*width/max(2,edge),0,1);m*=rng.uniform(*ar); m=m.astype('f'); idx=np.ix_((rng.integers(h)+y)%h,(rng.integers(w)+x)%w); tone=rgb(pal[rng.integers(len(pal))]);col[idx]+=(tone-col[idx])*m[:,:,None];val=rng.uniform(.12,.88);br[idx]+=(val-br[idx])*m
    emit('TEX_Veg_'+name+'_col',col,'sRGB',words[name][0],span,words[name][1],'U、V 可平铺'); emit('TEX_Veg_'+name+'_brk',soften(br,3)*255,'Non-Color','同步笔触明暗分界；0.5 中性，非投影、非高度图',span,words[name][1],'U、V 可平铺')
# 水边不是影子贴花。v=0 靠岸（Blender 下边），v=1 河心（PNG 上边）。
w=h=512; xx=(np.arange(w)+.5)/w;vv=1-(np.arange(h)+.5)/h;rng=np.random.default_rng(7301)
width=.19+.13*(.5+.5*np.cos(2*np.pi*xx*2+.4))+.045*np.sin(2*np.pi*xx*5+1.3); comb=np.zeros(w); amp=np.ones(w)*.28
for k in range(27):
    ctr=rng.random(); delta=((xx-ctr+.5)%1)-.5; g=np.exp(-.5*(delta/rng.uniform(.008,.026))**2);comb+=g*rng.uniform(.06,.21);amp+=g*rng.uniform(.07,.25)
lim=np.clip(width+comb,.06,.79); u=np.clip(1-vv[:,None]/lim[None,:],0,1); me=u**2*(3-2*u);m=np.clip(me*amp,.0,.95);m[0,:]=0;m[-1,:]=np.clip(amp,0,.95)
emit('TEX_Veg_WaterEdge',m*255,'Non-Color','R 为覆盖权重，白=影响强、黑=无影响；材质另控总强度',(4.,4.),'U 沿岸、V=0 靠岸→V=1 向水；PNG 上缘为水端','仅 U 周期；V 不重复')
meta=dict(version='M2-art-inputs-v1',provenance='本项目原创固定种子的方向性笔触；未将参考图像素用作纹理',unit='m',display_transform='Blender Standard / display sRGB',input_status='技术试做素材，不等于 M2 成品',files=files)
safe(bundled/'素材清单.json',(json.dumps(meta,ensure_ascii=False,indent=2)+'\n').encode());print('生成或核对 7 PNG',out)
