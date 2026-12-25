"""红蓝第 4 轮 B：磁铁-编码器、转动惯量、位置环、停住后抖不抖、喇叭/人碰带来的振动对雷达的影响"""
import json, math, numpy as np, trimesh
from layout import *
R={}; mu0=4e-7*np.pi
# ---------- 1 径向充磁磁环（Ø12/Ø5.5×3.3）在芯片霍尔平面的竖直磁场。磁荷法
def bz(gap_hall,off=(0.,0.),Br=1.18,r1=6.0,r0=2.75,t=3.3,n=(180,24)):
    ph=(np.arange(n[0])+.5)*2*np.pi/n[0]; zz=(np.arange(n[1])+.5)/n[1]*t; PH,Z=np.meshgrid(ph,zz); q=np.linspace(0,2*np.pi,4,endpoint=False); H=np.c_[np.cos(q),np.sin(q)]*1.0+np.array(off); out=[]
    for hx,hy in H:
        b=0
        for r,s in((r1,1),(r0,-1)):
            dA=r*2*np.pi/n[0]*t/n[1]; dx=hx-r*np.cos(PH); dy=hy-r*np.sin(PH); dz=-gap_hall-Z; b+=(s*Br*np.cos(PH)*dA*dz/(dx**2+dy**2+dz**2)**1.5).sum()/(4*np.pi)
        out.append(b*1000)
    return np.array(out)                                                          # mT，四个霍尔点
def pk(g,**k): b=bz(g,**k); return float(np.abs(b).max())
hp=.7; R['field']=[dict(gap=g,strong=round(pk(g+hp),1),weak=round(pk(g+hp,Br=.65),1)) for g in(.5,1.0,1.5,2.0,2.5,3.0,4.0,5.0,6.0)]
R['field_now']=dict(before=dict(gap=1.5,mT=round(pk(1.5+hp),1)),after=dict(gap=.7,mT=round(pk(.7+hp),1),lo=round(pk(1.0+hp),1),hi=round(pk(.4+hp),1)),need=[30,90]); lim=lambda Br: next((round(float(g),1) for g in np.arange(.2,9,.1) if pk(g+hp,Br=Br)<30),None); R['too_weak_over']=dict(strong=lim(1.18),weak=lim(.65))
def ang(off,th,**k):                                                              # 偏心引起的角度误差
    c,s=math.cos(th),math.sin(th); o=(off*c,-off*s); b=bz(.7+hp,off=o,**k); return math.atan2(b[1]-b[3],b[0]-b[2])
