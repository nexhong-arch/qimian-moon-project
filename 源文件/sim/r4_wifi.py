"""红蓝第 4 轮 D：贴了铜箔，Wi-Fi 天线还能发出去吗。三维 FDTD（2.5 mm 格），比较远场。
求解器里的小天线沿 x 方向，主控的天线沿整机的 y 方向 → 整机转 -90° 放进网格：网格 x = 整机 y，网格 y = -整机 x；算完再把方向转回来"""
import ctypes, json, math, sys, time, numpy as np
from layout import *; from voxel import *
LIB=ctypes.CDLL('./libfdtd.so'); LIB.fdtd.restype=ctypes.c_double; h=2.5; c0=299792458.; eps0=8.854e-12; mu0=4e-7*np.pi; f0=2.45e9; PM=10; W=place()
lo=np.array([-117.5,-117.5,-57.5]); n=np.array([94,94,102]); X=[lo[i]+(np.arange(n[i])+.5)*h for i in range(3)]; Z,Yg,Xg=np.meshgrid(X[2],X[1],X[0],indexing='ij'); rr=np.hypot(Xg,Yg); Xm,Ym=-Yg,Xg                    # Xm,Ym = 整机坐标
TOG=np.array([[0,1,0,0],[-1,0,0,0],[0,0,1,0.]]); ANT=(62.6,10.0,18.6); SRC=np.array([ANT[1]-6.25,-ANT[0]-.65,18.75])                    # 天线中心（整机坐标，板子数据 U10）；源从这里起 6 格
MET=('void','plug','plastic_white','plastic_black','led_g','pcb_black','ceramic','chip','dark','silpad','mark')                                      # 不当金属算的材料
TAND=.012                                                                                # 塑料、木头在 2.45 GHz 的损耗；不算损耗的话，铜箔围起来的空腔会一直响下去，算不出稳定的数
def world_grid(mode):
    er=np.ones(tuple(n[::-1])); pec=np.zeros(er.shape,bool); er[(Z<0)&(Z>-20)]=2.4 if mode!='free' else 1.                                                       # 木头床头柜
    if mode in('empty','free'): return er,pec
    for nm in list(MC.FIXED)+list(MC.ROTATE): er[vox(load(f'../build/parts/{nm}.ply').transform(TOG),lo,n,h)]=2.6
    def metal(k,up=0.):                                                                                                                      # 电路板按一层铜地算
        v=vox(solid(M[k],MET).transform(W[k][:3,:4]).translate([0,0,up]).transform(TOG),lo,n,h); pec[v]=True; return int(v.sum())
    CELL={}
    for k in W:
        if k in('main','esp','amp','foc','bk5'): CELL[k]=metal(k,.6)                                                                           # 主板 z 19.4–21.0 正好落在两层格子中心之间，抬 0.6 让它占上一层；模组的天线那一截没有铜，不算金属
        elif k in('front','inlet','moonb','rbase','ld','pd1','oled','mots','motr','hs1','enc'): CELL[k]=metal(k)
        elif k=='spk': b=np.array(world(k,W).bounding_box()).reshape(2,3).mean(0); pec[(np.hypot(Xm-b[0],Ym-b[1]+6)<11)&(Z>12)&(Z<20)]=True
    if mode=='plain': print('金属格子',CELL)
    pec[(rr>22.5)&(rr<29)&(Z>24)&(Z<31)]=True
    if mode in('foil','bad'):
        ri=MC.bowl_inner(np.clip(Z,5.4,34)); sh=(rr<ri)&(rr>ri-2.6); ca=np.where(Xm<0,Ym<-8,Ym<-25) if mode=='foil' else (Ym<200); pec[sh&(Z>5)&(Z<22)&ca]=True; pec[(rr<60)&((Ym<-28) if mode=='foil' else True)&(Z>5)&(Z<7.5)]=True
        if mode=='bad': pec[sh&(Z>24)&(Z<34)]=True
    a=(np.abs(Ym-ANT[1])<9.5)&(np.abs(Xm-ANT[0])<3.5)&(np.abs(Z-ANT[2])<2.6); pec[a]=False                                            # 天线本身的位置留给源
    return er,pec
def run(mode):
    er,pec=world_grid(mode); sg=np.zeros(er.shape); sg[pec]=1e6; I=np.indices(er.shape); d=np.max([np.maximum(PM-I[i],I[i]-(er.shape[i]-1-PM)) for i in range(3)],0).clip(0); so=(.8*4/(377*h/1000))*(d/PM)**3; dt=.55*h/1000/c0; e=er*eps0; s=sg+so*er+np.where(er>1,2*np.pi*f0*e*TAND,0.); sm=so*mu0/eps0; q=h/1000
    A=lambda s,e: ((1-s*dt/2/e)/(1+s*dt/2/e)).astype(np.float32); B=lambda s,e:((dt/e/q)/(1+s*dt/2/e)).astype(np.float32); Ca,Cb,Da,Db=A(s,e),B(s,e),A(sm,mu0),B(sm,mu0); Ca[pec]=0; Cb[pec]=0
    p=SRC; s0=((p-lo)/h).astype(int); box=np.array([PM+4,n[0]-PM-5,PM+4,n[1]-PM-5,PM+4,n[2]-PM-5],np.int32); m=box[1::2]-box[::2]+1; out=np.zeros((m[2],m[1],m[0],12),np.float32); sv=(ctypes.c_double*2)(); fp=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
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
    hor=np.roll(hor,9)                                                                 # 网格方位角 + 90° = 整机方位角
    return dict(mode=mode,hor=(10*np.log10(hor)).round(2).tolist(),tot=round(10*math.log10(tot),2),left=float(left),sec=round(time.time()-t,1))
STEPS=int(__import__('os').environ.get('STEPS',10000))
if __name__=='__main__':
    R=[run(m) for m in sys.argv[1:]]; 
    for r in R: print(r['mode'],'总辐射',r['tot'],'dB 水平面平均',round(float(10*np.log10(np.mean(10**(np.array(r['hor'])/10)))),2),'最弱方向',round(min(r['hor']),2),'最强',round(max(r['hor']),2),r['sec'],'s 残余',f"{r['left']:.1e}")
    json.dump(R,open('out/r4_wifi_%s.json'%'_'.join(sys.argv[1:]),'w'))
