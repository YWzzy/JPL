#!/usr/bin/env python3
"""绘制《风过青湾》的叶簇和草簇。使用 Blender 自带的 Python 与 NumPy，无需联网。

使用：python 叶草图集.py [--only LeafCluster_A] [--preview-dir /会话工作台/预览]
输出为标准 sRGB、直通道 RGBA PNG；每个格子在各自的画布上完成，最后拼版。
"""
import argparse, math, struct, zlib
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent.parent
TAU = math.tau

def rgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2],16) for i in (0,2,4)], np.float32)

def mix(a,b,t): return a*(1-t)+b*t
S0,S1,S2,S3 = map(rgb,['2C4B3B','2F3F29','3E5036','4F6345'])
M0,M1,M2 = map(rgb,['427642','688960','899F64'])
L0,L1 = map(rgb,['BBCE78','A3D052'])
G0,G1,G2,G3,G4 = map(rgb,['27563A','2F6B2E','4F9A2C','86C23A','B5CC52'])
TW, SE0,SE1 = map(rgb,['71857F','6E5230','A8824A'])

def savepng(path,im):
    h,w,n = im.shape
    def chunk(k,v): return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
    # Sub 滤波只用于无损压缩。RGBA 在滤波之前已还原成 straight alpha。
    diff=im.copy(); diff[:,1:]=im[:,1:]-im[:,:-1]
    raw = b''.join(b'\x01'+row.tobytes() for row in diff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6 if n==4 else 2,0,0,0))+chunk(b'sRGB',b'\x00')+chunk(b'IDAT',zlib.compress(raw,7))+chunk(b'IEND',b''))

def unit(v): return v/(np.linalg.norm(v)+1.e-8)
def side(v): return np.array([-v[1],v[0]])
def bez(p,t):
    t=np.asarray(t).reshape(-1,1); p=np.asarray(p)
    return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]

def curve(p,q,k=0,tilt=0):
    p,q=np.asarray(p,dtype=float),np.asarray(q,dtype=float); d=q-p; n=side(unit(d)); return np.array([p,p+.31*d+n*(k+tilt),p+.69*d+n*(k-tilt),q])

def smooth_loop(pts,soft=.45):
    p=np.array(pts,dtype=float); res=[]
    for i,b in enumerate(p):
        a=p[i-1]; c=p[(i+1)%len(p)]; d=p[(i+2)%len(p)]
        res.extend(bez([b,b+soft*(c-a)/3,c-soft*(d-b)/3,c],np.arange(8)/8))
    return np.array(res)

