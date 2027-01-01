"""协商式布线（PathFinder）：先允许互相压线，逐轮加价，直到没有冲突。0.05 mm 网格，三层。
所有障碍都预先按“线中心能不能到”涨开成位图；信号线之间用计数图，增删很快。"""
import sys,time,json,math,heapq
import numpy as np, numba as nb
from skimage.draw import polygon as fillpoly
from copper import *
import copper
G_=.0508; W=.127; C=.127; VR=.254; HR=.1524; CH=.14                                # 2 mil 网格；线 5 mil、间距 5 mil、孔 12/20 mil；对焊盘和大铜皮留 0.14
X0,Y0=BASE.bounds[0]-1,BASE.bounds[1]-1; NX=int((BASE.bounds[2]+1-X0)/G_)+1; NY=int((BASE.bounds[3]+1-Y0)/G_)+1
LAY=(1,3,4); EPS=.004
def polys(g):
    if g is None or g.is_empty: return []
    return [q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and not q.is_empty]
def ras(g,win=None):
    """多边形 -> 位图。win=(x0,y0,nx,ny) 只画一小块"""
    x0,y0,nx,ny=win or (X0,Y0,NX,NY); m=np.zeros((ny,nx),np.uint8)
    for q in polys(g):
        a,b,c,d=q.bounds; j0,j1=max(0,int((b-y0)/G_)-1),min(ny,int((d-y0)/G_)+2); i0,i1=max(0,int((a-x0)/G_)-1),min(nx,int((c-x0)/G_)+2)
        if j1<=j0 or i1<=i0: continue
        cs=[np.asarray(r.coords) for r in [q.exterior,*q.interiors]]; st=np.cumsum([0]+[len(c) for c in cs]); xy_=np.concatenate(cs); scan(m,(xy_[:,0]-x0)/G_,(xy_[:,1]-y0)/G_,st,j0,j1,i0,i1)
    return m.astype(bool)
@nb.njit(cache=True)
def scan(m,xs,ys,st,j0,j1,i0,i1):
    """扫描线：每条边在每一行翻一次奇偶，再沿行累积"""
    d=np.zeros((j1-j0,i1-i0+1),np.uint8)
    for r in range(len(st)-1):
        for i in range(st[r],st[r+1]-1):
            xa,ya,xb,yb=xs[i],ys[i],xs[i+1],ys[i+1]
            if ya==yb: continue
            if ya>yb: xa,ya,xb,yb=xb,yb,xa,ya
            for j in range(max(j0,int(math.ceil(ya))),min(j1,int(math.ceil(yb)))):
                x=int(math.ceil(xa+(xb-xa)*(j-ya)/(yb-ya)))-i0
                if x<0: x=0
                if x<=i1-i0: d[j-j0,x]^=1
    for j in range(j1-j0):
        p=0
        for i in range(i1-i0):
            p^=d[j,i]
            if p: m[j+j0,i+i0]=1
def cell(x,y): return int(round((x-X0)/G_)),int(round((y-Y0)/G_))
def xy(ix,iy): return X0+ix*G_,Y0+iy*G_
def disc(r):
    n=int(r/G_)+1; a,b=np.mgrid[-n:n+1,-n:n+1]; k=(a*a+b*b)*G_*G_<r*r; return np.c_[a[k],b[k]].astype(np.int32)
