"""红蓝第 4 轮 D：贴了铜箔，Wi-Fi 天线还能发出去吗。三维 FDTD（2.5 mm 格），比较远场"""
import ctypes, json, math, sys, time, numpy as np
from layout import *; from voxel import *
LIB=ctypes.CDLL('./libfdtd.so'); LIB.fdtd.restype=ctypes.c_double; h=2.5; c0=299792458.; eps0=8.854e-12; mu0=4e-7*np.pi; f0=2.45e9; PM=10; W=place(2)
lo=np.array([-117.5,-117.5,-57.5]); n=np.array([94,94,102]); X=[lo[i]+(np.arange(n[i])+.5)*h for i in range(3)]; Z,Y,Xg=np.meshgrid(X[2],X[1],X[0],indexing='ij'); rr=np.hypot(Xg,Y)
def world_grid(mode):
    er=np.ones(tuple(n[::-1])); pec=np.zeros(er.shape,bool); er[(Z<0)&(Z>-20)]=2.4 if mode!='free' else 1.                                                       # 木头床头柜
    if mode in('empty','free'): return er,pec
    for nm in list(MC.FIXED)+list(MC.ROTATE): er[vox(load(f'../build/parts/{nm}.ply'),lo,n,h)]=2.6
    def metal(k,z0=None):                                                                                                                    # 电路板按一层铜地算
        b=np.array(world(k,W).bounding_box()).reshape(2,3); v=vox(world(k,W),lo,n,h); pec[v]=True
    for k in W:
        if k=='esp':
            c=(np.abs(Xg-W[k][0,3])<14)&(Y>W[k][1,3]-28.5)&(Y<W[k][1,3]+22)&(np.abs(Z-14.5)<1.3); pec[c]=True; continue             # 天线那 6 mm 没有铜
        if k in('rbase','ld','fpcm','psb','c2','c3','pd1','pdin','bk5','amp','foc','oled','mots','motr','hs1','enc'): metal(k)
        if k=='spk': b=np.array(world(k,W).bounding_box()).reshape(2,3).mean(0); pec[(np.hypot(Xg-b[0],Y-b[1]+6)<11)&(Z>12)&(Z<20)]=True
    pec[(rr>22.5)&(rr<29)&(Z>24)&(Z<31)]=True
    if mode in('foil','bad'):
        ri=MC.bowl_inner(np.clip(Z,5.4,34)); sh=(rr<ri)&(rr>ri-2.6); ca=(Y<-8) if mode=='foil' else (Y<200); pec[sh&(Z>5)&(Z<22)&ca]=True; pec[sh&(Z>24)&(Z<34)&((Xg<-20) if mode=='foil' else True)]=True; pec[(rr<60)&((Y<-28) if mode=='foil' else True)&(Z>5)&(Z<7.5)]=True
    a=(np.abs(Xg-36)<9.5)&(np.abs(Y-(W['esp'][1,3]+28.6+3.2))<4.5)&(np.abs(Z-17)<3); pec[a]=False                                            # 天线本身的位置留给源
    return er,pec