class Paint:
    def __init__(self,w,h,seed):
        self.w,self.h=w,h; self.scale=np.array([w/100,h/100]); self.r=np.random.default_rng(seed); self.im=np.zeros((h,w,4),np.float32); self.clip=100
    def finish(self):
        a=self.im[:,:,3:4]; out=np.empty(self.im.shape,'uint8'); out[:,:,3]=np.clip(np.rint(a[:,:,0]*255),0,255).astype('uint8'); out[:,:,:3]=np.rint(np.clip(self.im[:,:,:3]/np.maximum(a,1.e-9),0,255)).astype('uint8'); out[out[:,:,3]==0]=0; return out
    def poly(self,points,color,axis=None,mode=None,opacity=1,grain=.8,edge=.14):
        # 测量每条扫描线与笔触的真实交点，仅在笔触覆盖区域计算颜料。
        # 笔腹有顺笔向的载色差，笔锋失水时轻微分叉；不铺整图噪点。
        r=self.r; pts=np.array(points,dtype=float); pix=pts*self.scale; nxt=np.roll(pix,-1,axis=0)
        x0,y0=np.maximum(np.floor(pix.min(axis=0)-2),0).astype(int); x1,y1=np.minimum(np.ceil(pix.max(axis=0)+2),[self.w,round(self.h*self.clip/100)]).astype(int)
        if x1<=x0 or y1<=y0: return
        def coverage(dy):
            ys=np.arange(y0,y1)[:,None]+dy
            valid=(np.minimum(pix[:,1],nxt[:,1])<=ys)&(ys<np.maximum(pix[:,1],nxt[:,1])); den=nxt[:,1]-pix[:,1]; den=np.where(abs(den)<1.e-9,1,den)
            cross=np.where(valid,pix[:,0]+(ys-pix[:,1])*(nxt[:,0]-pix[:,0])/den,np.inf); cross.sort(axis=1)
            X=np.arange(x0,x1)[None,:]+.5; mask=np.zeros((y1-y0,x1-x0),np.float32)
            for k in range(0,min(cross.shape[1]-1, int(valid.sum(axis=1).max())),2):
                l=cross[:,k:k+1]; rr=cross[:,k+1:k+2]; lo=np.clip((X-l)/(1+edge)+.5,0,1); hi=np.clip((rr-X)/(1+edge)+.5,0,1); mask+=np.where(np.isfinite(rr),np.minimum(lo,hi),0)
            return np.clip(mask,0,1)
        m=(coverage(.22)+coverage(.78))*.5*opacity; dest=self.im[y0:y1,x0:x1]; a=m[:,:,None]
        if mode=='hole': dest*=1-a; return
        if axis is None: p=pts.mean(axis=0); q=p+np.array([7.,-5.])
        else: p,q=np.array(axis[0]),np.array(axis[1]);
        d=q-p; ln=np.linalg.norm(d)+1.e-5; u=d/ln; n=side(u); X=(np.arange(x0,x1)[None,:]+.5)/self.scale[0]-p[0]; Y=(np.arange(y0,y1)[:,None]+.5)/self.scale[1]-p[1]; t=(X*u[0]+Y*u[1])/ln; v=(X*n[0]+Y*n[1]);
        ph=r.uniform(0,TAU,7); tongue=v+(.25+.20*np.sin(t*5+ph[1]))*np.sin(t*4+ph[0]);
        # 明暗差聚成较宽的水粉干笔丝，而不是逐像素的噪声，颜色保持平涂。
        loaded=1.4*np.sin(tongue*1.2+ph[3])+.90*np.sin(tongue*2.9+t*3+ph[0])+.55*np.cos(tongue*6.8+t*2.1+ph[4]); loaded*=.65+.35*np.cos(t*5+v*.12+ph[2]); loaded+=1.9*np.sin(v*.35+t*1.9+ph[5]);
        if callable(mode): c=mode(t,v,loaded)
        else: c=np.array(color)[None,None,:]
        c=c+(grain*loaded)[:,:,None]*np.array([1,.95,.67]); dest[:,:,:3]=dest[:,:,:3]*(1-a)+c*a; dest[:,:,3:4]=dest[:,:,3:4]*(1-a)+a
    def ribbon(self,ctr,width,color,shape='leaf',mode=None,grain=1.,edge=.16,opacity=1,split=0):
        r=self.r; tt=np.linspace(0,1,81); ctr=np.array(ctr,dtype=float); p=bez(ctr,tt); tangent=np.gradient(p,axis=0); tangent/=np.maximum(np.linalg.norm(tangent,axis=1)[:,None],.00001); n=np.array([-tangent[:,1],tangent[:,0]]).T
        if shape=='leaf':
            # 每片叶各有不同的最宽位置、两肩和一小段偏斜的滴水尖。
            peak=r.uniform(.36,.59); skew=r.uniform(-.13,.13); xp=[0,.12,peak, min(.82,peak+.21),.87,1]; amp=[.015,.39,1,.77,.32,0]; a=np.interp(tt,xp,amp); a=.53*a+.47*np.sin(np.pi*tt)**.87
            b=np.interp(tt,[0,.16,peak+skew,.77,.92,1],[.02,.55,r.uniform(.70,1.13),.64,.16,0]); b=.63*b+.37*np.sin(np.pi*tt)**.96
        elif shape=='blade':
            peak=r.uniform(.27,.52); a=np.interp(tt,[0,.16,peak,.73,.92,1],[.66,.92,1,.59,.17,0]); b=a.copy()
        elif shape=='dab':
            a=np.interp(tt,[0,.055,.21,.55,.81,.93,1],[.12,.57,.90,1,.69,.43,.025]); b=a*(.93+.13*np.sin(tt*5))
        elif shape=='bark':
            a=np.interp(tt,[0,.10,.46,.8,1],[.77,1,.67,.43,.10]); b=a
        else: a=np.interp(tt,[0,.13,.48,.8,1],[.12,.53,1,.81,0]); b=a
        for s,arr in enumerate([a,b]):
            fac=(.80 if shape=='leaf' else .50)*min(width*.17,.47); wav=np.interp(tt,np.linspace(0,1,23),r.uniform(-1,1,23)); val=width*arr+fac*wav*np.minimum(1,arr*3); val=np.maximum(0,val); val[-1]=max(0,width*arr[-1]);
            if s==0: left=val
            else: right=val
        if split>0: left*=split; right*=.02
        outline=np.vstack([p+n*left[:,None],(p-n*right[:,None])[::-1]])
        self.poly(outline,color,(ctr[0],ctr[-1]),mode,opacity,grain,edge)
    def leaf(self,base,tip,w,col,other=None,bend=.0,light=False):
        r=self.r; ctl=curve(base,tip,bend,r.uniform(-.6,.6)); self.ribbon(ctl,w,col,grain=1.15)
        if other is None: return
        # 第二笔是偏在一侧的有缺口的笔腹，不沿中轴描叶脉，也不贯穿尖端。
        if r.random()<.56:
            a,b=r.uniform(.035,.22),r.uniform(.62,.91); s=-1 if r.random()<.50 else 1; t=np.linspace(a,b,30); pts=bez(ctl,t); tg=np.gradient(pts,axis=0); tg/=np.linalg.norm(tg,axis=1)[:,None]; n=side(tg.T).T*s
            fullness=np.sin(np.pi*t)**.85; end=np.maximum(0,np.sin(np.pi*(t-a)/(b-a)))**.63; off=(.19+.1*np.sin(t*9+r.uniform(0,5)))*fullness*w; high=off+(.51+.11*np.sin(t*12+r.uniform(0,6)))*end*w; low=off-.1*end*w; outline=np.vstack([pts+n*high[:,None],(pts+n*low[:,None])[::-1]]); self.poly(outline,other,(base,tip),opacity=r.uniform(.57,.83),grain=.90,edge=.32)

