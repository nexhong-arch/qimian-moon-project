"""三维热传导（2 mm 方格，有限体积）。每个热源给 1 W 求一次稳态温升场，任何工况都是它们的线性叠加；另求升温过程。
没算内部热气流（按等效导热折算），也没算散热孔的好处 → 偏保守。用法 heat.py [ext_h] [标签]
标签里带 foil=贴铜箔 nohs=不装散热片 thin=铜箔只有一半厚"""
import json, math, sys, time, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, trimesh
from multiprocessing import get_context
from layout import *; from voxel import *
h=2.0; HX=float(sys.argv[1]) if len(sys.argv)>1 else 9.0; TAG=sys.argv[2] if len(sys.argv)>2 else 'n'; HS='nohs' not in TAG
W=place(); lo=np.array([-76.,-76.,2.0]); n=np.array([76,76,77]); X=[lo[i]+(np.arange(n[i])+.5)*h for i in range(3)]; Z,Y,Xg=np.meshgrid(X[2],X[1],X[0],indexing='ij')
CU_=json.load(open('copper.json'))['heat']; med=lambda k: float(np.median([v for r in CU_[k]['gx'] for v in r if v>.1]))/1000/(h/1000)          # 自己画的板：打板文件里量出来的沿面导热（copper.py）
KM=dict(pla=.17,air=.13,airm=.19,pcb=8.*.8,psb=11.,psm=med('moon'),metal=60.,alu=120.,mag=9.,spk=.5,sil=2.0)
rr=np.hypot(Xg,Y); base=((rr<MC.bowl_r(np.clip(Z,5,42)))&(Z>5)&(Z<38.5))|((rr<61)&(Z<=5.0)&(Z>2.4)); Mi=np.linalg.inv(MF()); lx=Xg; ly=Mi[1,1]*Y+Mi[1,2]*Z+Mi[1,3]; lz=Mi[2,1]*Y+Mi[2,2]*Z+Mi[2,3]; R_,b_,n_=MC.P['R'],MC.P['T']/2,MC.P['n']
moon=((np.hypot(lx,lz)/R_)**n_+(np.abs(ly)/b_)**n_<1)&(Z>38); ins=base|moon; K=np.where(moon&~base,KM['airm'],KM['air']).astype(float); rc=np.where(ins,1200.,0.)                    # 空腔热容小
UP_=np.array([0,0,.4]) ; hw_=lambda k,m: (m.translate(UP_.tolist()) if k=='main' or k in ONMAIN else m)          # 主板 z 19.4–21.0 正好骑在格子边上：整体抬 0.4，让板子占满 20–22 这一层
part=np.full(ins.shape,-1,np.int16); names=list(MC.FIXED)+list(MC.ROTATE)
for i,nm in enumerate(names): v=vox(load(f'../build/parts/{nm}.ply'),lo,n,h)&ins; K[v]=KM['pla']; rc[v]=1.24e6*1.5; part[v]=i
MATK=dict(alu='alu',steel='metal',copper='metal',gold='metal',tin='metal',magnet='mag',motor_blk='metal',motor_blk2='metal',spk_body='spk',silpad='sil')
src={}; 
for k in W:
    if not HS and k=='hs1': continue
    m=M[k]; v=vox(hw_(k,solid(m,('void','plug')).transform(W[k][:3,:4])),lo,n,h)&ins                                                 # 插头不算：塑料壳几乎不导热
    if k=='ntcb': c=world(k,W).bounding_box(); g=[int(((c[i]+c[i+3])/2-lo[i])/h) for i in(0,1)]; v=np.zeros_like(ins); v[int((21-lo[2])/h),g[1],g[0]]=True; src[k]=v; continue                 # 焊在板上的测温电阻：和它脚下那一格板子一样热
    if v.sum()<3:                                                                                                                                # 太薄的板：按中心层补上
        a=np.array(world(k,W).bounding_box()).reshape(2,3); c=(np.abs(Xg-(a[0,0]+a[1,0])/2)<(a[1,0]-a[0,0])/2)&(np.abs(Y-(a[0,1]+a[1,1])/2)<(a[1,1]-a[0,1])/2)&(np.abs(Z-(a[0,2]+a[1,2])/2)<1.01); v|=c&ins
    kk={'mots':'metal','motr':'metal','spk':'spk','hs1':'alu','main':'psb','front':'psb','inlet':'psb','moonb':'psm'}.get(k,'pcb'); K[v]=KM[kk]; rc[v]=2.0e6; src[k]=v
if HS:
    c=(np.abs(Xg-W['hs1'][0,3])<7)&(np.abs(Y-W['hs1'][1,3])<7); K[c&(Z>12.6)&(Z<14.2)]=KM['sil']; K[c&(np.abs(Z-7)<.5)]=.25                       # 上面垫 1 mm 导热垫；底下离底盖还有 1.8 mm，没贴着
