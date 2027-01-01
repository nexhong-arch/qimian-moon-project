"""板子公共库：焊盘、外形、零件。具体哪块板由环境变量 BD 指的文件夹里的 board.py 决定。
坐标（毫米）：元件面朝上看。主板/前板/进线板 X = 整机 x，Y = -整机 y（装机时元件朝下）。"""
import json, math, os, sys, importlib.util
import tabs
import numpy as np
from shapely.geometry import Polygon, Point, box, LineString
from shapely import affinity
from shapely.ops import unary_union
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BD=os.path.abspath(os.environ.get('BD') or os.getcwd())
D=json.load(open(ROOT+'/board/parts.json')); LIB=D['parts']; G=D['geo']['f']; K=.0254; POLY=json.load(open(ROOT+'/board/poly.json')); rad=math.radians
def pol(r,a): return r*math.cos(rad(a)), r*math.sin(rad(a))
def arc(r,a,b,n=240): t=np.radians(np.linspace(a,b,n)); return [tuple(q) for q in np.c_[r*np.cos(t),r*np.sin(t)]]
# 真实外形（查重叠用）：半宽 (a,b) 或 (x0,y0,x1,y1)
BODY={'U_BUCK':(1.8,1.8),'U_EF':(1.55,1.45),'U_SW':(1.5,1.75),'U_INA':(2.55,2.55),'L_33':(4.45,4.25),'D_TVS':(3.45,1.4),'D_SK':(2.3,.95),'F_4A':(3.8,1.5),'F_PTC':(2.05,.9),'R_050':(2.1,.87),
 'Q_N':(1.5,1.5),'C_100U':(3.35,3.35),'C_220U':(3.35,3.35),'RT_10K':(1.17,.45),'C_10U50':(2.35,.88),'C_22U25':(2.35,.88),'C_22U0805':(1.72,.7),'C_1U50':(1.1,.45),'C_10U10':(1.1,.45),'R_39K':(1.17,.45),'FB':(1.17,.45),'D_LED':(1.3,.5),
 'J_FFC':(-5.45,-3.45,5.45,2.3),'J_PH2':(-4.55,-4.7,4.55,3.3),'J_PH3':(-5.55,-4.7,5.55,3.3),'J_PH4':(-6.55,-4.7,6.55,3.3),'J_PH5':(-7.55,-4.7,7.55,3.3),'J_PH8':(-10.3,-4.52,10.3,3.35),'J_XH2':(-5.13,-4.03,5.13,4.62),'J_XH4':(-7.75,-3.95,7.75,4.55),
 'J_MX2':(-4.22,-2.95,4.22,2.25),'J_MX4':(-5.25,-2.72,5.25,2.47),'J_MX5':(-5.88,-2.72,5.88,2.47),'SW_K':(2.8,1.62),'U_ESP':(-9.0,-9.15,9.0,16.39),'U_DRV':(4.95,2.3),'U_AMP':(1.6,1.6),'U_PD':(1.55,1.6),'U_LDO':(1.85,3.35),'U_ESD':(1.55,1.45),'J_USBC':(-4.5,-5.09,4.5,2.3)}
HGT={'U_BUCK':1.0,'U_EF':1.0,'U_SW':1.25,'U_INA':1.0,'L_33':4.0,'D_TVS':2.4,'D_SK':1.3,'F_4A':2.7,'F_PTC':.7,'R_050':.7,'Q_N':1.15,'J_FFC':2.0,'C_100U':5.6,'C_220U':5.6,'C_10U50':1.8,'C_22U25':1.8,'C_22U0805':1.35,'J_XH2':8.0,'J_XH4':8.0,'J_PH2':6.4,'J_PH3':6.4,'J_PH4':6.4,'J_PH8':6.4,'J_MX2':4.5,'J_MX4':4.5,'J_MX5':4.5,'SW_K':2.0,'U_ESP':3.1,'U_DRV':1.2,'U_AMP':.8,'U_PD':.8,'U_LDO':1.8,'U_ESD':1.45,'J_USBC':3.26,'D_LED':.6,'FB':.9}
TP='TP'                                                                          # 测试点：自己画的圆焊盘
def pads_of(key):
    if key==TP: return [dict(n='1',s='ELLIPSE',x=0,y=0,w=1.5,h=1.5,r=0,hole=0)]
    g=G[LIB[key]['fp']]; out=[]
    for p in g['pads']:
        w,h=p['width']*K,p['height']*K; q=p['bbox']
        out.append(dict(n=p['padNumber'],s=p['shape'],x=p['x']*K,y=p['y']*K,w=w,h=h,r=p['rotation'],hole=(p.get('holeDiameter')or 0)*K,bb=[v*K for v in(q['minX'],q['minY'],q['maxX'],q['maxY'])]))
        if key=='J_USBC' and p['padNumber'] in('1','2','3','4'): out[-1]['hole']=.8                       # 外壳脚是穿孔（长圆孔）
    return out
