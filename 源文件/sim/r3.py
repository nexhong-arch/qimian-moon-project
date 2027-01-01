"""红蓝第 3 轮：发热。功率 → 每个热源的损耗 → 叠加温升场"""
import json, math, sys, numpy as np
ETA=.95; ETA5=.94                                                                       # 快充小板按偏差的估；板上 5V 降压：芯片手册 500 kHz 效率曲线折到 15V，加上这颗电感的内阻、发烫后电阻变大和 15% 余量，约等于 94%。做出来都要量
def P(c1=0,c2=0,c3=0,led=0,amp=.10,mot=0,esp=.12,radar=.14):                    # c1/c2/c3/led/mot: W；amp/esp/radar: A@5V
    i5=esp+radar+led/5+amp+(c2+c3)/5; pin=c1/ETA+i5*5/ETA5+mot+.1; q=(c2/5)**2+(c3/5)**2
    return dict(pd1=c1*(1/ETA-1)+(.06 if c1 else .02),bk5=i5*5*(1/ETA5-1)+.05,
        main=.05+(pin/15)**2*.022+(c1/15)**2*.117+q*.144+(radar+led/5)**2*.098,     # 测电流电阻、电子保险、三个开关、真实铜皮和插头：elec.loss() 在 140 种随机负载下算出来再拟合，最多差 0.01 W
        inlet=(pin/15)**2*.036+.03,front=q*.015,esp=esp*5,amp=amp*5*.12+.02,foc=.05+mot*.12,mots=mot*.88,radar=radar*5,led=led)                    # esp 里含 3.3V 稳压那一份，它就挨着主控
WORST={'充电':P(c1=20,c2=5,c3=2.5),'灯':P(led=2),'电机':P(mot=5),'只充 C1':P(c1=20),'只充 C2C3':P(c2=7.5,c3=7.5),'三口顶格':P(c1=20,c2=7.5,c3=7.5,led=1.2,amp=.2),'只监测':P(),'5V 口+灯+电机':P(c1=5,c2=7.5,c3=7.5,led=2,amp=.2,mot=1.3),'全开+电机':P(c1=20,c2=7.5,c3=7.5,led=1.2,amp=.2,mot=1.3),'灯+电机':P(led=2,mot=1.3),'C1 一半+C3+电机':P(c1=10,c3=5,amp=.2,mot=1.3),'C1+C3+电机':P(c1=20,c2=2.5,c3=7.5,amp=.2,mot=1.3)}          # 每种用法最热的地方不一样，监测点要都盯住
def lin(t,pts): return float(np.interp(t,[p[0] for p in pts],[p[1] for p in pts]))
PHONE=[(0,19),(30,19),(50,9),(90,3),(120,1),(150,.4),(600,.4)]; WATCH=[(0,5),(30,5),(75,2),(90,.3),(600,.3)]; BUDS=[(0,2.5),(30,2.5),(60,.5),(70,.1),(600,.1)]      # 分钟, W
def night(t): return P(c1=lin(t,PHONE),c2=lin(t,WATCH),c3=lin(t,BUDS),led=lin(t,[(0,1.0),(30,1.0),(45,0)]),amp=lin(t,[(0,.2),(60,.2),(75,.1)]))
class Heat:
    def __init__(s,tag):
        D=np.load(f'out/heat_{tag}.npz'); s.S=list(D['S']); s.n=list(D['mname']); s.TS=np.r_[0,D['TS']]; s.TR=np.concatenate([np.zeros((len(s.S),1,len(s.n))),D['TR']],1); s.ST=D['ST']; s.TR=np.minimum(s.TR,s.ST[:,None,:]); s.m=np.array([D['F_'+k].max() for k in s.S]); s.pw=3 if tag[0]=='b' else 2
        from scipy.optimize import nnls                                          # 每条升温曲线拆成 6 个时间常数，方便长时间推演，也给网页实时用
        s.tau=np.array([10.,60.,300.,1200.,4000.,14000.]); K=len(s.tau); B=np.r_[1-np.exp(-s.TS[1:,None]/s.tau),np.ones((1,K))*3]; s.A=np.zeros((len(s.S),K,len(s.n)))
        for j in range(len(s.S)):
            for i in range(len(s.n)): s.A[j,:,i]=nnls(B,np.r_[s.TR[j,1:,i],3*s.ST[j,i]])[0]
        s.err=max(np.abs((1-np.exp(-s.TS[1:,None]/s.tau))@s.A[j]-s.TR[j,1:]).max() for j in range(len(s.S)))
    def mapw(s):
        """页面热图的颜色用：每个热源两条升温曲线，离得远的慢、离得近的快，中间按 q^pw 过渡，q=sqrt(温升/最大温升)。返回 [热源][远,近][时间常数占比]"""
        from scipy.optimize import nnls
        T=s.A.sum(1); q=np.sqrt(np.clip(T/s.m[:,None],0,1))**s.pw; W=np.zeros((len(s.S),2,len(s.tau)))
        for j in range(len(s.S)):
            w=np.sqrt(T[j]); M=np.c_[(1-q[j])*w,q[j]*w]
            for k in range(len(s.tau)): W[j,:,k]=nnls(M,s.A[j,k]/np.maximum(T[j],1e-9)*w)[0]
        return W/np.maximum(W.sum(2,keepdims=True),1e-9)
    def run(s,f,minutes,Ta=25.,dt=30.,x0=None):
        x=np.zeros((len(s.S),len(s.tau))) if x0 is None else x0.copy(); out=[]; t=0
        for k in range(int(minutes*60/dt)+1):
            p=np.array([f(t/60)[q] for q in s.S]); x+=(p[:,None]-x)*(1-np.exp(-dt/s.tau)); t+=dt; out.append(Ta+np.einsum('jk,jki->i',x,s.A))
        return np.array(out)
    def steady(s,p,Ta=25.): return Ta+np.array([p[q] for q in s.S])@s.ST
    def tab(s,T):                                                                # 每个零件取最热的监测点
        d={}
        for n_,v in zip(s.n,T): d[n_]=max(d.get(n_,-99),float(v))
        return d
