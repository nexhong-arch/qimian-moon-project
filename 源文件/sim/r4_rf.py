"""红蓝第 4 轮 A：60 GHz 雷达隔着月亮壳还能不能看清。1) 从真实三维件量壳厚和天线间隙 2) 分层介质算透过率 3) 间隙驻波 4) 床边几何算照射角"""
import json, math, numpy as np, trimesh, sys
from layout import *
R={}; mf=MF(); Mi=np.linalg.inv(mf); D=trimesh.load_mesh('../build/parts/dark.ply'); D.apply_transform(Mi); W=place(2)
# ---------- 1 每个收发贴片往外看：到壳内面的距离、壳厚、入射角
A=Mi@W['ld']; z=1.09; P={'收 1':(-7.2,-2.6),'收 2':(-7.2,-.5),'发 1':(1.9,8.0),'发 2':(4.4,8.0)}; rows=[]
import rtree
ray=trimesh.ray.ray_triangle.RayMeshIntersector(D)
def look(p,d):
    loc,_,tri=ray.intersects_location([p],[d],multiple_hits=True); t=np.sort((loc-p)@d); o=np.argsort((loc-p)@d); return t,D.face_normals[tri[o]]
n0=A[:3,2]
for k,(x,y) in P.items():
    p=(A@np.array([x,y,z,1]))[:3]; t,nn=look(p,n0); rows.append(dict(k=k,gap=round(float(t[0]),2),wall=round(float(t[1]-t[0]),2),inc=round(math.degrees(math.acos(min(1,abs(nn[0]@n0)))),1)))
R['patch']=rows; u=A[:3,0]; v=A[:3,1]; G=[]
for p0 in ((-7.2,-1.55),(3.15,8.0)):                                             # ±60° 锥内每 10° 量一次壳厚和入射角
    p=(A@np.array([*p0,z,1]))[:3]
    for az in range(-60,61,10):
        for el in range(-40,41,10):
            d=n0*math.cos(math.radians(az))*math.cos(math.radians(el))+u*math.sin(math.radians(az))*math.cos(math.radians(el))+v*math.sin(math.radians(el)); t,nn=look(p,d)
            if len(t)>1: c=abs(nn[0]@d); G.append((az,el,t[0],(t[1]-t[0])*c,math.degrees(math.acos(min(1,c)))))
G=np.array(G); R['cone']=dict(n=len(G),wall=[round(float(G[:,3].min()),2),round(float(G[:,3].max()),2)],inc=[round(float(G[:,4].min()),1),round(float(G[:,4].max()),1)])
# ---------- 2 单层板的透射（两种极化），58–62 GHz
c0=299.792458
def slab(t,f,th,er=2.75,tan=.011,pol='s'):
    e=er*(1-1j*tan); k0=2*np.pi*f/c0; ct=np.cos(np.radians(th)); st=np.sin(np.radians(th)); q=np.sqrt(e-st**2); d=k0*t*q; Y0=ct if pol=='s' else 1/ct; Y1=q if pol=='s' else e/q; M11=np.cos(d); M12=1j*np.sin(d)/Y1; M21=1j*Y1*np.sin(d); den=Y0*M11+Y0*Y0*M12+M21+Y0*M11; return 2*Y0/den,(Y0*M11+Y0*Y0*M12-M21-Y0*M11)/den
dB=lambda x: 20*np.log10(np.maximum(np.abs(x),1e-6)); F=np.linspace(58,62,9)
def loss(t,th=0,**k): return float(np.mean([(-dB(slab(t,f,th,pol=p,**k)[0])) for f in F for p in 'sp']))
def refl(t,th=0,**k): return float(np.max([(dB(slab(t,f,th,pol=p,**k)[1])) for f in F for p in 'sp']))
R['wall']=[dict(t=t,loss2=round(2*loss(t),2),refl=round(refl(t),1)) for t in(1.0,1.2,1.4,1.52,1.6,1.8,2.0,2.4,3.0)]
R['angle']=[dict(th=a,loss2=round(2*loss(1.52,a),2),refl=round(refl(1.52,a),1)) for a in(0,20,40,60)]
R['er']=[dict(er=e,refl=round(refl(1.52,er=e),1),loss2=round(2*loss(1.52,er=e),2)) for e in(2.55,2.65,2.75,2.85,2.95)]
R['tan']=[dict(name=n_,loss2=round(2*loss(1.52,tan=t_),2)) for n_,t_ in(('普通 PLA',.011),('掺炭黑多的黑色 PLA（估）',.05),('碳纤维/金属粉 PLA（估）',.5))]
# ---------- 3 天线（自身反射 -8 dB）+ 间隙 + 壳：天线看到的反射和增益起伏
def gapsim(g,t): 
    o=[]
    for f in F: T,r=slab(t,f,0); Ga=10**(-8/20); ph=np.exp(-2j*np.pi*2*g*f/c0); o.append(abs(T/(1-Ga*r*ph))**2)
    return 10*np.log10(np.mean(o)),10*np.log10(np.min(o))
gs=np.arange(8,16.01,.25); R['gap']={str(t):[round(float(np.ptp([2*gapsim(g,t)[0] for g in gs])),2),round(float(2*min(gapsim(g,t)[1] for g in gs)),2)] for t in(1.52,1.2,2.0)}
gg=[r['gap'] for r in rows]; R['gap_now']=dict(gaps=gg,off=[round(((g+1.25)%2.5)-1.25,2) for g in gg]); best=min((max(abs((((g+dy)+1.25)%2.5)-1.25) for g in gg),dy) for dy in np.arange(-1.5,1.51,.1)); R['gap_best']=dict(dy=round(float(best[1]),1),worst=round(float(best[0]),2))
# ---------- 4 床边：雷达高 89 mm，壳仰 8°；胸口离床头柜面 -100…+300，水平 0.4–1.5 m
def off(d,hz): return abs(math.degrees(math.atan2(hz-89,d))-MC.P['tilt'])
R['bed']=[dict(d=d,h=h_,off=round(off(d*1000,h_),1),gain2=round(-2*12*(off(d*1000,h_)/120)**2*1.0,1)) for d in(.4,.7,1.0,1.5) for h_ in(-100,50,150,300)]
R['yaw']=[dict(yaw=a,gain2=round(-24*(a/120)**2,1)) for a in(0,10,20,30,45,60)]
json.dump(R,open('out/r4_rf.json','w'),ensure_ascii=False); 
for k,v in R.items(): print(k,json.dumps(v,ensure_ascii=False)[:900])
