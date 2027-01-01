"""从下单用的四个打板文件里量铜皮，给供电和发热仿真用，结果写进 copper.json。
① 每一路电源、地：从哪个焊盘到哪个焊盘有多少毫欧（四层铜一起算，过孔也算）
② 每块板每 2 mm 一格，热量往旁边传得有多快（发热仿真的格子也是 2 mm）
用法：python -B copper.py <分开打板文件夹>       要有 shapely、scipy。改了板子、重新导出打板文件以后跑一次
铜厚按嘉立创四层板默认：外层 35 µm，内层 15.2 µm；铜温按 60 °C；孔壁 18 µm"""
import json,math,os,sys,time,zipfile,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sla
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H=Path(__file__).resolve().parent; D=H.parent/'board/设计'; sys.path[:0]=[str(D),str(D/'lib')]
import gerb, panel as PN, gchk4 as GK
from shapely.geometry import Point
from shapely.strtree import STRtree
from voxel import raster
NAME={'main':'1-主板','inlet':'2-进线板','moon':'3-月亮板','front':'4-前插口板'}
T={1:35e-6,2:15.2e-6,3:15.2e-6,4:35e-6}; ZL={1:0.,2:.21,3:1.28,4:1.49}; RHO=1.72e-8*(1+.00393*40); KCU=385.; KFR=.9; KZ=.3      # 铜的电阻率、导热；板材沿面、穿厚度的导热
rings=lambda g:[np.asarray(r.coords)[:-1] for q in GK.polys(g) for r in(q.exterior,*q.interiors)]
def read(z):
    f=lambda n: z.read(n).decode('utf-8'); R={L:gerb.parse(f(n))[0] for L,n in gerb.CU.items()}; dr={k:gerb.drill(f(n)) if n in z.namelist() else [] for k,n in dict(pth='Drill_PTH_Through.DRL',via='Drill_PTH_Through_Via.DRL',npth='Drill_NPTH_Through.DRL').items()}; return R,dr
def nets(b,R,dr):
    """铜块 → 网络：过孔把各层连起来，焊盘告诉它叫什么。返回 {网络:{层:[多边形]}}、{网络:[过孔]}、{焊盘:(网络,形状,有没有孔)}"""
    nd=[(L,q) for L in R for q in GK.polys(R[L])]; par=list(range(len(nd)))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    ix={L:[i for i,(l,_) in enumerate(nd) if l==L] for L in R}; tr={L:STRtree([nd[i][1] for i in ix[L]]) for L in R}; at=lambda p,Ls=(1,2,3,4):[ix[L][k] for L in Ls for k in tr[L].query(p,predicate='intersects')]; H_=[(*h[:3],k) for k in('pth','via') for h in dr[k]]; hn=[]
    for h in H_:
        c=at(Point(h[0],h[1]).buffer(h[2]/2+.02)); [par.__setitem__(f(i),f(c[0])) for i in c[1:]]; hn.append(c[0] if c else None)
    own={q['ref'] for q in PN.O[b]['parts']}; pads={}; nm={}
    for ref,n,net,g,hole in GK.pads():
        if ref not in own: continue
        c=at(g.representative_point() if not hole else g,(1,) if not hole else (1,2,3,4)); pads[f'{ref}.{n}']=(net,g,bool(hole)); nm.setdefault(f(c[0]),net); assert nm[f(c[0])]==net,(ref,n,net,nm[f(c[0])])
    N={}; V={}
    for i,(L,q) in enumerate(nd): N.setdefault(nm.get(f(i)),{}).setdefault(L,[]).append(q)
    for h,c in zip(H_,hn):
        if c is not None: V.setdefault(nm.get(f(c)),[]).append(h)
    return N,V,pads
