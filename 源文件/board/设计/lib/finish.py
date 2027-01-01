"""精修：按真实几何距离拉直、加宽。读 routed.json，写 final.json（每段自带线宽）"""
import sys
from chk import *
from go import KEL,KN,padg,NM,nm
import shapely
from shapely import prepare
SP=.127; ED=.285; MAXW=getattr(CU,'MAXW',{})
def run(src='routed.json',dst='final.json'):
    d=json.load(open(BD+'/'+src)); vi=[tuple(v) for v in d['drop']]+list(VIAS)+[(nm(n),x,y,.508) for n,v in d['vi'].items() for x,y in v]; fix=[(L,n,LineString([a,b]),w) for L,n,(a,b),w in d['dtr'] if a!=b]
    segs={n:[(L,tuple(a),tuple(b),.127) for L,a,b in v if a!=b] for n,v in d['tr'].items()}
    def world(skip):
        """每层：别的网络的焊盘、孔、线（地的铺铜会自动让，不算）；同网络的大铜皮对取样线也算"""
        tr=fix+[(L,nm(n),LineString([a,b]),w) for n,v in segs.items() if n!=skip for L,a,b,w in v]; return tr
    base={}; net0=lambda p,n,m: m or f'~{p.ref}.{n}'
    P={L:[] for L in(1,3,4)}
    for p in PARTS:
        for n,m,g,q in p.pads():
            for L in((1,3,4) if q['hole'] else (1,)): P[L].append((net0(p,n,m),g,.14))
    for v in vi:
        for L in(1,3,4): P[L].append((v[0],Point(v[1],v[2]).buffer((v[3] if len(v)>3 else .6)/2),SP))
    cu0,_=emulate(fix+[(L,nm(n),LineString([a,b]),w) for n,v in segs.items() for L,a,b,w in v],vi)
    for L in(1,4):                                                                # 手画的大铜皮
        for n,g in cu0[L].items():
            if (L,n) not in SOFT: P[L].append((n,g,.15))
    edge=BOARD.boundary; prepare(edge); st=[0,0]
    def obst(name,L):
        net=nm(name); o=[(g,c) for n,g,c in P[L] if n!=net]+[(ln.buffer(w/2),SP) for l,n,ln,w in world(name) if l==L and n!=net]
        if name in KEL:              # 取样线不许贴着自己网络的大铜皮跑
            own=[g for n,g,c in P[L] if n==net and c==.15]
            if L==1:
                r=padg(*KEL[name][1].split('.'))[0].buffer(KN.get(name,.45)); own=[g.difference(r).buffer(-1e-3) for g in own]
            o+=[(g,.15) for g in own if not g.is_empty]
        t={}
        for g,c in o: t.setdefault(c,[]).append(g)
        t=[(unary_union(g),c) for c,g in t.items()]; [prepare(g) for g,_ in t]; return t
    def ok(a,b,w,ob): s=LineString([a,b]); return all(not g.dwithin(s,w/2+c-1e-6) for g,c in ob) and s.distance(edge)>=ED+w/2-1e-6
    def chain(v):
        """把首尾相接的线段串成折线；三岔点、换层点断开"""
        deg={}
        for L,a,b,w in v:
            for q in(a,b): deg[L,q]=deg.get((L,q),0)+1
        left=list(v); out=[]
        while left:
            L,a,b,w=left.pop(0); pts=[a,b]; go=True
            while go:
                go=False
                for i,(l,p,q,_) in enumerate(left):
                    if l!=L: continue
                    for end,new in((0,None),(-1,None)):
                        e=pts[end]
                        if deg[L,e]!=2 or any(g.covers(Point(e)) for g in own_[L]) or any(math.dist(e,(x[1],x[2]))<1e-3 for x in vi if x[0]==net_): continue
                        if p==e or q==e:
                            o=q if p==e else p; pts=[o]+pts if end==0 else pts+[o]; left.pop(i); go=True; break
                    if go: break
            out.append((L,pts))
        return out
    for rnd in range(2):
        for name in segs:
            net_=nm(name); own_={L:[g for n,g,c in P[L] if n==net_ and c==.14] for L in(1,3,4)}; new=[]; OB={}
            for L,pts in chain(segs[name]):
                if L not in OB: OB[L]=obst(name,L)
                n=len(pts); st[0]+=n-1; best=[0]+[1e9]*(n-1); prev=[0]*n
                for j in range(1,n):
                    for i in range(j):
                        c=best[i]+math.dist(pts[i],pts[j])+.35
                        if c<best[j]-1e-9 and (j==i+1 or ok(pts[i],pts[j],.127,OB[L])): best[j]=c; prev[j]=i
                k=n-1; q=[pts[k]]
                while k: k=prev[k]; q.append(pts[k])
                q=q[::-1]; st[1]+=len(q)-1; new.append((L,q))
            segs[name]=[(L,a,b,.127) for L,q in new for a,b in zip(q[:-1],q[1:])]
    n0=sum(len(v) for v in segs.values())
    for name in segs:                                                              # 加宽：整条折线用同一个宽度，且加宽后和别人仍有 0.15
        net_=nm(name); own_={L:[g for n,g,c in P[L] if n==net_ and c==.14] for L in(1,3,4)}; new=[]; OB={}
        for L,pts in chain(segs[name]):
            if L not in OB: OB[L]=[(g,max(c,.15)) for g,c in obst(name,L)]
            w=.127
            for t in(.3,.25,.2,.15):
                if t<=MAXW.get(name,.2)+1e-9 and all(ok(a,b,t,OB[L]) for a,b in zip(pts[:-1],pts[1:])): w=t; break
            new+=[(L,a,b,w) for a,b in zip(pts[:-1],pts[1:])]
        segs[name]=new
    out=dict(seg=[(n,nm(n),L,list(a),list(b),w) for n,v in segs.items() for L,a,b,w in v]+[('地/电源短线',n,L,list(a),list(b),w) for L,n,(a,b),w in d['dtr'] if a!=b],via=[[v[0],v[1],v[2],v[3] if len(v)>3 else .6] for v in vi],bad=d['bad'])
    json.dump(out,open(BD+'/'+dst,'w')); ws={}
    for *_,w in out['seg']: ws[w]=ws.get(w,0)+1
    print('线段',st[0]//2,'→',n0,'宽度分布',ws,'孔',len(out['via'])); return out
def final(fn='final.json'):
    d=json.load(open(BD+'/'+fn)); d['via']=[v for v in d['via'] if v[0]!=GNDNET or not any(z.distance(Point(v[1],v[2]))<v[3]/2+.2 for z in NOCU)]; return [(L,n,LineString([a,b]),w) for _,n,L,a,b,w in d['seg']],[tuple(v) for v in d['via']],d
if __name__=='__main__':
    import time; t=time.time(); run(); print(f'精修 {time.time()-t:.0f}s'); tr,vi,_=final(); report(tr,vi)
