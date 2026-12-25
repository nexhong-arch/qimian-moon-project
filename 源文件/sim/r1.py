"""红蓝第 1 轮：结构和安全。所有数都在这里算，结果写 out/r1.json"""
import json, math, sys, time, numpy as np, trimesh
from layout import *; from voxel import *; import wires
t0=time.time(); R={}; g=9.81
# ---------- 重量、重心、推倒、摩擦
fill=dict(bowl=.95,insert_front=1,insert_rear=1,ring=.72,deck=.85,midplate=.93,hub=.85,retainer=1,clamp_ring=1,bracket=.85,enc_tray=1,cover=.95,lit=1,partition=1,cradle=.75,dark=1,charger_tray=1,inlet_tray=1)
Wt=0; C=np.zeros(3); W=place(2); plast=0
for n in list(MC.FIXED)+list(MC.ROTATE):
    m=trimesh.load_mesh(f'../build/parts/{n}.ply'); k=m.volume/1000*1.24*fill[n]; plast+=k; Wt+=k; C+=k*m.center_mass
for k in W: a=np.array(world(k,W).bounding_box()).reshape(2,3).mean(0); Wt+=M[k].mass; C+=M[k].mass*a
extra=[(40,[0,0,27.5]),(28,[0,0,30]),(18,[0,0,22])]                             # 轴承、螺钉、线（线在走线后按长度再核一次）
for q_,c in extra: Wt+=q_; C+=q_*np.array(c,float)
C/=Wt; from scipy.spatial import ConvexHull
pts=np.array([pol(MC.R_FOOT,a) for a in MC.FEET]); cir=np.array([p+4*np.array([math.cos(t),math.sin(t)]) for p in pts for t in np.linspace(0,2*np.pi,36)]); H=ConvexHull(cir); d=float(np.min(-(H.equations[:,:2]@C[:2]+H.equations[:,2])))
R['mass']=dict(total=round(Wt),plastic=round(plast),cg=[round(v,1) for v in C],tip_N=round(Wt/1000*g*d/153,2),tip_deg=round(math.degrees(math.atan(d/C[2])),1),fric=[round(mu*Wt/1000*g,1) for mu in(.5,.8)])
# ---------- 插头能不能插到底：插头壳 6.65±0.10，母座深 6.20±0.20 → 外壳最多只能突出 0.45（最差 0.15）
R['plug']=dict(v1=round(66.8-65.6,2),v2=round(MC.P['port_plane']-MOUTH,2),limit=.45,worst=.15)
# ---------- 插拔力：20N（规格上限）推充电板 → 托架后挡
tr=load('../build/parts/charger_tray.ply'); hz=lambda P,x,y,r: np.hypot(P[:,0]-x,P[:,1]-y)<r
def fixc(P):                                                                     # 5 颗螺钉头压住；顶板后沿往上翘时会顶到中层板底面（只约束这一条边的竖直方向）
    f=np.zeros((len(P),3),bool); f[np.any([hz(P,x,y,2.4)&(P[:,2]>20.4) for x,y in MC.CT_SCR],0)]=True; f[(P[:,2]>21.9)&(P[:,1]>-31.0),2]=True; return f
