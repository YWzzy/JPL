"""花、积云和俯视苔藓的本地绘制。运行：Blender 自带 Python 花云苔.py。
所有几何、笔触、颜色和透明度在此生成；不读取图像。输出为带 sRGB 块的非预乘 RGBA PNG。
"""
from pathlib import Path
import math, zlib, struct, argparse
import numpy as np

OUT = Path(__file__).resolve().parent.parent
F = np.float32
TAU = math.tau

def rgb(s):
    return np.asarray(tuple(bytes.fromhex(s)), dtype=F)

def mix(a,b,t): return a*(1-t)+b*t

def tone(a,k): return np.clip(a+k,0,255)

def curve(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def chunk(f,t,s):
    f.write(struct.pack('>I',len(s))+t+s+struct.pack('>I',zlib.crc32(t+s)&0xffffffff))

def png(path,pix):
    h,w,n=pix.shape
    with open(path,'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n'); chunk(f,b'IHDR',struct.pack('>IIBBBBB',w,h,8,6 if n==4 else 2,0,0,0)); chunk(f,b'sRGB',b'\0')
        # Sub 行过滤，在普通 PNG 阅读器里解码为原始 straight RGB。
        sub=pix.copy(); sub[:,1:]-=pix[:,:-1]
        rows=b''.join(b'\x01'+row.tobytes() for row in sub)
        chunk(f,b'IDAT',zlib.compress(rows,6)); chunk(f,b'IEND',b'')

class Surface:
    def __init__(self,w,h,seed):
        self.w,self.h=w,h
        self.r=np.random.default_rng(seed)
        self.a=np.zeros((h,w,4),F)
        self.clip=None
    def layer(self,box,col,alpha):
        x1,y1,x2,y2=box; sub=self.a[y1:y2,x1:x2]
        if self.clip is not None: alpha=alpha*self.clip[y1:y2,x1:x2]
        al=np.clip(alpha,0,1)[...,None]
        sub[:,:,:3]*=1-al; sub[:,:,:3]+=col*al; sub[:,:,3:]=al+sub[:,:,3:]*(1-al)
    def field(self,col,alpha): self.layer((0,0,self.w,self.h),col,alpha)
    def savecell(self):
        a=self.a[:,:,3]; q=np.rint(np.clip(a,0,1)*255).astype(np.uint8)
        p=np.rint(np.clip(self.a[:,:,:3]/np.maximum(a[:,:,None],1e-8),0,255)).astype(np.uint8)
        p[q==0]=0; img=np.dstack((p,q)); ys,xs=np.nonzero(q); xx=(self.w-1-xs.max()-xs.min())//2; yy=(self.h-1-ys.max()-ys.min())//2
        return np.roll(img,(yy,xx),(0,1))
    def brush(self,p,q,width,col,*,shape='dab',bend=0,alpha=1,rough=.09,paint=.6,soft=.78,slant=0):
        """一笔为具有弯曲中轴、偏锋及分叉刷毛的色块；width 是最大半宽。"""
        x0,y0=p; x1,y1=q; dx=x1-x0; dy=y1-y0; L=math.hypot(dx,dy)
        if L<.3 or width<.25: return
        dx/=L; dy/=L; pad=width*1.45+abs(bend)+soft+3
        xa=max(0,math.floor(min(x0,x1)-pad)); xb=min(self.w,math.ceil(max(x0,x1)+pad)); ya=max(0,math.floor(min(y0,y1)-pad)); yb=min(self.h,math.ceil(max(y0,y1)+pad))
        if xa>=xb or ya>=yb: return
        Y,X=np.ogrid[ya:yb,xa:xb]; X=X.astype(F)+.5-x0;Y=Y.astype(F)+.5-y0
        v=(-X*dy+Y*dx); t=(X*dx+Y*dy-v*slant)/L; u=np.clip(t,0,1)
        v=v-bend*(4*u*(1-u)); ph=self.r.uniform(0,TAU,4)
        # 根、腹和落笔端宽度不同。较阔的花瓣用偏圆的顶端，小星花用尖锋。
        sine=np.maximum(0,np.sin(np.pi*u));
        if shape=='round': prof=np.maximum(0,1-(2*u-1)**2)**.55*(.69+.46*u)
        elif shape=='petal': prof=np.maximum(0,1-(2*u-1)**2)**.48*(.42+.94*u)
        elif shape=='leaf': prof=sine**.82*(1.24-.48*u)
        elif shape=='blade': prof=sine**.57*(1.43-.98*u)
        elif shape=='flat': prof=np.maximum(0,1-abs(2*u-1)**3.5)**.54
        else: prof=np.maximum(0,1-(2*u-1)**2)**.80*(1.08-.22*u)
        side=np.where(v>=0,1.,-1.).astype(F)
        prof*=1+rough*(.49*np.sin(9*u+ph[0]+side*2)+.31*np.sin(22*u+ph[1]+side)+.18*np.sin(41*u+ph[2]+side*2))
        edge=np.minimum(prof*width-np.abs(v),np.minimum(t,1-t)*L)
        aa=curve(.5+edge/max(soft,.55)) *alpha
        if paint>0:
            # 颜料随笔势运行。局部提白与干刷只出现在其所属笔触内。
            vv=v/max(width,1); vein=np.sin(4.2*vv+2*u+ph[2])+.36*np.sin(17*vv+1.9*u+ph[1]); facet=curve((vein+.11)*3.3)-.47
            trail=np.maximum(0,np.sin(27*vv+2.3*u+ph[0])-.84)*8*np.maximum(0,u-.27)
            pigment=(facet*8.5+trail*3.5)*paint
            col=tone(col,pigment[:,:,None])
        self.layer((xa,ya,xb,yb),col,aa)

WHITE=tuple(map(rgb,['CDD6D2','E3E6DA','F6F2E4','FFFCED'])); PINK=tuple(map(rgb,['984760','B04A66','D9607A','ED91A4'])); GOLD=tuple(map(rgb,['C99A2E','E7AD35','F2C84A','FFDA68'])); BLUE=tuple(map(rgb,['5F86BE','78A1CD','8FB4E0','B4CFE9'])); GREEN=tuple(map(rgb,['53734F','76905D','94A16A'])); PAL=[WHITE,PINK,GOLD,BLUE]

def add(p,v,k=1): return p[0]+v[0]*k,p[1]+v[1]*k

def axes(ang,fy=1): return (math.cos(ang),math.sin(ang)*fy)

def sepals(s,c,k,*,stem=True,tilt=0):
    x,y=c
    if stem: s.brush((x+3*k,y-3*k),(x+(7+tilt)*k,y+26*k),3.2*k,GREEN[1],shape='flat',bend=-3*k)
    for dx,dy,l in [(-19,-15,5),(-4,-20,5),(17,-15,3.4)]:
        s.brush((x+2*k,y+4*k),(x+dx*k,y+dy*k),l*k,GREEN[0 if dx>0 else 1],shape='blade',bend=dx*.14*k)

def center(s,c,k,kind,tilt):
    x,y=c; ry=(1-.38*tilt)*k; rx=k*(1 if kind!=3 else .62)
    pal=([rgb('D49435'),rgb('EFB23C'),rgb('FFCF58')] if kind in (0,2) else [rgb('D1BC74'),rgb('E9DCA2'),rgb('F6E9BC')]); b=s.brush
    b((x-rx*15,y+ry*3),(x+rx*17,y-ry*1.5),13*ry,pal[0],shape='flat'); b((x-rx*16,y),(x+rx*14,y-ry*1.4),10*ry,pal[1],shape='round');
    for a,xx,yy in [(5,-7,-2),(5,2,-5),(3.2,8,-1),(2.5,-2,3)]:
        b((x+xx*rx-a*rx/2,y+yy*ry),(x+xx*rx+a*rx/2,y+(yy-3)*ry),2.7*ry,pal[2],shape='round')

def bloom(s,c,k,kind,view,rot=0):
    pal=PAL[kind]; b=s.brush
    if view==2:
        # 侧面只见上沿及花托，重叠顺序从后瓣到前瓣。
        x,y=c; bottom=(x+7*k,y+40*k); sepals(s,bottom,k)
        if kind==0:
            fan=[(-105,-46,27,0),(-51,-65,27,1),(22,-69,29,0),(99,-49,25,1),(70,-21,32,2),(-85,-23,32,2),(-19,-24,28,1)]
        else: fan=[(-78,-61,34,1),(-32,-84,31,1),(31,-86,27,2),(76,-53,32,2),(49,-39,33,2),(-63,-34,35,2),(-20,-43,31,3)]
        for i,(dx,dy,w,ci) in enumerate(fan):
            dest=(x+dx*k,y+dy*k); b(bottom,dest,w*k,pal[ci],shape='petal',bend=(i%3-1)*6*k)
            if i in (0,3,4,5,6): b(add(bottom,(dx,dy-34),.28*k),add(dest,(-dx,-dy),.10*k),w*.44*k,pal[min(ci+1,3)],shape='petal',bend=(i%3-1)*5*k,alpha=.85)
        b((bottom[0]+2*k,bottom[1]+4*k),(bottom[0]-20*k,bottom[1]-13*k),5*k,GREEN[1],shape='blade'); return
    fy=1 if view==0 else .64; x,y=c; R={0:118,2:108,3:116}[kind]*k; w={0:40,2:43,3:31}[kind]*k
    phase={0:-1.76,2:-1.37,3:-1.52}[kind]+rot; r=s.r; pet=[]
    for i in range(5):
        a=phase+TAU*i/5+r.uniform(-.07,.07); d=axes(a,fy); d=(d[0]-.13*(1-fy)*math.sin(a),d[1]); length=R*r.uniform(.91,1.06)*(1 if view==0 else (.96+.12*math.sin(a))); pet.append((math.sin(a),d,length,a))
    if kind==2:
        # 金黄色花冠内有一块连续的杯腔，花瓣从杯壁伸出，不做成另一朵平开的白花。
        b((x-R*.69,y+R*.11*fy),(x+R*.73,y-R*.05*fy),R*.64*fy,pal[0],shape='round',slant=.08)
        b((x-R*.59,y+R*.05*fy),(x+R*.66,y-R*.07*fy),R*.55*fy,pal[1],shape='round')
    for i,(v,d,L,a) in enumerate(sorted(pet)):
        nx,ny=-math.sin(a),math.cos(a)*fy; base=add(c,d,-.045*L); end=add(c,d,L); wi=w*(.78+.22*abs(math.cos(a)) if view==1 else 1.)
        form='blade' if kind==3 else 'petal'; b(base,end,wi,pal[0 if kind==0 else 1 if v<0 else 0],shape=form,bend=5*k*math.cos(a),rough=.11)
        from_=add(add(c,d,.08*L),(nx,ny),-wi*.12); to=add(add(c,d,L*.97),(nx,ny),-wi*.12)
        b(from_,to,wi*.82,pal[2],shape=form,bend=3*k*math.cos(a),rough=.12)
        b(add(add(c,d,.37*L),(nx,ny),-wi*.26),add(add(c,d,.88*L),(nx,ny),-wi*.22),wi*(.34 if kind!=2 else .46),pal[3],shape=form,alpha=.88,rough=.1)
        if kind==2: b(add(c,d,.08*L),add(add(c,d,L*.52),(nx,ny),wi*.36),wi*.27,pal[1],shape='blade',bend=-3*k)
        elif kind==3: b(add(c,d,.08*L),add(c,d,L*.59),2.7*k,pal[1],shape='blade',alpha=.78)
    center(s,c,k*(.88 if kind==3 else 1.06),kind,view)
    if kind==2:
        for dx,dy in [(-8,-6),(-2,-8),(8,-5)]:
            b((x+dx*k*.55,y+2*k),(x+dx*k,y+dy*k*fy),2.4*k,rgb('CE912B'),shape='flat'); b((x+(dx-1.7)*k,y+dy*k*fy),(x+(dx+2.7)*k,y+(dy-1.4)*k*fy),2*k,rgb('FFE088'),shape='round')

def clover(s,c,k,view):
    b=s.brush; x,y=c; rx=(92,85,64)[view]*k; ry=(81,89,91)[view]*k
    # 红车轴草的球头由弯曲的筒状小花拼成；花冠端为圆唇，向外辐射。
    sepals(s,(x+5*k,y+ry*.78),k*.9,tilt=-4)
    b((x-.98*rx,y+ry*.05),(x+1.00*rx,y-ry*.06),ry*.97,mix(PINK[0],PINK[1],.52),shape='round',slant=.10)
    r=s.r; florets=[]
    for row,(yy,n,span) in enumerate([(-.76,3,.39),(-.52,5,.68),(-.25,6,.84),(.03,6,.91),(.28,6,.85),(.52,5,.70),(.70,3,.42)]):
        for i in range(n):
            xx=span*(i*2/(n-1)-1)+r.uniform(-.055,.055); v=yy+r.uniform(-.09,.08); angle=(xx*.88+.12*view+.1*r.normal());
            orient=(math.sin(angle),-math.cos(angle)); le=ry*r.uniform(.26,.43)*(1-.28*max(v,0)); pt=(x+rx*xx,y+ry*v); base=add(pt,orient,-.34*le); tip=add(pt,orient,.66*le)
            florets.append((v,xx,base,tip,le,orient))
    for j,(v,xx,base,tip,L,d) in enumerate(sorted(florets)):
        lit=.66-.30*xx-.47*v+r.uniform(-.13,.15); ci=2 if lit>.43 else 1; wd=rx*r.uniform(.088,.136); n=(-d[1],d[0]); co=mix(PINK[ci],PINK[min(ci+1,3)],np.clip(.43*lit,0,.49))
        # 外围小花的花管向球头内部扎入，圆唇与花托之间不中断。
        start=add(base,d,-.27*L); start=(start[0]+(x-start[0])*.12,start[1]+(y-start[1])*.12)
        b(start,tip,wd,co,shape='petal',bend=wd*(xx*.36+.17));
        if j%3!=1 or lit>.59:
            b(add(add(base,d,L*.34),n,-.14*wd),add(tip,n,-.24*wd),wd*.54,mix(co,PINK[3],np.clip(lit*.7,0,.82)),shape='round',alpha=.94,bend=-.13*wd)

def bud(s,c,k,kind):
    x,y=c; pal=PAL[kind]; b=s.brush
    if kind==1:
        sepals(s,(x+5*k,y+41*k),k*.95,tilt=-3)
        for i,(dx,dy,w,idx) in enumerate([(25,-39,18,1),(-16,-45,20,2),(1,-59,19,2),(-25,-25,13,2),(17,-34,17,2),(-5,-30,12,3)]):
            b((x+4*k,y+44*k),(x+dx*k,y+dy*k),w*k,pal[idx],shape='petal',bend=dx*.16*k)
    else:
        dim={0:(29,89),2:(34,92),3:(21,91)}; w,L=dim[kind]; base=(x+6*k,y+33*k); sepals(s,base,k,tilt=3)
        tip=(x-15*k,y+(33-L)*k); b(base,tip,w*k,pal[0],shape='round',bend=6*k)
        b((x+4*k,y+28*k),(tip[0]-7*k,tip[1]+5*k),w*.72*k,pal[2],shape='round',bend=-3*k)
        b((x+2*k,y+8*k),(tip[0]-8*k,tip[1]+11*k),w*.37*k,pal[3],shape='round',bend=-4*k)
    for dx,dy,w,ci in [(-26,-21,7,0),(16,-18,7,1),(-9,-9,8,2)]:
        b((x+6*k,y+44*k),(x+dx*k,y+dy*k),w*k,GREEN[ci],shape='blade',bend=dx*.17*k)

def makeflowers():
    sheet=np.zeros((1536,1536,4),np.uint8)
    for row in range(4):
        for col in range(4):
            s=Surface(384,384,1918+row*31+col)
            if col==3: bud(s,(192,192),1.5,row)
            elif row==1: clover(s,(192,192),1.27,col)
            elif row==3 and col==2:
                for x,y,k,rot,view in [(179,113,.57,.18,1),(118,216,.64,-.30,0),(250,208,.64,.37,1)]: bloom(s,(x,y),k,3,view,rot)
            else: bloom(s,(192,192),1.16,row,col,rot=-.24 if col==1 else 0)
            sheet[row*384:(row+1)*384,col*384:(col+1)*384]=s.savecell()
    return sheet

# 坐标从云底向上量。每格单独设计天际线；两种云集共用画法，不共用外形。
CLOUDS=[
(240, [(-.75,.17,.20,.21),(-.52,.28,.22,.31),(-.32,.46,.24,.40),(-.10,.56,.24,.45),(.12,.39,.24,.34),(.37,.28,.29,.31),(.63,.18,.25,.22),(.80,.11,.14,.14)]),
(257, [(-.77,.11,.17,.14),(-.54,.15,.24,.21),(-.32,.25,.26,.30),(-.13,.40,.19,.34),(.03,.54,.22,.40),(.23,.62,.20,.43),(.42,.39,.18,.31),(.55,.24,.27,.30),(.77,.15,.15,.19)]),
(241, [(-.75,.14,.17,.16),(-.58,.27,.19,.27),(-.44,.42,.19,.33),(-.30,.59,.21,.35),(-.06,.51,.25,.32),(.18,.40,.24,.34),(.40,.49,.18,.34),(.53,.29,.21,.28),(.72,.17,.22,.23)]),
(222, [(-.78,.17,.16,.18),(-.62,.39,.20,.28),(-.41,.47,.30,.34),(-.16,.40,.23,.30),(.04,.39,.27,.29),(.23,.47,.23,.32),(.37,.60,.20,.32),(.52,.52,.21,.27),(.67,.28,.24,.33),(.81,.14,.13,.18)]),
(176, [(-.79,.15,.16,.17),(-.61,.20,.21,.20),(-.37,.30,.27,.29),(-.18,.35,.22,.28),(.03,.28,.25,.22),(.25,.23,.25,.22),(.48,.17,.25,.19),(.72,.12,.22,.12)]),
(181, [(-.84,.18,.12,.12),(-.67,.22,.18,.14),(-.44,.30,.21,.23),(-.22,.32,.23,.22),(.00,.29,.18,.18),(.20,.34,.20,.23),(.39,.43,.21,.29),(.55,.39,.22,.26),(.73,.25,.20,.21)]),
(151, [(-.81,.39,.13,.16),(-.64,.42,.19,.24),(-.45,.31,.23,.23),(-.27,.22,.16,.15),(-.02,.16,.18,.14),(.19,.22,.22,.20),(.44,.28,.24,.23),(.62,.32,.17,.19),(.80,.22,.14,.14)]),
(181, [(-.82,.21,.16,.15),(-.62,.25,.23,.22),(-.49,.40,.17,.25),(-.35,.37,.18,.22),(-.15,.27,.24,.19),(.09,.22,.23,.18),(.32,.18,.24,.14),(.52,.21,.21,.20),(.73,.28,.19,.16),(.84,.25,.12,.12)])]
CW=list(map(rgb,['8FA8C2','A9BDD0','CBD1CA','E8E4D6','F7F3E8','FFFFFF']))

def clouds(idx):
    s=Surface(768,512,5981+idx); r=s.r; H,lobes=CLOUDS[idx]; normal=idx<4; base=321 if normal else 295; sx=332
    Y,X=np.mgrid[:512,:768].astype(F); u=X-384; v=base-Y
    p=r.uniform(-3,3,13)
    # 轮廓的褶皱贯穿整片，不给每个小云团套一圈明暗。
    ix=u+4*np.sin(v*.067+u*.046+p[0])+2.3*np.sin(v*.13-u*.032+p[1])+2*np.sin(v*.21+u*.057+p[2]); iy=v+7*np.sin(u*.064+v*.033+p[3])+3.6*np.sin(u*.126-v*.073+p[4])+1.6*np.sin(u*.28+v*.143+p[5])
    def ellipse(cx,cy,rx,ry,ix=ix,iy=iy):
        rx=max(3,rx); ry=max(3,ry)
        return (1-np.sqrt(((ix-cx)/rx)**2+((iy-cy)/ry)**2))*min(rx,ry)
    d=np.full_like(X,-9999); mid=np.full_like(X,-9999); front=np.full_like(X,-9999)
    for j,(cx,cy,rx,ry) in enumerate(lobes):
        cx*=sx; cy*=H; rx*=sx; ry*=H
        d=np.maximum(d,ellipse(cx,cy,rx,ry))
        # 一圈不均匀的小云沿，不生成均匀的扇贝花边。
        for a in r.uniform(-.12,3.23,4 if normal else 2):
            small=r.uniform(.13,.31); fx=cx+np.cos(a)*rx*.87; fy=cy+np.sin(a)*ry*.87
            d=np.maximum(d,ellipse(fx,fy,rx*small*.96,ry*small))
        mid=np.maximum(mid,ellipse(cx-rx*.14,cy+ry*.24,rx*1.04,ry*.86))
        if j%3!=idx%3:
            front=np.maximum(front,ellipse(cx+rx*.10,cy-ry*.24,rx*.83,ry*(.39 if normal else .29)))
    if normal:
        # 高耸积云要有一片连贯、偏平的底部，云塔不可悬成拱桥。
        d=np.maximum(d,ellipse(-5,27,sx*.89,H*.24)); d=np.maximum(d,ellipse(11,49,sx*.71,H*.28))
    bottom= (v + (11 if normal else 4)) + 4*np.sin(u*.025+p[2])+3*np.sin(u*.049+v*.11+p[6])+2*np.sin(u*.094+p[3]); btm=8+5*(np.sin(u*.029+p[8])*.5+.5)
    mask=curve(.5+d/(2.4+3.8*curve((22-v)/27)))*curve(.57+bottom/btm)
    # 悬在云底的擦笔。笔尖越向外越透；与云身保持同一灰蓝色系。
    for i in range(20 if normal else 30):
        j=r.integers(len(lobes)); cx,cy,rx,ry=lobes[j]; x=384+cx*sx+r.uniform(-.72,.72)*rx*sx; y=base-min(30,max(-4,(cy-ry*.80)*H))+r.uniform(-5,17); L=r.uniform(23,79); h=r.uniform(1.1,4.4)
        s.brush((x-L*.5,y+4),(x+L*.5,y-r.uniform(0,5)),h,mix(CW[1],CW[3],r.uniform(.0,.53)),shape='leaf',soft=3.3,alpha=r.uniform(.12,.52),bend=r.uniform(-3,3))
    s.field(CW[1],mask)
    # 先铺底阴影，再铺云身，最后提受光上沿。透明轮廓不因内笔反复叠加而变厚。
    temp=s.a.copy(); s.a[:,:,3]=1; s.a[:,:,:3]=CW[1]; s.clip=np.ones_like(mask)
    def field(co,a): s.field(co,a)
    drift=4*np.sin(.091*u+.051*v+p[11])+4*np.sin(.063*u+.093*v+p[0])+7*np.sin(.019*u-.081*v+p[5]);
    shadow=16+(14 if normal else 8)*np.sin(.015*u+p[2])+7*np.sin(.037*u+p[4])+(u/sx)*9+drift
    field(CW[0],curve((shadow-v-4)/12)*.72)
    field(CW[2],curve(.52+(mid+8)/13)); field(CW[3],curve(.48+(mid-2)/8))
    # 倾向左上的高光沿，区域让位给一两片纵深的奶黄阴面。
    high=np.full_like(d,-9999)
    for j,(cx,cy,rx,ry) in enumerate(lobes):
        if j%5==idx%5 and j not in (2,3): continue
        high=np.maximum(high,ellipse((cx-.19*rx)*sx,(cy+.44*ry)*H,rx*sx*.96,ry*H*.72))
    field(CW[4],curve(.46+high/8))
    cap=curve(.45+(high-9-5*np.sin(ix*.022+iy*.067))/8)
    field(CW[5],cap*.60)
    # 上部不做匀白的硬纸片。成组的短肩和弯折痕依照每座云峰向左上方受光。
    crest=np.full_like(d,-9999); rim=np.full_like(d,-9999)
    for j,(cx,cy,rx,ry) in enumerate(lobes):
        if j%5==1: continue
        xx=(cx+rx*.24)*sx; yy=(cy+ry*.30)*H; ww=rx*sx*.57; hh=ry*H*.38
        l=ellipse(xx,yy,ww,hh); m=ellipse(xx-ww*.25,yy+hh*.34,ww*.95,hh*.88)
        crest=np.maximum(crest,np.minimum(l,-m-1)); rim=np.maximum(rim,np.minimum(m,-l-1))
    field(CW[3],curve(.51+crest/8)*cap*.56); field(CW[5],curve(.50+rim/6)*cap*.65)
    darkness=curve(.5+(shadow+5-v)/13); field(CW[1],darkness*.78)
    # 少数正面冒起的较小团块借底部阴影显形，避免等距的一串圆球。
    if normal:
        ffront=curve(.5+front/9)*curve(.55+(v-27-drift)/18)*(1-curve((v-H*.62)/22)); field(CW[3],ffront*.78)
    # 用横扫或上挑的厚色刷痕开出小块转折，颜色取自已有画面；局部有窄锋。
    brush_count=215 if normal else 164
    for i in range(brush_count):
        x,y=int(r.integers(55,713)),int(r.integers(max(0,base-H-35),base+14));
        if mask[y,x]<.12: continue
        here=s.a[y,x,:3].copy(); hfrac=(base-y)/H; left=x<370; lit=here[0]>222; L=r.uniform(12,50)*(1 if normal else 1.33); k=r.uniform(.9,3.7) if not lit else r.uniform(1.5,5.4)
        slope=(-.27 if left and hfrac>.37 else -.08)+r.uniform(-.11,.13); local=mix(here,CW[5] if lit else (CW[3] if i%3 else CW[0]),r.uniform(.14,.41))
        s.brush((x-L*.5,y-L*slope*.5),(x+L*.5,y+L*slope*.5),k,local,alpha=r.uniform(.45,.90),soft=r.uniform(.8,2.5),bend=r.uniform(-2.1,1.5),shape='flat' if i%4==0 else 'dab',rough=.2)
    body=s.a[:,:,:3].copy(); s.a=temp; s.clip=None
    # temp 已包含一层底色，替换成完成的云面而不改变边缘透明度。
    s.a[:,:,:3]+=(body-CW[1])*mask[:,:,None]
    return s.savecell()

MOSS=list(map(rgb,['46612F','516F36','5E7F3C','6C8C40','7FA048','8CAB50']))
# 四种天然覆盖方式：带缺口的垫片、两叶相连、曲折的条状群落、分叉岛群。
M_LAYOUT=[
[(-.42,-.20,.31,.22),(-.12,-.34,.27,.24),(.19,-.20,.26,.23),(.39,.01,.22,.18),(.20,.19,.26,.20),(-.08,.31,.28,.18),(-.37,.17,.24,.22),(-.55,-.01,.15,.16)],
[(-.44,.22,.24,.18),(-.25,.11,.27,.26),(-.07,-.02,.25,.19),(.10,-.19,.24,.22),(.36,-.31,.23,.19),(.48,-.11,.19,.17),(.34,.03,.16,.18),(-.48,.36,.12,.13)],
[(-.58,-.32,.20,.18),(-.40,-.18,.28,.22),(-.19,-.10,.22,.22),(-.06,.06,.28,.18),(.12,.14,.26,.24),(.34,.24,.24,.21),(.53,.15,.18,.14),(.49,-.05,.13,.17),(-.40,.02,.17,.15)],
[(-.52,.22,.20,.21),(-.39,.07,.21,.25),(-.31,-.17,.22,.19),(-.19,-.33,.21,.20),(.05,-.27,.24,.18),(.26,-.16,.24,.22),(.40,.03,.20,.25),(.34,.28,.20,.20),(.14,.35,.13,.13),(-.13,-.02,.17,.15)]]

def moss(idx):
    s=Surface(768,768,8794+idx); r=s.r; Y,X=np.mgrid[:768,:768].astype(F); x=X-384;y=Y-384; dom=M_LAYOUT[idx]; p=r.uniform(-3,3,20)
    # 不规则细部只扰动苔的边缘，透明处不铺底也不撒颗粒。
    def wav(a,b,amp,ph): return amp*np.sin(a*x+b*y+p[ph])
    U=x+wav(.026,.013,16,0)+wav(.061,-.040,6,1)+wav(.110,.056,3,2)+wav(.29,.17,1.7,3)
    V=y+wav(.017,-.023,20,4)+wav(.063,.041,7,5)+wav(.120,-.062,3.7,6)+wav(.22,.15,1.6,7)
    d=np.full_like(X,-1e5)
    for cx,cy,rx,ry in dom:
        cx*=395;cy*=462;rx*=395;ry*=462
        rad=(1-np.sqrt(((U-cx)/rx)**2+((V-cy)/ry)**2))*min(rx,ry); d=np.maximum(d,rad)
    if idx in (0,3):
        hx,hy=(53,-15) if idx==0 else (-8,99); hole=(1-np.sqrt(((U-hx)/29)**2+((V-hy)/22)**2))*22
        d=np.minimum(d,-hole)
    base=curve(.50+d/17)*.97; inner=curve((d+14)/34)
    folds=wav(.024,.034,1,8)+wav(.046,-.023,.60,9)+wav(.014,-.042,.48,10)+wav(.077,.056,.21,11)
    patch=curve(.50+folds*.5); core=mix(MOSS[0],MOSS[2],(.27+.73*patch)[:,:,None]); s.field(core,base)
    # 苔垫由很多交叠的小簇构成。每簇约六笔，笔腹短厚而非草叶。
    centers=[]
    for side_count in (2080,):
        for _ in range(side_count):
            cx=int(r.integers(55,713)); cy=int(r.integers(55,713)); val=d[cy,cx]
            if val < -30: continue
            if val<11 and r.random()>np.clip((val+31)/38,.03,1): continue
            centers.append((cy,cx,val))
    for cy,cx,val in sorted(centers):
        lush=patch[cy,cx]; outer=val<6; size=r.uniform(.72,1.24)*(1 if not outer else r.uniform(.52,.94)); direction=-1.0+.66*math.sin(cx*.013+cy*.007+p[3])+.46*math.sin(cy*.031-cx*.021+p[12])+r.uniform(-.3,.3)
        dx,dy=axes(direction); n=(-dy,dx); root=(cx,cy); hue=r.uniform(-.16,.16); sun=np.clip(lush*.75+.17-.00018*(cx+cy-769)+hue,0,1); pal=1 if sun<.25 else 2 if sun<.56 else 3
        if outer: fade=np.clip((val+30)/32,.23,.92); sz=size*.92
        else: fade=.95;sz=size
        # 先落一笔小簇基色，再沿浅色面短点，只有部分簇有明亮嫩尖。
        L=r.uniform(13,24)*sz; wd=r.uniform(5,11)*sz; a=add(root,(dx,dy),-L*.48); c=add(root,(dx,dy),L*.52)
        s.brush(a,c,wd,mix(MOSS[max(0,pal-1)],MOSS[pal],.46),shape='flat',bend=-2*sz,alpha=fade*.91,soft=1.6*sz,rough=.20)
        blades=int(r.integers(4,9));
        for j in range(blades):
            along=r.uniform(-.48,.58)*L; cross=r.uniform(-.8,.8)*wd; near=add(add(root,(dx,dy),along),n,cross); tilt=direction+cross/max(wd,1)*.64+r.uniform(-.46,.46); di=axes(tilt); length=r.uniform(6,15)*sz; width=r.uniform(2.0,4.9)*sz; co=mix(MOSS[pal],MOSS[min(pal+1,5)],r.uniform(.22,.81))
            if j%4==0 and sun>.37: co=mix(co,MOSS[4],.58)
            s.brush(add(near,di,-length*.25),add(near,di,length*.75),width,co,shape='round' if j%3 else 'leaf',bend=length*r.uniform(-.17,.19),alpha=fade*r.uniform(.65,.98),soft=r.uniform(.7,1.7),rough=.17)
    # 在边缘加较小的松散孢叶簇。均为局部笔触，格外保持全透明。
    return s.savecell()

def square_atlas(cells):
    return np.vstack([np.hstack(cells[:2]),np.hstack(cells[2:])])

def validate(img,n,filename):
    h,w,_=img.shape; step_x=w//n;step_y=h//n; stats=[]
    assert np.all(img[:,:,:3][img[:,:,3]==0]==0)
    for row in range(n):
        for col in range(n):
            a=img[row*step_y:(row+1)*step_y,col*step_x:(col+1)*step_x,3]; ys,xs=np.nonzero(a)
            margins=(xs.min()/step_x,(step_x-xs.max()-1)/step_x,ys.min()/step_y,(step_y-ys.max()-1)/step_y)
            assert min(margins)>=.06, (filename,row,col,margins)
            assert a.max()==255 and np.any((a>0)&(a<255)); stats.append(min(margins))
    print(filename, f'{w}×{h}；最小格内留白 {min(stats):.1%}；透明像素 RGB 为零。',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('which',nargs='*',help='可选：花、云、苔；默认全套'); args=parser.parse_args(); wanted=set(args.which or ['花','云','苔']);
    for name,n,fn in ([('CARD_Flowers',4,makeflowers)] if '花' in wanted else [])+([(f'CARD_Clouds_{ch}',2,lambda i=i:square_atlas([clouds(i*4+j) for j in range(4)])) for i,ch in enumerate('AB')] if '云' in wanted else [])+([('CARD_Moss',2,lambda:square_atlas([moss(i) for i in range(4)]))] if '苔' in wanted else []):
        img=fn(); validate(img,n,name); png(OUT/(name+'.png'),img)
