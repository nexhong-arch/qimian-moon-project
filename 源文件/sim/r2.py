"""红蓝第 2 轮：供电和接线"""
import json, math, time, numpy as np, wires
from elec import *
t0=time.time(); R={}; LDO=4.6
R['cases']={k:{x:y for x,y in report(l).items() if x!='I'} for k,l in SC.items()}
# ---------- 每根线的压降和发热（顶格工况 + 单口 20W）
A=report(SC['5V 全部同时顶格'])['I']; B=report(dict(esp=.4,radar=.6,led=.4,amp=1.25,c2=1.5,c1=20,mot=2))['I']; rows=[]
for w in wires.W:
    i=max(abs(A.get(w['id'],0)),abs(B.get(w['id'],0))); r=rwire(w); L=RT[w['id']]['L'] if w['id'] in RT else 5; rows.append((round(i*r*1000,1),w['id'],w['a'],w['b'],round(i,2),round(i*i*r/(L/1000),2) if L else 0))
R['wire_drop']=sorted(rows,reverse=True)[:6]; R['wire_Wm']=max(r[5] for r in rows)
# ---------- 第一稿接法：一个 5V/3A 充电头，功放、雷达、灯全从主控 5V 脚转接（26 号杜邦线 150 mm）
def draft(load,caps=False):
    n=Net(); rw=wires.RHO*.15/.129; n.v('a','0',5.05,.02); n.r('a','i',R_CAB+.02).r('0','g',R_CAB+.02).r('i','e',rw).r('g','eg',rw).r('e','p',rw).r('eg','pg',rw).r('e','r',rw+R_FFC).r('eg','rg',rw+R_FFC).r('e','l',rw+R_FFC); n.j('e','eg',load['esp']); n.j('p','pg',load['amp']); n.j('r','rg',load['radar']); n.j('l','rg',load['led'])
    if caps: n.c('e','eg',22e-6,.02).c('p','pg',10e-6,.02).c('r','rg',10e-6,.02)
    return n
def tran(n,probes,T,dt):
    V=n.solve(t=0.); 
    for f in n.J: pass
    out={k:[] for k in probes}; ts=[]; Vp=V.copy()
    for k in range(int(T/dt)):
        t=(k+1)*dt; V=n.solve(V0=V,dt=dt,Vp=Vp,t=t,it=6); Vp=V.copy(); ts.append(t*1000); [out[q].append(n.dv(V,*probes[q])) for q in probes]
    return np.array(ts),{k:np.array(v) for k,v in out.items()}
kick=lambda t: 1.25*(math.sin(2*math.pi*70*t)**2 if .004<t<.0325 else 0)+.02; wifi=lambda t: .12+(.28 if (t*1000)%9<2.5 else 0); rad_=lambda t: .14+(.46 if 12<t*1000<15 else 0); led=lambda t: .4 if (t*1000)%1<.5 else 0.
L=dict(esp=wifi,amp=kick,radar=rad_,led=led)
n=draft(L,True); t,d=tran(n,{'esp':('e','eg'),'radar':('r','rg')},.036,4e-5); R['kick_draft']=dict(t=np.round(t[::4],2).tolist(),esp=np.round(d['esp'][::4],3).tolist(),min=round(float(d['esp'].min()),2))
class F(dict):
    def get(s,k,z=0): return dict.get(s,k,z)
def final(L):
    n=build(dict(esp=0,radar=0,led=0,amp=0,c2=1.5,mot=0)); n.J=[]; n.j('c2.VBUS','c2.GND',1.5)
    n.j('esp.5Vin','esp.GND',L['esp']); n.j('amp.VIN','amp.GND',L['amp']); n.j('rbase.J17_5V','rbase.J17_GND',L['radar']); n.j('led1.+R','led1.-R',L['led']); n.c('V5','PG',264e-6,.05).c('esp.5Vin','esp.GND',22e-6,.02).c('amp.VIN','amp.GND',10e-6,.02).c('fpcm.V1','fpcm.G1',220e-6,.12).c('rbase.J17_5V','rbase.J17_GND',10e-6,.02); return n
t,d=tran(final(L),{'esp':('esp.5Vin','esp.GND'),'radar':('rbase.J17_5V','rbase.J17_GND')},.036,4e-5); R['kick_final']=dict(t=np.round(t[::4],2).tolist(),esp=np.round(d['esp'][::4],3).tolist(),radar=np.round(d['radar'][::4],3).tolist(),min=round(float(d['esp'].min()),2),rmin=round(float(d['radar'].min()),2))
m=(t>17)&(t<30); R['led_ripple']=dict(mVpp5=round(float(np.ptp(d['radar'][m]))*1000),mVpp33=round(float(np.ptp(d['radar'][m]))*1000/10**(45/20),2),limit=50)                                                          # LDO 在 1 kHz 按 45 dB 算（手册 100 Hz 58 dB、10 kHz 37 dB）
# ---------- 通电瞬间给小板输入电容充电：直接开关 vs 3 ms 慢开
def inrush(ramp,Cl=100e-6,Cb=200e-6):
    dt=4e-7; v=14.9; il=.5; vl=0.; T=.008; mn=99; mx=0
    for k in range(int(T/dt)):
        t=k*dt; Rs=.07 if ramp==0 else None; vb=v-0
        if ramp==0: i=max((vb-vl)/(Rs+.05+.02),0)
        else: tgt=min(15.,15.*t/ramp); i=min(max((min(tgt,vb)-vl)/.12,0),40)
        src=min((15.-v)/.25,5.); il+=(src-il)*dt/3e-5; v+=(il-i-.5)*dt/Cb; vl+=i*dt/Cl; mn=min(mn,v); mx=max(mx,i)
    return dict(v=round(mn,1),i=round(mx,1))
R['inrush']=dict(hard=inrush(0),soft=inrush(.003))
# ---------- 软排线磨破短路：芯线温升（0.05 mm 铜，绝热 + 两面对流）
def short(I,T=30):
    r=.63*(I/2)**2; c=.44; th=0; t=0
    while t<T:
        th+=(r-.022*th)*.05/c; t+=.05
        if th>60: return dict(I=I,t60=round(t,1),dT30=None)
    return dict(I=I,t60=None,dT30=round(th))
R['short']=dict(no=short(5.5),ptc=short(1.1))
# ---------- 软排线插反：每个位置的 A 端信号碰到 B 端什么
def flip(order): return [(a,b) for a,b in zip(order,order[::-1]) if a!=b]
R['ffc']=dict(naive=flip(['5V','5V','地','地','数据','灯-']),ours=flip(['地','5V','灯-','数据','5V','地']),mA=round((5.0-2.8-.6-0)/1.0+0,1))
R['bus_ms']=round((512+40)*9/400e3*1000,1); R['ina']=dict(old=round(.1638/.1,2),new=round(.1638/.05,2),P=round(1.6**2*.05,3)); R['sec']=round(time.time()-t0,1)
json.dump(R,open('out/r2.json','w'),ensure_ascii=False,default=float); print(json.dumps({k:(v if not isinstance(v,dict) else {a:b for a,b in v.items() if a not in('t','esp','radar')}) for k,v in R.items() if k!='cases'},ensure_ascii=False,default=float)); [print(k,v['Iin'],v['Pin'],'★' if v['lim'] else '',v['V']) for k,v in R['cases'].items()]