# 冠缘从顶部开始顺时针排布；数组描述的是笔根和叶尖，不是均匀的极坐标花瓣。
OUTER=[(32,39,21,31,4.0),(34,33,28,21,4.2),(41,31,36,15,4.2),(47,27,48,13,3.9),(53,28,59,14,4.0),(62,28,74,20,4.2),(65,34,82,30,4.9),(73,40,88,38,4.0),(74,44,87,49,4.1),(75,50,91,56,4.3),(69,54,82,64,4.8),(64,64,72,77,5.),(57,66,62,82,4.1),(53,68,50,85,4.3),(45,67,39,79,4.7),(38,65,31,78,4.6),(31,63,18,70,4.4),(28,55,12,61,4.3),(25,49,10,48,4.9),(27,43,13,40,4.4)]
# 同向的叶片组成邻近的笔群；不同笔群朝向不同，避免球状排布。
INNER=[(41,58,24,61,5.7),(45,63,34,69,5.6),(53,60,47,72,5.1),(55,61,67,71,5.6),(61,54,75,59,5.9),(67,48,79,53,5.1),(48,50,32,54,6.1),(39,43,22,45,5.2),(50,45,38,51,5.6),(54,47,68,53,6.2),(54,40,66,46,5.2),(59,37,76,38,5.3),(35,40,24,34,4.1),(48,35,35,32,5.3),(46,32,36,23,4.2),(53,32,59,21,4.3),(57,34,69,27,4.6),(42,40,30,39,4.1)]
CORE=[(19,41),(27,34),(31,25),(40,27),(47,20),(53,24),(63,21),(69,26),(73,31),(80,34),(77,39),(83,46),(77,51),(81,56),(72,59),(69,67),(61,70),(55,74),(49,71),(41,73),(36,69),(29,69),(27,63),(20,62),(22,56),(17,51),(22,47)]

