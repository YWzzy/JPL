"""有方向的厚涂色面。仅 NumPy，完全本地；在二维环面构图，越界笔画会接到对侧。\n示例：带 NumPy 的 Python 运行本脚本 <空输出目录>。不接受覆盖不同文件。"""
import sys, math, zlib, struct, binascii
from pathlib import Path
import numpy as np

def col(h):return np.array(list(bytes.fromhex(h.strip('#'))),dtype=np.float32)
def write_png(p,a):
    if not np.isfinite(a).all():raise RuntimeError('画布包含无效像素')
    a=np.ascontiguousarray(np.clip(np.rint(a),0,255).astype(np.uint8));h,w,_=a.shape
    def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',binascii.crc32(t+d)&0xffffffff)
    s=a.reshape(h,-1); q=s.copy();q[:,3:]=s[:,3:]-s[:,:-3]; raw=b''.join(b'\1'+row.tobytes() for row in q)
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'sRGB',b'\0')+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'');
    if p.exists() and p.read_bytes()!=data:raise RuntimeError(f'已有不同的文件：{p}')
    if not p.exists():p.write_bytes(data)

def interp(x):return x*x*(3-2*x)
class Sheet:
    def __init__(self,w,h,pal,seed):
        self.w,self.h=w,h;self.r=np.random.default_rng(seed);self.a=np.empty((h,w,3),'f');self.colors=np.array([col(i) for i in pal]);self.x,self.y=np.meshgrid(np.arange(w,dtype='f')/w,np.arange(h,dtype='f')/h);self.a[:]=self.colors[0]
    def field(self,nx,ny):
        x=self.x*nx;y=self.y*ny;ix=x.astype(int);iy=y.astype(int);a=interp(x-ix);b=interp(y-iy);t=self.r.random((ny,nx));return (t[iy%ny,ix%nx]*(1-a)+t[iy%ny,(ix+1)%nx]*a)*(1-b)+(t[(iy+1)%ny,ix%nx]*(1-a)+t[(iy+1)%ny,(ix+1)%nx]*a)*b
    def base(self,a,pal):
        h=self.h;w=self.w;v=np.clip(a,0,.99999)*(len(pal)-1);i=v.astype('i');f=interp(v-i);self.a[:]=self.colors[np.take(pal,i)]*(1-f[...,None])+self.colors[np.take(pal,i+1)]*f[...,None]
    def stroke(self,x,y,l,w,ang,ink,alpha=.8,edge=.12,kind='dagger',curve=.18):
        g=self.r;l=min(l,self.h*.7,self.w*.7);c,s=math.cos(ang),math.sin(ang);hx=int(abs(c)*l*.51+abs(s)*w*(.72+abs(curve))+4);hy=int(abs(s)*l*.51+abs(c)*w*(.72+abs(curve))+4);X=np.arange(-hx,hx+1,dtype='f')[None,:];Y=np.arange(-hy,hy+1,dtype='f')[:,None];u=(X*c+Y*s)/l+.5;t=np.clip(u,0,1);v=(-X*s+Y*c);cur=g.uniform(-curve,curve)*w;v-=cur*np.sin(np.pi*t)*(1.5*t+.15);pr=g.uniform(0,6.28);irreg=1+.04*np.sin(9*t+pr)+.026*np.sin(21*t-pr);n1=g.uniform(.33,.65)
        if kind=='block':foot=np.minimum(np.minimum(t*9,(1-t)*8),1)*(.83+.25*np.sin((t+n1)*4.5))
        elif kind=='shard':foot=np.minimum(t/n1,(1-t)/(1-n1))*(1.10-.21*t)
        elif kind=='leaf':foot=1.6*np.minimum(np.sqrt(t)*1.30,(1-t)**.86)*(.9+.1*t)
        else:foot=np.maximum(0.,np.sin(np.pi*t))**.45*(1.23-.52*t)
        half=w*.50*foot*irreg;blend=np.clip((half-np.abs(v))/max(.72,w*edge)+.47,0,1)*np.clip(np.minimum(t,1-t)*l/max(1,w*edge),0,1);brush=(1-.13*np.clip(np.sin(v*2.4+pr+.15*np.sin(7*t))-.45,0,1)*np.power(t,2.1));mask=(alpha*blend*brush).astype('f')[:,:,None]
        rows=(int(y)+np.arange(-hy,hy+1))%self.h;cols=(int(x)+np.arange(-hx,hx+1))%self.w;ii=np.ix_(rows,cols);patch=self.a[ii];self.a[ii]=patch+(ink-patch)*mask
    def series(self,count,length,width,axis,angsd,ids,opacity,edge,mode,c=.17,local=0):
        g=self.r
        for _ in range(count):
            x=g.integers(self.w);y=g.integers(self.h);ink=self.colors[g.choice(ids)]*(1-local)+self.a[y,x]*local;self.stroke(x,y,g.uniform(*length),g.uniform(*width),axis+g.normal(0,angsd)+(math.pi if g.random()<.5 else 0),ink,g.uniform(*opacity),edge,mode,c)

