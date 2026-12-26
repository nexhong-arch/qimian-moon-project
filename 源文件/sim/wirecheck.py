"""把每根线做成真实粗细的圆管，和全部实体求交；线和线之间也查。离自己焊点 3 mm 内不算"""
import json, time, numpy as np, manifold3d as m3, itertools
from route import *
def tube(P,r,cut=3.0):
    P=resample(P,1.2); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; P=P[(s>=cut)&(s<=s[-1]-cut)] if s[-1]>2*cut+2 else P[len(P)//2-1:len(P)//2+1]
    b=m3.Manifold.sphere(r,10); S=[b.translate(p.tolist()) for p in P]; return m3.Manifold.batch_boolean([m3.Manifold.batch_hull([a,c]) for a,c in zip(S[:-1],S[1:])],m3.OpType.Add) if len(S)>1 else S[0]
def under_esp(W,R,WL):
    """从主控板底下（两排针中间）走的线：那里有托板子的柱子和 22 µF 电容，套了热缩管的脚缝也穿不出来，应该一根都没有。R: 线号 → 中心线点列"""
    A=np.linalg.inv(W['esp']); o={}
    for x in WL:
        if x['id'] not in R: continue
        q=resample(np.array(R[x['id']]),.3); q=(np.c_[q,np.ones(len(q))]@A.T)[:,:3]; u=((np.abs(q[:,0])<12.0)&(np.abs(q[:,1])<28.5)&(q[:,2]<0)).sum()*.3
        if u>0: o[x['id']]=(x['a'],x['b'],round(float(u),1))
    return o
if __name__=='__main__':
    t0=time.time(); R=json.load(open('out/routes.json')); H={k:world(k,W) for k in W}; Pn={n:load(f'{BD}/parts/{n}.ply') for n in list(MC.FIXED)+list(MC.ROTATE)}
    SF={p.stem.split('__')[1]:load(p) for p in Path(BD+'/hw').glob('sf__*.ply')}; SR={p.stem.split('__')[1]:load(p) for p in Path(BD+'/hw').glob('sr__*.ply')}
    inv=lambda m: m.transform(MFi[:3,:4]); base={**{k:H[k] for k in W if k not in ROT},**{n:Pn[n] for n in MC.FIXED},**SF}; moon={**{k:inv(H[k]) for k in ROT-{'motr'}},**{n:inv(Pn[n]) for n in('partition','lit','dark','cradle')},**{k:inv(v) for k,v in SR.items()}}
    bb=lambda a: np.array(a.bounding_box()).reshape(2,3)
    def hit(a,b,A,B): return 0 if np.any(A[0]>B[1]) or np.any(B[0]>A[1]) else (a^b).volume()
    Tb={int(i):tube(np.array(o['pts']),wires.AWG[wires.W[int(i)-1]['awg']][1]/2*.97) for i,o in R.items()}; bx={i:bb(t) for i,t in Tb.items()}; bad=[]
    for grp,D in (('base',base),('moon',moon)):
        B={k:bb(v) for k,v in D.items()}; ids=[i for i in Tb if (i<=wires.NB)==(grp=='base')]
        for i in ids:
            for k,v in D.items():
                q=hit(Tb[i],v,bx[i],B[k])
                if q>.25: bad.append((round(q,2),i,wires.W[i-1]['a'],wires.W[i-1]['b'],'×',k,np.round(bb(Tb[i]^v).mean(0),1).tolist()))
        for i,j in itertools.combinations(ids,2):
            q=hit(Tb[i],Tb[j],bx[i],bx[j])
            if q>.8: bad.append((round(q,2),i,j,'线碰线',wires.W[i-1]['a'],wires.W[j-1]['a'],np.round(bb(Tb[i]^Tb[j]).mean(0),1).tolist()))
    print(f'{len(Tb)} 根线；穿模:',*(sorted(bad,reverse=True,key=lambda r:r[0]) or ['无']),sep='\n  '); un=under_esp(W,{int(i):o['pts'] for i,o in R.items()},[w for w in wires.W if w['id']<=wires.NB]); print('接主控的线',sum('esp.' in w['a']+w['b'] for w in wires.W),'根；从主控板底下走的:',un or '没有'); bad+=list(un); print(round(time.time()-t0,1),'s'); raise SystemExit(1 if bad else 0)