@nb.njit(cache=True)
def search(hard,hv,ot,ov,hist,hvh,base,src,dst,cx,cy,rr,pen,vc,x0,y0,x1,y1):
    """src: 起点格 [l,y,x]…；dst: 目标位图；返回路径 [l,y,x]…（从终点往回）"""
    w=x1-x0; h=y1-y0; NL=3; INF=np.float32(1e18); g=np.full((NL,h,w),INF,np.float32); par=np.full((NL,h,w),-1,np.int32); heap=[(np.float64(0.0),0)]; heap.pop()
    for i in range(src.shape[0]):
        l,y,x=src[i,0],src[i,1]-y0,src[i,2]-x0
        if y<0 or x<0 or y>=h or x>=w: continue
        g[l,y,x]=0; f=math.hypot(x+x0-cx,y+y0-cy)-rr; heapq.heappush(heap,(np.float64(max(0.0,f)),(l*h+y)*w+x))
    dx=(1,-1,0,0,1,1,-1,-1); dy=(0,0,1,-1,1,-1,1,-1); s2=1.41421356; end=-1
    while heap:
        f,k=heapq.heappop(heap); x=k%w; r=k//w; y=r%h; l=r//h; gc=g[l,y,x]; hh=max(0.0,math.hypot(x+x0-cx,y+y0-cy)-rr)
        if f>gc+hh+1e-2: continue
        if dst[l,y+y0,x+x0]: end=k; break
        for d in range(8):
            a=x+dx[d]; b=y+dy[d]
            if a<0 or b<0 or a>=w or b>=h: continue
            A=a+x0; B=b+y0
            if hard[l,B,A]: continue
            c=base[l,B,A]+pen*ot[l,B,A]+hist[l,B,A]; n=gc+c*(1.0 if d<4 else s2)
            if n<g[l,b,a]-1e-3: g[l,b,a]=n; par[l,b,a]=k; heapq.heappush(heap,(np.float64(n+max(0.0,math.hypot(A-cx,B-cy)-rr)),(l*h+b)*w+a))
        if not hv[y+y0,x+x0]:
            for m in range(NL):
                if m==l or hard[m,y+y0,x+x0]: continue
                n=gc+vc+pen*4*ov[y+y0,x+x0]+hvh[y+y0,x+x0]
                if n<g[m,y,x]-1e-3: g[m,y,x]=n; par[m,y,x]=k; heapq.heappush(heap,(np.float64(n+hh),(m*h+y)*w+x))
    if end<0: return np.zeros((0,3),np.int32)
    n=0; k=end
    while k>=0: n+=1; k=par[k//w//h,(k//w)%h,k%w]
    out=np.zeros((n,3),np.int32); k=end; i=0
    while k>=0: out[i,0]=k//w//h; out[i,1]=(k//w)%h+y0; out[i,2]=k%w+x0; i+=1; k=par[k//w//h,(k//w)%h,k%w]
    return out
@nb.njit(cache=True)
def stamp(cells,dsc,mark,buf,n,NY,NX):
    """把每个格子按圆盘涨开，返回不重复的下标"""
    for i in range(cells.shape[0]):
        y,x=cells[i,0],cells[i,1]
        for j in range(dsc.shape[0]):
            b=y+dsc[j,0]; a=x+dsc[j,1]
            if a<0 or b<0 or a>=NX or b>=NY: continue
            if not mark[b,a]: mark[b,a]=1; buf[n]=b*NX+a; n+=1
    return n
class Net:
    def __init__(s,name,terms): s.name=name; s.terms=terms; s.path=[]; s.via=[]; s.st=None
class Router:
    def __init__(s,nets,keep3,kel=None,track=(),extra=(),cost5=1.7,railvia=False):
        """nets: {名字:[(形状,(层…))…]}；kel: 取样线说明；track/extra: 已经定死的线和孔"""
        t0=time.time(); s.kel=kel or {}; allv=list(VIAS)+list(extra); cu,b0=emulate(track,allv); s.cu,s.b0=cu,b0
        hard=[{} for _ in LAY]
        for i,L in enumerate(LAY):
            for n,g in cu[L].items():
                if (L,n) in SOFT or L==3: g=b0[L].get(n)
                if g is not None and not g.is_empty: hard[i][n]=g
        s.hardg=hard; rt=W/2+CH-EPS; rv=VR+CH-EPS
        cnt=np.zeros((3,NY,NX),np.int16); cv=np.zeros((NY,NX),np.int16); own={}; ownv={}
        for i in range(3):
            for n,g in hard[i].items():
                m=ras(g.buffer(rt,quad_segs=6)); cnt[i]+=m; own[i,n]=m; v=ras(g.buffer(rv,quad_segs=6)); cv+=v; ownv[i,n]=v
        inner=BOARD.buffer(-(EDGE+W/2-.02)); edge=~ras(inner); edgev=~ras(BOARD.buffer(-(EDGE+VR-.02)))
        smd=ras(unary_union([q[2].buffer(VR+.05) for p in PARTS for q in p.pads() if not q[3]['hole']])); hole=ras(unary_union([Point(v[1],v[2]).buffer(.15+HR+.25) for v in allv]+[q[2].centroid.buffer(q[3]['hole']/2+HR+.25) for p in PARTS for q in p.pads() if q[3]['hole']]))
        k3=~ras(keep3); s.H={}; s.V={}
        for name in nets:
            kk=s.kel.get(name); b=kk['net'] if kk else name; h=np.zeros((3,NY,NX),bool); v=cv.copy()
            for i in range(3): h[i]=(cnt[i]-own.get((i,b),0))>0; v-=ownv.get((i,b),np.int16(0)) if (i,b) in ownv else np.int16(0)
            if kk:                                                                # 取样线：同网络的大铜皮也算障碍，只能在电阻脚相连
                for i,g in enumerate(kk['bad']):
                    if g is None or g.is_empty: continue
                    h[i]|=ras(g.buffer(rt,quad_segs=6)); v+=ras(g.buffer(rv,quad_segs=6))
                h[0]&=~ras(kk['free'])|((cnt[0]-own.get((0,b),0))>0); v+=ras(kk['comp'].buffer(VR+.05))
            h|=edge; h[1]|=k3; s.H[name]=h; s.V[name]=(v>0)|edgev|smd|hole
        s.base=np.ones((3,NY,NX),np.float32); s.base[1]*=1.1
        g5=unary_union([cu[4][n] for l,n in SOFT if l==4 and n!=GNDNET and n in cu[4]]); s.base[2]=np.where(ras(g5),cost5,1.0) if not g5.is_empty else 1.0
        s.ot=np.zeros((3,NY,NX),np.int16); s.ov=np.zeros((NY,NX),np.int16); s.hist=np.zeros((3,NY,NX),np.float32); s.hvh=np.zeros((NY,NX),np.float32)
        s.mark=np.zeros((NY,NX),np.uint8); s.buf=np.zeros(NY*NX,np.int64); s.dT=disc(W+C-EPS); s.dTV=disc(VR+W/2+C-EPS); s.dVV=disc(max(2*VR+C,2*HR+.25)-EPS); s.dst=np.zeros((3,NY,NX),np.uint8)
        s.N={n:Net(n,t) for n,t in nets.items()}; s.dead=[]
        for n,N in s.N.items():
            N.cells=[]
            for g,ls in N.terms:
                m=ras(g.buffer(-.04) if g.area>.05 else g)
                if not m.any(): c=cell(g.centroid.x,g.centroid.y); m[c[1],c[0]]=True
                yy,xx=np.nonzero(m); q=np.concatenate([np.c_[np.full(len(yy),l),yy,xx] for l in ls]).astype(np.int32); q=q[~s.H[n][q[:,0],q[:,1],q[:,2]]]
                if not len(q): print('  焊盘被堵死',n,round(g.centroid.x,2),round(g.centroid.y,2)); s.dead.append(n)
                N.cells.append(q)
        s.prep=time.time()-t0
    def put(s,N,sg):
        if N.st is None:
            st=[]
            for l in range(3):
                n=0; p=N.path[N.path[:,0]==l][:,1:] if len(N.path) else np.zeros((0,2),np.int32)
                if len(p): n=stamp(np.ascontiguousarray(p),s.dT,s.mark,s.buf,n,NY,NX)
                if len(N.via): n=stamp(N.via,s.dTV,s.mark,s.buf,n,NY,NX)
                q=s.buf[:n].copy(); s.mark.ravel()[q]=0; st.append(q)
            n=0
            if len(N.path): n=stamp(np.ascontiguousarray(N.path[:,1:]),s.dTV,s.mark,s.buf,n,NY,NX)
            if len(N.via): n=stamp(N.via,s.dVV,s.mark,s.buf,n,NY,NX)
            q=s.buf[:n].copy(); s.mark.ravel()[q]=0; st.append(q); N.st=st
        for l in range(3): s.ot[l].ravel()[N.st[l]]+=sg
        s.ov.ravel()[N.st[3]]+=sg
    def rip(s,N):
        if N.st is not None: s.put(N,-1); N.st=None; N.path=np.zeros((0,3),np.int32); N.via=np.zeros((0,2),np.int32); N.runs=[]
    def route(s,N,pen,vc):
        H,V=s.H[N.name],s.V[N.name]; cs=N.cells; cen=[c[:,1:].mean(0) if len(c) else np.zeros(2) for c in cs]; rr=[np.hypot(*(c[:,1:]-m).T).max() if len(c) else 0 for c,m in zip(cs,cen)]
        tree=[cs[0]]; done=[0]; left=list(range(1,len(cs))); paths=[]; vias=[]; runs=[]; pin=[]
        while left:
            j=min(left,key=lambda j:min(np.hypot(*(cen[j]-cen[k])) for k in done)); left.remove(j); c=cs[j]; s.dst[c[:,0],c[:,1],c[:,2]]=1; src=np.concatenate(tree)
            allc=np.concatenate([src,c]); mg=int(9/G_); y0,x0=np.maximum(allc[:,1:].min(0)-mg,0); y1,x1=np.minimum(allc[:,1:].max(0)+mg,(NY-1,NX-1))
            p=search(H,V,s.ot,s.ov,s.hist,s.hvh,s.base,src,s.dst,float(cen[j][1]),float(cen[j][0]),float(rr[j]),pen,vc,int(x0),int(y0),int(x1),int(y1)); s.dst[c[:,0],c[:,1],c[:,2]]=0
            if not len(p): return False
            p=p[::-1]; tree+=[c,p]; done.append(j); paths.append(p)
            if len(p)==1: pin.append(tuple(p[0,1:]))                                # 已有的线正好穿过这个焊盘：把这一点钉住
            d=np.nonzero(p[1:,0]!=p[:-1,0])[0]; vias+=[p[i,1:] for i in d]; k=0
            for i in list(d)+[len(p)-1]:
                if i>k: runs.append((int(p[k,0]),p[k:i+1,1:].copy()))
                k=i+1
        N.path=np.concatenate(paths).astype(np.int32) if paths else np.zeros((0,3),np.int32); N.via=np.unique(np.array(vias,np.int32).reshape(-1,2),axis=0); N.runs=runs; N.pin=pin; N.st=None; s.put(N,1); return True
    def conflict(s,N):
        p=N.path; a=s.ot[p[:,0],p[:,1],p[:,2]]>1 if len(p) else np.zeros(0,bool); b=s.ov[N.via[:,0],N.via[:,1]]>1 if len(N.via) else np.zeros(0,bool); return a,b
    def run(s,order,iters=60,vc=10.0,pen=.4,grow=1.35,pmax=60,log=True,limit=100,full=0,seed=None,hs=.35,stop=None):
        t0=time.time(); fail=set(); n=0; best=None; rng=np.random.default_rng(seed); order=list(order)
        for it in range(iters):
            if seed is not None and it: rng.shuffle(order)
            todo=[]
            for x in order:
                N=s.N[x]
                if x in fail or x in s.dead: continue
                if it==0: todo.append(x); continue
                a,b=s.conflict(N)
                if a.any() or b.any(): todo.append(x)
            if not todo: break
            if it:
                if it<full: todo2=[x for x in order if x not in fail and x not in s.dead]
                else: todo2=todo
                for x in todo:                                                    # 记住哪里挤
                    N=s.N[x]; a,b=s.conflict(N); q=N.path[a]
                    for l in range(3):
                        c=np.ascontiguousarray(q[q[:,0]==l][:,1:])
                        if len(c): m=stamp(c,D3,s.mark,s.buf,0,NY,NX); k=s.buf[:m]; s.hist[l].ravel()[k]+=hs; s.mark.ravel()[k]=0
                    for y,z in N.via[b]: s.hvh[max(0,y-4):y+5,max(0,z-4):z+5]+=3.0
            for x in (todo2 if it else todo):
                N=s.N[x]
                if it>=max(1,full):
                    a,b=s.conflict(N)
                    if not(a.any() or b.any()): continue
                s.rip(N); n+=1
                if not s.route(N,pen,vc): fail.add(x); print('  硬障碍下走不通',x)
            if stop is not None and stop.is_set(): break
            if log and(it<3 or it%5==4): print(f'  第 {it+1} 轮：重走 {len(todo)} 根，压价 {pen:.1f}，{time.time()-t0:.0f}s')
            pen=min(pmax,pen*grow)
            if time.time()-t0>limit: print('  到时间上限'); break
        bad=[x for x in order if x in fail or x in s.dead or any(q.any() for q in s.conflict(s.N[x]))]
        if log: print(f'布线：{it+1} 轮 {n} 次，准备 {s.prep:.0f}s + 布线 {time.time()-t0:.0f}s，没布通：{bad}')
        return bad
    def clean(s,order):
        """拉直：在不碰别人的前提下换成长直线；拉两遍"""
        for _ in range(2):
            for x in order:
                N=s.N[x]
                if N.st is None: continue
                s.put(N,-1); new=[]; anc={tuple(p[k]) for _,p in N.runs for k in(0,-1)}|set(N.pin); runs=[]
                for l,p in N.runs:                                                # 三岔路口的接点不能动：在那里断开分别拉直
                    cut=[0]+[i for i in range(1,len(p)-1) if tuple(p[i]) in anc]+[len(p)-1]; runs+=[(l,p[a:b+1]) for a,b in zip(cut[:-1],cut[1:]) if b>a]
                for l,p in runs:
                    B=grow1(s.H[x][l]|(s.ot[l]>0)); new.append((l,pull(p.astype(np.int64),B)))
                N.runs=new; pp=[]
                for l,p in new:
                    for a,b in zip(p[:-1],p[1:]):
                        m=max(abs(a-b))+1; pp.append(np.c_[np.full(m,l),np.round(np.linspace(a[0],b[0],m)),np.round(np.linspace(a[1],b[1],m))])
                N.path=np.concatenate(pp).astype(np.int32) if pp else np.zeros((0,3),np.int32); N.st=None; s.put(N,1)
    def result(s):
        tr={}; vi={}
        for x,N in s.N.items():
            if N.st is None: continue
            tr[x]=[(LAY[l],xy(a[1],a[0]),xy(b[1],b[0])) for l,p in N.runs for a,b in zip(p[:-1].tolist(),p[1:].tolist())]; vi[x]=[xy(b,a) for a,b in N.via.tolist()]
        return tr,vi
@nb.njit(cache=True)
def _free(B,ay,ax,by,bx):
    m=max(abs(ay-by),abs(ax-bx))*2+1
    for i in range(m):
        t=i/(m-1) if m>1 else 0.0
        if B[int(np.floor(ay+(by-ay)*t+.5)),int(np.floor(ax+(bx-ax)*t+.5))]: return False
    return True
def grow1(b):
    c=b.copy(); c[1:]|=b[:-1]; c[:-1]|=b[1:]; c[:,1:]|=b[:,:-1]; c[:,:-1]|=b[:,1:]; return c
def pull(p,B):
    """动态规划：在折线点里挑一串，段数少、长度短（每个拐点罚 6 格）"""
    n=len(p); idx=list(range(0,n,max(1,n//160)))
    if idx[-1]!=n-1: idx.append(n-1)
    m=len(idx); q=p[idx]; best=np.full(m,1e18); prev=np.zeros(m,int); best[0]=0
    for j in range(1,m):
        for i in range(j):
            c=best[i]+math.hypot(*(q[j]-q[i]))+6
            if c<best[j]-1e-9 and _free(B,q[i][0],q[i][1],q[j][0],q[j][1]): best[j]=c; prev[j]=i
        if best[j]>1e17:                                                          # 抽样点之间看不见：老实沿原路
            best[j]=best[j-1]+99; prev[j]=-(j)
    out=[m-1]; j=m-1; pts=[q[j]]
    while j>0:
        if prev[j]<0:
            seg=p[idx[j-1]:idx[j]][::-1]; pts+=list(seg); j=j-1
        else: j=prev[j]; pts.append(q[j])
    r=np.array(pts[::-1]); k=np.r_[True,(np.diff(r,axis=0)!=0).any(1)]; r=r[k]
    keep=[0]                                                                      # 合并共线
    for i in range(1,len(r)-1):
        a,b=r[i]-r[keep[-1]],r[i+1]-r[i]
        if a[0]*b[1]-a[1]*b[0]!=0 or (a*b).sum()<0: keep.append(i)
    if len(r)>1: keep.append(len(r)-1)
    return r[keep]
D3=disc(.17)
