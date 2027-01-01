"""拼板丝印：座子名、脚名、板名、对照表。拼板坐标（毫米）。先离线排好存 silk.json，silk_put4.py 再写进软件"""
import sys,os,json,math; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/lib',H+'/lib']; os.environ['BD']=H+'/main'
import numpy as np, gerb, panel as PNL, bd
from PIL import Image,ImageDraw
from shapely.geometry import box,Point,Polygon
from shapely.ops import unary_union
from shapely import affinity
K=.0254; D=H+'/exp/g'; G=.1; NX,NY=int(PNL.W/G)+1,int(PNL.HH/G)+1
f=lambda n: gerb.parse(open(f'{D}/{n}').read())[0]
WT=json.load(open(H+'/txtw.json')); NEED=set(); L=[]; miss=[]
cj=lambda t: any(ord(c)>0x2e7f for c in t)
def size(t,h,lw=6):
    fo='黑体' if cj(t) else 'default'; k=f'{t}|{fo}|{round(h/K)}|{lw}'
    if k not in WT: NEED.add((t,fo,round(h/K),lw)); return (len(t)*h*(1.0 if cj(t) else .75),h)
    return WT[k]
P={}                                                                             # 位号 → (板, 零件)
for b in PNL.PL:
    for q in PNL.O[b]['parts']: P[q['ref']]=(b,bd.Part(q['ref'],q['key'],q['nets'],q['x'],q['y'],q['rot']))
dr=gerb.load(D)[1]; big=unary_union([Point(h[0],h[1]).buffer(h[2]/2+.3) for k in('npth','pth') for h in dr[k] if h[2]>.5]); vh=[(h[0],h[1],h[2]/2+.05) for h in dr['via']]
def ras(g,buf=0):
    im=Image.new('1',(NX,NY),0); d=ImageDraw.Draw(im); g=g.buffer(buf) if buf else g
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon' or q.is_empty: continue
        d.polygon([(x/G,y/G) for x,y in q.exterior.coords],fill=1)
        for r in q.interiors: d.polygon([(x/G,y/G) for x,y in r.coords],fill=0)
    return np.array(im)