R['ecc']=[dict(off=o,err=round(math.degrees(max(abs((ang(o,t)+0)%math.pi if False else ang(o,t)) for t in np.linspace(0,2*np.pi,12,endpoint=False))),2)) for o in(0,.1,.25,.5,1.0)]
m=.15*.9; R['spk_field_mT']=round(1e-7*m/(.040**3)*1000,2)                         # 喇叭磁钢漏磁（按 15% 漏出估）到编码器 40 mm
# ---------- 2 月亮的转动惯量
W=place(2); fill=dict(hub=.85,clamp_ring=1,deck=.85,cradle=.75,partition=1,lit=1,dark=1); Iz=0; mass=0; cx=np.zeros(3)
for n in MC.ROTATE: q_=trimesh.load_mesh(f'../build/parts/{n}.ply'); q_.density=1.24e-6*fill[n]; I=q_.moment_inertia; c=q_.center_mass; Iz+=I[2,2]+q_.mass*(c[0]**2+c[1]**2); mass+=q_.mass; cx+=q_.mass*c
for k in ROT: b=np.array(world(k,W).bounding_box()).reshape(2,3); c=b.mean(0); d=b[1]-b[0]; mk=M[k].mass/1000; Iz+=mk*(c[0]**2+c[1]**2+(d[0]**2+d[1]**2)/12); mass+=mk; cx+=mk*c
J=Iz*1e-6; cx/=mass; R['inertia']=dict(J=round(J*1e6),mass_g=round(mass*1000),cg=[round(float(v),1) for v in cx]); print(R['inertia'],'g·cm² x10' )
# ---------- 3 位置环：电压型力矩（峰值 1.5V），静/动摩擦，齿槽，磁编码 12 位，2 kHz；S 曲线 40°/s
def servo(move=90.,vmax=1.5,Tf=.007,Ts=.010,block=None,quiet=1.0,push=None,T=None,v=40.,a=60.,hold=True,dt=1/2000,noise=1.0,seed=1,Kp=.045,Kd=.0035,Ki=.05,off_after=.8):
    rng=np.random.default_rng(seed); Kt,Rm=.0434,2.55; th=w=0.; I=0.; T=T or (move/v+v/a+2.5); log=[]; cut=None; tacc=v/a; dist=move; L=2**12/360; prev=0.; wf=0.; blk=0; done=None; en=True
    for k in range(int(T/dt)):
        t=k*dt
        if dist<v*v/a: tp=2*math.sqrt(dist/a); vp=a*tp/2
        else: vp=v; tp=dist/v+v/a
        ta=vp/a; r=0 if t<0 else (.5*a*t*t if t<ta else (vp*(t-ta/2) if t<tp-ta else (dist-.5*a*max(tp-t,0)**2 if t<tp else dist)))
        meas=math.floor((math.degrees(th)+rng.normal(0,.03*noise))*L)/L; e=math.radians(r-meas); wm=(meas-prev)/dt; prev=meas; wf+=(math.radians(wm)-wf)*.03
        I=max(min(I+e*Ki*dt*20,.02),-.02) if en else 0; u=Kp*40*e/1.0*.5-Kd*8*wf+I; lim=Kt*vmax/Rm; tq=max(min(u,lim),-lim) if en else 0.
        ext=0.
        if block is not None and math.degrees(th)>=block: ext=-max(min(9.*(th-math.radians(block))+.01*w,2.0),0.)       # 被手/杂物挡住（软接触）
        if push: ext+=push(t)
        tot=tq+ext-.0005*math.sin(7*12*th) if en else ext-.0008*math.sin(84*th)
        if abs(w)<1e-3 and abs(tot)<Ts: w=0.
        else: s=np.sign(w) if abs(w)>1e-3 else np.sign(tot); w2=w+(tot-Tf*s)/J*dt; w=0. if (w!=0 and np.sign(w2)!=np.sign(w) and abs(tot)<Ts) else w2
        th+=w*dt
        blk=blk+dt if (en and abs(e)>math.radians(6)) else 0
        if blk>.35 and cut is None: cut=t; en=False
        if done is None and t>tp and abs(e)<math.radians(.35): done=t
        if done is not None and hold is False and t>done+off_after: en=False
        if k%20==0: log.append((t,r,math.degrees(th),tq,ext))
    return np.array(log),dict(done=None if done is None else round(done,2),end=round(math.degrees(th),2),cut=None if cut is None else round(cut,2),over=round(max(l[2] for l in log)-move,2),tmax=round(max(abs(l[3]) for l in log)*1000,1))
A,s=servo(90,hold=False); R['move']=dict(**s,curve=[[round(float(v),3) for v in r_[:3]] for r_ in A[::4]]); B,s2=servo(90,block=35); R['block']=dict(**s2,force_N=round(float(np.abs(B[:,4]).max())/.055,2),curve=[[round(float(v),3) for v in r_[:3]] for r_ in B[::4]])
H_,s3=servo(20,hold=True,T=6); hold=H_[H_[:,0]>3,2]; O_,s4=servo(20,hold=False,T=6); rest=O_[O_[:,0]>4,2]; x_ant=.0102; R['jitter']=dict(hold_deg=round(float(np.ptp(hold)),3),hold_um=round(float(np.radians(np.ptp(hold)))*x_ant*1e6,1),off_deg=round(float(np.ptp(rest)),4),off_um=round(float(np.radians(np.ptp(rest)))*x_ant*1e6,1),heart_um=[100,500],breath_um=[4000,12000])
_,s5=servo(90,Tf=.014,Ts=.018); _,s6=servo(90,Tf=.022,Ts=.025); R['stiff']=dict(x2=s5,x3=s6)
bend=20/2*(1/MC.FFC_R1**2-1/MC.FFC_R2**2)*(MC.FFC_R1+MC.FFC_R2)/2; R['ffc_torque_mNm']=round(bend,3); R['reaction']=dict(motor_mNm=25.5,table_mNm=round(.5*.58*9.81*52,0))
# ---------- 4 振动：喇叭反作用力、橡胶脚共振（底座 0.58 kg，四脚 Ø8 硅胶约 2e5 N/m 每只）
ms=.0012; k=4*2e5; M0=.58; f0=math.sqrt(k/M0)/2/math.pi; vib=[]
for nm,f,x in(('白噪音（睡觉音量）',300,.02e-3),('闹铃（最大声）',400,.5e-3)): F=ms*(2*math.pi*f)**2*x; r=f/f0; H=1/math.sqrt((1-r*r)**2+(.2*r)**2); vib.append(dict(name=nm,F=round(F,3),um=round(F/k*H*1e6,3)))
R['vib']=dict(f0=round(f0),rows=vib)
json.dump(R,open('out/r4_motor.json','w'),ensure_ascii=False); [print(k,json.dumps({a:b for a,b in v.items() if a!='curve'} if isinstance(v,dict) else v,ensure_ascii=False)[:700]) for k,v in R.items()]
