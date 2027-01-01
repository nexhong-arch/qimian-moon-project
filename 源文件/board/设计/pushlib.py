"""四块板的数据 → 拼板坐标（软件单位 mil）"""
import json,math,sys,os
import panel as P
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
K=.0254; LY={1:1,2:15,3:16,4:2}; NM={1:'顶',2:'内1',3:'内2',4:'底'}; r4=lambda v:round(v/K,4); r3=lambda v:round(v/K,3)
def xy(b,x,y): X,Y=P.T(b,x,y); return r4(X),r4(Y)
def pos(): return {p['ref']:[*xy(b,p['x'],p['y']),round(P.rot(b,p['rot']),4)%360] for b in P.PL for p in P.O[b]['parts']}
def src(c): c=[(r3(x),r3(y)) for x,y in c]; c=c[:-1] if c[0]==c[-1] else c; return [*c[0],'L',*[v for q in c[1:]+c[:1] for v in q]]
def outline():
    g=P.PANEL.simplify(.004); return {'外形':src(g.exterior.coords),**{f'槽{i+1}':src(r.coords) for i,r in enumerate(g.interiors)}},g
def holes(): return [[f'H{i+1}',r4(x),r4(y),r4(d)] for i,(x,y,d) in enumerate(P.SCREW+P.TOOL)]+[[f'YP{i+1}',r4(x),r4(y),r4(.6)] for i,(x,y) in enumerate(P.BITE)]
def seg(): return [[n,LY[L],*xy(b,*a),*xy(b,*c),r4(w)] for b in P.PL for n,L,a,c,w in P.O[b]['seg']]+(json.load(open(P.H+'/bridge.json')) if os.path.exists(P.H+'/bridge.json') else [])
def via(): return [[n,*xy(b,x,y),r4(.3),r4(d)] for b in P.PL for n,x,y,d in P.O[b]['via']]
def pours():
    o=[]
    for b in P.PL:
        for L in(1,2,3,4):
            for i,p in enumerate(sorted((x for x in P.O[b]['pours'] if x['L']==L),key=lambda x:x['pr'])):
                assert p['hole']==0; o.append(dict(net=p['net'],layer=LY[L],pr=i,name=f"{b}-{NM[L]}-{p['net']}-{i}",src=src([P.T(b,*q) for q in p['pts']])))
    return o
def rail():
    """边框上的平衡铜：离板边/槽边 0.6，离定位孔、光学点、邮票孔 1 以上"""
    keep=unary_union([Point(x,y).buffer(d/2+1.0) for x,y,d in P.TOOL]+[Point(x,y).buffer(2.0) for x,y in P.FID]+[Point(x,y).buffer(1.3) for x,y in P.BITE]+[P.BO[b].buffer(1.0) for b in P.BO]+[g.buffer(.8) for g in over()])
    g=P.PANEL.buffer(-.6).difference(keep).intersection(P.RAIL.buffer(-.6)).buffer(-.4).buffer(.4).simplify(.01)
    q=[k for k in (g.geoms if hasattr(g,'geoms') else [g]) if k.area>4]; o=[]
    for k in q:                                                                    # 有洞的竖着切开，变成没洞的几块
        if k.interiors:
            xs=sorted(Point(Polygon(r).centroid).x for r in k.interiors); cuts=[k.bounds[0]-1]+xs+[k.bounds[2]+1]
            for a,c in zip(cuts,cuts[1:]):
                z=k.intersection(box(a,-9,c,199)); o+=[t for t in (z.geoms if hasattr(z,'geoms') else [z]) if t.area>1]
        else: o.append(k)
    assert not any(k.interiors for k in o); return o
def over():
    """伸出板边的零件身体（天线、插口嘴）"""
    os.environ['BD']=P.H+'/main'; import bd; o=[]
    for b in P.PL:
        for p in P.O[b]['parts']:
            if p['key']==bd.TP: continue
            g=P.TG(b,bd.Part(p['ref'],p['key'],{},p['x'],p['y'],p['rot']).body())
            if g.difference(P.BO[b]).area>.01: o.append(g)
    return o
if __name__=='__main__':
    o,g=outline(); print('位置',len(pos()),'外形点',{k:(len(v)-1)//2 for k,v in o.items()},'面积差',round(g.symmetric_difference(P.PANEL).area,3)); print('孔',len(holes()),'线',len(seg()),'过孔',len(via()),'铺铜',len(pours()),'边框铜',[round(k.area) for k in rail()])
