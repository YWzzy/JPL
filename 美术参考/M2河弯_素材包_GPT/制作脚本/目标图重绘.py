"""以三张交付渲染及同机位分类图作画。仅依赖 numpy、OpenImageIO、系统 C 编译器。
运行：/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 目标图重绘.py
可在命令末尾指定一个或多个机位。默认不产生任何中间图。输出为 8 位 RGB、标准 sRGB PNG。
"""
from pathlib import Path
import ctypes as ct, math, os, shutil, struct, subprocess, sys, tempfile, zlib
import numpy as np
import OpenImageIO as oi

PACK=Path(__file__).resolve().parents[1]; PROJECT=PACK.parents[1]
SRC=PROJECT/'场景/风过青湾/预览/M2_交付'
NAMES=('BankDetail','BankReverse','TexStone')
W,H=1600,900
X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'))
MASKRGB=np.array([[0,0,0],[240,80,60],[65,200,75],[185,65,200],[180,115,35],[120,135,165],[55,130,230],[215,180,70]],dtype='i')
# 笔上有分股、侧锋、弯曲和带色，不在全画布撒噪声。笔形：排笔、叶、草、岩面、水平拉笔。
C=r'''
#include <stdint.h>
#include <math.h>
#include <stdlib.h>
static float clip(float a,float l,float h){return fminf(h,fmaxf(a,l));}
void mark(float* img,const unsigned char* lab,int W,int H,unsigned allowed,int form,float x,float y,float len,float wid,float an,float bend,float rr,float gg,float bb,float opacity,float seed){
 if(len<.3f || wid<.28f || opacity<=0)return;
 float dx=cosf(an),dy=sinf(an),ex=.5f*len,ey=.5f*wid;
 float rx=fabsf(dx)*ex+fabsf(dy)*(ey+fabsf(bend)) + 3, ry=fabsf(dy)*ex+fabsf(dx)*(ey+fabsf(bend)) + 3;
 int left=fmaxf(0,floorf(x-rx)),right=fminf(W-1,ceilf(x+rx)),top=fmaxf(0,floorf(y-ry)),bot=fminf(H-1,ceilf(y+ry));
 float phase=seed*6.28318f, ash=sinf(phase*9.27f), split=0.12f*sinf(phase*13);
 for(int j=top;j<=bot;j++)for(int i=left;i<=right;i++){
  int o=j*W+i;if(!(allowed & (1u<<lab[o])))continue;
  float a=(i-x)*dx+(j-y)*dy,b=-(i-x)*dy+(j-y)*dx;
  float u=a/ex;if(fabsf(u)>1.12f)continue;
  b-=bend*(1-u*u); float v=b/ey, av=fabsf(v);
  float tip=clip(1-u*u,0,1), shaft, caps;
  if(form==2){ // 一笔从较宽的根部收向尖端。
   shaft=powf(clip((1-u)*.5f,0,1),.73f)*1.55f*(.9f+.1f*ash*u); caps=(1-fabsf(u))*ex;
  }else if(form==1){shaft=powf(tip,.74f)*(.98f+split*u);caps=(1-fabsf(u))*ex;
  }else if(form==3){shaft=clip((1.15f-fabsf(u+split))*(2.0f+ash*.50f),0,1.02f);caps=(1-fabsf(u+v*.06f*ash))*ex;
  }else{shaft=powf(tip,form==4?.48f:.29f)*(.97f+.08f*ash*u);caps=(1-fabsf(u+.035f*v*ash))*ex;}
  shaft*=1+.060f*sinf(6*u+phase)+.045f*sinf(12*u-phase*2)+.027f*sinf(21*u+phase);
  float dist=fminf(caps,(shaft-av)*ey),al=clip(dist+.55f,0,1)*opacity;if(al<=0)continue;
  float br=sinf(v*11.3f+phase+u*.69f)+.53f*sinf(v*24.4f-phase*.8f+u*1.19f);
  if(form!=1&&form!=2&&av>.77f && br>.85f) al*=.58f;
  float load=br*(form==2?1.3f:1.65f) + (form==1?2.75f:1.6f)*(-v) + .90f*u*ash;
  float *p=img+o*3;p[0]+=(rr+load-p[0])*al;p[1]+=(gg+.85f*load-p[1])*al;p[2]+=(bb+.52f*load-p[2])*al;
 }
}
'''
_tmp=tempfile.TemporaryDirectory(); libsrc=Path(_tmp.name)/'brush.c';libsrc.write_text(C)
lib=libsrc.with_suffix('.dylib' if sys.platform=='darwin' else '.so');subprocess.run([os.environ.get('CC','cc'),'-O3','-ffast-math','-shared','-fPIC',str(libsrc),'-o',str(lib),'-lm'],check=True)
mark=ct.CDLL(str(lib)).mark;mark.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_uint,ct.c_int]+[ct.c_float]*11;mark.restype=None

