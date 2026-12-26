"""三维热传导（2 mm 方格，有限体积）。每个热源给 1 W 求一次稳态温升场，任何工况都是它们的线性叠加；另求升温过程。
没算内部热气流（按等效导热折算），也没算散热孔的好处 → 偏保守。用法 heat.py [ext_h] [标签]
标签里带 foil=贴铜箔 rfoil=分电板降压那一头旁边的碗壁也贴，并在电感和碗壁之间塞导热垫 nopad=不塞那条垫 nohs=不装散热片 thin=铜箔只有一半厚"""
import json, math, sys, time, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, trimesh
from multiprocessing import get_context
from layout import *; from voxel import *
h=2.0; HX=float(sys.argv[1]) if len(sys.argv)>1 else 9.0; TAG=sys.argv[2] if len(sys.argv)>2 else 'n'; HS='nohs' not in TAG
W=place(2); lo=np.array([-76.,-76.,2.0]); n=np.array([76,76,77]); X=[lo[i]+(np.arange(n[i])+.5)*h for i in range(3)]; Z,Y,Xg=np.meshgrid(X[2],X[1],X[0],indexing='ij')
KM=dict(pla=.17,air=.13,airm=.19,pcb=8.*.8,psb=11.,metal=60.,alu=120.,mag=9.,spk=.5,sil=2.0)
rr=np.hypot(Xg,Y); base=((rr<MC.bowl_r(np.clip(Z,5,42)))&(Z>5)&(Z<38.5))|((rr<61)&(Z<=5.0)&(Z>2.4)); Mi=np.linalg.inv(MF()); lx=Xg; ly=Mi[1,1]*Y+Mi[1,2]*Z+Mi[1,3]; lz=Mi[2,1]*Y+Mi[2,2]*Z+Mi[2,3]; R_,b_,n_=MC.P['R'],MC.P['T']/2,MC.P['n']
moon=((np.hypot(lx,lz)/R_)**n_+(np.abs(ly)/b_)**n_<1)&(Z>38); ins=base|moon; K=np.where(moon&~base,KM['airm'],KM['air']).astype(float); rc=np.where(ins,1200.,0.)                    # 空腔热容小
part=np.full(ins.shape,-1,np.int16); names=list(MC.FIXED)+list(MC.ROTATE)
for i,nm in enumerate(names): v=vox(load(f'../build/parts/{nm}.ply'),lo,n,h)&ins; K[v]=KM['pla']; rc[v]=1.24e6*1.5; part[v]=i
MATK=dict(alu='alu',steel='metal',copper='metal',gold='metal',tin='metal',magnet='mag',motor_blk='metal',motor_blk2='metal',spk_body='spk',silpad='sil')
src={}; 
for k in W:
    if not HS and k=='hs1': continue
    m=M[k]; v=vox(solid(m,('void','sleeve','cap_can')).transform(W[k][:3,:4]),lo,n,h)&ins                                                 # 主控针脚上的热缩管和那颗电容不算：塑料和悬空的小件几乎不导热，按电路板算进去反而会把主控算凉
    if k=='ntcb': c=world(k,W).bounding_box(); g=[int(((c[i]+c[i+3])/2-lo[i])/h) for i in(0,1)]; v=np.zeros_like(ins); v[int((25-lo[2])/h),g[1],g[0]]=True; src[k]=v; continue                 # 焊在板上的测温电阻：和它脚下那一格板子一样热
    if v.sum()<3:                                                                                                                                # 太薄的板：按中心层补上
        a=np.array(world(k,W).bounding_box()).reshape(2,3); c=(np.abs(Xg-(a[0,0]+a[1,0])/2)<(a[1,0]-a[0,0])/2)&(np.abs(Y-(a[0,1]+a[1,1])/2)<(a[1,1]-a[0,1])/2)&(np.abs(Z-(a[0,2]+a[1,2])/2)<1.01); v|=c&ins
    kk={'mots':'metal','motr':'metal','spk':'spk','hs1':'alu','psb':'psb'}.get(k,'pcb'); K[v]=KM[kk]; rc[v]=2.0e6; src[k]=v
if HS:
    c=(np.abs(Xg-W['hs1'][0,3])<7)&(np.abs(Y-W['hs1'][1,3])<7); K[c&(Z>12.6)&(Z<14.2)]=KM['sil']; K[c&(np.abs(Z-7)<.5)]=.25                       # 上面垫 1 mm 导热垫；底下离底盖还有 1.8 mm，没贴着
