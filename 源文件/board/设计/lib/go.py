"""总布线（新）：地焊盘就近打孔 → 信号线和取样线协商布线 → 拉直 → 存 routed.json"""
import sys
from rt2 import *
import rt2
def padg(ref,pin):
    for n,net,g,q in BYREF[ref].pads():
        if n==str(pin): return g,((0,1,2) if q['hole'] else (0,)),net
    raise KeyError((ref,pin))
def netpads(net): return [(p.ref,n) for p in PARTS for n,m,g,q in p.pads() if m==net]
KEL=getattr(CU,'KEL',{}); KN=getattr(CU,'KN',{}); LOCAL=getattr(CU,'LOCAL',[]); LONG=getattr(CU,'LONG',[]); HOT=getattr(CU,'HOT',{}); KEEP3=getattr(CU,'KEEP3',Polygon()); NOVIA=getattr(CU,'NOVIA',Polygon()); RAILS=getattr(CU,'RAILS',()); DROP=getattr(CU,'DROP',[]); FIX=getattr(CU,'FIX',[])
NM={k:v[0] for k,v in KEL.items()}
nm=lambda n: NM.get(n,n)
@nb.njit(cache=True)
def dij(walk,src,goal,extra):
    h,w=walk.shape; g=np.full((h,w),1e9,np.float32); par=np.full((h,w),-1,np.int32); heap=[(np.float64(0.0),0)]; heap.pop(); best=1e9; bk=-1
    for y in range(h):
        for x in range(w):
            if src[y,x]: g[y,x]=0; heapq.heappush(heap,(np.float64(0.0),y*w+x))
    while heap:
        f,k=heapq.heappop(heap); y=k//w; x=k%w
        if f>g[y,x]+1e-3: continue
        if f>=best: break
        if goal[y,x] and f+extra[y,x]<best: best=f+extra[y,x]; bk=k
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                b=y+dy; a=x+dx
                if a<0 or b<0 or a>=w or b>=h or not(walk[b,a] or src[b,a]): continue
                n=f+math.hypot(dx,dy)
                if n<g[b,a]-1e-3: g[b,a]=n; par[b,a]=k; heapq.heappush(heap,(np.float64(n),b*w+a))
    out=[(0,0)]; out.pop(); k=bk
    while k>=0: out.append((k//w,k%w)); k=par[k//w,k%w]
    return best,out
def drops(want,track=(),width=.25,vr=.3,span=3.4,reuse=True):
    """want: [(位号,脚,目标层)]。底层供电宽条可以穿（会多算 1.2 mm 路程）；返回孔、短线、打不下的"""
    cu,b0=emulate(track,VIAS); new=[]; tr=[]; miss=[]; allp=[(q[2],q[1]) for p in PARTS for q in p.pads()]
    L1={n:g for n,g in cu[1].items() if n!=GNDNET}; L1[GNDNET]=b0[1].get(GNDNET)
    inner=BOARD.buffer(-(EDGE+vr)); innt=BOARD.buffer(-(EDGE+width/2)); holes=[(v[1],v[2]) for v in VIAS]+[(q[2].centroid.x,q[2].centroid.y) for p in PARTS for q in p.pads() if q[3]['hole']]
    from shapely.geometry import box as bx_
    for ref,pin,L in want:
        g,ls,net=padg(ref,pin)
        if len(ls)>1: continue
        c=g.centroid; ix,iy=cell(c.x-span,c.y-span); x0,y0=xy(ix,iy); n=int(2*span/G_)+1; win=(x0,y0,n,n); B=bx_(x0-1,y0-1,x0+n*G_+1,y0+n*G_+1); clip=lambda q: q.intersection(B) if q is not None else Polygon()
        ob=unary_union([clip(q) for k,q in L1.items() if k!=net]+[clip(q) for _,k,q in [(0,v[0],Point(v[1],v[2]).buffer(.3)) for v in new] if k!=net])
        walk=~ras(ob.buffer(width/2+C),win)&ras(clip(innt),win); src=ras(g,win); src=(src&walk) if (src&walk).any() else src
        no=[ob.buffer(vr+C),clip(NOVIA).buffer(vr)]+[clip(q).buffer(vr+C) for M in(3,4) for k,q in b0[M].items() if k!=net]+[clip(q).buffer(HR+.15 if m==net else vr+C) for q,m in allp if q.intersects(B)]+[Point(h).buffer(.62) for h in holes if B.contains(Point(h))]
        ok=~ras(unary_union(no),win)&ras(clip(inner),win)
        if L in(3,4): ok&=ras(clip(cu[L].get(net,Polygon())).buffer(-vr-.1),win)
        rails=unary_union([cu[4].get(k,Polygon()).buffer(0) for k in RAILS]); wide=unary_union([cu[4].get(k,Polygon()).buffer(-1.2).buffer(1.2) for k in RAILS]); ok&=~ras(clip(rails.difference(wide)).buffer(vr+.2),win) if net==GNDNET and RAILS else True; rail=ras(clip(wide).buffer(vr+.2),win) if net==GNDNET and RAILS else np.zeros((n,n),bool)
        ex=np.where(rail,1.2/G_,0).astype(np.float32); old=np.zeros((n,n),bool)
        if reuse:
            old=ras(unary_union([Point(v[1],v[2]).buffer(.08) for v in VIAS if v[0]==net and B.contains(Point(v[1],v[2]))]),win)&walk; ex=np.where(old,.5/G_,ex).astype(np.float32); ok=ok|old
        best,path=dij(walk,src,ok,ex)
        if not path: miss.append((ref,pin,net)); continue
        e=path[0]; k=path[-1]; pts=pull(np.array(path[::-1]),~(walk|src)); f=lambda q:(x0+q[1]*G_,y0+q[0]*G_); x,y=f(e); 
        if not old[e[0],e[1]]: v=(net,x,y)+(() if vr==.3 else (2*vr,)); new.append(v); holes.append((x,y)); VIAS.append(v)
        for a,b in zip(pts[:-1],pts[1:]): tr.append((1,net,(f(a),f(b)),width))
    return new,tr,miss
def lines(tr): return [(L,n,LineString([a,b]),w) for L,n,(a,b),w in tr if a!=b]
def kelspec(track,extra):
    cu,_=emulate(track,list(VIAS)+list(extra)); K={}; T={}                            # 取样线必须在电阻脚边 0.45 mm 内离开大铜皮
    for k,(net,at,*to) in KEL.items():
        ref,pin=at.split('.'); g,_,_=padg(ref,pin); c1=cu[1][net]; comp=[q for q in polys(c1) if q.intersects(g.buffer(-.05))][0]; pads=[padg(*t.split('.'))[0] for t in to]; fr_=unary_union([comp.intersection(g.buffer(KN.get(k,.45)))]+pads)
        K[k]=dict(net=net,comp=comp,free=fr_,bad=[c1.difference(fr_.buffer(2e-3)),cu[3].get(net),cu[4].get(net)]); T[k]=[(comp.intersection(g.buffer(.25)),(0,))]+[(p,(0,)) for p in pads]
    return K,T
def fixed(tr,vi): return [(L,nm(n),LineString([a,b]),W) for n,v in tr.items() for L,a,b in v if a!=b],[(nm(n),x,y,2*VR) for n,v in vi.items() for x,y in v]
def one(a):
    k,B,order=a; rng=np.random.default_rng(k); vc=[35,60,90,20,70,35,50,90,25,60][k%10]; B.base=(B.base*(1+.12*rng.random(B.base.shape,np.float32))).astype(np.float32); o=list(order); rng.shuffle(o)
    bad=B.run(o,vc=float(vc),grow=[1.2,1.3][k//4%2],full=[10,4,16,8][k%4],seed=k,limit=38,iters=120,pmax=[600,300,1200,600][k%4],log=False,hs=[.35,.7][k%2],stop=_S)
    if not bad: _S.set()
    if len(bad)<3: B.clean(LONG)
    tr,vi=B.result(); L=sum(math.dist(p,q) for v in tr.values() for _,p,q in v); return len(bad),L+sum(map(len,vi.values()))*2,k,bad,tr,vi
_B=None; _S=None
def _w(k): return one((k,_B,LONG))
def multi(B,order,n=9):
    import multiprocessing as mp; global _B,_S; _B=B; t=time.time(); c=mp.get_context('fork'); _S=c.Event()
    with c.Pool(n) as p: r=p.map(_w,range(n),1)
    r.sort(key=lambda x:x[:2]); print('并行',n,'次',f'{time.time()-t:.0f}s：',[(x[2],x[0],round(x[1])) for x in r],'最好的没布通：',r[0][3]); return r[0][3:]
def stitch(track,extra,gap=2.6,vr=.3):
    """补地孔：大电流地脚旁边密一点，其余地方每 gap 毫米一个。只打在顶层已经是地、第三第四层不伤信号和窄供电条的位置"""
    allv=list(VIAS)+list(extra); cu,b0=emulate(track,allv); add=[]
    fre=polys(unary_union([cu[1][GNDNET].buffer(-vr-.02)])); ok=ras(unary_union(fre)); nets=[(M,k,g) for M in(1,3,4) for k,g in b0[M].items() if k!=GNDNET]
    bad=[g.buffer(vr+CH) for M,k,g in nets]; rails=unary_union([cu[4].get(k,Polygon()) for k in RAILS]); bad.append(rails.buffer(vr+.2)); bad.append(NOVIA.buffer(vr))
    pads=[(q[2],q[1]) for p in PARTS for q in p.pads()]; bad+=[g.buffer(HR+.15 if m==GNDNET else vr+CH) for g,m in pads]; ok&=~ras(unary_union(bad)); ok&=ras(BOARD.buffer(-(EDGE+vr)))
    pts=[(v[1],v[2]) for v in allv]+[(q[2].centroid.x,q[2].centroid.y) for p in PARTS for q in p.pads() if q[3]['hole']]; gp=[(v[1],v[2]) for v in allv if v[0]==GNDNET]; big=[(q[2].centroid.x,q[2].centroid.y) for p in PARTS for q in p.pads() if q[3]['hole']]
    yy,xx=np.nonzero(ok); C_=np.c_[X0+xx*G_,Y0+yy*G_]
    from scipy.spatial import cKDTree
    d=cKDTree(np.array(pts)).query(C_)[0]>=.66
    for b in big: d&=np.hypot(*(C_-b).T)>=1.25
    C_=C_[d]; pass
    def take(c): add.append((GNDNET,float(c[0]),float(c[1]))); gp.append((c[0],c[1]))
    for k,n in HOT.items():
        ref,pin=k.split('.'); g=padg(ref,pin)[0]; have=sum(g.distance(Point(q))<.75 for q in gp); near=C_[np.hypot(*(C_-np.array(g.centroid.coords[0])).T)<4.5]
        if not len(near): continue
        import shapely; dd=shapely.distance(g,shapely.points(near)); near=near[dd<.85]; dd=dd[dd<.85]
        for i in np.argsort(dd):
            if have>=n: break
            if all(math.hypot(near[i][0]-q[0],near[i][1]-q[1])>=.72 for q in gp): take(near[i]); have+=1
    from shapely import contains_xy
    pw4=unary_union([g for k,g in cu[4].items() if k!=GNDNET and any(L==4 and n==k for L,n,_,_ in POURS)]); free=~contains_xy(pw4.buffer(.5),C_[:,0],C_[:,1]); C2_=C_[free]
    while len(C2_):
        t=cKDTree(np.array(gp)); d,_=t.query(C2_); i=int(np.argmax(np.minimum(d,gap*1.4)-1e-4*np.hypot(*(C2_-np.array([BASE.centroid.x,BASE.centroid.y])).T)))
        if d[i]<gap: break
        take(C2_[i]); C2_=C2_[d>=min(gap,d[i])] if False else C2_[d>=gap*.6]
    return add
def main(save='routed.json',vc=30.,n=9):
    global VIAS
    t0=time.time(); VIAS+=FIX; terms=lambda ns: {n:[padg(*r)[:2] for r in netpads(n)] for n in ns if n not in KEL}
    loc=[x for x in LOCAL]; lon=[x for x in LONG]; K,T=kelspec((),()); fa=[]; va=[]; trA=viA={}; badA=[]
    if loc:
        na=terms(loc); na.update({k:v for k,v in T.items() if k in loc}); A=Router(na,KEEP3,K); badA=A.run(loc,vc=vc); A.clean(loc); trA,viA=A.result(); fa,va=fixed(trA,viA); VIAS+=va
    gnd=[(p.ref,n,2) for p in PARTS for n,m,g,q in p.pads() if m==GNDNET and not q['hole'] and (p.ref,n) not in getattr(CU,'NODROP',())]; pri=getattr(CU,'PRI',{}); gnd.sort(key=lambda w:pri.get(f'{w[0]}.{w[1]}',5))
    done=set(); gg=[]
    for w in gnd:                                                                 # 盘里已经有孔的不再打
        g=padg(w[0],w[1])[0]
        if any(v[0]==GNDNET and g.contains(Point(v[1],v[2])) for v in VIAS): continue
        gg.append(w)
    new,tr0,miss=drops([tuple(d) for d in DROP]+gg,fa)
    if miss: n2,t2,miss=drops([(a,b,2 if c==GNDNET else 3) for a,b,c in miss],fa+lines(tr0),width=.2,vr=VR); new+=n2; tr0+=t2
    print('就近打孔',len(new),f'{time.time()-t0:.0f}s','打不下：',miss)
    fl=fa+lines(tr0); trB=viB={}; badB=[]; fb=[]; vb=[]
    if lon:
        K,T=kelspec(fl,()); nb_=terms(lon); nb_.update({k:v for k,v in T.items() if k in lon}); B=Router(nb_,KEEP3,K,fl,cost5=3.); badB,trB,viB=multi(B,lon,n); fb,vb=fixed(trB,viB)
    st=stitch(fl+fb,vb); print('补地孔',len(st)); new+=st
    json.dump(dict(tr={**trA,**trB},vi={**viA,**viB},drop=[list(v) for v in FIX+new],dtr=tr0,bad=badA+badB,miss=miss,w={n:W for n in [*trA,*trB]}),open(BD+'/'+save,'w')); print('总用时',f'{time.time()-t0:.0f}s','没布通',badA+badB)
if __name__=='__main__': main(n=int(os.environ.get('NP','9')))
