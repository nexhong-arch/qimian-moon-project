"""降阶发热模型 对 完整三维温度场。①300 组随机负载的稳态：监测点有没有漏掉真正最热的地方 ②同一夜的功率，完整三维逐分钟推一遍，比峰值。
③页面热图的颜色：同一夜几个时刻，和完整三维逐格比。
用法 heat_check.py n|b"""
import sys, time, numpy as np
W_=sys.argv[1] if len(sys.argv)>1 else 'n'; sys.argv=['heat.py',*(('9','n_foil_rfoil') if W_=='n' else ('1.8','b_foil_rfoil'))]
from heat import *; import r3
t0=time.time(); H=r3.Heat(TAG); z=np.load(f'out/heat_{TAG}.npz'); F=np.array([z['F_'+s] for s in S]); pt=part[ins]
sk=np.zeros_like(ins); pad=np.pad(ins,1)
for ax,d in((0,-1),(1,1),(1,-1),(2,1),(2,-1)): sk|=ins&~np.roll(pad,d,ax)[1:-1,1:-1,1:-1]                       # 外表面，不算贴桌子的底面
so=sk[ins]; G={n:np.nonzero(pt==i)[0] for i,n in enumerate(names)}; G['外壳摸到']=np.nonzero(so)[0]; G={k:v for k,v in G.items() if len(v)}
rng=np.random.default_rng(11); wo=0; at=''; ok=True
for q in range(300):
    c=dict(c1=rng.choice([0,5,10,20]),c2=rng.choice([0,2.5,5,7.5]),c3=rng.choice([0,2.5,5,7.5]),led=rng.choice([0,1.2,2]),amp=rng.choice([.05,.1,.2]),mot=rng.choice([0,0,0,1.3])); p=r3.P(**c); T=25+np.array([p[s] for s in S])@F; m=H.tab(H.steady(p))
    for k,w in G.items():
        d=float(T[w].max())-m[k]
        if d>wo: wo=d; at=f'{k} {c} 真 {T[w].max():.1f} 监测点 {m[k]:.1f}'
print(f'① 300 组随机负载，稳态：监测点最多漏报 {wo:.2f} °C  {at}')
# ② 完整三维推一夜：每步 60 秒，隐式
dt=60.; B=A+sp.diags(C/dt); Mi=sp.diags(1/B.diagonal()); qs=np.array([src[s][ins]/src[s].sum() for s in S]); T=np.zeros(N); pk={k:-9 for k in G}; pk.update({'@'+s:-9 for s in('pd1','bk5')}); x=np.zeros((len(S),len(H.tau))); pr=dict(pk); E=0; EN=300; WM=H.mapw(); Q=np.sqrt(np.clip(F/F.max(1)[:,None],0,1))**H.pw; hard=(pt>=0)|np.any([src[s][ins] for s in S],0); MP=[]
for k in range(EN):
    t=(k+.5)*dt/60; p=np.array([r3.night(t)[s] for s in S]); T,_=sla.cg(B,p@qs+C/dt*T,x0=T,rtol=1e-6,maxiter=3000,M=Mi); x+=(p[:,None]-x)*(1-np.exp(-dt/H.tau)); m=H.tab(25+np.einsum('jk,jki->i',x,H.A))
    for n,w in G.items(): v=25+float(T[w].max()); pk[n]=max(pk[n],v); pr[n]=max(pr[n],m[n]); E=max(E,abs(v-m[n]))
    if k+1 in(15,33,60,120,240): f_=(x*WM[:,0]).sum(1); n_=(x*WM[:,1]).sum(1); e=np.abs((f_[:,None]*F*(1-Q)+n_[:,None]*F*Q).sum(0)-T)[hard]; MP.append((k+1,round(float(e.max()),1),round(float(np.percentile(e,95)),1)))
    for s in('pd1','bk5'): v=25+float(T[src[s][ins]].max()); pk['@'+s]=max(pk['@'+s],v); pr['@'+s]=max(pr['@'+s],m['@'+s])
K=('@pd1','@bk5','外壳摸到','bowl','charger_tray','midplate','cover','partition'); print('② 前 5 小时（最热的都在里面）峰值，完整三维 / 降阶：',' '.join(f'{k} {pk[k]:.1f}/{pr[k]:.1f}' for k in K)); dm=max(abs(pk[k]-pr[k]) for k in K); print(f'   峰值最多差 {dm:.1f} °C；任何零件任何时刻最多差 {E:.1f} °C')
print('③ 热图颜色对完整三维（塑料和板子，每一格）：',' '.join(f'{a} 分钟 最多差 {b} °C、95% 在 {c} 以内;' for a,b,c in MP)); ok=wo<(1.5 if W_=='n' else 3) and dm<(2.5 if W_=='n' else 5) and max(q[1] for q in MP)<(6 if W_=='n' else 10); print('结论:','通过' if ok else '★差得多',round(time.time()-t0,1),'s'); sys.exit(0 if ok else 1)