KEEP=('bowl','insert_front','charger_tray','midplate','cover','bracket','partition','@pd1','@ntc','@bk5','@ntcb','@main','@esp','@radar','@mots','@amp','外壳摸到')
def guard(H,prof,minutes,Ta=25.,cut=60.,res=46.,wait=20.,dt=30.,on=True):
    """带保护的一夜：测温头 ≥cut 关 C1，凉到 res 以下且至少等 wait 分钟才再开。返回曲线和开关次数"""
    i=H.n.index('@ntc'); x=np.zeros((len(H.S),len(H.tau))); out=[]; off=-1e9; c1=True; n=0; sw=[]
    for k in range(int(minutes*60/dt)+1):
        t=k*dt/60; p=prof(t); 
        if not c1: b=P(); p=dict(p); d=p['pd1']-b['pd1']; p['pd1']=.0; p['bk5']=p['bk5']; p['main']=min(p['main'],.35); p['inlet']=min(p['inlet'],.06)
        x+=(np.array([p[q] for q in H.S])[:,None]-x)*(1-np.exp(-dt/H.tau)); T=Ta+np.einsum('jk,jki->i',x,H.A); out.append(T)
        if on and c1 and T[i]>=cut: c1=False; off=t; n+=1; sw.append((round(t,1),0))
        elif on and not c1 and T[i]<=res and t-off>=wait: c1=True; sw.append((round(t,1),1))
    return np.array(out),n,sw
if __name__=='__main__':
    R={}; TG=[t for t in sys.argv[1:]] or ['n_plain','n_foil','n_foil_nohs','b_foil']
    ST={'整夜监测':P(),'灯全亮不关':P(led=2,amp=.2),'灯 60%':P(led=1.2,amp=.2),'C1 一直 20W':P(c1=20),'C1 20W+C2 5W+C3 2.5W 不停':P(c1=20,c2=5,c3=2.5),'C1 一直 10W':P(c1=10),'两个 5V 口都顶格 7.5W':P(c2=7.5,c3=7.5),'电机卡死 11W':P(mot=11),'电机卡死 1.3W':P(mot=1.3)}
    for tg in TG:
        H=Heat(tg); r={}; print('==',tg,'曲线拟合最大误差',round(H.err,2),'°C/W')
        for k,p in ST.items(): t=H.tab(H.steady(p)); r[k]={q:round(t[q],1) for q in KEEP if q in t}; print(f'{k:24s}',' '.join(f'{q}{v:.0f}' for q,v in r[k].items()))
        T=H.run(night,600); mx=H.tab(T.max(0)); r['真实一夜 峰值']={q:round(mx[q],1) for q in KEEP if q in mx}; print('真实一夜(手机+手表+耳机) 峰值',' '.join(f'{q}{v:.0f}' for q,v in r['真实一夜 峰值'].items()))
        tp=lambda t:P(c1=20,c2=5,c3=2.5)
        for nm,f,on in(('一直 20W 有保护',tp,True),('真实一夜 有保护',night,True)):
            T,n,sw=guard(H,f,600,on=on); mx=H.tab(T.max(0)); r[nm]={**{q:round(mx[q],1) for q in KEEP if q in mx},'断开次数':n,'开关':sw[:12]}; print(f'{nm}: 断开 {n} 次',' '.join(f'{q}{v:.0f}' for q,v in mx.items() if q in KEEP),sw[:6])
        R[tg]=r
    json.dump(R,open('out/r3.json','w'),ensure_ascii=False)