K[(rr>22.5)&(rr<29)&(Z>24)&(Z<31)]=20.                                                                                          # psb 只管穿过板子厚度的方向；沿板面怎么传在 sheet() 里换成真实铜皮的数
ly_led=(np.abs(ly+2.4)<1.6)&(np.hypot(lx,lz)<52)&moon; src['led']=np.zeros_like(ins)
for zz,w in zip(MC.LED_ROWS,LEDW): src['led']|=ly_led&(np.abs(lz-zz)<5)&(np.abs(lx)<w)
src['radar']=src.pop('rbase')|src.pop('ld'); S=['pd1','bk5','main','inlet','front','esp','amp','foc','mots','radar','led']
UB=vox(hw_('main',solid(U1_).transform(W['bk5'][:3,:4])),lo,n,h)&ins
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
def sheet():
    """主板、前插口板、进线板：沿板面的导热换成按打板文件量的，每 2 mm 一格。隔热缝、孔、被线切开的地方都算进去了。月亮板是斜的，格子对不齐，用它的中位数"""
    for k in('main','front','inlet'):
        q=CU_[k]; gx,gy=np.array(q['gx'])[::-1]/1000,np.array(q['gy'])[::-1]/1000; m_,n_=gx.shape[0],gy.shape[1]; i0=round((q['lo'][0]-lo[0])/h); j0=round((-q['lo'][1]-m_*h-lo[1])/h); kz=int((W[k][2,3]-.8+(.4 if k=='main' else 0)-lo[2])/h); w=(slice(j0,j0+m_),slice(i0,i0+n_)); I,K_,on=idx[kz][w],K[kz][w],src[k][kz][w]&ins[kz][w]; s0=s1=c_=0      # 板子的 y 在整机里反号
        for (a,b),(ka,kb),(oa,ob),g in(((I[:,:-1],I[:,1:]),(K_[:,:-1],K_[:,1:]),(on[:,:-1],on[:,1:]),gx),((I[:-1],I[1:]),(K_[:-1],K_[1:]),(on[:-1],on[1:]),gy)):
            o=oa&ob; g0=2*ka[o]*kb[o]/(ka[o]+kb[o])*A_/(h/1000); g1=np.maximum(g[o],2.6e-4); d=g1-g0; a,b=a[o],b[o]; rows.extend([a,b]); cols.extend([b,a]); vals.extend([-d,-d]); np.add.at(diag,a,d); np.add.at(diag,b,d); s0+=g0.sum(); s1+=g1.sum(); c_+=o.sum()
        print(k,'板面格子',int(on.sum()),'换掉的面',int(c_),'平均沿面导热 W/mK：原来',round(s0/c_/.002,1),'→ 真实铜皮',round(s1/c_/.002,1))
def gap():
    """主板和中层板之间是 1 mm 厚的打印垫片，2 mm 的格子会把两边直接贴死 → 这一层重算：有垫片的地方串上 1 mm 塑料和两道贴合缝，没垫片的地方是 1 mm 空气（导热 27 + 辐射 6 W/m²K）"""
    kz=int((21-lo[2])/h); q=.5; nn=int(152/q); B=raster(world('main',W).slice(20.2).to_polygons(),nn,nn,lo[0],lo[1],q); P_=raster(load('../build/parts/spacer_main.ply').slice(21.5).to_polygons(),nn,nn,lo[0],lo[1],q)&B; m4=lambda a: a.reshape(76,4,76,4).mean((1,3)); fc=m4(P_)/np.maximum(m4(B),1e-9)
    o=src['main'][kz]&(part[kz+1]==names.index('midplate')); a,b=idx[kz+1][o],idx[kz][o]; g0=2*KM['pla']*KM['psb']/(KM['pla']+KM['psb'])*A_/(h/1000); g=fc[o]*A_/(1/112+A_/g0)+(1-fc[o])*A_/(1/33+A_/g0)
    d=g-g0; rows.extend([a,b]); cols.extend([b,a]); vals.extend([-d,-d]); np.add.at(diag,a,d); np.add.at(diag,b,d); print('主板背面 隔垫片 mm²',round(float(fc[o].sum()*4)),'隔空气',round(float((1-fc[o]).sum()*4)))
for ax in range(3): faces(ax)
sheet(); gap()
def foil():
    """铜箔胶带只有 0.1 mm，2 mm 的格子装不下：当成一张皮，在它贴着的格子之间直接加“沿面导热”。能不能贴按零件真实形状判断，开孔、有东西顶着的地方跳过"""
    kt=390*(.05e-3 if 'thin' in TAG else .1e-3); lk=[]; F_=[load(f'../build/parts/{k}.ply') for k in MC.FIXED if k!='bowl']+[world(k,W) for k in W if k not in('rbase','ld','moonb','motr') and not k.startswith('led')]; bw=load('../build/parts/bowl.ply'); q=.25; nn=int(152/q); R=lambda m,z: raster(m.slice(float(z)).to_polygons(),nn,nn,lo[0],lo[1],q); area={}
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
    wall('碗内壁前半圈',np.arange(7,22,h),lambda x,y:np.where(x<0,y<-8,y<-25))                                   # 右边只贴到 y=-25：离主控天线留 25 mm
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