def read(p):
 f=oi.ImageInput.open(str(p));assert f,str(p);a=f.read_image(format=oi.UINT8)[...,:3].copy();f.close();assert a.shape==(H,W,3);return a

def dump(p,a):
 def chunk(s,b):return struct.pack('>I',len(b))+s+b+struct.pack('>I',zlib.crc32(s+b)&0xffffffff)
 # 明确写 sRGB chunk；不依赖不同 OIIO 版本的颜色元数据映射。
 raw=np.pad(np.uint8(np.clip(a+.5,0,255)).reshape(H,W*3),((0,0),(1,0))).tobytes()
 p.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))+chunk(b'sRGB',b'\0')+chunk(b'IDAT',zlib.compress(raw,8))+chunk(b'IEND',b''))

def box(a,r,ry=None):
 if ry is None:ry=r
 if r==ry==0:return a
 a=np.asarray(a,dtype='f');p=np.pad(a,((ry,ry),(r,r))+((0,0),)*(a.ndim-2),'edge');p=np.cumsum(p,0,dtype='d');p=np.concatenate((np.zeros_like(p[:1]),p),axis=0);p=p[2*ry+1:]-p[:-2*ry-1];p=np.cumsum(p,1,dtype='d');p=np.concatenate((np.zeros_like(p[:,:1]),p),axis=1);return ((p[:,2*r+1:]-p[:,:-2*r-1])/((2*r+1)*(2*ry+1))).astype('f')

def normblur(a,m,r,ry=None):
 m=m.astype('f');q=box(m,r,ry);return box(a*m,r,ry)/np.maximum(q,1.e-7)

def curve(v,knots,pal):
 return np.stack([np.interp(v,knots,np.array(pal)[:,i]) for i in range(3)],axis=-1).astype('f')

def ramp(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)

def graded(x,step,strength=.65):return x*(1-strength)+strength*(np.floor(x/step)+ramp((x%step/step-.32)/.36))*step