yb=MC.PD_Y[1]+.2; stop=lambda x0,x1: (lambda P:(np.abs(P[:,1]-yb)<.26)&(P[:,2]>13.7)&(P[:,2]<15.5)&(P[:,0]>x0)&(P[:,0]<x1))
r=fea(tr,.5,fixc,[(stop(-27,-7),(0,20,0))]); i=r['vm'].argmax(); sel=stop(-27,-7)(r['P']); R['tray1']=dict(N=20,mm=round(float(r['U'][sel,1].mean()),3),MPa=round(float(np.percentile(r['vm'],99.9)),1),peak=round(float(r['vm'].max()),1),at=[round(float(v),1) for v in r['C'][i]],nodes=r['n'],info=int(r['info']))
sel2=lambda P:(np.abs(P[:,1]+43.5)<.26)&(P[:,2]>18.5)&(P[:,2]<20.3)&(np.abs(P[:,0])<7)
r2=fea(tr,.5,fixc,[(sel2,(0,20,0))]); R['tray2']=dict(N=20,mm=round(float(r2['U'][sel2(r2['P']),1].mean()),3),MPa=round(float(np.percentile(r2['vm'],99.9)),1))
sel3=lambda P:(np.abs(P[:,1]+43.5)<.26)&(P[:,2]>18.5)&(P[:,2]<20.3)&(P[:,0]>10)&(P[:,0]<24)
r3=fea(tr,.5,fixc,[(sel3,(0,20,0))]); R['tray3']=dict(N=20,mm=round(float(r3['U'][sel3(r3['P']),1].mean()),3),MPa=round(float(np.percentile(r3['vm'],99.9)),1))
np.savez_compressed('out/r1_tray.npz',C=r['C'].astype(np.float32),vm=r['vm'].astype(np.float32))
it=load('../build/parts/inlet_tray.ply'); fix=lambda P: np.any([hz(P,x,y,2.4)&(P[:,2]>20.4) for x,y in MC.IT_SCR],0)
r=fea(it,.5,fix,[(lambda P:(np.abs(P[:,1]-(MC.IN_Y[0]-.2))<.26)&(P[:,2]>18.5)&(P[:,2]<20.3),(0,-20,0))]); R['inlet']=dict(N=20,mm=round(float(np.linalg.norm(r['U'],axis=1).max()),3),MPa=round(float(np.percentile(r['vm'],99.9)),1))
print('托架',round(time.time()-t0,1),'s',R['tray1'],R['tray2'],R['tray3'],R['inlet'])
# ---------- 夹手、硬拧
T=.03; arm=.055; R['pinch']=dict(N=round(T/arm,2),g=round(T/arm/g*1000)); Tq=20*.064; F=Tq/(MC.P['pin_r']/1000); R['twist']=dict(Nm=round(Tq,2),pinN=round(F),bear=round(F/(3*3.5),1),base=round(F*4/(4*7.5**2/6),1))
# ---------- 手机掉下去拽线：手机 0.23kg 掉 0.5m 后线绷直，插头卡住不脱
m,Mb=.23,Wt/1000
def drag(mu): v=m*math.sqrt(2*g*.5)/(m+Mb); a=(mu*Mb*g-m*g)/(m+Mb); return round(v*v/(2*a),2) if a>0 else None
R['drag']={str(mu):drag(mu) for mu in(.5,.8)}
# ---------- 水：从转盘缝漏进水槽。第一版唯一的出口就是排线孔；第二版有 2.2 高的坝 + 泄水管
A=math.pi*(45.9**2-33.5**2)
def spill(ml,sec,v2,dt=.005):
    V=0; cab=0; dr=0; t=0; q_=ml*1000/sec
    while t<60:
        V+=q_*dt if t<sec else 0; h=V/A
        if v2:
            a=math.pi*2.3**2; o=.6*a*math.sqrt(2*9810*(h+2.0))*dt if h>.15 else 0; o=min(o,V); V-=o; dr+=o; h=V/A
            if h>2.2: w=.55*math.sqrt(9810)*28*(h-2.2)**1.5*dt; w=min(w,V); V-=w; cab+=w
        else: o=min(.6*9.8*2.0*math.sqrt(2*9810*(h+2.0))*dt,V) if h>.05 else 0; V-=o; cab+=o
        t+=dt
    return round(cab/1000,1)
R['spill']=[dict(ml=v,v1=spill(v,2,False),v2=spill(v,2,True)) for v in(5,10,15,30,60)]
R['hold_ml']=round(A*2.2/1000,1); R['sec']=round(time.time()-t0,1); json.dump(R,open('out/r1.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False))
