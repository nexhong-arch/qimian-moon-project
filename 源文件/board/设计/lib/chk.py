"""独立检查：连通、间距、离边、孔距。只看几何，不看布线器自己的记录。"""
import sys,json,itertools
from shapely.strtree import STRtree
from copper import *
import copper
def polys(g): return [q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and not q.is_empty] if g is not None else []
def connect(cu,vias):
    """返回 {网络: [ [脚名…], … ]}，长度大于 1 就是断开的"""
    out={}
    vias=[*vias,*copper.FPVIA] if False else vias
    for net in {n for L in cu for n in cu[L]}:
        nodes=[(L,q) for L in cu for q in polys(cu[L].get(net))]; par=list(range(len(nodes)))
        def f(i):
            while par[i]!=i: par[i]=par[par[i]]; i=par[i]
            return i
        trees={L:([i for i,(l,q) in enumerate(nodes) if l==L]) for L in cu}; tr={L:STRtree([nodes[i][1] for i in ix]) for L,ix in trees.items()}
        def at(p): return [trees[L][k] for L in cu if trees[L] for k in tr[L].query(p,predicate='intersects')]
        for v in vias:
            if v[0]==net:
                c=at(Point(v[1],v[2]))
                for i in c[1:]: par[f(i)]=f(c[0])
        pads=[(f'{p.ref}.{n}',g.representative_point(),q['hole']) for p in PARTS for n,m,g,q in p.pads() if (m or f'~{p.ref}.{n}')==net]; grp={}
        for k,g,h in pads:
            c=at(g) if h else [trees[1][i] for i in tr[1].query(g,predicate='intersects')]
            for i in c[1:]: par[f(i)]=f(c[0])
        for k,g,h in pads:
            c=at(g) if h else [trees[1][i] for i in tr[1].query(g,predicate='intersects')]; grp.setdefault(f(c[0]) if c else k,[]).append(k)
        out[net]=list(grp.values())
    return out
def clearance(cu,lim=.125):
    bad=[]
    for L in cu:
        it=[(n,q) for n in cu[L] for q in polys(cu[L][n])]; t=STRtree([q for _,q in it])
        for i,(n,q) in enumerate(it):
            for j in t.query(q,predicate='dwithin',distance=lim):
                if j<=i or it[j][0]==n: continue
                d=q.distance(it[j][1])
                if d<lim-1e-3:
                    from shapely.ops import nearest_points
                    a,b=nearest_points(q,it[j][1]); bad.append((round(d,3),L,n,it[j][0],round(a.x,2),round(a.y,2)))
    return sorted(bad)
def edges(cu,lim=.29):
    b=BOARD.boundary; return sorted((round(q.distance(b),3),L,n,round(q.centroid.x,1),round(q.centroid.y,1)) for L in cu for n in cu[L] for q in polys(cu[L][n]) if q.distance(b)<lim)
def holes(vias,cu):
    h=[(v[0],v[1],v[2],(.3 if len(v)<5 else v[4])) for v in vias]+[(m,g.centroid.x,g.centroid.y,q['hole']) for p in PARTS for n,m,g,q in p.pads() if q['hole']]; bad=[]
    P=np.array([(a[1],a[2]) for a in h]); R=np.array([a[3]/2 for a in h])
    from scipy.spatial import cKDTree
    for i,j in cKDTree(P).query_pairs(2.0):
        d=math.dist(P[i],P[j])-R[i]-R[j]
        if d<(.25 if h[i][0]==h[j][0] else .3): bad.append((round(d,3),'孔对孔',h[i][0],h[j][0],*[round(float(x),2) for x in P[i]]))
    for L in cu:
        it=[(n,q) for n in cu[L] for q in polys(cu[L][n])]; t=STRtree([q for _,q in it])
        for n,x,y,d in h:
            c=Point(x,y)
            for k in t.query(c,predicate='dwithin',distance=d/2+.2):
                if it[k][0]!=n and it[k][1].distance(c)-d/2<.2-1e-3: bad.append((round(it[k][1].distance(c)-d/2,3),f'孔到铜 L{L}',n,it[k][0],round(x,2),round(y,2)))
    return sorted(bad)
def inpad(vias):
    out={}; t=[(f'{p.ref}.{n}',m,g) for p in PARTS for n,m,g,q in p.pads() if not q['hole']]; s=STRtree([g for *_,g in t])
    for v in vias:
        for k in s.query(Point(v[1],v[2]).buffer(.15),predicate='intersects'): out.setdefault(t[k][0],[]).append(v[0])
    return out
def report(tr,vi,full=True):
    cu,base=emulate(tr,vi); con=connect(cu,vi); op={n:g for n,g in con.items() if len(g)>1}; cl=clearance(cu); ed=edges(cu); ho=holes(vi,cu); ip=inpad(vi)
    print(f'网络 {len(con)} 个，断开 {len(op)} 个；间距不足 {len(cl)}；离边不足 {len(ed)}；孔距问题 {len(ho)}；过孔 {len(vi)}；孔打在贴片焊盘上：',{k:len(v) for k,v in ip.items()})
    if full:
        for n,g in op.items(): print('  断开',n,' | '.join(','.join(sorted(x)[:14])+('…' if len(x)>14 else '') for x in sorted(g,key=len,reverse=True)))
        for x in cl[:25]: print('  间距',x)
        for x in ed[:12]: print('  离边',x)
        for x in ho[:25]: print('  孔',x)
    return cu,op,cl,ed,ho
if __name__=='__main__':
    from finish import final
    tr,vi,d=final(); report(tr,vi)
