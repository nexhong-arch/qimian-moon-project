"""只看给工厂的文件（Gerber＋钻孔）：把铜皮还原出来，对照网络表查断开、短路、离边、间距。拼板坐标"""
import sys,time,os,glob,math
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/lib',H+'/lib']
import gerb, panel as PNL
from concurrent.futures import ProcessPoolExecutor
from shapely.geometry import Point,Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import affinity
def polys(g): return [q for q in(g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>1e-6]
def one(a): L,p=a; return L,gerb.parse(open(p).read())
def pads():
    os.environ['BD']=H+'/main'; import bd; o=[]
    for b in PNL.PL:
        for q in PNL.O[b]['parts']:
            p=bd.Part(q['ref'],q['key'],q['nets'],q['x'],q['y'],q['rot'])
            for n,net,g,r in p.pads(): o.append((p.ref,n,net or f'~{p.ref}.{n}',PNL.TG(b,g),r['hole']))
    return o
def main(d):
    t=time.time()
    with ProcessPoolExecutor(4) as ex: R=dict(ex.map(one,[(L,f'{d}/{f}') for L,f in gerb.CU.items()]))
    dr={k:gerb.drill(open(f'{d}/{f}').read()) if os.path.exists(f'{d}/{f}') else [] for k,f in dict(pth='Drill_PTH_Through.DRL',via='Drill_PTH_Through_Via.DRL',npth='Drill_NPTH_Through.DRL').items()}
    from collections import Counter
    print('解析',round(time.time()-t,1),'秒；孔',{k:dict(Counter(round(h[2],2) for h in v)) for k,v in dr.items()})
    hol=[Point(h[0],h[1]).buffer(h[2]/2) if len(h)<4 else __import__('shapely').LineString([(h[0],h[1]),(h[3],h[4])]).buffer(h[2]/2) for h in dr['npth']]
    PB=PNL.PANEL; e=PB.boundary; hu=unary_union(hol); edge=9; gap=9
    for L in(1,2,3,4): g=R[L][0]; edge=min(edge,g.distance(e)); print('层',L,'铜',round(g.area),'mm²，块',len(polys(g)),'离板边最小',round(g.distance(e),3),'离不镀铜孔最小',round(g.distance(hu),3),'出界',round(g.difference(PB).area,4))
    nodes=[(L,q) for L in(1,2,3,4) for q in polys(R[L][0])]; par=list(range(len(nodes)))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    ix={L:[i for i,(l,_) in enumerate(nodes) if l==L] for L in R}; tr={L:STRtree([nodes[i][1] for i in ix[L]]) for L in R}
    at=lambda p,Ls=(1,2,3,4):[ix[L][k] for L in Ls for k in tr[L].query(p,predicate='intersects')]
    for h in dr['pth']+dr['via']:
        c=at(Point(h[0],h[1]).buffer(h[2]/2+.02))
        for i in c[1:]: par[f(i)]=f(c[0])
    own={}; bad=[]; np=0
    for ref,n,net,g,hole in pads():
        np+=1; c=at(g.representative_point() if not hole else g,(1,) if not hole else (1,2,3,4))
        if not c: bad.append(('没有铜',ref,n)); continue
        own.setdefault(net,{}).setdefault(f(c[0]),[]).append(f'{ref}.{n}')
    op={n:v for n,v in own.items() if len(v)>1}; rev={}
    for n,v in own.items():
        for r in v: rev.setdefault(r,[]).append(n)
    sh=[v for v in rev.values() if len(v)>1]; print('焊盘',np,'网络',len([n for n in own if n[0]!='~']),'断开',len(op),{n:[x[:6] for x in v.values()] for n,v in list(op.items())[:6]},'短路',sh[:6],'缺铜',bad[:6])
    lone=[(nodes[i][0],round(nodes[i][1].area,2),[round(v,1) for v in nodes[i][1].centroid.coords[0]]) for i in range(len(nodes)) if f(i) not in rev]; print('没接脚的铜块',len(lone),lone[:22])
    for L in(1,2,3,4):
        it=[(f(i),nodes[i][1]) for i in ix[L]]; m=[]
        for a,(ra,q) in enumerate(it):
            for k in tr[L].query(q,predicate='dwithin',distance=.15):
                if k>a: m.append((round(q.distance(it[k][1]),3),rev.get(ra,['?'])[0],rev.get(it[k][0],['?'])[0]))
        m.sort(); n=[x for x in m if x[1]!=x[2]]; print('层',L,'最近的两块铜',m[:1],'；不同网络最近',n[:2]); gap=min([gap]+[x[0] for x in n])
    print(round(time.time()-t,1),'秒'); return dict(断=list(op),短=sh,缺=bad,间距=gap,离边=edge,焊盘=np,网络=len([n for n in own if n[0]!='~']),孔=dr)
if __name__=='__main__': main(sys.argv[1])