def canopy(index,dark):
    pic=Paint(768,768,1841+index*213+dark*518); r=pic.r
    # 四个大形的个性：分叉扁冠、偏肩圆冠、斜伸冠及下垂冠。
    pars=[(.97,.92,0,0,.5),(.88,1.08,-.09,1.6,2.3),(1,.87,.17,-3,3.9),(.91,.98,-.15,2.2,5.1)][index]
    sx,sy,tilt,step,phase=pars; mirror=(index in [1,3])!=dark
    def place(x,y):
        u,v=x-50,y-49; h=2.45*math.sin(u/13+phase)+1.2*math.sin((u+v*.5)/7+phase); yy=50+sy*v+tilt*u+h+step*(u/40)**2; xx=50+sx*u+1.65*math.sin(v/10+phase); return np.array([100-xx if mirror else xx,yy])
    pts=[place(x+r.uniform(-1,1),y+r.uniform(-1,1)) for x,y in CORE]; pic.poly(smooth_loop(pts,.29),mix(S1,S2,.55) if dark else mix(S0,S2,.52),grain=1)
    # 基底上的大笔连接互相遮盖的叶片，无枝条，也没有后加的深色描边。
    for x,y,qx,qy,w in [(43,55,22,47,8.2),(61,60,48,71,8),(47,43,28,46,8),(46,39,62,24,8),(50,39,71,36,7),(53,51,69,57,8),(33,60,47,65,6),(45,52,59,49,7)]:
        b,t=place(x,y),place(qx,qy); c=(mix(S2,S3,r.uniform(0,.42)) if dark else mix(M0,S3,r.uniform(.15,.78))); pic.ribbon(curve(b,t,r.uniform(-2,2)),w,c,shape='dab')
    leaves=[]
    for internal,ls in enumerate((OUTER,INNER)):
        for k,(x,y,qx,qy,w) in enumerate(ls):
            b=place(x+r.uniform(-1.2,1.2),y+r.uniform(-1.2,1.2)); t=place(qx+r.uniform(-1.8,1.8),qy+r.uniform(-1.6,1.6)); my=(b[1]*.41+t[1]*.59); rank=-my + r.uniform(-5,5)+internal*5
            leaves.append((rank,my,b,t,w*r.uniform(.87,1.14),internal))
    accents=sorted(range(len(leaves)),key=lambda k:leaves[k][1]+r.uniform(-5,5))[:3+(index%2)]
    for k in sorted(range(len(leaves)),key=lambda k:leaves[k][0]):
        _,yy,b,t,w,inner=leaves[k]; z=r.random(); lit=yy+r.uniform(-4,4)
        if dark:
            if k in accents: col=mix(S3,M1,.48+.34*z); other=mix(col,M1,.8)
            elif lit<44: col=mix(S2,S3,.55+.45*z); other=mix(col,M1,.23)
            elif lit<60: col=mix(S2,S3,z*.75); other=mix(col,S3,.68)
            else: col=mix(S1,S0,z*.8) if z<.6 else mix(S1,S2,.69); other=mix(col,S3,.38)
        else:
            if lit<31: col=mix(L0,L1,.12+.78*z) if z>.18 else mix(M2,L0,.59); other=mix(col,L0,.78)
            elif lit<41: col=mix(M1,M2,.35+.62*z) if z<.72 else mix(M2,L0,.78); other=mix(col,L0,.48)
            elif lit<57: col=mix(M0,M1,.15+.82*z); other=mix(col,M2,.42)
            elif lit<66: col=mix(S2,M0,.27+.64*z); other=mix(col,M1,.36)
            else: col=mix(S0,S1,z) if z<.46 else mix(S2,S3,.14+.37*z); other=mix(col,S3,.55)
        pic.leaf(b,t,w,col,other,bend=r.uniform(-2.7,2.7))
    # 两片遮叠叶的弧边围出真正的天空孔。孔随大轮廓同样变形，避免制表式的圆眼。
    holes=[[(34,45),(36.5,44.4),(38.6,43.1),(38.2,44.8),(39.3,45.6),(36.5,46.0),(34.9,47.8)],[(55,54),(57,53.4),(59.7,51.7),(58.9,53.9),(59.6,55.4),(57.2,55.5),(55.4,56.9)],[(67,39.9),(70.7,38.5),(70.1,39.9),(71,40.6),(68.2,41.2)]]
    chosen=([holes[1]] if dark and index in [1,3] else ([] if dark else holes[:2+index%2]));
    for loop in chosen: pic.poly(smooth_loop([place(x,y) for x,y in loop],.27),None,mode='hole')
    return pic.finish()

