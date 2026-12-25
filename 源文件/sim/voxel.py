"""把实体切成小方格（体素），给受力、发热、走线共用；再加一个小的三维弹性有限元"""
import numpy as np, manifold3d as m3, trimesh, scipy.sparse as sp, scipy.sparse.linalg as sla
def mani(m): return m3.Manifold(m3.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.uint32)))
def load(p): return mani(trimesh.load_mesh(str(p)))
def raster(polys,nx,ny,x0,y0,h):
    """奇偶填充；格子中心在里面 = True"""
    E=[np.c_[np.asarray(p),np.roll(np.asarray(p),-1,0)] for p in polys if len(p)>2]
    if not E: return np.zeros((ny,nx),bool)
    e=np.vstack(E); up=e[:,3]>=e[:,1]; e=np.where(up[:,None],e,e[:,[2,3,0,1]]); j0=np.ceil((e[:,1]-y0)/h-.5).astype(int); j1=np.ceil((e[:,3]-y0)/h-.5).astype(int); j0=np.clip(j0,0,ny); j1=np.clip(j1,0,ny); n=j1-j0; k=n>0; e,j0,n=e[k],j0[k],n[k]
    if len(n)==0: return np.zeros((ny,nx),bool)
    r=np.repeat(np.arange(len(n)),n); J=np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n)+j0[r]; yc=y0+(J+.5)*h; x=e[r,0]+(yc-e[r,1])/(e[r,3]-e[r,1])*(e[r,2]-e[r,0]); I=np.clip(np.ceil((x-x0)/h-.5).astype(int),0,nx)
    t=np.zeros((ny,nx+1),np.int32); np.add.at(t,(J,I),1); return (np.cumsum(t,1)[:,:nx]&1).astype(bool)
def vox(man,lo,shape,h):
    """返回 [z,y,x] 布尔体；lo 是网格角点"""
    nx,ny,nz=shape; out=np.zeros((nz,ny,nx),bool); b=np.array(man.bounding_box()).reshape(2,3); k0=max(0,int((b[0,2]-lo[2])/h)-1); k1=min(nz,int((b[1,2]-lo[2])/h)+2)
    for k in range(k0,k1): out[k]=raster(man.slice(lo[2]+(k+.5)*h).to_polygons(),nx,ny,lo[0],lo[1],h)
    return out
def hexK(E,nu,h):
    g=1/np.sqrt(3); C=E/((1+nu)*(1-2*nu))*np.array([[1-nu,nu,nu,0,0,0],[nu,1-nu,nu,0,0,0],[nu,nu,1-nu,0,0,0],[0,0,0,(1-2*nu)/2,0,0],[0,0,0,0,(1-2*nu)/2,0],[0,0,0,0,0,(1-2*nu)/2]]); S=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    def B(p):
        d=np.array([[S[i,0]*(1+S[i,1]*p[1])*(1+S[i,2]*p[2]),S[i,1]*(1+S[i,0]*p[0])*(1+S[i,2]*p[2]),S[i,2]*(1+S[i,0]*p[0])*(1+S[i,1]*p[1])] for i in range(8)])/8*(2/h); b=np.zeros((6,24))
        for i in range(8): x,y,z=d[i]; b[:,3*i:3*i+3]=[[x,0,0],[0,y,0],[0,0,z],[y,x,0],[0,z,y],[z,0,x]]
        return b
    K=sum(B([a*g,b*g,c*g]).T@C@B([a*g,b*g,c*g]) for a in(-1,1) for b in(-1,1) for c in(-1,1))*(h/2)**3; return K,C@B([0,0,0])
def fea(man,h,fix,loads,E=2300.,nu=.35,pad=1,tol=1e-6):
    """fix(P)->bool 固定的节点；loads=[(sel(P)->bool,(Fx,Fy,Fz))] 平均分到选中的节点。返回 节点坐标、位移、单元中心、冯氏应力"""
    b=np.array(man.bounding_box()).reshape(2,3); lo=b[0]-pad*h; n=np.ceil((b[1]-b[0])/h).astype(int)+2*pad; V=vox(man,lo,n,h); k,j,i=np.nonzero(V); nx,ny,nz=n+1
    c=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]]); N=(i[:,None]+c[:,0])+(j[:,None]+c[:,1])*nx+(k[:,None]+c[:,2])*nx*ny; u,inv=np.unique(N,return_inverse=True); en=inv.reshape(N.shape); P=np.c_[u%nx,(u//nx)%ny,u//(nx*ny)]*h+lo
    K,S=hexK(E,nu,h); d=(en[:,:,None]*3+np.arange(3)).reshape(len(en),24); I=np.repeat(d,24,1).ravel(); J=np.tile(d,(1,24)).ravel(); A=sp.coo_matrix((np.tile(K.ravel(),len(en)),(I,J)),shape=(3*len(u),)*2).tocsr(); f=np.zeros((len(u),3))
    for sel,F in loads: s=sel(P); assert s.any(),'载荷没选中节点'; f[s]+=np.array(F,float)/s.sum()
    fx=fix(P); assert fx.any(); free=np.repeat(~fx,3) if fx.ndim==1 else ~fx.ravel(); Af=A[free][:,free]; D=1/Af.diagonal(); x,info=sla.cg(Af,f.ravel()[free],rtol=tol,maxiter=20000,M=sp.diags(D)); U=np.zeros(3*len(u)); U[free]=x; U=U.reshape(-1,3); s=(U.reshape(-1)[d])@S.T
    vm=np.sqrt(.5*((s[:,0]-s[:,1])**2+(s[:,1]-s[:,2])**2+(s[:,2]-s[:,0])**2)+3*(s[:,3]**2+s[:,4]**2+s[:,5]**2)); return dict(P=P,U=U,C=np.c_[i,j,k]*h+lo+h/2,vm=vm,info=info,n=len(u))
if __name__=='__main__':                                                      # 自检：悬臂梁对理论解
    L,b,t,F=40.,6.,4.,10.; r=fea(m3.Manifold.cube([L,b,t]),1.0,lambda P:P[:,0]<1e-6,[(lambda P:P[:,0]>L-1e-6,(0,0,-F))],2300.); th=F*L**3/(3*2300*b*t**3/12)*(1+.0); print('悬臂梁 挠度 有限元/理论 =',round(-r['U'][:,2].min()/th,3),' 应力 有限元/理论(离根 5mm) =',round(r['vm'][np.abs(r['C'][:,0]-5.5)<.1].max()/(F*(L-5.5)*(t/2-.5)/(b*t**3/12)),3))
