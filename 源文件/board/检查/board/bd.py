"""分电板：元件、网络、摆放。坐标 = 整机坐标（毫米，原点在机器中轴，+x 右，+y 后），和三维模型同一套。
每个小组有自己的朝向：组内 +y 指向板外沿，+x 指向角度变小的一侧（面朝外沿看的右手边）。"""
import json, math, os
import numpy as np
from shapely.geometry import Polygon, Point, box, LineString
from shapely import affinity
from shapely.ops import unary_union
H=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(H+'/parts.json')); LIB=D['parts']; G=D['geo']['f']; K=.0254
rad=math.radians
A0,A1=60.5,169.8; R0,R1=49.6,68.2; RL,RR=2.6,2.0
def pol(r,a): return r*math.cos(rad(a)), r*math.sin(rad(a))
def arc(r,a,b,n=240): t=np.radians(np.linspace(a,b,n)); return np.c_[r*np.cos(t),r*np.sin(t)]
def rbox(r,a,lr,lt,rr=0,grow=0):                                                  # 极坐标矩形：lr 径向，lt 切向，rr 圆角
    g=box(-lt/2-grow,-lr/2-grow,lt/2+grow,lr/2+grow)
    if rr: g=g.buffer(-rr).buffer(rr,quad_segs=16)
    return affinity.translate(affinity.rotate(g,a-90,origin=(0,0)),*pol(r,a))
def outline():
    b=Polygon(np.vstack([arc(R1,A0,A1),arc(R0,A1,A0)])); b0=b; b=b.buffer(-1.0).buffer(1.0,quad_segs=16)      # 四个外角倒 1 mm
    for r_,a in((RL,A1),(RR,A0)): z=Point(pol(R1,a)).buffer(6); b=b.difference(z).union(b0.buffer(-r_).buffer(r_,quad_segs=32).intersection(z)).buffer(.001).buffer(-.001)      # 两头靠外的角倒大一点：总长压到 99.5，好进嘉立创 10 厘米那一档
    cuts=[Point(pol(58.0,135)).buffer(4.8,quad_segs=32)]+[Point(pol(64.6,a)).buffer(1.7,quad_segs=24) for a in(66,114,142)]
    cuts+=[rbox(55.4,90,7.0,14.6,1.0), rbox(49.0,110,5.0,10.4,1.0), rbox(68.8,160.4,4.0,8.0,1.0)]        # 走线窗、排线缺口、外沿缺口（加宽到 8，圆角不碰原来 6 宽的位置）
    return b, cuts
BASE,CUTS=outline(); BOARD=BASE.difference(unary_union(CUTS))
SCREW=[pol(64.6,a) for a in(66,114,142)]; HEAD=3.6                                 # 螺钉头禁放半径
UNDER=[(pol(52.6,72),1.8),(pol(52.6,131),1.8),(pol(63.6,100),1.8)]+[(pol(64.6,a),3.1) for a in(66,114,142)]+[(pol(58.94,a),3.5) for a in(75.26,104.74)]   # 板底顶着的塑料柱
# ---------------------------------------------------------------- 自己画的焊盘
# 圆＝正极/信号，方＝地
OWN={'W_TH':[('1','ELLIPSE',0,0,1.9,1.9,0,1.1)],'W_TG':[('1','RECT',0,0,1.9,1.9,0,1.1)],'W_SM':[('1','OVAL',0,0,1.7,1.5,0,0)],'W_SG':[('1','RECT',0,0,1.7,1.5,0,0)],'W_SS':[('1','OVAL',0,0,1.7,1.1,0,0)],
     'JP':[('1','RECT',-1.4,0,2.4,4.0,0,0),('2','RECT',1.4,0,2.4,4.0,0,0)]}
OWNB={'W_TH':(-.95,-.95,.95,.95),'W_TG':(-.95,-.95,.95,.95),'W_SM':(-.85,-.75,.85,.75),'W_SG':(-.85,-.75,.85,.75),'W_SS':(-.85,-.55,.85,.55),'JP':(-2.75,-2.15,2.75,2.15)}
# 真实外形（查重叠用，半宽），比丝印框准
BODY={'U_BUCK':(1.8,1.8),'U_EF':(1.55,1.45),'U_SW':(1.5,1.75),'U_INA':(2.55,2.55),'L_33':(4.45,4.25),'D_TVS':(3.45,1.4),'D_SK':(2.3,.95),'F_4A':(3.8,1.5),'F_PTC':(2.05,.9),'R_050':(2.1,.87),
      'Q_N':(1.5,1.5),'C_100U':(3.35,3.35),'RT_10K':(1.17,.45),'C_10U50':(2.35,.88),'C_22U25':(2.35,.88),'C_22U0805':(1.72,.7),'C_1U50':(1.1,.45),'C_10U10':(1.1,.45),'R_36K':(1.17,.45)}
