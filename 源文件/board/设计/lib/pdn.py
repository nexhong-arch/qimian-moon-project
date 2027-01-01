"""大电流路径：把每个电源网络的铜切成小格解电阻网络。给出压降、发热、过孔电流、最挤的地方。
铜厚：外层 35 µm，内层 15.2 µm（嘉立创四层板默认），铜温按 60 °C，孔壁 18 µm。"""
import sys,json,time
import scipy.sparse as sp, scipy.sparse.linalg as sl
from chk import *
from finish import final
from rt2 import scan
RHO=1.72e-8*(1+.00393*40); T={1:35e-6,2:15.2e-6,3:15.2e-6,4:35e-6}; Z={1:0,2:.21,3:1.28,4:1.49}
import copper
CASE=copper.CU.CASE
def solve(a):
    net,cu,vias,g=a; src,snk=CASE[net]; L_=[L for L in(1,2,3,4) if net in cu.get(L,{}) and not cu[L][net].is_empty]; gs=[cu[L][net] for L in L_]; b=np.array([q.bounds for q in gs]); x0,y0=b[:,0].min()-g,b[:,1].min()-g; nx=int((b[:,2].max()-x0)/g)+3; ny=int((b[:,3].max()-y0)/g)+3
    M=[]
    for q in gs:
        m=np.zeros((ny,nx),np.uint8)
        for p in polys(q):
            cs=[np.asarray(r.coords) for r in [p.exterior,*p.interiors]]; st=np.cumsum([0]+[len(c) for c in cs]); c=np.concatenate(cs); scan(m,(c[:,0]-x0)/g,(c[:,1]-y0)/g,st,0,ny,0,nx)
        M.append(m.astype(bool))
    M=np.array(M); idx=np.full(M.shape,-1,np.int64); idx[M]=np.arange(M.sum()); n=int(M.sum()); I=[];J=[];V=[]; thick=np.ones(M.shape)
    def rm(poly):
        m=np.zeros((ny,nx),np.uint8); c=np.asarray(poly.exterior.coords); scan(m,(c[:,0]-x0)/g,(c[:,1]-y0)/g,np.array([0,len(c)]),0,ny,0,nx); return m.astype(bool)
    pads={f'{p.ref}.{k}':(q,z['hole'],p) for p in PARTS for k,m,q,z in p.pads() if m==net}
    for q,h,_ in pads.values():                                                   # 焊盘上有锡和引脚，厚很多
        r=rm(q)
        for i,L in enumerate(L_):
            if L==1 or h: thick[i][r]=12
    for i,L in enumerate(L_):
        s=T[L]/RHO
        for ax in(0,1):
            A=idx[i][:-1] if ax==0 else idx[i][:,:-1]; B=idx[i][1:] if ax==0 else idx[i][:,1:]; ta=thick[i][:-1] if ax==0 else thick[i][:,:-1]; tb=thick[i][1:] if ax==0 else thick[i][:,1:]
            k=(A>=0)&(B>=0); I.append(A[k]); J.append(B[k]); V.append(s*2/(1/ta[k]+1/tb[k]))
    vl=[]; ne=n
    for v in list(vias)+[(net,p.x,p.y,2.1,'th') for q,h,p in pads.values() if h]:
        if v[0]!=net: continue
        th=len(v)>4; r=(.55 if th else .15); m=rm(Point(v[1],v[2]).buffer(max(r+.04,g*.9))); nodes=[]
        for i,L in enumerate(L_):
            c=idx[i][m]; c=c[c>=0]
            if len(c): nodes.append((L,ne)); I.append(c); J.append(np.full(len(c),ne)); V.append(np.full(len(c),2e4/len(c)*T[L]/35e-6)); ne+=1
        for (La,na),(Lb,nb) in zip(nodes[:-1],nodes[1:]):
            R=RHO*abs(Z[Lb]-Z[La])*1e-3/(np.pi*2*r*1e-3*18e-6)*(.15 if th else 1); vl.append((len(I),v,La,Lb,na,nb,1/R)); I.append(np.array([na])); J.append(np.array([nb])); V.append(np.array([1/R]))
    I=np.concatenate(I); J=np.concatenate(J); V=np.concatenate(V); G=sp.coo_matrix((np.r_[V,V,-V,-V],(np.r_[I,J,I,J],np.r_[I,J,J,I])),shape=(ne,ne)).tocsc(); rhs=np.zeros(ne); cells={}
    for d,sg in((src,1),(snk,-1)):
        for k,a in d.items():
            q,h,_=pads[k]; c=idx[L_.index(1)][rm(q)]; c=c[c>=0]; cells[k]=c; rhs[c]+=sg*a/len(c)
    comp=sp.csgraph.connected_components(G,directed=False)[1]; keep=comp==comp[cells[next(iter(snk))][0]]; bad=[k for k in cells if not keep[cells[k]].all()]; ref=cells[max(snk,key=snk.get)][0]; keep[ref]=False; q=np.nonzero(keep)[0]
    x=np.zeros(ne); x[q]=sl.spsolve(G[q][:,q],rhs[q],permc_spec='COLAMD') if len(q)<9e4 else sl.splu(G[q][:,q],permc_spec='MMD_AT_PLUS_A',options=dict(SymmetricMode=True),diag_pivot_thresh=0.).solve(rhs[q])
    pw=float((V*(x[I]-x[J])**2).sum()); va=sorted(((abs(x[a]-x[b])*c,v,La,Lb) for _,v,La,Lb,a,b,c in vl if len(v)<5),key=lambda t:-t[0]); hot=[]; J_=np.zeros(M.shape)
    P=np.zeros(M.shape); P[M]=x[:n]
    for i,L in enumerate(L_):
        s=T[L]/RHO; gx=np.zeros((ny,nx)); gy=np.zeros((ny,nx)); k=M[i][:,1:]&M[i][:,:-1]; gx[:,1:][k]=((P[i][:,1:]-P[i][:,:-1])[k])*s/(g*1e-3)*1e-3; k=M[i][1:]&M[i][:-1]; gy[1:][k]=((P[i][1:]-P[i][:-1])[k])*s/(g*1e-3)*1e-3
        a=np.hypot(gx,gy); a[thick[i]>1]=0; J_[i]=a; from scipy.ndimage import uniform_filter; f=uniform_filter(a,max(1,int(round(.3/g)))); k=np.unravel_index(np.argmax(f),f.shape); hot.append((L,round(float(f[k]),2),round(x0+k[1]*g,1),round(y0+k[0]*g,1)))
    vs={k:float(x[c].mean()) for k,c in cells.items()}; top=max(vs[k] for k in src); return net,dict(drop={k:round((max(vs[s] for s in src)-vs[k])*1e3,1) for k in snk},heat=round(pw*1e3,1),via=[(round(a,2),round(v[1],1),round(v[2],1),f'L{La}-L{Lb}') for a,v,La,Lb in va[:3]],hot=hot,bad=bad,cells=n),(J_,x0,y0,g,L_)
