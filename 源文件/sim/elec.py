"""整机电路网：72 根线按真实长度算电阻 + 6 芯软排线 + 分电板内部 + 各模块负载。节点法求稳态；同一张网加电容求瞬态"""
import json, math, numpy as np, wires
RT={int(k):v for k,v in json.load(open('out/routes.json')).items()}
SPARE=lambda w: 70 if ('esp.' in w['a']+w['b'] or 'foc.' in w['a']+w['b'] or 'mic.' in w['a']+w['b'] or 'spk.' in w['a']+w['b']) else 15             # 跨底盖的线多留 70 mm，好让底盖翻开；其余留 15
def rwire(w): L=RT[w['id']]['L']+SPARE(w) if w['id'] in RT else 5; return wires.RHO*(L/1000)/wires.AWG[w['awg']][0]
R_FFC=.63*.35+.06                                                                  # 0.05 mm 铜 1.0 间距：0.63 Ω/m × 350 mm + 两头接触
R_CAB=.09                                                                          # 1 m 充电线，单程
class Net:
    def __init__(s): s.id={'0':-1}; s.R=[]; s.C=[]; s.J=[]; s.S=[]; s.P=[]
    def n(s,k): return s.id.setdefault(k,len(s.id)-1)
    def r(s,a,b,R,tag=None): s.R.append((s.n(a),s.n(b),1/max(R,1e-6),tag)); return s
    def c(s,a,b,C,esr=.02): k=f'_c{len(s.C)}'; s.r(a,k,esr); s.C.append((s.n(k),s.n(b),C)); return s
    def v(s,a,b,V,Ro,Ilim=None): s.S.append([s.n(a),s.n(b),V,1/Ro,Ilim]); return s
    def j(s,a,b,I): s.J.append([s.n(a),s.n(b),I]); return s                         # 从 a 流到 b 的恒流负载（可以是 t 的函数）
    def p(s,a,b,P,vmin=3.0,vnom=15.): s.P.append([s.n(a),s.n(b),P,vmin,vnom]); return s           # 恒功率负载
    def base(s):
        N=len(s.id)-1; G=np.zeros((N,N)); 
        for a,b,g,_ in s.R:
            if a>=0: G[a,a]+=g
            if b>=0: G[b,b]+=g
            if a>=0 and b>=0: G[a,b]-=g; G[b,a]-=g
        return G+np.eye(N)*1e-9
    def solve(s,V0=None,dt=None,Vp=None,t=0.,it=40):
        G0=s.base(); N=len(G0); V=np.zeros(N) if V0 is None else V0.copy(); lim=[False]*len(s.S)
        for k in range(it):
            G=G0.copy(); I=np.zeros(N); at=lambda a: V[a] if a>=0 else 0.
            for q,(a,b,E,g,Il) in enumerate(s.S):
                if lim[q]: 
                    if a>=0: I[a]+=Il
                    if b>=0: I[b]-=Il
                    continue
                for u,w,sg in((a,b,1),(b,a,-1)):
                    if u>=0: G[u,u]+=g; I[u]+=sg*g*E
                    if u>=0 and w>=0: G[u,w]-=g
            for a,b,J in s.J:
                J=J(t) if callable(J) else J
                if a>=0: I[a]-=J
                if b>=0: I[b]+=J
            for a,b,P,vm,vn in s.P:
                P=P(t) if callable(P) else P; d=max(at(a)-at(b),vm) if (k or V0 is not None) else vn; J=P/d; gq=-J/d if d>vm else 0.                     # 牛顿线性化
                i0=J-gq*(at(a)-at(b)) if d>vm else J
                for u,w,sg in((a,b,1),(b,a,-1)):
                    if u>=0: I[u]-=sg*i0; G[u,u]+=gq
                    if u>=0 and w>=0: G[u,w]-=gq
            if dt:
                for a,b,C in s.C:
                    g=C/dt; dv=(Vp[a] if a>=0 else 0)-(Vp[b] if b>=0 else 0)
                    for u,w,sg in((a,b,1),(b,a,-1)):
                        if u>=0: G[u,u]+=g; I[u]+=sg*g*dv
                        if u>=0 and w>=0: G[u,w]-=g
            X=np.linalg.solve(G,I); e=np.abs(X-V).max(); V=X; ch=False
            for q,(a,b,E,g,Il) in enumerate(s.S):
                if Il is not None:
                    i=Il if lim[q] else g*(E-((V[a] if a>=0 else 0)-(V[b] if b>=0 else 0))); new=(i>Il+1e-9) if not lim[q] else ((V[a] if a>=0 else 0)-(V[b] if b>=0 else 0))<E-Il/g-1e-9
                    if new!=lim[q]: lim[q]=new; ch=True
            if e<1e-7 and not ch: break
        s.lim=lim; return V
    def dv(s,V,a,b): f=lambda k: V[s.id[k]] if s.id[k]>=0 else 0.; return f(a)-f(b)
