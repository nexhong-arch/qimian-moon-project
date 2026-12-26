"""用 Gerber 还原的铜皮做：离边、连通（对照网络表）、间距"""
import sys,time; import gerb; sys.path.insert(0,'board')
from bd import *
from shapely.strtree import STRtree
def polys(g): return [q for q in(g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>1e-6]
def main(d):
    t=time.time(); R,dr=gerb.load(d); print('解析',round(time.time()-t,1),'秒；孔',{k:len(v) for k,v in dr.items()}); b=BOARD.boundary; N=unary_union([Point(h[0],h[1]).buffer(h[2]/2+.02) for h in dr['npth']]); R={L:(v[0].difference(N),*v[1:]) for L,v in R.items()}      # 螺丝孔里的铜会被钻掉，不算
    for L in R: print('层',L,'铜面积',round(R[L][0].area,1),'块数',len(polys(R[L][0])),'离边最小',round(R[L][0].distance(b),3),'出界',round(R[L][0].difference(BOARD).area,4))
    nodes=[(L,q) for L in R for q in polys(R[L][0])]; par=list(range(len(nodes)))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    ix={L:[i for i,(l,_) in enumerate(nodes) if l==L] for L in R}; tr={L:STRtree([nodes[i][1] for i in ix[L]]) for L in R}
    at=lambda p,Ls=(1,2,3,4):[ix[L][k] for L in Ls for k in tr[L].query(p,predicate='intersects')]
    for h in dr['pth']+dr['via']:
        c=at(Point(h[0],h[1]).buffer(h[2]/2+.02))
        for i in c[1:]: par[f(i)]=f(c[0])
    own={}; bad=[]
    for p in PARTS:
        for n,net,g,q in p.pads():
            net=net or f'~{p.ref}.{n}'; c=at(g.representative_point() if not q['hole'] else g,(1,) if not q['hole'] else (1,2,3,4))
            if not c: bad.append(('没有铜',p.ref,n)); continue
            own.setdefault(net,{}).setdefault(f(c[0]),[]).append(f'{p.ref}.{n}')
    op={n:v for n,v in own.items() if len(v)>1}; rev={}
    for n,v in own.items():
        for r in v: rev.setdefault(r,[]).append(n)
    sh=[v for v in rev.values() if len(v)>1]; print('网络',len(own),'断开',{n:[x[:8] for x in v.values()] if len(v)<6 else len(v) for n,v in op.items()},'短路',sh,'缺铜',bad)
    lone=[(nodes[i][0],round(nodes[i][1].area,2),[round(v,1) for v in nodes[i][1].centroid.coords[0]]) for i in range(len(nodes)) if f(i) not in rev]; print('没接任何脚的铜块',len(lone),lone[:12])
    gap=[]
    for L in R:
        it=[(f(i),nodes[i][1]) for i in ix[L]]; m=[]
        for a,(ra,q) in enumerate(it):
            for k in tr[L].query(q,predicate='dwithin',distance=.15):
                if k>a: m.append((round(q.distance(it[k][1]),3),rev.get(ra,['?'])[0],rev.get(it[k][0],['?'])[0]))
        m.sort(); print('层',L,'铜块最小间距',m[:4]); gap+=[x[0] for x in m if x[1]!=x[2]]
    return dict(R=R,dr=dr,断=op,短=sh,缺=bad,间距=min(gap) if gap else .15,网络=len(own))
if __name__=='__main__': main(sys.argv[1])