if __name__=='__main__':
    import multiprocessing as mp
    t0=time.time(); tr,vi,d=final(); cu,_=emulate(tr,vi); vv=[(v[0],v[1],v[2]) for v in vi]; jobs=[(n,{L:{n:cu[L][n]} for L in cu if n in cu[L]},vv,.2 if n=='GND' else .1) for n in CASE]; jobs.sort(key=lambda j:-sum(q[j[0]].area/j[3]**2 for q in j[1].values() if j[0] in q)); None
    with mp.get_context('fork').Pool(int(os.environ.get('NP','6'))) as p:
        out={}
        for net,r,f in p.imap_unordered(solve,jobs,1): out[net]=(r,f)
    lim={1:2.4,2:.85,3:.85,4:2.4}
    for n in CASE:
        r=out[n][0]; w=[h for h in r['hot'] if h[1]>lim[h[0]]]; print(f"{n:8} 压降 mV {r['drop']}  发热 {r['heat']} mW  最忙过孔 {r['via'][:2]}  最挤(安/毫米宽) {r['hot']}{'  ←超' if w else ''}{'  断：'+str(r['bad']) if r['bad'] else ''}")
    print('铜皮总发热',round(sum(r['heat'] for r,_ in out.values())),'mW',f'{time.time()-t0:.0f}s')
    import pickle; pickle.dump({k:v for k,v in out.items()},open(BD+'/pdn.pkl','wb'))