def net_R(a):
    """一个网络：几个焊盘之间的等效电阻网。铜切成小格，焊盘各当一个点，把中间的格子全消掉，剩下焊盘两两之间的电阻（跟原来的铜皮等价）"""
    name,lay,vias,term,g=a; allp=[q for L in lay.values() for q in L]; bb=np.array([q.bounds for q in allp]); x0,y0=bb[:,0].min()-g,bb[:,1].min()-g; nx=int((bb[:,2].max()-x0)/g)+3; ny=int((bb[:,3].max()-y0)/g)+3; Ls=sorted(lay); ss=2
    cov=lambda gs: raster([r for q in gs for r in rings(q)],nx*ss,ny*ss,x0,y0,g/ss).reshape(ny,ss,nx,ss).mean((1,3)); C=np.array([cov(lay[L]) for L in Ls]); M=C>.12; C=np.maximum(C,.12); idx=np.full(M.shape,-1,np.int64); idx[M]=np.arange(M.sum()); n=int(M.sum()); I=[];J=[];V=[]
    K=list(term); tn={}; own=np.arange(n)                                    # 焊盘上有锡和引脚，电阻可以不计：盖住的格子并成一个点
    for k,(pg,hole) in term.items():
        m=cov([pg])>.5
        if not m.any(): c=pg.centroid; m[int((c.y-y0)/g),int((c.x-x0)/g)]=True
        cs=[idx[i][m] for i,L in enumerate(Ls) if L==1 or hole]; cs=np.concatenate(cs); tn[k]=cs[cs>=0]; assert len(tn[k]),(name,k)
    for i,L in enumerate(Ls):
        s=T[L]/RHO
        for A,B,ca,cb in((idx[i][:-1],idx[i][1:],C[i][:-1],C[i][1:]),(idx[i][:,:-1],idx[i][:,1:],C[i][:,:-1],C[i][:,1:])): k=(A>=0)&(B>=0); I.append(A[k]); J.append(B[k]); V.append(s*2*ca[k]*cb[k]/(ca[k]+cb[k]))
    ne=n; yy,xx=np.mgrid[0:ny,0:nx]; px,py=x0+(xx+.5)*g,y0+(yy+.5)*g; vk=[]
    for vx,vy,d,_ in vias:
        r=d/2; w=r+.08; j0,j1=max(0,int((vy-w-y0)/g)-1),int((vy+w-y0)/g)+2; i0,i1=max(0,int((vx-w-x0)/g)-1),int((vx+w-x0)/g)+2; q=np.hypot(px[j0:j1,i0:i1]-vx,py[j0:j1,i0:i1]-vy)<max(w,g*.75); nodes=[]
        for i,L in enumerate(Ls):
            c=idx[i][j0:j1,i0:i1][q]; c=c[c>=0]
            if len(c): nodes.append((L,ne)); I.append(c); J.append(np.full(len(c),ne)); V.append(np.full(len(c),4*T[L]/RHO)); ne+=1
        for (a_,na),(b_,nb) in zip(nodes[:-1],nodes[1:]): I.append(np.array([na])); J.append(np.array([nb])); V.append(np.array([math.pi*2*r*1e-3*18e-6/(RHO*(ZL[b_]-ZL[a_])*1e-3)]))
    I,J,V=map(np.concatenate,(I,J,V)); T_=len(K); mp=np.arange(ne)+T_; [mp.__setitem__(tn[k],i) for i,k in enumerate(K)]; I,J=mp[I],mp[J]; k=I!=J; I,J,V=I[k],J[k],V[k]; N_=ne+T_; G=sp.coo_matrix((np.r_[V,V,-V,-V],(np.r_[I,J,I,J],np.r_[I,J,J,I])),shape=(N_,N_)).tocsc(); lab=sp.csgraph.connected_components(G,directed=False)[1]; assert len({lab[i] for i in range(T_)})==1,(name,'焊盘没连在一起'); q=np.nonzero(lab==lab[0])[0]; q=q[q>=T_]
    lu=sla.splu(G[q][:,q].tocsc(),permc_spec='MMD_AT_PLUS_A',options=dict(SymmetricMode=True),diag_pivot_thresh=0.); B_=G[q][:,:T_].toarray(); Y=G[:T_][:,:T_].toarray()-B_.T@lu.solve(B_); return name,K,Y,n
def eqR(Y,a,b):                                                               # 只有 a、b 两头通电时的电阻
    n=len(Y); k=[i for i in range(n) if i!=b]; e=np.zeros(n-1); e[k.index(a)]=1; return float(np.linalg.solve(Y[np.ix_(k,k)],e)[k.index(a)])