K[(rr>22.5)&(rr<29)&(Z>24)&(Z<31)]=20.                                                                                          # psb：四层铜合计约 83 微米厚（按制板文件的铺铜面积），被切开的缝打 7 折，折到 2 mm 格子是 11
if 'rfoil' in TAG and 'nopad' not in TAG: ri=MC.bowl_inner(np.clip(Z,5.4,34)); c=(rr>65.7)&(rr<ri)&(np.abs(np.degrees(np.arctan2(Y,Xg))-161)<7.7)&(Z>26.6)&(Z<30.7); K[c]=3.0        # 电感朝碗壁那一面塞一条导热垫（14×4，6 厚），顶到铜箔
ly_led=(np.abs(ly+2.4)<1.6)&(np.hypot(lx,lz)<52)&moon; src['led']=np.zeros_like(ins)
for zz,w in zip(MC.LED_ROWS,LEDW): src['led']|=ly_led&(np.abs(lz-zz)<5)&(np.abs(lx)<w)
src['radar']=src.pop('rbase')|src.pop('ld'); S=['pd1','bk5','psb','pdin','esp','amp','foc','mots','radar','led']
UB=vox(solid(U1_).transform(W['bk5'][:3,:4]),lo,n,h)&ins
def qv(s):                                                                     # 1 W 怎么分到格子里：降压那块六成在芯片、四成在电感和电容，其余均匀
    v=src[s][ins]; q=np.zeros(N)
    if s=='bk5': u=UB[ins]; q[u]=.6/u.sum(); w_=v&~u; q[w_]+=.4/w_.sum(); return q
    q[v]=1/v.sum(); return q
idx=-np.ones(ins.shape,int); idx[ins]=np.arange(ins.sum()); N=int(ins.sum()); A_=(h/1000)**2; rows=[];cols=[];vals=[]; diag=np.zeros(N)
def faces(ax):
    a=[slice(None)]*3; b=[slice(None)]*3; a[ax]=slice(0,-1); b[ax]=slice(1,None); a,b=tuple(a),tuple(b); ia,ib=idx[a],idx[b]; both=(ia>=0)&(ib>=0); g=2*K[a][both]*K[b][both]/(K[a][both]+K[b][both])*A_/(h/1000); p,q=ia[both],ib[both]; rows.extend([p,q]); cols.extend([q,p]); vals.extend([-g,-g]); np.add.at(diag,p,g); np.add.at(diag,q,g)
    for i,j in((ia,ib),(ib,ia)):
        e=(i>=0)&(j<0); c=i[e]; hh=np.full(len(c),HX)
        if ax==0 and i is ib: zc=Z[b][e]; hh=np.where(zc<6,3.2,HX)                                                                            # 底面：隔 2.5 mm 空气贴着木桌
        k_=K[ins][c]; g=A_/(1/hh+h/2000/k_); np.add.at(diag,c,g)
def gap():
    """分电板靠几个小柱子架着，底面离中隔板 1 mm。2 mm 的格子会把两边直接贴死 → 这一层按空气（导热 27 + 辐射 6 W/m²K）重算，柱子那几块仍算贴着"""
    kz=int((25-lo[2])/h); q=.5; nn=int(152/q); B=raster(world('psb',W).slice(25.8).to_polygons(),nn,nn,lo[0],lo[1],q); P_=raster(load('../build/parts/midplate.ply').slice(24.9).to_polygons(),nn,nn,lo[0],lo[1],q)&B; m4=lambda a: a.reshape(76,4,76,4).mean((1,3)); fc=m4(P_)/np.maximum(m4(B),1e-9)
    o=src['psb'][kz]&(part[kz-1]==names.index('midplate')); a,b=idx[kz-1][o],idx[kz][o]; g0=2*KM['pla']*KM['psb']/(KM['pla']+KM['psb'])*A_/(h/1000); g=g0*fc[o]+(1-fc[o])*A_/(1/33+A_/g0)
    d=g-g0; rows.extend([a,b]); cols.extend([b,a]); vals.extend([-d,-d]); np.add.at(diag,a,d); np.add.at(diag,b,d); print('板底隔空气的面积 mm²',round(float((1-fc[o]).sum()*4)),'贴着柱子的',round(float(fc[o].sum()*4)))
