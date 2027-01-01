"""红蓝第 1 轮：结构和安全。所有数都在这里算，结果写 out/r1.json"""
import json, math, sys, time, numpy as np, trimesh
from layout import *; from voxel import *; import wires
t0=time.time(); R={}; g=9.81
# ---------- 重量、重心、推倒、摩擦
fill=dict(bowl=.95,insert_front=1,insert_rear=1,ring=.72,deck=.85,midplate=.93,hub=.85,retainer=1,clamp_ring=1,bracket=.85,enc_tray=1,cover=.95,lit=1,partition=1,cradle=.75,dark=1,charger_tray=1,spacer_main=1,spacer_front=1,spacer_inlet=1)
Wt=0; C=np.zeros(3); W=place(); plast=0
for n in list(MC.FIXED)+list(MC.ROTATE):
    m=trimesh.load_mesh(f'../build/parts/{n}.ply'); k=m.volume/1000*1.24*fill[n]; plast+=k; Wt+=k; C+=k*m.center_mass
for k in W: a=np.array(world(k,W).bounding_box()).reshape(2,3).mean(0); Wt+=M[k].mass; C+=M[k].mass*a
extra=[(40,[0,0,27.5]),(30,[0,0,26]),(14,[0,0,17])]                             # 轴承、螺钉（约 40 颗）、带插头的线（15 根）
for q_,c in extra: Wt+=q_; C+=q_*np.array(c,float)
C/=Wt; from scipy.spatial import ConvexHull
pts=np.array([pol(MC.R_FOOT,a) for a in MC.FEET]); cir=np.array([p+4*np.array([math.cos(t),math.sin(t)]) for p in pts for t in np.linspace(0,2*np.pi,36)]); H=ConvexHull(cir); d=float(np.min(-(H.equations[:,:2]@C[:2]+H.equations[:,2])))
R['mass']=dict(total=round(Wt),plastic=round(plast),cg=[round(v,1) for v in C],tip_N=round(Wt/1000*g*d/153,2),tip_deg=round(math.degrees(math.atan(d/C[2])),1),fric=[round(mu*Wt/1000*g,1) for mu in(.5,.8)])
# ---------- 插头能不能插到底：插头壳 6.65±0.10，母座深 6.20±0.20 → 外壳最多只能突出 0.45（最差 0.15）
R['plug']=dict(v1=round(66.8-65.6,2),v2=round(MC.P['port_plane']-MOUTH,2),limit=.45,worst=.15)
# ---------- 插拔力：20N（规格上限）推充电板 → 托架后挡
tr=load('../build/parts/charger_tray.ply'); hz=lambda P,x,y,r: np.hypot(P[:,0]-x,P[:,1]-y)<r
def fixc(P):                                                                     # 3 颗螺钉头压住；顶板后沿往上翘时会顶到中层板底面（只约束这一条边的竖直方向）
    f=np.zeros((len(P),3),bool); f[np.any([hz(P,x,y,2.8)&(P[:,2]>19.9) for x,y in MC.CT_SCR],0)]=True; f[(P[:,2]>21.9)&(P[:,1]>-31.0),2]=True; return f
yb=MC.PD_Y[1]+.2; stop=lambda x0,x1: (lambda P:(np.abs(P[:,1]-yb)<.26)&(P[:,2]>13.7)&(P[:,2]<15.5)&(P[:,0]>x0)&(P[:,0]<x1))
r=fea(tr,.5,fixc,[(stop(-27,-7),(0,20,0))]); i=r['vm'].argmax(); sel=stop(-27,-7)(r['P']); R['tray1']=dict(N=20,mm=round(float(r['U'][sel,1].mean()),3),MPa=round(float(np.percentile(r['vm'],99.9)),1),peak=round(float(r['vm'].max()),1),at=[round(float(v),1) for v in r['C'][i]],nodes=r['n'],info=int(r['info']))
np.savez_compressed('out/r1_tray.npz',C=r['C'].astype(np.float32),vm=r['vm'].astype(np.float32))
# ---------- 另外三个口（C2、C3、进线）直接焊在小板上，小板用 M3x6 拧在中层板底面：推力全由螺钉吃。板子 1.6 玻纤，比塑料硬得多，只查螺钉周围的塑料
def board(key,scr,mouth,n_plug=1,F=20.,eng=2.6,d=3.0):
    """scr=螺钉位置；mouth=受力那个口的中心 x；口轴心比板面低 zarm。水平力平均分 + 偏心引起的扭转；竖向：口轴心在板子下面，力矩变成前后螺钉一推一拉"""
    P=np.array(scr,float); c=P.mean(0); zarm=MC.FB_Z-(MC.P['zport']); r=P-c; Mz=F*(mouth-c[0]); q=(r**2).sum(); f=np.array([[-Mz*y/q,F/len(P)+Mz*x/q] for x,y in r]); h_=np.hypot(f[:,0],f[:,1]).max(); arm=np.ptp(P[:,1]); pull=F*zarm/max(arm,1); return dict(N=F,screws=len(P),max_N=round(float(h_),1),MPa=round(float(h_/(d*eng)),2),pull_N=round(float(pull),1),hold_N=round(math.pi*d*eng*.5*22))   # 22 = PLA 层间剪切按一半强度算，再打 5 折当螺纹有效面积
R['front']=max((board('front',MC.FB_SCR,x) for x in (0.,MC.P['port_pitch'])),key=lambda q:q['MPa']); R['inlet']=board('inlet',MC.IB_SCR,0.)
print('托架',round(time.time()-t0,1),'s',R['tray1'],'前插口板',R['front'],'进线板',R['inlet'])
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
