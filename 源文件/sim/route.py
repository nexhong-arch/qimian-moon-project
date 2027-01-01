"""全部走线：底座一套格子，月亮里一套格子（月亮局部坐标）。输出 out/routes.json（每一芯的中心线点列、长度、最小净距）。同一根插头线里的几芯先走一芯领头，其余的被拉着跟它走在一起"""
import json, math, sys, time, ctypes, numpy as np, trimesh
from scipy.ndimage import distance_transform_edt, map_coordinates
from pathlib import Path
from layout import *; from voxel import *; import wires
LIB=ctypes.CDLL('./librt.so'); FP=ctypes.POINTER(ctypes.c_float); IP=ctypes.POINTER(ctypes.c_int); UP=ctypes.POINTER(ctypes.c_ubyte)
h=.6; W=place(); BD='../build'
MFi=np.linalg.inv(MF())
class Grid:
    def __init__(s,lo,hi): s.lo=np.array(lo,float); s.n=np.ceil((np.array(hi)-s.lo)/h).astype(int); s.occ=np.zeros(s.n[::-1],bool); s.zone=np.zeros(s.n[::-1],np.uint8); s.ex=np.zeros(s.n[::-1],np.float32); s.wd=np.full(s.n[::-1],50.,np.float32); X=[s.lo[i]+(np.arange(s.n[i])+.5)*h for i in range(3)]; s.Z,s.Y,s.X=np.meshgrid(X[2],X[1],X[0],indexing='ij')
    def add(s,man): s.occ|=vox(man,s.lo,s.n,h)
    def done(s): s.dist=(distance_transform_edt(~s.occ)*h-h*.5).astype(np.float32)
    def cell(s,p): return np.clip(((np.asarray(p)-s.lo)/h).astype(int),0,s.n-1)
    def idx(s,p): c=s.cell(p); return int(c[0]+s.n[0]*(c[1]+s.n[1]*c[2]))
    def pos(s,i): i=np.asarray(i); return np.c_[i%s.n[0],(i//s.n[0])%s.n[1],i//(s.n[0]*s.n[1])]*h+s.lo+h/2
    def samp(s,F,P): q=(np.asarray(P)-s.lo)/h-.5; return map_coordinates(F,[q[:,2],q[:,1],q[:,0]],order=1,mode='nearest')
    def stamp(s,P,r):                                                        # 已走的线变成别人的障碍
        P=resample(P,h*.5); R=4.0; k=int(R/h)+1; o=np.arange(-k,k+1); oz,oy,ox=np.meshgrid(o,o,o,indexing='ij'); O=np.c_[ox.ravel(),oy.ravel(),oz.ravel()]; O=O[(O**2).sum(1)*h*h<=(R+h)**2]
        for p in P:
            c=((p-s.lo)/h).astype(int); q=c+O; ok=np.all((q>=0)&(q<s.n),1); q=q[ok]; d=np.linalg.norm(q*h+s.lo+h/2-p,axis=1)-r; a=(q[:,2],q[:,1],q[:,0]); s.wd[a]=np.minimum(s.wd[a],d.astype(np.float32))
    def route(s,a,da,b,db,r,relax=3.6,clr=.15,bundle=.62):
        for lead in (2.0,1.4,2.8,.8):
            A=np.asarray(a)+np.asarray(da)*lead; B=np.asarray(b)+np.asarray(db)*lead; out=np.zeros(20000,np.int32)
            m=LIB.route(*[int(v) for v in s.n],s.dist.ctypes.data_as(FP),s.wd.ctypes.data_as(FP),s.ex.ctypes.data_as(FP),s.zone.ctypes.data_as(UP),ctypes.c_float(h),s.idx(A),s.idx(B),ctypes.c_float(r),ctypes.c_float(clr),ctypes.c_float(relax),ctypes.c_float(bundle),out.ctypes.data_as(IP),len(out))
            if m: return np.vstack([[a],[A],s.pos(out[:m][::-1])[1:-1],[B],[b]])
        return None
def together(g,P,free=3.0,k=.55):
    """离领头那一芯越远越贵：一根线里的几芯不许各走各的"""
    m=np.ones(g.occ.shape,bool); c=g.cell(resample(P,h*.5)); m[c[:,2],c[:,1],c[:,0]]=False; return (k*np.clip(distance_transform_edt(m)*h-free,0,14)).astype(np.float32)
def run_all(g,L,ends,relax):
    """按“根”走：L=[(线号, [芯...])]"""
    res={}; fail=[]; ex0=g.ex.copy()
    for no,ws in L:
        g.ex=ex0.copy(); ws=sorted(ws,key=lambda w:abs(ws.index(w)-(len(ws)-1)/2)); lead=None                          # 中间那一芯领头
        for w in ws:
            r=wires.AWG[w['awg']][1]/2; P=g.route(*ends(w),r,relax=relax)
            if P is None: fail.append((no,w['id'],w['a'],w['b'])); continue
            Q=smooth(g,P,r); g.stamp(Q,r); res[w['id']]=Q
            if lead is None: lead=Q; g.ex=ex0+together(g,Q)
    g.ex=ex0; return res,fail
def resample(P,ds):
    P=np.asarray(P,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=max(2,int(math.ceil(L[-1]/ds))+1); t=np.linspace(0,L[-1],n); return np.c_[[np.interp(t,L,P[:,i]) for i in range(3)]].T
def length(P): return float(np.linalg.norm(np.diff(P,axis=0),axis=1).sum())
def smooth(g,P,r,it=60):
    """收紧 + 圆角：每个点往左右中点靠，但不许离实体/别的线比允许的更近"""
    Q=resample(P,1.6); f=lambda P_:(g.samp(g.dist,P_),g.samp(g.wd,P_)); mids=lambda A,B: (A+B)/2
    for _ in range(it):
        M=Q.copy(); M[2:-2]=Q[2:-2]*.4+(Q[1:-3]+Q[3:-1])*.3; M[1:-1:2]=Q[1:-1:2] if _%2 else M[1:-1:2]; M[2:-1:2]=M[2:-1:2] if _%2 else Q[2:-1:2]          # 奇偶点轮流动，中点也一起查
        d,w=f(M); d0,w0=f(Q); ok=((d>=r+.12)|(d>=d0))&((w>=r-.05)|(w>=w0)); mm=mids(M[:-1],M[1:]); m0=mids(Q[:-1],Q[1:]); dm,wm=f(mm); dm0,wm0=f(m0); okm=((dm>=r+.08)|(dm>=dm0))&((wm>=r-.05)|(wm>=wm0)); ok[1:]&=okm; ok[:-1]&=okm; ok[:2]=False; ok[-2:]=False; Q[ok]=M[ok]
    return resample(Q,1.5)
if __name__=='__main__':
    t0=time.time()
    # ---------------- 底座
    G=Grid([-72.4,-72.4,2.4],[72.4,72.4,36.4])
    for n in MC.FIXED: G.add(load(f'{BD}/parts/{n}.ply'))
    for p in Path(BD+'/hw').glob('sf__*.ply'): G.add(load(p))
    for k in W:
        if k not in ROT: G.add(world(k,W))
    rr=np.hypot(G.X,G.Y); G.zone|=((rr<48.4)&(G.Z>21.9))|((rr<18.4)&(G.Z>20.2))|((rr<26.0)&(G.Z>20.6))|((rr<7.5)&(G.Z>8.5)&(G.Z<17))|(rr>70.9)|(G.Z<5.0)|(G.Z>33.9)                        # 转盘、水槽、电机转子、磁环气隙：禁入
    a0=math.radians(MC.FFC_OUT); fx,fy=math.cos(a0),math.sin(a0); u=G.X*fx+G.Y*fy; v=-G.X*fy+G.Y*fx; G.zone|=(np.abs(v)<4.8)&(u>33.0)&(u<47.0)&(G.Z>13.0)&(G.Z<29.0)            # 软排线插进主板前兜的那个弯
    ax,ay,az=62.3,10.0,18.0; da=np.sqrt(np.clip(np.abs(G.X-ax)-3.3,0,None)**2+np.clip(np.abs(G.Y-ay)-9,0,None)**2+np.clip(np.abs(G.Z-az)-1.5,0,None)**2); G.ex+=(6*np.clip(1-da/12,0,1)).astype(np.float32)        # 离主控天线 12 mm 内越近越贵
    G.ex+=(1.2*((np.abs(G.X)<13)&(np.abs(G.Y)<13.5)&(G.Z<13.5))).astype(np.float32); G.done(); print('底座格子',G.n,round(time.time()-t0,1),'s')
    CB=lambda lo,hi,order: [(c,[w for w in wires.W if w['cab']==c and lo<w['id']<=hi and w['note']!='板上短接']) for c in order]
    res,fail=run_all(G,CB(0,wires.NB,['L1','L2','L3','L6','L4','L7','L9','L8','L5']),lambda w:(*pw(W,w['a']),*pw(W,w['b'])),3.6); nb=len(res)
    print('底座',nb,'芯走通',round(time.time()-t0,1),'s；没走通:',fail or '无')
    # ---------------- 月亮（局部坐标）
    inv=lambda m: m.transform(MFi[:3,:4]); K=Grid([-62,-12,-56],[62,36,62])
    for n in ('partition','lit','dark','cradle'): K.add(inv(load(f'{BD}/parts/{n}.ply')))
    for p in Path(BD+'/hw').glob('sr__*.ply'): K.add(inv(load(p)))
    for k in ROT-{'motr'}: K.add(inv(world(k,W)))
    K.zone|=(np.abs(K.X-33.4)<4.6)&(K.Y>2.0)&(K.Y<9.0)&(K.Z<-11.5)                      # 软排线上来的位置
    K.ex+=(5*((K.Y>18.5)&(np.abs(K.X)<20)&(K.Z>8))).astype(np.float32)               # 雷达天线前面不走线（天线朝 +y）
    K.done(); loc=lambda e: (lambda p,d: ((MFi@np.r_[p,1])[:3],MFi[:3,:3]@d))(*pw(W,e))
    r2,mfail=run_all(K,CB(wires.NB,999,['L10','L11','L12','L13','L14']),lambda w:(*loc(w['a']),*loc(w['b'])),4.2); res.update(r2)
    print('月亮',len(r2),'芯走通；没走通:',mfail or '无',round(time.time()-t0,1),'s')
    out={}
    for i,Q in res.items():
        w=wires.W[i-1]; r=wires.AWG[w['awg']][1]/2; g=G if i<=wires.NB else K; L=length(Q); mid=resample(Q,.5); s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(mid,axis=0),axis=1))]; m=(s_>6)&(s_<s_[-1]-6); d=g.samp(g.dist,mid[m]) if m.any() else np.array([9.]); out[i]=dict(pts=np.round(Q,2).tolist(),L=round(L,1),clear=round(float(d.min()-r),2))
    json.dump(out,open('out/routes.json','w')); print('总长',round(sum(o['L'] for o in out.values())/1000,2),'m；最短/最长',min(o['L'] for o in out.values()),max(o['L'] for o in out.values())); bad=[(i,wires.W[i-1]['a'],wires.W[i-1]['b'],o['clear']) for i,o in out.items() if o['clear']<-.15]; print('净距偏紧:',bad or '无'); print(round(time.time()-t0,1),'s'); sys.exit(1 if fail or mfail else 0)