def field(rng,step):
 a=rng.normal(0,1,(H//step+3,W//step+3)).astype('f');i=(X/step).astype('i');j=(Y/step).astype('i');u=ramp(X/step-i);v=ramp(Y/step-j);return (1-u)*((1-v)*a[j,i]+v*a[j+1,i])+u*((1-v)*a[j,i+1]+v*a[j+1,i+1])

class Painting:
 def __init__(self,name):
  self.name=name;self.rng=np.random.default_rng(41265+NAMES.index(name)*1003);a=read(SRC/'02_成图'/('改后_'+name+'.png')).astype('f');self.src=a
  mask=read(SRC/'03_诊断'/('分类_'+name+'.png')).astype('f');lab=np.zeros((H,W),'B');best=np.full((H,W),1e8,'f')
  for i,c in enumerate(MASKRGB):
   d=np.sum((mask-c)**2,axis=2);use=d<best;lab[use]=i;best[use]=d[use]
  lum=a@np.array([.25,.63,.12],dtype='f');self.lum=lum;R,G,B=a.transpose(2,0,1);geo=lab.copy();self.geo=geo
  # 精确保留原机位分类，地形内只分离青灰山脊，背景内只分离原有云。
  if name=='BankDetail':
   mt=(lab==1)&(Y<.463*H)&(G-B<44)&((R-G>-28)|(B>G+1));lab[mt]=8
   self.rockblend=np.clip((G-B-7)/43,0,1)*.67*np.clip((Y/H-.20)/.14,0,1)
   sky=(lab==0);cloud=sky & ((R-G)>-53);lab[cloud]=9
  if name=='BankReverse':
   sky=lab==0;skyref=np.array([np.percentile(R[y,sky[y]],5) if sky[y].sum()>8 else 190 for y in range(H)])
   # 亮天际与云的区别由同行天色决定，不把海天线画成云底。
   lab[sky&(R>skyref[:,None]+17)&(R-G>-49)]=9
  # 避免分类边反锯齿产生错误岩点/树干伪影，尤其不把花茎误判为另棵树。
  if name=='TexStone':lab[np.isin(lab,[0,3,4,8,9])]=2
  g=(geo==2)|(geo==1)|(geo==7);petal=((R>168)&(B>149)&(R>G-15)&(B>G-40))|((R>G+6)&(B>G-13)&(R>B-12));flower=g&petal&(Y>(.60*H if name!='TexStone' else 0));lab[flower]=10
  if name=='BankDetail':
   # 双峰间原有水/雪亮部使用原图色相保留，不造新水路。
   lab[(lab==1)&(B>G-8)&(R>178)&(Y<.45*H)]=8
   lab[(lab==6)&(Y<.46*H)]=11  # 原分类水体中，远瀑与主河之间有整段无水的地面。
  self.lab=np.ascontiguousarray(lab);self.ns=field(self.rng,91);self.nd=field(self.rng,36);self.nf=field(self.rng,20);self.sw=field(self.rng,163)
  self.img=np.empty_like(a);self.ref=np.empty_like(a);self.ang=np.zeros((H,W),'f');self.tone=np.zeros_like(lum);self.cache={};self.terrain_mask=np.isin(lab,[1,2,7]);self.blockin();self.ref[:]=self.img;self.p=self.img.ctypes.data;self.l=self.lab.ctypes.data
 def put(self,i,c,ang=0,lv=None):
  m=self.lab==i;self.img[m]=np.asarray(c,dtype='f')[m];self.ang[m]=np.broadcast_to(ang,(H,W))[m];self.tone[m]=self.lum[m] if lv is None else lv[m]
 def blockin(self):
  a=self.src;L=self.lum;R,G,B=a.transpose(2,0,1);lab=self.lab;ns,nd,sw=self.ns,self.nd,self.sw;near=self.name=='TexStone';detail=self.name=='BankDetail'
  if np.any(lab==0):
   ty=(Y/H);top=(50,141,192) if detail else (91,167,203);bot=(123,195,222) if detail else (214,228,228);t=np.clip(ty/(.38 if detail else .375),0,1)**1.12
   sky=np.array(top)+(np.array(bot)-top)*t[...,None];self.put(0,sky+(.95*sw+.45*ns)[...,None],-.03+.08*sw)
  for i,mask in [(1,self.terrain_mask),(2,self.terrain_mask),(7,self.terrain_mask),(3,lab==3),(4,lab==4),(5,lab==5),(6,lab==6),(8,lab==8),(9,lab==9),(10,lab==10),(11,lab==11)]:
   if not (lab==i).any():continue
   if i in (1,2,7):
    if 'ground' not in self.cache:
     broad=normblur(L,mask,27 if near else 22,17 if near else 12);mid=normblur(L,mask,7,5);grad=box(broad,4);gy,gx=np.gradient(grad);slope=np.arctan(np.clip(-gx/(np.maximum(abs(gy),.30)*np.sign(gy+.000001)),-.38,.38));self.cache['ground']=(broad,mid,slope)
    broad,mid,slope=self.cache['ground']; lv=broad*.80+mid*.20+3.7*ns+1.8*nd
    if i==2:lv=lv*.43+L*.57+1.2
    if i==7:lv=lv*.59+normblur(L,lab==7,8)*.41
    if near: lv += 3.8*sw
    val=graded(lv,12,.45);c=curve(val,[53,76,95,107,119,133,148,163,185],[(39,67,60),(49,87,64),(62,107,64),(76,124,65),(87,140,61),(100,157,59),(119,172,64),(139,184,74),(164,196,90)])
    if i==7:
     mix=ramp((R-B-5)/40)*.58+.13;c=c*(1-mix[...,None])+curve(val,[56,93,116,145,180],[(61,76,60),(97,103,69),(132,132,81),(160,150,94),(186,164,104)])*mix[...,None]
    if i==1 and not near:
     # 远近以地平线与前景位置分组，让草坡后退。
     distant=np.clip((.58-Y/H)/.25,0,1)*.23;c=c*(1-distant[...,None])+np.array([137,169,112])*distant[...,None]
    angle=slope*.56-.17+.105*sw+.11*ns
   elif i==3:
    broad=normblur(L,mask,11);mid=normblur(L,mask,3);lv=.48*mid+.36*broad+.16*L+ns*4+nd*3;c=curve(graded(lv,13,.65),[49,59,68,85,105,130,155,179],[(42,62,54),(48,69,53),(58,81,56),(69,94,60),(88,115,68),(107,138,75),(148,170,91),(185,198,110)]);angle=-.55+.48*nd
   elif i==4:
    lv=.48*normblur(L,mask,5)+.52*L;c=curve(graded(lv,14,.66),[72,92,108,126,145,167,195],[(71,83,66),(82,96,75),(99,112,85),(131,131,90),(165,152,104),(192,171,123),(220,193,144)]);angle=-1.51+.10*ns
   elif i==5:
    lv=.55*normblur(L,mask,6)+.45*normblur(L,mask,2)+1.5*ns;c=curve(graded(lv,16,.82),[69,94,111,126,149,170,189,206,225],[(65,82,78),(79,99,94),(92,112,104),(110,126,113),(143,144,118),(170,157,121),(194,173,132),(220,198,155),(237,220,183)]);angle=np.where(lv>158,-.51,1.21)+.15*ns
   elif i==6:
    # 光带只作大色域，另用断续的水平侧锋重建水纹，不照描宽镜面条。
    local=normblur(L,mask,19,7);wide=normblur(np.minimum(L,164),mask,39,16);lv=.68*wide+.24*local+.08*np.minimum(L,165)+ns*1.4
    c=curve(lv,[65,89,101,117,134,147,157,181,202],[(44,90,82),(54,106,90),(59,121,104),(66,139,132),(73,154,167),(84,165,192),(100,177,200),(136,195,207),(168,211,217)]);
    # 反打远处海面单独保留水平色带，不把深蓝大海调成河岸绿色。
    if self.name=='BankReverse':
     far=(Y/H<.438)&(B>R+26);mc=curve(local,[64,93,115,140,162,190],[(67,112,132),(72,122,147),(84,138,161),(112,158,177),(138,179,190),(164,199,205)]);c[far]=mc[far]
    angle=.008+.008*sw
   elif i==8:
    lv=.54*normblur(L,mask,5)+.46*L;c=curve(graded(lv,15,.8),[73,101,126,148,169,189,209,230],[(79,99,105),(98,116,122),(119,134,139),(142,149,149),(165,167,157),(190,190,174),(213,211,188),(233,231,213)]);f=self.rockblend[...,None];foot=curve(lv,[68,115,145,170,200],[(65,98,80),(83,118,87),(113,140,93),(138,154,112),(156,167,125)]);c=c*(1-f)+foot*f;angle=np.where(R-B>16,-.91,1.02)+.16*ns
   elif i==9:
    lv=.67*normblur(L,mask,13,8)+.33*normblur(L,mask,4)+1.4*ns;c=curve(graded(lv,11,.72),[137,163,181,196,208,221,235,248],[(142,173,190),(159,186,199),(178,201,209),(197,214,218),(214,225,222),(229,234,225),(243,244,231),(250,248,234)]);angle=-.12+.37*ns
   elif i==11:
    lv=.64*L+.36*normblur(L,mask,2);c=curve(lv,[67,100,125,152,177,202,223],[(110,146,155),(147,177,182),(173,197,195),(195,214,208),(213,226,218),(229,236,224),(240,243,232)]);angle=1.48+.16*ns
   else:
    lv=L;c=a*.88+np.array([234,211,196])*.12;angle=-.18+.56*ns
   self.put(i,c,angle,lv)
 def stroke(self,bits,kind,x,y,ll,ww,ang,bend,col,alpha,phase):
  mark(self.p,self.l,W,H,bits,kind,x,y,ll,ww,ang,bend,*col,alpha,phase)
 def unif(self,a,b):return self.rng.uniform(a,b)
 def pts(self,m,n):
  ix=np.flatnonzero(m);return np.divmod(self.rng.choice(ix,size=max(0,int(n))),W) if ix.size else ([],[])
 def layers(self):
  # 画幅中的每个大面均经独立落笔。长/宽为实际画布像素；笔数依据该材质面积计算。
  reg={0:[(119,26,.94,.33,0),(62,12,.42,.24,0)],1:[(65,25,2.8,.88,0),(34,10,1.05,.74,0)],2:[(43,18,2.15,.93,0),(29,9,1.12,.83,0)],7:[(39,16,1.95,.87,0),(22,7,.82,.83,0)],3:[(36,21,2.5,.91,0),(19,11,1.40,.9,1)],4:[(30,7,1.1,.78,0)],5:[(34,15,2.5,.91,3),(21,8,1.05,.80,3)],6:[(131,20,1.65,.66,0),(71,7,.59,.65,4)],8:[(30,13,2.8,.90,3),(17,6,1.12,.85,3)],9:[(59,28,2.55,.86,0),(32,13,1.24,.74,0)],10:[(7,3,1,.78,1)],11:[(12,3,2,.83,0),(6,1.3,.8,.8,0)]}
  for i,params in reg.items():
   m=self.lab==i;area=m.sum();
   if not area:continue
   bit=1<<i
   for scale,(ll,ww,k,opa,form) in enumerate(params):
    ys,xs=self.pts(m,area/(ll*ww)*k);z=self.rng.random((len(xs),7));
    for y,x,v in zip(ys,xs,z):
     d=.6+v[0]*.87;n=(v[1]-.5)*2;ang=self.ang[y,x]+n*{0:.055,1:.13,2:.23,3:.65,4:.15,5:.20,6:.020,7:.26,8:.24,9:.38,10:.3,11:.20}[i];leng=ll*d;wid=ww*(.63+.73*v[2]);shift=(v[3]-.5)*{0:3.2,1:11,2:14,3:13,4:9,5:12,6:5,7:10,8:15,9:6,10:8,11:16}[i]
     c=self.ref[y,x]+np.array([1.13,1,.60])*shift+np.array([2,-.5,-1.6])*(v[4]-.5);self.stroke(bit,form,x,y,leng,wid,ang,wid*(v[5]-.5)*.35,c,opa,v[6])
 def grass(self):
  near=self.name=='TexStone';m=self.terrain_mask;cov=box((self.lab==2).astype('f'),16,11);rng=self.rng
  # 成团安排的草叶。远坡留白，前景风向统一；只有草/地面分类才能收笔。
  rate=np.where(cov>.30,.78,np.where(cov>.065,.23,.06));rate*=np.clip(.55+self.sw*.40+self.ns*.26,.07,1.2)
  if not near:rate*=np.clip((Y/H-.30)/.41,.07,1)*.95
  ys,xs=self.pts(m,m.sum()/(420 if near else 365));bits=(1<<1)|(1<<2)|(1<<7)
  for y,x in zip(ys,xs):
   if rng.random()>rate[y,x]:continue
   mid=self.ref[y,x];dist=(.72+.63*y/H) if near else np.clip((y/H-.30)*1.24,.14,.96);sz=self.unif(13,30)*dist*(1.20 if near else 1.0);theta=-.98+.29*self.ns[y,x]+self.unif(-.23,.25);swing=self.unif(.10,.38);sgn=self.nd[y,x];bits2=bits
   # 根据同带坡色变化调和根、叶腹及少量受光尖，不为每一株加醒目的轮廓。
   n=int(rng.integers(3,9));base=mid*np.array([.77,.80,.83])+np.array([0,1,3]);light=mid+np.array([28,23,3])*(.66+max(0,sgn)*.32);high=rng.random()>.49
   for j in range(n):
    q=j/(n-1);bx=x+(q-.5)*sz*.99+self.unif(-2,2);by=y+self.unif(-2,2)*dist;an=theta+(q-.5)*.99+self.unif(-.18,.18);ll=sz*self.unif(.53,1.55);wid=max(.8,ll*self.unif(.075,.24));col=base if j%3==0 else (light if high and j%3==1 else mid+np.array([6,5,-1]));self.stroke(bits2,2,bx+math.cos(an)*ll*.5,by+math.sin(an)*ll*.5,ll,wid,an,-ll*swing*.31,col,self.unif(.77,.96),rng.random())
  # 远坡用扁侧锋叠出不连续的横向草色，避免像等宽的绒毯。
  if not near:
   far=(self.lab==1)&(Y<.65*H);ys,xs=self.pts(far,far.sum()/1460)
   for y,x in zip(ys,xs):
    if self.ns[y,x]+self.nd[y,x] < -.2:continue
    ll=self.unif(5,18);col=self.ref[y,x]+np.array([9,8,-1])*self.unif(.45,1.1);self.stroke(1<<1,0,x,y,ll,ll*self.unif(.16,.32),self.ang[y,x]+self.unif(-.15,.15),.20,col,.78,rng.random())
 def foliage(self):
  m=self.lab==3
  if not m.any():return
  density=box(m.astype('f'),15,12);light=normblur(self.lum,m,9);ys,xs=self.pts(m,m.sum()/159);rng=self.rng
  for y,x in zip(ys,xs):
   rim=1-density[y,x];lv=light[y,x];k=.24+.30*rim+np.clip((lv-62)/70,0,.9)*.75+.26*max(0,self.ns[y,x]);
   if rng.random()>k:continue
   # 几笔同组的小叶，内侧冷，透光孔周围暖；不重新盖住分类中的孔。
   n=int(rng.integers(3,11));angle=self.unif(-.72,-.16)+self.ns[y,x]*.35;s=self.unif(3.2,8.3);fac=np.clip((lv-58)/82+rim*.65+.12*self.nd[y,x],0,1)
   c=(1-fac)*np.array([64,90,60])+fac*np.array([179,196,106]);c=c*.74+self.ref[y,x]*.26
   for j in range(n):
    bx=x+self.unif(-s*1.5,s*1.5);by=y+self.unif(-s,s);ll=s*self.unif(.75,1.76);an=angle+self.unif(-.68,.66);v=self.unif(-6,8)+(8 if j<2 and fac>.49 else 0);self.stroke(1<<3,1,bx,by,ll,ll*self.unif(.35,.58),an,ll*self.unif(-.065,.10),c+np.array([1.28,1,.57])*v,self.unif(.83,.99),rng.random())
 def stone(self):
  m=self.lab==5
  if not m.any():return
  # 在青灰石面和暖受光面内提几笔断面、暗湿线及窄亮的石棱；不用描边围一圈。
  rng=self.rng;frac=box(m.astype('f'),8);ys,xs=self.pts(m,m.sum()/228)
  for y,x in zip(ys,xs):
   v=self.tone[y,x];q=self.ns[y,x]+.55*self.nd[y,x]
   if q<-.50 and v>177:continue
   sz=self.unif(4,21);an=self.ang[y,x]+self.unif(-.35,.38);base=self.ref[y,x];d=self.unif(-14,16)
   if frac[y,x]<.82 and v<130:d-=7
   self.stroke(1<<5,3,x,y,sz,sz*self.unif(.11,.44),an,sz*.015,base+np.array([1.0,.89,.71])*d,.86,rng.random())
 def water(self):
  m=self.lab==6
  if not m.any():return
  rng=self.rng;wet=box(m.astype('f'),16,5);ys,xs=self.pts(m,m.sum()/2800);detail=self.name=='BankDetail';near=self.name=='TexStone'
  for y,x in zip(ys,xs):
   depth=np.clip((y/H-.34)*1.7,.10,1);q=self.ns[y,x]+self.nd[y,x]*.65;edge=1-wet[y,x];v=self.lum[y,x];ref=self.ref[y,x]
   if q<(.07 if detail else .28) and v<179:continue
   n=int(rng.integers(1,4));ll=self.unif(13,73)*(.42+.74*depth);bright=(v>172 or (q>.80 and rng.random()>.81));offset=np.array([38,28,17]) if bright else np.array([10,12,8]);c=ref+offset*self.unif(.58,1.22);ty=0
   for j in range(n):
    ln=ll*self.unif(.38,1.31);bx=x+self.unif(-ll*.65,ll*.65);by=y+ty;self.stroke(1<<6,4,bx,by,ln,self.unif(.85,3.15)*(.78+.45*depth),self.unif(-.019,.020),self.unif(-.40,.51),c,self.unif(.61,.91),rng.random());ty+=self.unif(2,6.2)
 def cloud(self):
  m=self.lab==9
  if not m.any():return
  rng=self.rng;ys,xs=self.pts(m,m.sum()/790);light=normblur(self.lum,m,12)
  for y,x in zip(ys,xs):
   v=light[y,x];diff=self.lum[y,x]-v
   if abs(diff)<2.7 and self.ns[y,x]<.4:continue
   if v<188:continue
   ll=self.unif(12,39);ang=self.ang[y,x]+self.unif(-.35,.30);cc=self.ref[y,x]+np.array([1.14,1,.70])*(self.unif(2,10) if diff>0 else self.unif(-7,1));self.stroke(1<<9,0,x,y,ll,ll*self.unif(.23,.55),ang,ll*self.unif(-.12,.09),cc,.80,rng.random())
 def finish(self):
  self.layers();self.grass();self.foliage();self.stone();self.cloud();self.water();return self.img

if __name__=='__main__':
 for name in sys.argv[1:] or NAMES:
  if name not in NAMES:raise SystemExit('未知机位：'+name)
  art=Painting(name);pic=art.finish();out=PACK/('TARGET_'+name+'.png');dump(out,pic);print(out,flush=True);del art,pic