def build(load,adapter=(15.0,3.0),eta5=.90,pd_eta=.92,cable=R_CAB,manual=None):
    """load: esp,radar,led,amp,c2,c3 (A@5V)；c1 (W 输出)；mot (W)"""
    n=Net(); V,Il=adapter; n.v('ad+','0',V,.02); n.r('ad+','pdin.V+',cable+.02,'cable'); n.r('0','pdin.G',cable+.02,'cable')
    for w in wires.W:
        if w['pk'] and w['pk']>=.02: n.r(w['a'],w['b'],rwire(w),w['id'])
    for a,b,r in (('psb.VIN','V15',.028),('psb.VIG','PG',.001),('V15','psb.VM',.25),('psb.VMG','PG',.001),('V15','psb.C1P',.07),('psb.C1G','PG',.001),('V15','psb.B5P',.002),('psb.B5G','PG',.001),('psb.5VI','V5',.001),('psb.5VIG','PG',.001),('V5','psb.E5',.002),('psb.EG','PG',.001),('V5','psb.A5',.002),('psb.AG','PG',.001),('V5','psb.C2O',.11),('psb.C2OG','PG',.001),('V5','psb.C3O',.11),('psb.C3OG','PG',.001),('V5','M5',.07),('bk5.GND','bk5.GNDo',.001)): n.r(a,b,r)
    for a,b in (('M5','fpcm.V1'),('M5','fpcm.V2'),('PG','fpcm.G1'),('PG','fpcm.G2')): n.r(a,b,R_FFC,'ffc')
    n.r('LS','fpcm.LED',R_FFC,'ffc'); n.r('LS','PG',.03); n.r('fpcm.V1','fpcm.V2',.002); n.r('fpcm.G1','fpcm.G2',.002)
    n.v('bk5.VOUT','bk5.GNDo',5.08,.012,5.5); i5=load.get('esp',0)+load.get('radar',0)+load.get('led',0)+load.get('amp',0)+load.get('c2',0)+load.get('c3',0)
    vn=adapter[0]; n.p('bk5.VIN','bk5.GND',5.08*i5/eta5+.05,.5*vn,vn); n.j('esp.5Vin','esp.GND',load.get('esp',0)); n.j('rbase.J17_5V','rbase.J17_GND',load.get('radar',0)); n.j('led1.+R','led1.-R',load.get('led',0)); n.j('amp.VIN','amp.GND',load.get('amp',0)); n.j('c2.VBUS','c2.GND',load.get('c2',0)); n.j('c3.VBUS','c3.GND',load.get('c3',0))
    if load.get('c1'): n.p('pd1.IN+','pd1.IN-',load['c1']/pd_eta+.06,.5*vn,vn)
    n.p('foc.VM','foc.GNDP',load.get('mot',0)+.02,.5*vn,vn)
    for k in list(n.id):
        if k!='0' and not any(n.id[k] in(a,b) and g>1e-3 for a,b,g,_ in n.R): n.r(k,'PG',1e5)
    return n
KEY=[('主控','esp.5Vin','esp.GND'),('雷达','rbase.J17_5V','rbase.J17_GND'),('功放','amp.VIN','amp.GND'),('C2 口','c2.VBUS','c2.GND'),('灯','led1.+R','led1.-R'),('电机','foc.VM','foc.GNDP'),('C1 小板','pd1.IN+','pd1.IN-'),('C3 口','c3.VBUS','c3.GND'),('15V 总线','V15','PG')]
def report(load,**k):
    n=build(load,**k); V=n.solve(); d={a:round(n.dv(V,b,c),3) for a,b,c in KEY}; at=lambda a: V[a] if a>=0 else 0; I={}
    for a,b,g,t in n.R:
        if isinstance(t,int): I[t]=round(g*(at(a)-at(b)),4)
    ad=k.get('adapter',(15.,3.)); inn=n.S[0][3]*(n.S[0][2]-n.dv(V,'ad+','0')); return dict(V=d,Iin=round(float(inn),2),Pin=round(float(inn)*ad[0],1),lim=bool(inn>ad[1]*1.02),I=I)
SC={'整夜监测':dict(esp=.12,radar=.14,led=0,amp=.10),'睡前：灯全亮+白噪音+转动':dict(esp=.15,radar=.14,led=.40,amp=.45,mot=2.0),'5V 全部同时顶格':dict(esp=.40,radar=.60,led=.40,amp=1.25,c2=1.5,c3=1.0,mot=2.0),'只充 C1 20W':dict(esp=.12,radar=.14,led=.1,amp=.1,c1=20),'三口都插':dict(esp=.15,radar=.14,led=.20,amp=.25,c2=1.0,c3=.5,c1=20),'三口都插 + 灯 + 转动':dict(esp=.15,radar=.14,led=.40,amp=.45,c2=1.0,c3=.5,c1=20,mot=2.0)}
if __name__=='__main__':
    for k,l in SC.items():
        r=report(l); print(f"{k:16s} 入口 {r['Iin']}A {r['Pin']}W {'★超过充电头' if r['lim'] else ''}  "+' '.join(f'{a}{v}' for a,v in r['V'].items()))
    r=report(dict(esp=.15,radar=.14,led=.1,amp=.1),adapter=(5.0,2.0)); print('弱充电头 5V2A（降压不起作用时按直通估）',r['V']['15V 总线'])