def run(mode):
    er,pec=world_grid(mode); sg=np.zeros(er.shape); sg[pec]=1e6; I=np.indices(er.shape); d=np.max([np.maximum(PM-I[i],I[i]-(er.shape[i]-1-PM)) for i in range(3)],0).clip(0); so=(.8*4/(377*h/1000))*(d/PM)**3; dt=.55*h/1000/c0; e=er*eps0; s=sg+so*er; sm=so*mu0/eps0; q=h/1000
    A=lambda s,e: ((1-s*dt/2/e)/(1+s*dt/2/e)).astype(np.float32); B=lambda s,e:((dt/e/q)/(1+s*dt/2/e)).astype(np.float32); Ca,Cb,Da,Db=A(s,e),B(s,e),A(sm,mu0),B(sm,mu0); Ca[pec]=0; Cb[pec]=0
    p=np.array([36-6.25,W['esp'][1,3]+28.6+3.2,17.0]); s0=((p-lo)/h).astype(int); box=np.array([PM+4,n[0]-PM-5,PM+4,n[1]-PM-5,PM+4,n[2]-PM-5],np.int32); m=box[1::2]-box[::2]+1; out=np.zeros((m[2],m[1],m[0],12),np.float32); sv=(ctypes.c_double*2)(); fp=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    t=time.time(); left=LIB.fdtd(*[int(v) for v in n],STEPS,ctypes.c_double(dt),ctypes.c_double(f0),fp(Ca),fp(Cb),fp(Da),fp(Db),*[int(v) for v in s0],6,box.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),fp(out),sv); src=complex(sv[0],sv[1]); F=(out[...,0::2]+1j*out[...,1::2])/src
    # 等效面电流 → 远场
    k=2*np.pi*f0/c0; ax=[lo[i]+(np.arange(box[2*i],box[2*i+1]+1)+.5)*h for i in range(3)]; zz,yy,xx=np.meshgrid(ax[2],ax[1],ax[0],indexing='ij'); faces=[]
    for a,sl,sgn in((0,(slice(1,-1),slice(1,-1),0),-1),(0,(slice(1,-1),slice(1,-1),-1),1),(1,(slice(1,-1),0,slice(1,-1)),-1),(1,(slice(1,-1),-1,slice(1,-1)),1),(2,(0,slice(1,-1),slice(1,-1)),-1),(2,(-1,slice(1,-1),slice(1,-1)),1)):
        nrm=np.zeros(3); nrm[a]=sgn; e_=F[sl][...,:3].reshape(-1,3); h_=F[sl][...,3:].reshape(-1,3); P=np.c_[xx[sl].ravel(),yy[sl].ravel(),zz[sl].ravel()]*1e-3; faces.append((P,np.cross(nrm,h_),-np.cross(nrm,e_)))
    P=np.vstack([f[0] for f in faces]); J=np.vstack([f[1] for f in faces]); M_=np.vstack([f[2] for f in faces]); dA=(h/1000)**2; eta=377.
    def far(dirs):
        o=[]
        for r in dirs:
            ph=np.exp(1j*k*(P@r)); N=(J*ph[:,None]).sum(0)*dA; L=(M_*ph[:,None]).sum(0)*dA; Et=eta*(N-r*(N@r))+np.cross(L,r)*1.0; o.append(float((np.abs(Et)**2).sum()))
        return np.array(o)
    az=np.radians(np.arange(0,360,10)); hor=far(np.c_[np.cos(az)*math.cos(math.radians(10)),np.sin(az)*math.cos(math.radians(10)),np.full(len(az),math.sin(math.radians(10)))])
    th=np.arccos(1-2*(np.arange(12)+.5)/12); sph=np.array([[math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)] for a in th for b in np.radians(np.arange(0,360,20))]); tot=far(sph).mean()
    chk=far(np.array([[1,0,0],[0,1,0],[0,0,1],[.7071,.7071,0]],float)); print(mode,'自检 沿x/沿y/沿z/45°(理论 0:1:1:0.5)',np.round(chk/chk[1],3)) if mode=='free' else None
    return dict(mode=mode,hor=(10*np.log10(hor)).round(2).tolist(),tot=round(10*math.log10(tot),2),left=float(left),sec=round(time.time()-t,1))
STEPS=5200
if __name__=='__main__':
    R=[run(m) for m in sys.argv[1:]]; 
    for r in R: print(r['mode'],'总辐射',r['tot'],'dB 水平面平均',round(float(10*np.log10(np.mean(10**(np.array(r['hor'])/10)))),2),'最弱方向',round(min(r['hor']),2),'最强',round(max(r['hor']),2),r['sec'],'s 残余',f"{r['left']:.1e}")
    json.dump(R,open('out/r4_wifi_%s.json'%'_'.join(sys.argv[1:]),'w'))
