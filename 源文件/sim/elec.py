"""整机电路网：每一芯按买来的线长算电阻、两头插头各加一个触点电阻 + 6 芯软排线 + 四块板上的真实铜皮（copper.json，从下单用的打板文件里量的）+ 开关和保险 + 各部分负载。节点法求稳态；同一张网加电容求瞬态"""
import json, math, numpy as np, wires
CU=json.load(open('copper.json'))['R']
R_PIN=.012                                                                         # 一个插头触点，新的约 5–10 mΩ，按用旧了算
def rwire(w): return wires.RHO*(wires.CAB[w['cab']]['buy']/1000)/wires.AWG[w['awg']][0]+R_PIN*(2 if w['cab'] in('L1','L2','L10') else 1)
R_FFC=.63*.30+.06                                                                  # 0.05 mm 铜 1.0 间距：0.63 Ω/m × 300 mm + 两头接触
R_CAB=.09                                                                          # 1 m 充电线，单程
class Net:
    def __init__(s): s.id={'0':-1}; s.R=[]; s.C=[]; s.J=[]; s.S=[]; s.P=[]; s.brd=None; s.own=[]                 # own：每个电阻长在哪块板上，算板子自己发多少热用
    def n(s,k): return s.id.setdefault(k,len(s.id)-1)
    def r(s,a,b,R,tag=None): s.R.append((s.n(a),s.n(b),1/max(R,1e-6),tag)); s.own.append(s.brd); return s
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
def lump(b,net,at):
    """一片铜皮：{焊盘: 名字} → 名字两两之间的导纳。同名的焊盘并成一点，没列的焊盘没有电流，先消掉"""
    K=CU[b][net]['pads']; Y=np.array(CU[b][net]['Y']); assert set(at)<=set(K),(b,net,at); u=list(dict.fromkeys(at.values())); o=[k for k in K if k not in at]; P=np.zeros((len(K),len(u)+len(o))); [P.__setitem__((i,u.index(at[k]) if k in at else len(u)+o.index(k)),1) for i,k in enumerate(K)]; Z=P.T@Y@P; m=len(u)
    return u,(Z[:m,:m]-Z[:m,m:]@np.linalg.solve(Z[m:,m:],Z[m:,:m]) if o else Z)
def copper(n,b,net,at):
    u,Y=lump(b,net,at)
    for i in range(len(u)):
        for j in range(i):
            if -Y[i,j]>.01: n.r(u[i],u[j],-1/Y[i,j])
def two(b,net,p,q): return -1/lump(b,net,{p:'a',q:'b'})[1][0,1]                    # 只从 p 进、q 出的一段铜皮，欧
def build(load,adapter=(15.0,3.0),eta5=.90,pd_eta=.92,cable=R_CAB,manual=None):
    """load: esp,radar,led,amp,c2,c3 (A@5V)；c1 (W 输出)；mot (W)"""
    n=Net(); V,Il=adapter; J=lambda b,j,ks: {f'{j}.{k}':f'{b}.{j}.{k}' for k in ks}; n.v('ad+','0',V,.02); n.r('ad+','JV',cable+.02,'cable'); n.r('0','FI',cable+.02,'cable')          # 插头 → 4A 保险 → 进线板 15V
    n.brd='inlet'; copper(n,'inlet','VBUS',{'J101.A4B9':'JV','J101.B4A9':'JV','F101.1':'JF'}); n.r('JF','VI',.022,'fuse'); copper(n,'inlet','15V_I',{'F101.2':'VI',**J('inlet','J102','27')}); copper(n,'inlet','GND_I',{'J101.A1B12':'FI','J101.B1A12':'FI',**J('inlet','J102','18')})
    n.brd=None
    for w in wires.W:
        if w['pk'] and w['pk']>=.02: n.r(w['a'],w['b'],rwire(w),w['id'])
    n.brd='main'; copper(n,'main','15V',{**J('main','J2','27'),'RS1.1':'V15','U1.8':'BI','F2.2':'VF'}); copper(n,'main','GND',{**J('main','J2','18'),'U1.9':'PG',**J('main','J3','2'),**J('main','J4','14'),**J('main','J1','16')})      # 15V 和地
    copper(n,'main','5V',{'L1.2':'V5','U3.5':'V52','U4.5':'V53','U6.5':'V5M','U9.7':'V5A','U7.3':'V5E'}); copper(n,'main','5V_MOON',{'U6.1':'M5',**J('main','J1','25')})
    n.r('V15','main.J3.1',.05+.028+two('main','C1_S','RS1.2','U2.5')+two('main','C1P','U2.6','J3.1'),'sw1'); n.r('V52','main.J4.2',.05+.08+two('main','C2_S','U3.1','RS2.1')+two('main','C2P','RS2.2','J4.2'),'sw2'); n.r('V53','main.J4.3',.05+.08+two('main','C3_S','U4.1','RS3.1')+two('main','C3P','RS3.2','J4.3'),'sw3')      # 量电流的 50 毫欧 + 开关管 + 铜皮
    n.r('VF','VM',.25+two('main','VM','F2.1','U8.4'),'ptc'); n.r('V5M','M5',.09)      # 电机的自恢复保险；月亮的 5V 开关
    n.brd='front'; copper(n,'front','C2P_F',{**J('front','J203','2'),'J201.A4B9':'C2V','J201.B4A9':'C2V'}); copper(n,'front','C3P_F',{**J('front','J203','3'),'J202.A4B9':'C3V','J202.B4A9':'C3V'}); copper(n,'front','GND_F',{**J('front','J203','14'),**{f'J20{i}.{p}':'FF' for i in(1,2) for p in('A1B12','B1A12')}})
    n.brd='moon'; copper(n,'moon','5V_M',{**J('moonb','J301','25'),'C301.1':'MV',**{f'J30{i}.1':f'moonb.J30{i}.1' for i in range(2,7)}}); copper(n,'moon','GND_M',{**J('moonb','J301','16'),'C301.2':'MG',**J('moonb','J302','24'),'Q301.2':'MQ'}); copper(n,'moon','LED-',{'Q301.3':'MD',**{f'J30{i}.2':f'moonb.J30{i}.2' for i in range(3,7)}}); n.r('MD','MQ',.03,'led')      # 调光管在月亮板上：灯的电流不走排线的信号芯
    n.brd=None
    for i,v,g in((1,2,1),(2,5,6)): n.r(f'main.J1.{v}',f'moonb.J301.{v}',R_FFC,f'ffcV{i}'); n.r(f'main.J1.{g}',f'moonb.J301.{g}',R_FFC,f'ffcG{i}')
    n.v('V5','PG',5.08,.012,5.5); i5=sum(load.get(k,0) for k in('esp','radar','led','amp','c2','c3'))
    vn=adapter[0]; n.p('BI','PG',5.08*i5/eta5+.05,.5*vn,vn); n.j('V5E','PG',load.get('esp',0)); n.j('rbase.J17_5V','rbase.J17_GND',load.get('radar',0)); n.j('V5A','PG',load.get('amp',0)); n.j('C2V','FF',load.get('c2',0)); n.j('C3V','FF',load.get('c3',0))
    for i in(1,2,3,4): n.j(f'led{i}.+R',f'led{i}.-R',load.get('led',0)/4)
    if load.get('c1'): n.p('pd1.IN+','pd1.IN-',load['c1']/pd_eta+.06,.5*vn,vn)
    n.p('VM','PG',load.get('mot',0)+.02,.5*vn,vn)
    for k in list(n.id):
        if k!='0' and not any(n.id[k] in(a,b) and g>1e-3 for a,b,g,_ in n.R): n.r(k,'PG',1e5)
    return n