# 四根枝梢：用枝上真实节点将叶柄连接到主枝，而不是在卡上漂浮叶片。
SPRAYS=[
 ([(20,78),(31,68),(42,55),(54,48),(66,37),(73,29)],[(1,24,52,16,43,4.5),(1,39,72,51,77,4.7),(2,37,45,34,30,5.8),(2,51,57,67,60,5.3),(3,53,39,48,25,5),(4,70,41,84,39,4.5),(4,67,29,66,16,4.1),(5,76,25,85,19,3.5)]),
 ([(18,43),(30,40),(41,43),(53,48),(62,54),(68,59)],[(1,26,34,19,20,5.2),(1,34,46,31,64,5.8),(2,45,36,47,23,5.1),(2,50,42,62,38,4.5),(3,50,56,44,68,5.7),(3,64,46,77,44,4.9),(4,63,64,64,80,5.3),(5,72,63,84,69,4.2)]),
 ([(34,83),(38,69),(46,57),(52,45),(55,34),(60,24)],[(1,29,63,16,61,5.4),(1,42,75,54,81,4.8),(2,39,49,28,41,4.7),(2,53,58,68,55,6),(3,47,38,42,25,4.7),(3,63,43,78,41,4.8),(4,57,27,54,14,3.8),(5,63,24,73,17,3)]),
 ([(16,62),(31,61),(45,55),(55,47),(67,43),(77,36)],[(1,27,53,20,38,5.6),(1,37,69,46,77,4.9),(2,42,46,39,31,5.8),(2,53,57,66,62,5),(3,56,36,61,22,4.8),(4,71,49,82,52,4.9),(5,80,32,89,27,3.8)])]

def spray(i):
    pic=Paint(768,768,6721+i); r=pic.r; trunk,leaves=SPRAYS[i]; tr=np.array(trunk,float)
    for k in range(len(tr)-1):
        a,b=tr[k:k+2]; ctl=curve(a,b,r.uniform(-.75,.65)); pic.ribbon(ctl,(.81-.51*k/len(tr)),mix(TW,S3,.10+.16*k/len(tr)),shape='bark',grain=.7)
    for j,(idx,x,y,qx,qy,w) in enumerate(leaves):
        a=tr[idx]; b=np.array([x,y]); t=np.array([qx,qy]); ctl=curve(a,b,r.uniform(-.7,.7)); pic.ribbon(ctl,.32+.14*r.random(),mix(TW,S3,.13),shape='bark'); height=(y+qy)/2+r.uniform(-6,6)
        if height<32: c=mix(M2,L0,.58+.38*r.random()); other=mix(c,L1,.49)
        elif height<46: c=mix(M1,M2,.17+.69*r.random()); other=mix(c,L0,.48)
        elif height<60: c=mix(M0,M1,.30+.68*r.random()); other=mix(c,M2,.44)
        else: c=mix(S2,M0,.25+.64*r.random()); other=mix(c,M1,.41)
        pic.leaf(b,t,w,c,other,bend=r.uniform(-2.1,2.4))
    return pic.finish()

BASE=91.0

def pigment(t,v,loaded,palette,stops,phase,sharp):
    # 湿接处交错的短笔脚有共同方向，但每个笔瓣的浓淡交界不在同一高度。
    a,b,c=palette; s0,s1=stops; wobble=.056*np.sin(v*1.4+phase)+.023*np.sin(v*3.7+phase*2)+.033*v+loaded*.007; f=np.clip((t-s0+wobble)/sharp+.5,0,1); g=np.clip((t-s1+wobble*.61)/(sharp*1.08)+.5,0,1); f=f*f*(3-2*f); g=g*g*(3-2*g)
    return (a[None,None,:]*(1-f[:,:,None])+b[None,None,:]*f[:,:,None])*(1-g[:,:,None])+c[None,None,:]*g[:,:,None]

def grass_blade(pic,ctrl,w,brightness=1,front=False,fold=False):
    r=pic.r; ctrl=np.array(ctrl,float); j=r.random(); low=mix(G0,G1,.12+.59*j); med=mix(G1,G2,np.clip(.37+.50*brightness+r.uniform(-.12,.12),0,1)); tip=mix(G2,G3,min(.97,.26+.64*brightness+r.uniform(-.12,.13))); phase=r.uniform(0,TAU); stops=(r.uniform(.32,.47),r.uniform(.65,.82)); sharp=r.uniform(.15,.24)
    pic.ribbon(ctrl,w,None,'blade',lambda t,v,l:pigment(t,v,l,(low,med,tip),stops,phase,sharp),grain=1.08,edge=.23)
    if (front and j>.48) or fold:
        a=r.uniform(.49,.71); b=r.uniform(.84,.97); tt=np.linspace(a,b,42); p=bez(ctrl,tt); tangent=np.gradient(p,axis=0); tangent/=np.linalg.norm(tangent,axis=1)[:,None]; n=side(tangent.T).T*(1 if r.random()<.55 else -1); ws=np.interp(tt,[0,.4,.72,.92,1],[.68,1,.60,.17,0])*w; end=np.sin(np.linspace(0,math.pi,42))**.7; shift=.47*ws; width=(.22 if fold else .14)*ws*end; outline=np.vstack((p+n*(shift+width)[:,None],(p+n*(shift-width*.6)[:,None])[::-1])); pic.poly(outline,mix(G3,G4,.44+.5*j),(p[0],p[-1]),opacity=.85,edge=.31)