integ=lambda a: np.pad(a.astype(np.int32).cumsum(0).cumsum(1),((1,0),(1,0)))
class Side:
    def __init__(s,side):
        t=side=='t'; mk=f('Gerber_TopSolderMaskLayer.GTS' if t else 'Gerber_BottomSolderMaskLayer.GBS'); fn='Gerber_TopSilkscreenLayer.GTO' if t else 'Gerber_BottomSilkscreenLayer.GBO'
        s.base=~ras(unary_union([g.buffer(-.35) for g in PNL.BO.values()])); s.base|=ras(mk,.12)|ras(big)
        if t:
            s.base|=ras(f(fn),.12); s.base|=ras(unary_union([PNL.TG(b,p.body()) for b,p in P.values()]),.05)
        for b in PNL.BO: pass
        s.via=ras(unary_union([Point(x,y).buffer(r) for x,y,r in vh])); s.txt=np.zeros_like(s.base); s.side=side; s.vi=integ(s.via); s.re()
    def re(s): s.bi=integ(s.base|s.txt)
    def sm(s,I,w,h):
        """以每个格点为中心、w×h 的矩形里有多少格被占"""
        a,b=max(1,round(w/G/2)),max(1,round(h/G/2)); o=np.full((NY,NX),10**6,np.int64); o[b:NY-b,a:NX-a]=I[2*b+1:NY+1,2*a+1:NX+1][:NY-2*b,:NX-2*a]-I[:NY-2*b,2*a+1:NX+1][:,:NX-2*a]-I[2*b+1:NY+1,:NX-2*a][:NY-2*b]+I[:NY-2*b,:NX-2*a]; return o
    def spot(s,w,h,x,y,rmax,rot,zone=None,via=2.0,pull=1.0,gap=0):
        """离 (x,y) 最近的空位；返回 (代价, x, y)"""
        W,HH=(w,h) if rot%180==0 else (h,w); occ=s.sm(s.bi,W+2*gap,HH+2*gap); v=s.sm(s.vi,W,HH); yy,xx=np.mgrid[0:NY,0:NX]; dx=np.maximum(np.abs(xx*G-x)-W/2,0); dy=np.maximum(np.abs(yy*G-y)-HH/2,0); d=np.hypot(dx,dy)+.12*np.hypot(xx*G-x,yy*G-y)
        c=np.where((occ==0)&(d<=rmax),pull*d+via*v*G*G/.1,1e9)
        if zone is not None: c=np.where(zone,c,1e9)
        k=int(np.argmin(c)); return float(c.flat[k]),(k%NX)*G,(k//NX)*G
    def put(s,t,x,y,rot,h,lw=6,fat=None):
        w,hh=size(t,h,lw); g=affinity.translate(affinity.rotate(box(-w/2,-hh/2,w/2,hh/2),rot,origin=(0,0)),x,y); L.append(dict(t=t,s=s.side,x=round(x,3),y=round(y,3),r=rot%360,h=h,font='黑体' if cj(t) else 'default',lw=lw,fat=(.02 if cj(t) else 0) if fat is None else fat,w=w,hh=hh)); s.txt|=ras(g,.12); s.re(); return g
TOP=Side('t'); BOT=Side('b')
def fr(b): return PNL.PL[b][0]                                                      # 那块板在拼板里转了多少
ZN={b:ras(g.buffer(-.3)) for b,g in PNL.BO.items()}
def near(t,x,y,b,h=1.6,rmax=4,rots=(0,90,-90),side=TOP,lw=6,rp=.5,via=2.0,gap=0,zone=None):
    zone=ZN[b] if zone is None else zone
    w,hh=size(t,h,lw); best=(1e8,)
    for r in rots:
        q=side.spot(w,hh,x,y,rmax,r,via=via,gap=gap,zone=zone); c=q[0]+(rp if r else 0)
        if c<best[0]: best=(c,q[1],q[2],r)
    if best[0]>1e7: miss.append(t); return None
    side.put(t,best[1],best[2],best[3]+fr(b),h,lw); return best
# ------------------------------------------------ 脚名：一排，贴着焊盘外端
def pins(ref,names,h=.8,lw=6,dmax=3.2):
    b,p=P[ref]; pad={n:(PNL.TG(b,g)) for n,_,g,_ in p.pads()}; c=PNL.T(b,p.x,p.y); it=[(t,pad[n]) for n,t in names]
    a=it[0][1].centroid; z=it[-1][1].centroid; L_=math.hypot(z.x-a.x,z.y-a.y) or 1; ux,uy=(z.x-a.x)/L_,(z.y-a.y)/L_; pitch=L_/max(1,len(it)-1); nx,ny=-uy,ux
    if (a.x-c[0])*nx+(a.y-c[1])*ny<0: nx,ny=-nx,-ny
    if min(abs(nx),abs(ny))>.05: return miss.append(ref+'脚名（斜的）')
    along=max(size(t,h,lw)[0] for t,_ in it)+.25<pitch; ax=0 if abs(ux)>.5 else 90                 # 沿着排的方向写得下就平写，不然转 90°
    ro=ax if along else ax+90; out=[]
    for d in np.arange(.2,dmax,.1):
        q=[]
        for t,g in it:
            w,hh=size(t,h,lw); e=(w if not along else hh)/2; x0,y0,x1,y1=g.bounds; end=(x1-x0 if abs(nx)>.5 else y1-y0)/2; X,Y=g.centroid.x+nx*(end+d+e),g.centroid.y+ny*(end+d+e); W,HH=(w,hh) if ro%180==0 else (hh,w)
            i,j=round(X/G),round(Y/G); a_,b_=round(W/G/2),round(HH/G/2); I=TOP.bi; ok=I[j+b_+1,i+a_+1]-I[j-b_,i+a_+1]-I[j+b_+1,i-a_]+I[j-b_,i-a_]==0; V=TOP.vi; v=V[j+b_+1,i+a_+1]-V[j-b_,i+a_+1]-V[j+b_+1,i-a_]+V[j-b_,i-a_]; q.append((ok,v,t,X,Y))
        if all(k[0] for k in q): out.append((d+.02*sum(k[1] for k in q),q))
    if not out: miss.append(ref+' 脚名'); return
    ro+=0 if ro%180 else fr(b); 
    for _,_,t,X,Y in min(out,key=lambda k:k[0])[1]: TOP.put(t,X,Y,ro if ro<180 else ro,h,lw)