for ax in range(3): faces(ax)
gap()
def foil():
    """铜箔胶带只有 0.1 mm，2 mm 的格子装不下：当成一张皮，在它贴着的格子之间直接加“沿面导热”。能不能贴按零件真实形状判断，开孔、有东西顶着的地方跳过"""
    kt=390*(.05e-3 if 'thin' in TAG else .1e-3); lk=[]; F_=[load(f'../build/parts/{k}.ply') for k in MC.FIXED if k!='bowl']+[world(k,W) for k in W if k not in('rbase','ld','fpcm','motr') and not k.startswith('led')]; bw=load('../build/parts/bowl.ply'); q=.25; nn=int(152/q); R=lambda m,z: raster(m.slice(float(z)).to_polygons(),nn,nn,lo[0],lo[1],q); area={}
    def wall(tag,zs,sel):                                                          # 贴碗内壁：每层沿圆周连，上下层之间也连
        prev=None; ds=1.0
        for z in zs:
            r=float(MC.bowl_inner(max(z,5.4))); m=int(2*math.pi*r/ds); th=np.arange(m)*2*math.pi/m; cs,sn=np.cos(th),np.sin(th); at=lambda G,rad_: G[((rad_*sn-lo[1])/q).astype(int),((rad_*cs-lo[0])/q).astype(int)]; oth=np.zeros((nn,nn),bool)
            for f in F_: oth|=R(f,z)
            B=R(bw,z); ok=sel(r*cs,r*sn)&at(B,r+.5)&~at(B,r-.5)&~at(oth,r-.5); c=idx[int((z-lo[2])/h),(((r-.6)*sn-lo[1])/h).astype(int),(((r-.6)*cs-lo[0])/h).astype(int)]; ok&=c>=0; area[tag]=area.get(tag,0)+ok.sum()*ds*h
            st=np.r_[0,np.nonzero((c[1:]!=c[:-1])|(ok[1:]!=ok[:-1]))[0]+1,m]; run=[(c[a],ok[a],(b-a)*ds) for a,b in zip(st[:-1],st[1:])]
            for (a,oa,la),(b,ob,lb) in zip(run,run[1:]+run[:1]):
                if oa and ob and a!=b: lk.append((a,b,kt*h/(.5*(la+lb))))
            if prev is not None:
                j=(np.arange(m)*len(prev[0])/m).astype(int); o=ok&prev[1][j]; lk.extend((a,b,kt*ds/h) for a,b in zip(c[o],prev[0][j][o]) if a!=b)
            prev=(c,ok)
    wall('碗内壁前半圈',np.arange(7,22,h),lambda x,y:y<-8)
    if 'rfoil' in TAG: wall('降压旁碗壁',np.arange(25,34,h),lambda x,y:x<-20)
    cv=load('../build/parts/cover.ply'); m=[int(n[0]*h),int(n[1]*h),1]; a=vox(cv,np.array([lo[0],lo[1],4.3]),m,1.0)[0]&~vox(cv,np.array([lo[0],lo[1],4.7]),m,1.0)[0]; YY,XX=np.meshgrid(lo[1]+np.arange(m[1])+.5,lo[0]+np.arange(m[0])+.5,indexing='ij'); a&=(np.hypot(XX,YY)<60)&(YY<-28)      # 底盖朝上那面的前部
    for k in W:
        b=np.array(world(k,W).bounding_box()).reshape(2,3)
        if b[0,2]<6.2: a&=~((XX>b[0,0]-1)&(XX<b[1,0]+1)&(YY>b[0,1]-1)&(YY<b[1,1]+1))
    f=a.reshape(n[1],2,n[0],2).mean((1,3)); I=idx[int((5-lo[2])/h)]; area['底盖前部']=a.sum()
    for u,v,x,y in((f[1:],f[:-1],I[1:],I[:-1]),(f[:,1:],f[:,:-1],I[:,1:],I[:,:-1])): g=np.minimum(u,v); o=(g>.2)&(x>=0)&(y>=0); lk.extend(zip(x[o],y[o],kt*g[o]))
    a,b,g=(np.array(t) for t in zip(*lk)); a=a.astype(int); b=b.astype(int); print('铜箔实际能贴 mm²:',{k:int(v) for k,v in area.items()})
    L_=sp.coo_matrix((np.r_[-g,-g],(np.r_[a,b],np.r_[b,a])),shape=(N,N)).tocsr(); return L_-sp.diags(np.asarray(L_.sum(1)).ravel())