SHARE={1:.12,2:.38,3:.38,4:.12}                                                # 板材自己的沿面导热，分给挨着的那层铜
def heatmap(b,R,h=2.0,g=.1):
    """每 2 mm 一格的沿面导热（W/K，格子中心到中心）。细格 0.1 mm：每层铜各算各的（顺着热流串联、横着并联，上下限取几何平均），四层再加起来。
    跟四层分开算的 0.2 mm 细网格对过：芯片发热 1 W 时，最热那一格差 2 °C 以内；要是先把四层叠起来再算，会偏凉 2–4 °C"""
    P=PN.BO[b]; A,tx,ty=PN.PL[b]; W=lambda gs:[(r-[tx,ty])*([1,1] if A==0 else [-1,-1]) for q in gs for r in rings(q)]           # 拼板坐标 → 板坐标
    o=np.vstack(W([P])); lo=np.floor(o.min(0)/h)*h-h; hi=np.ceil(o.max(0)/h)*h+h; nx,ny=((hi-lo)/h).round().astype(int); m=int(round(h/g)); B=raster(W([P]),nx*m,ny*m,lo[0],lo[1],g); cov={}; gx=gy=0
    def face(s,n):                                                            # s[行,列]，热沿列走；第 i 个面 = 从第 i 格中心到第 i+1 格中心
        q=s[:,m//2:-(m//2)].reshape(n*m,-1,m); low=(1/(1/q).sum(2)).reshape(n,m,-1).sum(1); up=1/(1/q.reshape(n,m,-1,m).sum(1)).sum(2); return np.sqrt(low*up)
    for L in R: c=raster(W(GK.polys(R[L])),nx*m,ny*m,lo[0],lo[1],g)&B; cov[L]=float(c.sum()/B.sum()); s=np.where(B,c*T[L]*KCU+SHARE[L]*KFR*1.6e-3,1e-9); gx=gx+face(s,ny); gy=gy+face(s.T,nx).T
    return dict(lo=lo.tolist(),h=h,cov={str(k):round(v,3) for k,v in cov.items()},gx=gx,gy=gy)
# 每个网络只留跟大电流有关的焊盘（测试点、小电容这些不留）
TERM={'main':{'15V':('J2.2','J2.7','RS1.1','U1.8','F2.2'),'C1_S':('RS1.2','U2.5'),'C1P':('U2.6','J3.1'),'5V':('L1.2','U3.5','U4.5','U6.5','U9.7','U7.3'),'C2_S':('U3.1','RS2.1'),'C3_S':('U4.1','RS3.1'),'C2P':('RS2.2','J4.2'),'C3P':('RS3.2','J4.3'),'5V_MOON':('U6.1','J1.2','J1.5'),'VM':('F2.1','U8.4','U8.11'),'SW':('U1.6','L1.1'),'GND':('J2.1','J2.8','U1.9','J3.2','J4.1','J4.4','J1.1','J1.6','U9.17','U7.1','U10.41','U8.29')},
 'inlet':{'VBUS':('J101.A4B9','J101.B4A9','F101.1'),'15V_I':('F101.2','J102.2','J102.7'),'GND_I':('J101.A1B12','J101.B1A12','J102.1','J102.8')},
 'front':{'C2P_F':('J203.2','J201.A4B9','J201.B4A9'),'C3P_F':('J203.3','J202.A4B9','J202.B4A9'),'GND_F':('J203.1','J203.4','J201.A1B12','J201.B1A12','J202.A1B12','J202.B1A12')},
 'moon':{'5V_M':('J301.2','J301.5','C301.1','J302.1','J303.1','J304.1','J305.1','J306.1'),'LED-':('Q301.3','J303.2','J304.2','J305.2','J306.2'),'GND_M':('J301.1','J301.6','C301.2','J302.2','J302.4','Q301.2')}}
def load(root): return {b:read(zipfile.ZipFile(Path(root)/n/f'{n}-打板文件.zip')) for b,n in NAME.items()}
def main(root):
    t0=time.time(); F=load(root); jobs=[]; O={'R':{},'heat':{}}
    for b,(R,dr) in F.items():
        N,V,pads=nets(b,R,dr)
        for net,tm in TERM[b].items():
            assert all(pads[k][0]==net for k in tm),(b,net,[(k,pads[k][0]) for k in tm if pads[k][0]!=net]); jobs.append(((b,net),N[net],V.get(net,[]),{k:pads[k][1:] for k in tm},.2 if net=='GND' else .1))
    jobs.sort(key=lambda j:-sum(q.area for L in j[1].values() for q in L)/j[4]**2)
    with ProcessPoolExecutor(5) as ex:
        for (b,net),K,Y,n in ex.map(net_R,jobs): O['R'].setdefault(b,{})[net]=dict(pads=K,Y=[[round(float(v),3) for v in r] for r in Y]); print(f'{NAME[b]:8s}{net:8s}{n:7d} 格 ',' '.join(f'{K[0]}→{k} {eqR(Y,0,i)*1e3:.2f}' for i,k in enumerate(K) if i),'mΩ')
    for b,(R,_) in F.items(): q=heatmap(b,R); O['heat'][b]=dict(lo=q['lo'],h=q['h'],cov=q['cov'],gx=np.round(q['gx']*1e3,2).tolist(),gy=np.round(q['gy']*1e3,2).tolist()); on=q['gx'][q['gx']>1e-4]; print(NAME[b],'铜盖住板面的比例',q['cov'],'沿面导热中位数',round(float(np.median(on))*1e3,1),'mW/K，合成 2 mm 厚的格子等于',round(float(np.median(on))/2e-3,1),'W/mK')
    json.dump(O,open(H/'copper.json','w'),ensure_ascii=False,separators=(',',':')); print(round(time.time()-t0,1),'秒')
if __name__=='__main__': main(sys.argv[1])