def pad_shape(key,p):
    w,h=p['w'],p['h']; k=f"{key}.{p['n']}"
    if p['s']=='POLYGON' or k in POLY:
        if k in POLY and p['s']=='POLYGON': return Polygon(POLY[k]['pts']).buffer(0)
        x0,y0,x1,y1=p['bb']; return box(x0,y0,x1,y1)
    if p['s']=='ELLIPSE': g=Point(0,0).buffer(w/2,quad_segs=16)
    elif p['s']=='OVAL':
        d=min(w,h); l=max(w,h)-d; g=LineString([(-l/2,0),(l/2,0)] if w>=h else [(0,-l/2),(0,l/2)]).buffer(d/2,quad_segs=8) if l>1e-6 else Point(0,0).buffer(d/2,quad_segs=16)
    else: g=box(-w/2,-h/2,w/2,h/2)
    return affinity.translate(affinity.rotate(g,p['r'],origin=(0,0)),p['x'],p['y'])
class Part:
    def __init__(s,ref,key,nets,x,y,rot=0,label=''):
        s.ref,s.key,s.x,s.y,s.rot,s.label=ref,key,x,y,rot%360,label; ns=[p['n'] for p in pads_of(key)]; s.nets={k:v for k,v in nets.items()}
        for k in s.nets: assert k in ns,(ref,key,k,'没有这个脚',ns[:20])
    def tf(s,g): return affinity.translate(affinity.rotate(g,s.rot,origin=(0,0)),s.x,s.y)
    def pads(s):
        if not hasattr(s,'_p'): s._p=[(p['n'],s.nets.get(p['n']),s.tf(pad_shape(s.key,p)),p) for p in pads_of(s.key)]
        return s._p
    def body(s):
        if s.key==TP: b=(-.75,-.75,.75,.75)
        elif s.key in BODY: q=BODY[s.key]; b=(-q[0],-q[1],q[0],q[1]) if len(q)==2 else q
        elif s.key[:2] in('C_','R_'): b=(-.75,-.33,.75,.33)
        else: q=G[LIB[s.key]['fp']]['fullBBox']; b=[q[k]*K for k in('minX','minY','maxX','maxY')]
        return s.tf(box(*b))
    def env(s): return unary_union([s.body()]+[g for _,_,g,_ in s.pads()])
PARTS=[]
def put(ref,key,nets,x,y,rot=0,label=''): PARTS.append(Part(ref,key,nets,x,y,rot,label)); return PARTS[-1]
def group(ox,oy,phi=0):                                                          # 小组：局部坐标 → 板坐标，整组可平移、转动
    c,s=math.cos(rad(phi)),math.sin(rad(phi))
    def f(ref,key,nets,x,y,rot=0,label=''): return put(ref,key,nets,ox+x*c-y*s,oy+x*s+y*c,rot+phi,label)
    f.pt=lambda *q:[(round(ox+x*c-y*s,4),round(oy+x*s+y*c,4)) for x,y in q]
    return f
N=None
_s=importlib.util.spec_from_file_location('board',BD+'/board.py'); B=importlib.util.module_from_spec(_s)
B.__dict__.update(dict(put=put,group=group,Polygon=Polygon,Point=Point,box=box,LineString=LineString,unary_union=unary_union,affinity=affinity,math=math,np=np,pol=pol,arc=arc,N=N,PARTS=PARTS,Part=Part)); _s.loader.exec_module(B)
BASE=B.BASE; CUTS=getattr(B,'CUTS',[]); BOARD=BASE.difference(unary_union(CUTS)) if CUTS else BASE; SCREW=getattr(B,'SCREW',[]); HEAD=getattr(B,'HEAD',3.6); HOLE=getattr(B,'HOLE',1.7); GNDNET=getattr(B,'GNDNET','GND'); NOCU=list(getattr(B,'NOCU',[]))+[tabs.zone(t) for t in tabs.TABS.get(os.path.basename(BD),[])]; LOW=getattr(B,'LOW',[])
if SCREW: BOARD=BOARD.difference(unary_union([Point(s).buffer(HOLE,quad_segs=24) for s in SCREW]))
PEG=[p.tf(Point(sx*2.9,1.2056)).buffer(.3,quad_segs=12) for p in PARTS if p.key=='J_USBC' for sx in(-1,1)]     # Type-C 座子的两个塑料定位柱：封装里是 Ø0.6 的槽，不是焊盘
if PEG: BOARD=BOARD.difference(unary_union(PEG))
BYREF={p.ref:p for p in PARTS}
assert len(BYREF)==len(PARTS),'位号重复：'+str([p.ref for p in PARTS if [q.ref for q in PARTS].count(p.ref)>1])
