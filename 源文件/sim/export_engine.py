"""把 Python 里算好的东西交给网页引擎：电路网（每根线按真实长度的电阻）、降阶发热模型（正常/盖被子）、接线表"""
import json, numpy as np, wires
from elec import *; import r3
n=build({}); nm=[None]*(len(n.id)-1)
for k,i in n.id.items():
    if i>=0: nm[i]=k
sp={('V15','psb.VM'):'ptc',('V15','psb.C1P'):'sw1',('V5','psb.C2O'):'sw2',('V5','psb.C3O'):'sw3',('LS','PG'):'led',('M5','fpcm.V1'):'ffcV1',('M5','fpcm.V2'):'ffcV2',('PG','fpcm.G1'):'ffcG1',('PG','fpcm.G2'):'ffcG2',('LS','fpcm.LED'):'ffcL'}
f=lambda i: 'GND' if i<0 else nm[i]; R=[]
for a,b,g,t in n.R:
    A,B=f(a),f(b); tag=sp.get((A,B)) or sp.get((B,A)) or (t if isinstance(t,(int,str)) else None)
    if g<2e-5: continue
    R.append([a,b,round(1/g,6),tag])
H,B_=r3.Heat('n_foil_rfoil'),r3.Heat('b_foil_rfoil')
rng=np.random.default_rng(3); PMX=np.array([1.6,1.4,.7,.35,.9,.3,.6,3.,.8,2.]); LOAD=rng.random((3000,10))*(rng.random((3000,10))<.6)*PMX; TT=10**rng.uniform(1.5,4.8,3000)          # 3000 组随机负载、随机时刻
def pack(h):
    d={}; G={}; X=LOAD[:,:,None]*(1-np.exp(-TT[:,None,None]/h.tau))
    for i,k in enumerate(h.n): G.setdefault(k,[]).append(i)
    for k,I in G.items():                                                                    # 监测点太多网页会慢：贪心挑几个，保证随机负载下漏掉的不超过 0.15 °C
        V=np.einsum('qjk,jki->qi',X,h.A[:,:,I]); top=V.max(1); keep=[int(V.mean(0).argmax())]
        while (top-V[:,keep].max(1)).max()>.15: keep.append(int(((V-V[:,keep].max(1)[:,None]).max(0)).argmax()))
        d[k]=[np.round(h.A[:,:,I[q]],3).tolist() for q in keep]
    return d
KEEP=['bowl','insert_front','insert_rear','ring','midplate','retainer','cover','bracket','enc_tray','charger_tray','inlet_tray','hub','clamp_ring','deck','cradle','partition','lit','dark','外壳摸到']+[k for k in H.n if k.startswith('@')]
pn,pb=pack(H),pack(B_); th=dict(S=H.S,tau=H.tau.tolist(),w=dict(n=H.mapw().round(3).tolist(),b=B_.mapw().round(3).tolist()),n={k:pn[k] for k in KEEP},b={k:pb[k] for k in KEEP if k in pb})
L={w['id']:(RT[w['id']]['L'] if w['id'] in RT else 5) for w in wires.W}
D=dict(nodes=nm,R=R,heat=th,wires=[dict(id=w['id'],a=w['a'],b=w['b'],g=w['g'],awg=w['awg'],col=w['col'],sig=w['sig'],note=w['note'],pk=w['pk'],i=w['i'],L=round(L[w['id']])) for w in wires.W],ffc=wires.FFC,prof=dict(phone=r3.PHONE,watch=r3.WATCH,buds=r3.BUDS))
json.dump(D,open('../view/engine_data.json','w'),ensure_ascii=False,separators=(',',':'),default=lambda o:o.item() if hasattr(o,'item') else str(o)); print('节点',len(nm),'电阻',len(R),'发热监测点',{k:len(v) for k,v in th['n'].items() if len(v)>1},'大小',round(len(json.dumps(D,default=str))/1024),'KB')