KEY=[('主控','V5E','PG'),('雷达','rbase.J17_5V','rbase.J17_GND'),('功放','V5A','PG'),('C2 口','C2V','FF'),('灯','led4.+R','led4.-R'),('电机','VM','PG'),('C1 小板','pd1.IN+','pd1.IN-'),('C3 口','C3V','FF'),('15V 总线','V15','PG')]
def report(load,**k):
    n=build(load,**k); V=n.solve(); d={a:round(float(n.dv(V,b,c)),3) for a,b,c in KEY}; at=lambda a: V[a] if a>=0 else 0; I={}
    for a,b,g,t in n.R:
        if isinstance(t,int): I[t]=round(g*(at(a)-at(b)),4)
    ad=k.get('adapter',(15.,3.)); inn=n.S[0][3]*(n.S[0][2]-n.dv(V,'ad+','0')); return dict(V=d,Iin=round(float(inn),2),Pin=round(float(inn)*ad[0],1),lim=bool(inn>ad[1]*1.02),I=I)
def loss(load,**k):
    """每块板上的铜皮、开关、量电流的电阻一共发多少热（W）。插头触点的热算一半在板子上"""
    n=build(load,**k); V=n.solve(); at=lambda a: V[a] if a>=0 else 0; Q=dict(main=0.,inlet=0.,front=0.,moon=0.); nm={i:k for k,i in n.id.items()}
    for (a,b,g,t),o in zip(n.R,n.own):
        i=g*(at(a)-at(b))
        if o: Q[o]+=i*i/g
        elif isinstance(t,int):
            for e in(nm[a],nm[b]):
                if e.split('.')[0] in('main','inlet','front','moonb'): Q[e.split('.')[0].replace('moonb','moon')]+=i*i*R_PIN/2
    return Q
SC={'整夜监测':dict(esp=.12,radar=.14,led=0,amp=.10),'睡前：灯全亮+白噪音+转动':dict(esp=.15,radar=.14,led=.40,amp=.45,mot=2.0),'5V 全部同时顶格':dict(esp=.40,radar=.60,led=.40,amp=1.25,c2=1.5,c3=1.0,mot=2.0),'只充 C1 20W':dict(esp=.12,radar=.14,led=.1,amp=.1,c1=20),'三口都插':dict(esp=.15,radar=.14,led=.20,amp=.25,c2=1.0,c3=.5,c1=20),'三口都插 + 灯 + 转动':dict(esp=.15,radar=.14,led=.40,amp=.45,c2=1.0,c3=.5,c1=20,mot=2.0)}
if __name__=='__main__':
    for k,l in SC.items():
        r=report(l); print(f"{k:16s} 入口 {r['Iin']}A {r['Pin']}W {'★超过充电头' if r['lim'] else ''}  "+' '.join(f'{a}{v}' for a,v in r['V'].items()))
    r=report(dict(esp=.15,radar=.14,led=.1,amp=.1),adapter=(5.0,2.0)); print('弱充电头 5V2A（降压不起作用时按直通估）',r['V']['15V 总线'])
