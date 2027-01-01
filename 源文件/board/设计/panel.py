"""把四块板拼成一张：坐标毫米，左下角 (0,0)"""
import sys,json,math,os
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/lib')
from shapely.geometry import Polygon,Point,box,LineString
from shapely.ops import unary_union
from shapely import affinity
import tabs as TB
W,HH=99.2,95.2
PL={'main':(0,-1.5,43.0),'inlet':(180,82.2,-33.7),'moon':(0,117.2,45.4),'front':(0,70.9,24.1)}
O={b:json.load(open(f'{H}/{b}/out.json')) for b in PL}
def T(b,x,y): a,tx,ty=PL[b]; return (x+tx,y+ty) if a==0 else (-x+tx,-y+ty)
def TG(b,g): a,tx,ty=PL[b]; return affinity.translate(affinity.rotate(g,a,origin=(0,0)),tx,ty)
def inv(b,X,Y): a,tx,ty=PL[b]; return (X-tx,Y-ty) if a==0 else (tx-X,ty-Y)
BO={b:TG(b,Polygon(O[b]['base'])) for b in PL}
RAIL=unary_union([box(0,0,W,5),box(0,HH-5,W,HH),box(0,0,3,HH),box(W-3,0,W,HH),box(0,81,62.4,HH)])
def flip(d): return {'u':'d','d':'u','l':'r','r':'l'}[d]
TABP=[]                                                                           # 拼板坐标里的连接位
for b in PL:
    for x,y,d in TB.TABS[b]: X,Y=T(b,x,y); TABP.append((b,(X,Y,d if PL[b][0]==0 else flip(d))))
BITE=[]; bars=[]
for b,t in TABP:
    BITE+=TB.holes(t)
    for ln in [i*.1 for i in range(8,160)]:                                       # 往外伸到碰上边框或另一块板
        g=TB.bar(t,ln); tip=TB.bar(t,ln,over=-(ln-.05))
        if tip.within(unary_union([RAIL]+[BO[k] for k in BO if k!=b]).buffer(.01)): bars.append(TB.bar(t,ln+.4)); break
    else: raise SystemExit(f'连接位没接上 {b} {t}')
PANEL=unary_union([RAIL,*BO.values(),*bars]).buffer(.0005).buffer(-.0005)
SCREW=[(*T(b,x,y),O[b]['hole']*2) for b in PL for x,y in O[b]['screw']]
TOOL=[(6,2.5,2.0),(W-6,2.5,2.0),(6,HH-2.5,2.0),(W-11,HH-2.5,2.0)]                    # 定位孔，右上那个错开 5 mm
FID=[(14,3.85),(W-14,3.85),(14,HH-3.85),(W-19,HH-3.85)]                              # 光学点，同样错开一个
def rot(b,r): return (r+PL[b][0])%360
if __name__=='__main__':
    print('拼板',PANEL.geom_type,[round(v,2) for v in PANEL.bounds],'面积',round(PANEL.area),'内槽',len(PANEL.interiors),'顶点',[len(PANEL.exterior.coords)]+[len(r.coords) for r in PANEL.interiors])
    ks=list(BO)
    for i,a in enumerate(ks):
        print('  ',a,[round(v,1) for v in BO[a].bounds],'离边框',round(BO[a].distance(RAIL),2),{b:round(BO[a].distance(BO[b]),2) for b in ks[i+1:]})
    # 零件伸出板边的，不许碰到别的板、边框、连接位
    os.environ['BD']=H+'/main'; import bd
    B={k:v for k,v in bd.BODY.items()}; al=[]
    for b in PL:
        for p in O[b]['parts']:
            if p['key']==bd.TP: continue
            q=bd.Part(p['ref'],p['key'],{},p['x'],p['y'],p['rot']); g=TG(b,q.body()); al.append((b,p['ref'],g))
            o=g.difference(BO[b])
            if o.area>.01:
                oth=unary_union([RAIL,*bars]+[BO[k] for k in BO if k!=b]); print('   伸出板边',b,p['ref'],round(o.area,1),'mm²，离别的板/边框/连接位',round(o.distance(oth),2))
    from itertools import combinations
    print('   跨板零件最近',min((round(g.distance(h),2),r,s) for (a,r,g),(c,s,h) in combinations(al,2) if a!=c))
    ho=[(x,y,d/2) for x,y,d in SCREW+TOOL]+[(x,y,TB.HD/2) for x,y in BITE]; print('   孔',len(ho),'最近孔边距',round(min(math.dist(a[:2],b[:2])-a[2]-b[2] for a,b in combinations(ho,2)),3),'零件离邮票孔最近',sorted((round(g.distance(Point(x,y))-.3,2),r) for _,r,g in al for x,y in BITE)[:4])
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.path import Path; from matplotlib.patches import PathPatch
    def pp(g,**k):
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            v=[];c=[]
            for r in [q.exterior,*q.interiors]: z=list(r.coords); v+=z; c+=[Path.MOVETO]+[Path.LINETO]*(len(z)-2)+[Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(v,c),**k))
    f,ax=plt.subplots(figsize=(10.4,10)); pp(PANEL,fc='#1d4d3a',ec='#9fd',lw=.8)
    for b,g in BO.items(): pp(g,fc='#256b4f',ec='none'); c=g.representative_point(); ax.text(c.x,c.y,b,color='#fff',fontsize=13,ha='center')
    for _,r,g in al: pp(g,fc='#0003',ec='#fffa',lw=.4)
    for x,y,r in ho: ax.add_patch(plt.Circle((x,y),r,fc='#fff',ec='none'))
    for x,y in FID: ax.add_patch(plt.Circle((x,y),.5,fc='#fb0')); ax.add_patch(plt.Circle((x,y),1,fc='none',ec='#fb0',lw=.6))
    ax.set_xlim(-2,W+2); ax.set_ylim(-2,HH+2); ax.set_aspect('equal'); f.savefig(H+'/panel.png',dpi=75,bbox_inches='tight')
