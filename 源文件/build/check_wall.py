"""独立核对：①体积用解析积分/蒙特卡洛和网格对一遍 ②射线量实际壁厚"""
import numpy as np, trimesh, math, sys
import moon_cad as M
P=M.P; rng=np.random.default_rng(1)
# ① 月壳体积：超椭球外形减法向偏置，按旋转体积分，再按切割面(斜 8 度)用蒙特卡洛取比例
def rev(off):
    r,y=M.superell(off,2000); r=r[::-1]; y=y[::-1]; return 2*np.pi*np.trapezoid(r**2,y)
for n,t,lo,hi in(('lit',P['t_lit'],-80,-1.25),('dark',P['t_dark'],0.05,80)):
    a=math.radians(P['tilt']); q=rng.uniform(-1,1,(6_000_000,3))*[P['R'],P['T']/2,P['R']]; v=8*P['R']**2*P['T']/2
    ro,yo=M.superell(0,1500); ri,yi=M.superell(t,1500); h=np.hypot(q[:,0],q[:,2]); y=np.abs(q[:,1])
    ins=(y<np.interp(h,ro,yo,right=-1))&~(y<np.interp(h,ri,yi,right=-1)); z=q[:,1]*math.sin(a)+q[:,2]*math.cos(a)+P['zc']; k=ins&(q[:,1]>lo)&(q[:,1]<hi)&(z>M.Z_EDGE)
    m=trimesh.load_mesh(f'parts/{n}.ply'); print(f'{n}: 壳体(解析形状,抽样 6e6) {k.mean()*v/1000:.2f} cm3 ; 网格总体积 {m.volume/1000:.2f} cm3 (多出的是固定耳/加强边)')
def rays(name,org,dirs,T=None):
    m=trimesh.load_mesh(f'parts/{name}.ply'); 
    if T is not None: m.apply_transform(np.linalg.inv(T))
    loc,ir,_=m.ray.intersects_location(org,dirs,multiple_hits=True); d={}
    for l,i in zip(loc,ir): d.setdefault(int(i),[]).append(float(np.dot(l-org[i],dirs[i])))
    return np.array([ (sorted(v)[1]-sorted(v)[0]) if len(v)>1 else np.nan for v in (d.get(i,[]) for i in range(len(org)))])
# ② 壁厚：沿外表面法向往里打
R=trimesh.transformations.rotation_matrix(math.radians(P['tilt']),[1,0,0]); R[2,3]=P['zc']; n=P['n']
for nm,s in(('lit',-1),('dark',1)):
    o=[];d=[]
    for h in np.linspace(6,56,11):
        r0,y0=M.superell(0,3000); y=np.interp(h,r0,y0)
        for w in np.linspace(20,160,8):
            x,z=h*math.cos(math.radians(w)),h*math.sin(math.radians(w)); gx=(h/P['R'])**(n-1)/P['R']; gy=(y/(P['T']/2))**(n-1)/(P['T']/2); g=math.hypot(gx,gy); N=np.array([x/h*gx/g,s*gy/g,z/h*gx/g]); p=np.array([x,s*y,z]); o.append(p+N*0.5); d.append(-N)
    t=rays(nm,np.array(o),np.array(d),R); t=t[~np.isnan(t)]; print(f'{nm}: 壁厚 {len(t)} 点 最小 {t.min():.3f} 中位 {np.median(t):.3f} 最大 {np.percentile(t,95):.3f} (设计 {P["t_"+nm]})')
o=[];d=[]
for z in np.linspace(7,33,14):
    for w in list(range(60,121,20))+[10,170,190,350]:
        sl=float(M.bowl_slope(z)); N=np.array([math.cos(math.radians(w)),math.sin(math.radians(w)),-sl]); N/=np.linalg.norm(N); r=float(M.bowl_r(z)); p=np.array([r*math.cos(math.radians(w)),r*math.sin(math.radians(w)),z]); o.append(p+N*0.5); d.append(-N)
t=rays('bowl',np.array(o),np.array(d)); t=t[~np.isnan(t)]; print(f'bowl: 壁厚 {len(t)} 点 最小 {t.min():.2f} 中位 {np.median(t):.2f} (设计 {P["wall"]}；大的是支耳)')
xs=np.linspace(-11,11,9); zs=np.linspace(27,33,5); o=[];d=[]
for x in xs:
    for z in zs: r=float(M.bowl_r(z)); w=math.atan2(-math.sqrt(r*r-x*x),x); o.append([ (r+0.5)*math.cos(w),(r+0.5)*math.sin(w),z]); d.append([-math.cos(w),-math.sin(w),0])
t=rays('bowl',np.array(o),np.array(d)); print(f'屏幕窗: 厚度 {np.nanmin(t):.3f} ~ {np.nanmax(t):.3f} (设计 {P["oled_skin"]})')