def meadow():
    s=Sheet(1536,1536,['3A902B','5FA326','58AA3E','74AF30','76B44A'],50214);g=s.r;s.base(np.clip(.73*s.field(4,5)+.27*s.field(9,8),0,.9999),[0,1,2,3,4]);s.series(530,(60,245),(27,78),-.53,.18,[0,1,2,3,4],(.33,.72),.24,'block',.17,.33)
    # 小笔成群、群间节奏不同；不是满幅等距草叶法线。
    for _ in range(650):
        x,y=g.uniform(0,1536,2);theta=g.uniform(-.83,-.31);i=g.integers(5);base=s.a[int(y),int(x)].copy();size=g.uniform(.7,1.43);ink=s.colors[i]*.64+base*.36
        for j in range(g.integers(6,21)):
            a,b=g.normal(0,54*size),g.normal(0,19*size);xx=x+math.cos(theta)*a-math.sin(theta)*b;yy=y+math.sin(theta)*a+math.cos(theta)*b;s.stroke(xx,yy,g.uniform(15,75)*size,g.uniform(4.2,17)*size,theta+g.normal(0,.14),ink*.85+s.colors[g.integers(5)]*.15,g.uniform(.60,.98),.12,'leaf',.22)
    return s.a

def bark():
    s=Sheet(1024,1536,['9FA58C','B3AC91','C3B596','CDC19C','D8C9A0','6A6A50'],3812);g=s.r;s.base(.63*s.field(9,4)+.37*s.field(5,2),[0,1,2,3,4]);s.series(134,(160,575),(31,95),math.pi/2,.105,[0,1,2,3,4],(.53,.92),.09,'block',.30,.1);s.series(310,(70,370),(9,35),math.pi/2,.095,[0,1,2,3,4],(.37,.85),.13,'dagger',.37,.18)
    for _ in range(35):
        x,y=g.uniform(0,1024),g.uniform(0,1536);w=g.uniform(1.8,5.7);l=g.uniform(38,142);ang=math.pi/2+g.normal(0,.095);s.stroke(x,y,l,w,ang,s.colors[5],g.uniform(.38,.69),.16,'shard',.5)
        if g.random()<.41:s.stroke(x+w*1.2,y+l*.08,l*.65,w*.62,ang+.017,s.colors[4],.49,.16,'leaf',.28)
    return s.a

def rock():
    s=Sheet(1536,1536,['D2C8B0','B9B7A6','C5BFAB','DACEB4','8C8672','C8C8B3'],61);g=s.r;s.base(.62*s.field(5,6)+.38*s.field(9,12),[1,2,0,3]);s.series(161,(129,463),(40,158),.08,.25,[0,1,2,3,5],(.38,.80),.19,'block',.14,.10);s.series(310,(51,197),(14,66),-.08,.29,[0,1,2,3,5],(.25,.70),.17,'shard',.13,.20)
    for _ in range(83):
        x,y=g.uniform(0,1536,2);a=g.normal(-.08,.42);l=g.uniform(6,33);s.stroke(x,y,l,g.uniform(1.4,5.),a,s.colors[4],g.uniform(.34,.70),.15,'shard',.16)
        if g.random()<.23:s.stroke(x+.61*l*math.cos(a),y+.60*l*math.sin(a),l*.47,1.7,a+.25,s.colors[4],.49,.15,'shard')
    return s.a

def cliff():
    s=Sheet(1536,1536,['656E7F','7C828B','A4A59D','4B5362','909495','697482','858997'],913);g=s.r;s.base(.63*s.field(6,5)+.37*s.field(12,8),[0,5,1,4,2]);s.series(105,(190,540),(76,208),-1.08,.25,[0,1,2,4,5,6],(.46,.83),.12,'block',.105,.12)
    # 每组岩层有共同走向，但走向由错落的局部面塑造，不沿全图画竖条。
    for _ in range(92):
        x,y=g.uniform(0,1536,2);a=g.choice([-1.25,-1.44,-.82,.69])+g.normal(0,.12);ink=s.colors[g.choice([0,1,2,4,5])];l=g.uniform(105,350);w=g.uniform(27,92)
        for j in range(g.integers(2,5)):
            f=g.uniform(.36,1.1);shift=g.normal(0,33);s.stroke(x+shift*math.sin(a)+g.normal(0,24),y-shift*math.cos(a)+g.normal(0,29),l*f,w*f*g.uniform(.47,1.1),a+g.normal(0,.11),ink,g.uniform(.40,.78),.13,'block' if j%3 else 'shard',.15)
    s.series(39,(31,160),(3,13),-1.02,.59,[3,0],(.36,.75),.10,'shard',.11,.08);return s.a
if __name__=='__main__':
    out=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1];out.mkdir(exist_ok=True,parents=True)
    for k,fn in [('TEX_Ground_Meadow',meadow),('TEX_Bark',bark),('TEX_Rock',rock),('TEX_Cliff',cliff)]:
        a=fn();write_png(out/(k+'.png'),a);print(k,a.shape,flush=True)