HGT={'U_BUCK':1.0,'U_EF':1.0,'U_SW':1.25,'U_INA':1.0,'L_33':4.0,'D_TVS':2.4,'D_SK':1.3,'F_4A':2.7,'F_PTC':.7,'R_050':.7,'Q_N':1.15,'J_FFC':2.0,'C_100U':5.6,'C_10U50':1.8,'C_22U25':1.8,'C_22U0805':1.35}
def pads_of(key):
    if key in OWN: return [dict(n=n,s=s,x=x,y=y,w=w,h=h,r=r,hole=o) for n,s,x,y,w,h,r,o in OWN[key]]
    g=G[LIB[key]['fp']]; out=[]
    for p in g['pads']:
        w,h=p['width']*K,p['height']*K
        out.append(dict(n=p['padNumber'],s=p['shape'],x=p['x']*K,y=p['y']*K,w=w,h=h,r=p['rotation'],hole=(p.get('holeDiameter')or 0)*K,bb=[v*K for v in(p['bbox']['minX'],p['bbox']['minY'],p['bbox']['maxX'],p['bbox']['maxY'])]))
    return out
POLY={}                                                                          # 异形焊盘的真实轮廓（从封装源码里取）
if os.path.exists(H+'/poly.json'): POLY=json.load(open(H+'/poly.json'))
CORNER={'W_TG':.475,'W_SG':.1875}
def pad_shape(key,p):
    w,h=p['w'],p['h']
    if p['s']=='POLYGON':
        k=f"{key}.{p['n']}"
        if k in POLY: return Polygon(POLY[k])
        x0,y0,x1,y1=p['bb']; return box(x0,y0,x1,y1)
    if p['s']=='ELLIPSE': g=Point(0,0).buffer(w/2,quad_segs=16)
    elif p['s']=='OVAL':
        d=min(w,h); l=max(w,h)-d; g=LineString([(-l/2,0),(l/2,0)] if w>=h else [(0,-l/2),(0,l/2)]).buffer(d/2,quad_segs=8)
    else:
        g=box(-w/2,-h/2,w/2,h/2); k=CORNER.get(key,0)                                  # 地线方焊盘的圆角
        if k: g=g.buffer(-k).buffer(k,quad_segs=10)
    return affinity.translate(affinity.rotate(g,p['r'],origin=(0,0)),p['x'],p['y'])
class Part:
    def __init__(s,ref,key,nets,at,rot,phi,note=''):
        s.ref,s.key,s.nets,s.note=ref,key,nets,note; s.phi=phi; c,n=math.cos(rad(phi)),math.sin(rad(phi)); s.x,s.y=at[0]*c-at[1]*n,at[0]*n+at[1]*c; s.rot=(phi+rot)%360; s.at=at
    def tf(s,g): return affinity.translate(affinity.rotate(g,s.rot,origin=(0,0)),s.x,s.y)
    def pads(s): return [(p['n'],s.nets.get(p['n']),s.tf(pad_shape(s.key,p)),p) for p in pads_of(s.key)]
    def body(s):
        if s.key in OWNB: b=OWNB[s.key]
        elif s.key in BODY: a,h=BODY[s.key]; b=(-a,-h,a,h)
        else: q=G[LIB[s.key]['fp']]['fullBBox']; b=[q[k]*K for k in('minX','minY','maxX','maxY')]
        if s.key in('R_050',) or s.key[:2] in('C_','R_') and s.key not in BODY: b=(-.75,-.33,.75,.33)
        if s.key=='J_FFC': b=(-5.45,-3.45,5.45,2.3)
        return s.tf(box(*b))
PARTS=[]
def grp(phi_theta):                                                               # 小组：按角度定朝向
    phi=phi_theta-90
    def put(ref,key,nets,x,y,rot=0,note=''): PARTS.append(Part(ref,key,nets,(x,y),rot,phi,note))
    return put
def polar(ref,key,nets,r,a,rot=0,note=''): PARTS.append(Part(ref,key,nets,(0,r),rot,a-90,note))
from place import *                                                              # 摆放表单独放，方便反复调
place(grp,polar)
BYREF={p.ref:p for p in PARTS}
assert len(BYREF)==len(PARTS), '位号重复'
