"""第 3 轮第二步：保护温度怎么定。C1 小板效率两档、测温头 1（C1 板）和主板上的测温电阻 RT1（5V 降压旁边）两个阈值一起扫"""
import json, itertools, numpy as np, r3
from r3 import *
def sim(H,eta,eta5,cut1,res1,cut2,res2,Ta,prof,minutes=600,wait=20.,dt=30.):
    r3.ETA=eta; r3.ETA5=eta5; i1=H.n.index('@ntc'); i2=H.n.index('@ntcb'); x=np.zeros((len(H.S),len(H.tau))); mx=np.full(len(H.n),-99.); t1=t2=-1e9; a=b=True; n1=n2=0; E=[0.,0.,0.]; e60=None
    for k in range(int(minutes*60/dt)+1):
        t=k*dt/60; c1,c2,c3,led,amp=prof(t); c1=c1 if a else 0; c3=c3 if b else 0; c2=c2 if b else 0; led=led if b else min(led,.6); p=P(c1=c1,c2=c2,c3=c3,led=led,amp=amp)
        if not a: p['pd1']=0.
        x+=(np.array([p[q] for q in H.S])[:,None]-x)*(1-np.exp(-dt/H.tau)); T=Ta+np.einsum('jk,jki->i',x,H.A); mx=np.maximum(mx,T); E=[e+v*dt/3600 for e,v in zip(E,(c1,c2,c3))]
        if t>=60 and e60 is None: e60=E[0]
        if a and T[i1]>=cut1: a=False; t1=t; n1+=1
        elif not a and T[i1]<=res1 and t-t1>=wait: a=True
        if b and T[i2]>=cut2: b=False; t2=t; n2+=1
        elif not b and T[i2]<=res2 and t-t2>=wait: b=True
    m=H.tab(mx); return dict(n1=n1,n2=n2,wh=[round(e,1) for e in E],wh60=round(e60,1),**{k:round(m[k]) for k in('外壳摸到','bowl','insert_front','charger_tray','midplate','cover','@pd1','@bk5','@ntcb','partition','@radar')})
def phone(t): return lin(t,PHONE),lin(t,WATCH),lin(t,BUDS),lin(t,[(0,1.0),(30,1.0),(45,0)]),lin(t,[(0,.2),(60,.2),(75,.1)])
def full(t): return 20,7.5,7.5,1.2,.2                                                # 三口一直顶格 + 灯 60% + 白噪音，十小时
if __name__=='__main__':
    H=Heat('n_foil'); B=Heat('b_foil'); R=[]; G=(60,46,62,50)
    for nm,pf in (('一夜充电',phone),('三口一直顶格 10 小时',full)):
        for lab,h_,Ta in (('25 度',H,25),('夏天 30 度',H,30),('被子盖住',B,25)):
            for q,e,e5 in (('合格小板',.95,.94),('差的小板',.90,.91)):                     # 降压在自己的板上：差的情况按损耗比预计多一半算
                r=sim(h_,e,e5,*G,Ta,pf); R.append(dict(case=nm,env=lab,board=q,**r)); print(nm,lab,q,r)
                if lab=='25 度': u=sim(h_,e,e5,999,0,999,0,Ta,pf); R.append(dict(case=nm,env=lab,board=q,noguard=1,**u)); print('   不加保护',u)
    json.dump(R,open('out/r3b.json','w'),ensure_ascii=False)
