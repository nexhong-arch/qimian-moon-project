"""给网页引擎出对照答案：六种供电工况（电压、电流、每根线）+ 发热（稳态、升温 10/60/300 分钟）"""
import json, numpy as np; from elec import *; import r3
o=dict(cases={k:dict(load=l,**report(l)) for k,l in SC.items()},w20={k:dict(load=SC[k],**report(SC[k],adapter=(9.,2.22))) for k in('整夜监测','睡前：灯全亮+白噪音+转动')},key=KEY,heat=[])
rng=np.random.default_rng(5)
for tag in('n_foil_rfoil','b_foil_rfoil'):
    H=r3.Heat(tag)
    for q in range(4):
        p=dict(zip(H.S,(rng.random(10)*[1.6,1.2,.6,.3,.9,.3,.4,1.,.8,1.5]).round(3).tolist()))
        for mins in(10,60,300):
            P=np.array([p[s] for s in H.S])[:,None]; x=P*(1-np.exp(-mins*60/H.tau)); T=25+np.einsum('jk,jki->i',x,H.A); o['heat'].append(dict(tag=tag[0],p=p,mins=mins,T={k:round(v,3) for k,v in H.tab(T).items()}))
json.dump(o,open('out/x_ref.json','w'),ensure_ascii=False,default=float); print('对照答案',len(o['cases'])+len(o['w20']),'种供电',len(o['heat']),'种发热')