def meadow(i):
    pic=Paint(384,512,3130+i*179); pic.clip=BASE; r=pic.r
    # 草丛宽度、最高点和风向各有差异，但所有草根在同一条水平的地线收住。
    specs=[
      [(40,58),(31,63),(51,39),(62,34),(73,48),(78,48),(86,63),(21,54),(35,45),(46,53),(57,44),(70,43),(78,60),(84,68),(47,66),(58,59),(64,54),(27,69),(39,63),(71,69),(55,71)],
      [(28,66),(40,56),(51,47),(68,44),(74,53),(85,55),(88,73),(21,63),(33,52),(50,44),(61,39),(71,42),(79,62),(80,68),(46,62),(53,63),(61,59),(69,58),(36,69)],
      [(23,63),(34,52),(40,40),(55,32),(63,34),(73,41),(82,50),(25,56),(36,49),(50,44),(62,36),(69,46),(78,53),(84,67),(45,58),(54,53),(60,54),(67,62),(74,67),(33,62),(48,72),(61,68)],
      [(24,68),(32,57),(43,48),(55,44),(65,49),(79,52),(87,62),(22,61),(36,54),(48,43),(60,40),(70,47),(78,57),(83,69),(39,66),(47,61),(55,59),(65,57),(70,67),(52,70)]][i]
    for j,(tx,ty) in enumerate(specs):
        # 风将尖端推右，但草丛左侧的外展叶仍然从根部先向左倾出。
        front=j>=len(specs)*.61; bx=49+(tx-51)*.48+r.uniform(-3.4,3.4); tx+=r.uniform(-.95,.95); ty+=r.uniform(-1.4,1.4); a=np.array([bx,93.8]); b=np.array([tx,ty]); h=a[1]-ty; lean=tx-bx; elbow=max(3.8,3.0+.14*h); c1=[bx+lean*.16-elbow*.82,92-h*.37]; c2=[tx-elbow-r.uniform(.5,3.1),ty+r.uniform(-1.3,4.)]; grass_blade(pic,[a,c1,c2,b],r.uniform(1.55,2.8)*(1.13 if front else 1),(.96 if front else r.uniform(.51,1.)),front)
    return pic.finish()

def broad(i):
    pic=Paint(384,512,6474+i*124); pic.clip=BASE; r=pic.r
    # 起点横坐标、第一折腰、第二折腰、下垂尖点及笔宽；特意分开银河形与拱形的两簇。
    bends=[
     [(45,39,54,21,38,17,55,2.8),(46,47,43,35,21,29,30,3.5),(51,52,38,60,18,66,22,3.8),(53,62,53,79,34,83,45,3.2),(56,63,63,83,46,87,57,3.1),(38,39,62,19,55,13,70,3.4),(47,42,46,44,22,52,16,3.4),(52,57,43,68,23,72,34,4.0),(57,63,55,77,49,82,61,3.6),(42,41,60,27,49,23,64,3.9),(47,45,65,33,62,34,76,3.2),(52,52,59,59,40,67,41,4.3),(56,58,63,72,57,76,68,3.2),(50,51,74,62,65,67,73,3.4)],
     [(42,38,57,20,46,15,55,3.1),(47,45,52,32,26,28,35,3.2),(52,53,41,57,22,64,25,3.4),(55,62,51,75,30,78,36,4.0),(59,65,61,79,45,86,47,3.0),(43,38,59,27,41,19,43,3.8),(45,43,48,39,27,45,20,3.4),(51,53,41,67,16,73,20,3.3),(56,62,55,77,39,83,47,3.5),(45,44,59,30,55,28,69,4.1),(52,56,53,64,37,72,41,4.3),(56,63,60,75,56,79,65,3.4),(49,47,70,40,62,39,73,3.1)]][i]
    for j,(x,x1,y1,x2,y2,tx,ty,w) in enumerate(bends):
        grass_blade(pic,[(x,94),(x1,y1),(x2,y2),(tx,ty)],w*(1+r.uniform(-.07,.07)),.85+r.uniform(-.09,.14),j>=6,j in (2,6,7,10))
    return pic.finish()