A=sp.coo_matrix((np.r_[tuple(vals)],(np.r_[tuple(rows)],np.r_[tuple(cols)])),shape=(N,N)).tocsr()+sp.diags(diag); A=(A+foil()).tocsr() if 'foil' in TAG else A; C=rc[ins]*(h/1000)**3
TS=(5,15,30,60,120,240,480,900,1800,3600,7200,14400,28800)
def steady(s):
    q=qv(s); x,_=sla.cg(A,q,rtol=1e-6,maxiter=8000,M=sp.diags(1/A.diagonal())); return s,x.astype(np.float32)
def basis(s):
    """升温过程：在几个时间尺度上各解一次，拿这些解当基底把 14.5 万个格子降到 11 维，再精确算任意时刻。结果和逐分钟推的完整三维一致（见 heat_check.py）"""
    q=qv(s); x=F[s].astype(float); V=[x]
    slv=lambda sh,b,g,tol: sla.cg(A+sp.diags(C*sh) if sh else A,b,x0=g,rtol=tol,maxiter=4000,M=sp.diags(1/(A.diagonal()+C*sh)))[0]
    y=slv(0,C*x,x*6000,1e-4); V.append(y); V.append(slv(0,C*y,y*9000,1e-4))                                        # 最慢的几档
    for tau in(9000.,3000.,1000.,350.,120.,40.,14.,5.): x=slv(1/tau,q,x,1e-6); V.append(x)
    return s,q,np.array(V)
def curve(q,V,mon):                                                              # 小矩阵的分解放在主进程做：macOS 的矩阵库在 fork 出来的子进程里会卡死
    V=V.T; V=V/np.linalg.norm(V,axis=0); w=np.sqrt(C)[:,None]; Q,_=np.linalg.qr(V*w); V=Q/w; Kr=V.T@(A@V); l,U=np.linalg.eigh((Kr+Kr.T)/2); c=U.T@(V.T@q); P_=V[mon]@U
    return np.array([P_@(c*(1-np.exp(-l*t))/l) for t in TS])
if __name__=='__main__':
    t0=time.time(); import r3
    with get_context('fork').Pool(4) as p: F=dict(p.map(steady,S,chunksize=1))
    pt=part[ins]; mon=[]; mn=[]
    for k,pw_ in r3.WORST.items():                                                                                       # 每个塑料件在十种用法下各自最热的那一格
        T=sum(F[s]*pw_[s] for s in S)
        for i,nm in enumerate(names):
            w=np.nonzero(pt==i)[0]
            if len(w): j=int(w[np.round(T[w],3).argmax()]); 
            if len(w) and (nm,j) not in mn: mn.append((nm,j)); mon.append(j)
    for k,v in src.items():
        w=np.nonzero(v[ins])[0]
        if len(w): j=int(w[np.round(F[k][w],3).argmax()] if k in F else w[np.round(F['pd1'][w],3).argmax()]); mn.append(('@'+k,j)); mon.append(j)
    sk=np.nonzero((idx[1:-1,1:-1,1:-1]>=0)&((idx[1:-1,1:-1,:-2]<0)|(idx[1:-1,1:-1,2:]<0)|(idx[1:-1,:-2,1:-1]<0)|(idx[1:-1,2:,1:-1]<0)|(idx[2:,1:-1,1:-1]<0)))  # 外表面：手能摸到的地方
    so=idx[1:-1,1:-1,1:-1][sk]
    for pw_ in r3.WORST.values():
        T=sum(F[s]*pw_[s] for s in S); j=int(so[np.round(T[so],3).argmax()])
        if ('外壳摸到',j) not in mn: mn.append(('外壳摸到',j)); mon.append(j)
    with get_context('fork').Pool(4) as p: TR={s:curve(q,V,np.array(mon)) for s,q,V in p.imap(basis,S)}
    kz=int((15-lo[2])/h); kx=int((-17-lo[0])/h); full=lambda x:(lambda G:(G.__setitem__(ins,x),G)[1])(np.zeros(ins.shape,np.float32))
    np.savez_compressed(f'out/heat_{TAG}.npz',ins=ins,part=part,names=np.array(names),S=np.array(S),mon=np.array(mon),mname=np.array([a for a,_ in mn]),TS=np.array(TS),TR=np.array([TR[s] for s in S]),ST=np.array([F[s][mon] for s in S]),**{f'F_{k}':v for k,v in F.items()},**{f'S_{k}':src[k] for k in src},SZ=np.array([full(F[s])[kz] for s in S]),SX=np.array([full(F[s])[:,:,kx] for s in S]))
    print(TAG,'格子',N,'自身热阻',{s:round(float(F[s][src[s][ins]].mean()),1) for s in S},round(time.time()-t0,1),'s')