def sedge(i):
    pic=Paint(384,512,9089+i*108); pic.clip=BASE; r=pic.r
    stems=([(38,80,28,30,25,25),(45,68,39,24,44,18),(50,62,56,24,61,15),(53,68,64,31,69,26),(58,79,73,48,79,43)] if i==0 else [(39,75,29,43,22,37),(45,69,36,28,37,22),(52,64,51,23,54,16),(54,65,62,30,68,24),(61,76,75,39,79,34)])
    for j,(x,y1,x2,y2,tx,ty) in enumerate(stems):
        path=np.array([(x,93),(x-.8,y1),(x2,y2),(tx,ty)]); pic.ribbon(path,r.uniform(.41,.56),None,'bark',lambda t,v,l:pigment(t,v,l,(G1,mix(G2,G3,.14),mix(G3,SE1,.38)),(.3,.67),j*1.3,.28),grain=.8)
        root=path[-1]; v=unit(root-path[-2]); end=root+v*r.uniform(4.4,6.4); pic.ribbon(curve(root,end,.22),r.uniform(.78,1.15),SE0,'seed',grain=1.3); pic.ribbon(curve(root*.66+end*.34+side(v)*.23,end+side(v)*.1,.10),.37,SE1,'seed',grain=1.3); 
        if j in (0,2,3):
            q=root-v*1.35; t=q+np.array([r.choice([-1,1])*r.uniform(2.1,3.7),-r.uniform(1.4,2.9)]); pic.ribbon(curve(q,t,-.08),.63,mix(SE0,SE1,.22),'seed',grain=.9)
    tips=([(20,61),(28,48),(34,51),(42,39),(50,45),(58,35),(68,43),(77,54),(82,63),(30,59),(42,53),(55,51),(66,55),(73,66),(44,66),(56,62)] if i==0 else [(17,56),(30,52),(36,39),(44,50),(50,38),(59,43),(66,37),(74,47),(84,54),(28,62),(39,50),(52,59),(66,51),(77,58),(43,66),(59,62)])
    for j,(x,y) in enumerate(tips):
        bx=49+(x-50)*.45+r.uniform(-2.4,2.4); ctl=[(bx,93),(bx+(x-bx)*.22,74+r.uniform(-3,3)),(x+r.uniform(-5,-1),y+r.uniform(-1,6)),(x,y)]; grass_blade(pic,ctl,r.uniform(1.05,2.02),r.uniform(.57,.98),j>=8)
    return pic.finish()

# 远草可在屏幕上只占几像素；不增加用于近景的细叶纹，所有形都按笔群组织。
def mass(i):
    pic=Paint(384,512,4914+i*158); pic.clip=BASE; r=pic.r
    specs=[[(33,13,70,4),(38,25,59,6),(45,44,56,6),(50,59,53,6),(54,75,61,6.9),(61,86,70,6),(49,62,66,5.9)],[(35,13,75,4.6),(42,31,65,6.6),(46,43,58,6.3),(53,62,55,7.1),(57,75,64,6.4),(63,88,70,5.5)],[(32,12,71,4.3),(40,23,58,5.9),(45,43,50,6.4),(52,59,55,6.4),(57,68,52,6.3),(63,84,64,6.5),(49,58,65,6.9)],[(34,12,69,4.3),(41,31,61,6.5),(45,49,54,7.0),(54,66,60,7.2),(61,84,64,6.1),(49,60,66,6.6)]][i]
    for j,(bx,tx,ty,w) in enumerate(specs):
        h=94-ty; dx=tx-bx; ctrl=[(bx,94),(bx+dx*.18-1.2,94-h*.59),(tx-4,ty+1.2),(tx,ty)]; grass_blade(pic,ctrl,w,.43+.29*r.random(),False)
    return pic.finish()

# 远处圆簇的外缘由大块湿擦构成；形近穹隆、阶肩、长椭圆、偏心堆，不描单叶。
TUS=[[(11,87),(14,78),(20,77),(23,68),(29,66),(33,59),(44,58),(48,51),(56,53),(60,55),(66,54),(74,61),(77,65),(82,66),(86,74),(89,78),(87,87),(78,92),(26,94)],[(13,86),(16,77),(23,76),(25,70),(34,68),(38,61),(47,61),(54,55),(62,54),(65,58),(73,61),(76,67),(81,69),(85,77),(88,80),(85,88),(72,93),(27,94)],[(10,87),(13,80),(18,77),(25,75),(30,67),(37,65),(43,63),(49,57),(56,57),(61,60),(69,60),(76,66),(80,72),(87,75),(90,83),(86,89),(72,93),(25,94)],[(12,86),(15,78),(22,74),(26,67),(32,63),(38,62),(42,55),(49,53),(56,55),(60,60),(68,61),(73,66),(80,68),(84,74),(88,82),(84,90),(72,94),(26,94)]]

def tussock(i):
    pic=Paint(384,512,7739+i*218); pic.clip=BASE; r=pic.r; shape=TUS[i]; orig=smooth_loop(shape,.38); pic.poly(orig,mix(G0,G1,.59),grain=1.03,edge=.66); silhouette=pic.im.copy();
    # 大笔在前一层湿色中擦过，不过冠缘；保留偏右倾斜的暗面和大片未受光的下部。
    for j,(x,y,x1,y1,w,cc) in enumerate([(12,87,38,66,8,.56),(22,80,53,60,10,.74),(37,70,64,57,10,.73),(50,69,76,63,9,.68),(64,78,85,73,8,.46),(15,92,46,76,7,.34),(42,84,70,70,9,.54),(52,87,81,80,8,.36),(25,75,45,64,6,.81),(41,67,57,58,6,.85),(54,65,68,60,5,.77)]):
        y+=r.uniform(-2.6,2.6); y1+=r.uniform(-2.8,2.8)+(2 if i in (1,2) else 0); p=np.array([x,y]); q=np.array([x1,y1]); cc+=r.uniform(-.05,.04); col=mix(G1,G2,min(1,cc*1.35)) if cc<.70 else mix(G2,G3,(cc-.64)*2.1); pic.ribbon(curve(p,q,r.uniform(-2,1.2)),w*r.uniform(.8,1.1),col,'dab',grain=1.18,edge=.9,opacity=r.uniform(.81,.99))
    old=silhouette[:,:,3]; aa=pic.im[:,:,3]; diff=np.maximum(old,1.e-6)/np.maximum(aa,1.e-6); pic.im[:,:,:3]*=diff[:,:,None]; pic.im[:,:,3]=old; pic.im[old==0]=0; return pic.finish()

def output(name,pieces,cols,preview=None):
    hh,ww=pieces[0].shape[:2]; sheet=np.concatenate([np.concatenate(pieces[k:k+cols],axis=1) for k in range(0,len(pieces),cols)]); path=OUT/('CARD_'+name+'.png'); savepng(path,sheet); stats=[]
    for im in pieces:
        a=im[:,:,3]; y,x=np.where(a>0); margins=(x.min()/ww,y.min()/hh,(ww-x.max()-1)/ww,(hh-y.max()-1)/hh); assert min(margins)>=.06, (name,margins); assert np.all(im[a==0,:3]==0); assert np.any((a>0)&(a<255)); stats.append((int(x.min()),int(y.min()),int(x.max()),int(y.max())))
    if preview:
        # 预览缩小前先与灰色合成，不影响真正导出的直通道色值。
        preview.mkdir(parents=True,exist_ok=True); alpha=sheet[:,:,3,None].astype(np.float32)/255; bg=np.array([213,210,193],np.float32); small=(sheet[:,:,:3]*alpha+bg*(1-alpha)); f=3 if hh==768 else 2; h,w=small.shape[:2]; f= f if h%f==0 and w%f==0 else 2; small=small.reshape(h//f,f,w//f,f,3).mean(axis=(1,3)); savepng(preview/(name+'.png'),np.rint(small).astype('uint8'))
    print(name, '格内边界：',stats,flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--only',choices=['LeafCluster_A','LeafCluster_B','LeafCluster_C','GrassTuft_A','GrassTuft_B']); ap.add_argument('--preview-dir',type=Path); opt=ap.parse_args(); names=[opt.only] if opt.only else ['LeafCluster_A','LeafCluster_B','LeafCluster_C','GrassTuft_A','GrassTuft_B'];
    for name in names:
        if name.startswith('Leaf'): pieces=[spray(i) if name.endswith('C') else canopy(i,name.endswith('B')) for i in range(4)]; cols=2
        elif name.endswith('A'): pieces=[meadow(i) for i in range(4)]+[broad(0),broad(1),sedge(0),sedge(1)]; cols=4
        else: pieces=[mass(i) for i in range(4)]+[tussock(i) for i in range(4)]; cols=4
        output(name,pieces,cols,opt.preview_dir)

if __name__=='__main__': main()
