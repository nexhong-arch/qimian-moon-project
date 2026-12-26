"""样机版走线：模块、线、位置都来自 proto.py，走线办法和整机版一样。先查小板有没有撞，再走线，再把每根线做成真实粗细的圆管查穿模。输出 out/routes_p.json"""
import json, math, sys, time, itertools, numpy as np, manifold3d as m3
from pathlib import Path
import proto as PR; from proto import W as WL, NB, AWG
import route as RT; from route import Grid, smooth, resample, length, h, BD, MFi
from voxel import load; from layout import *; from wirecheck import tube, under_esp
t0=time.time(); W=PR.place_p(); H={k:world(k,W) for k in W}; FX={n:load(f'{BD}/parts/{n}.ply') for n in MC.FIXED}; SF={p.stem.split('__')[1]:load(p) for p in Path(BD+'/hw').glob('sf__*.ply')}
FB=PR.ffc_boxes(); bb=lambda a: np.array(a.bounding_box()).reshape(2,3)
def bad_boards():
    new=('strip','mini','fpcb','mos','ksd'); out=[]; near={}
    env={'mos':m3.Manifold.cube([30,17,7],True).translate([0,0,3.5]).transform(W['mos'][:3,:4])}                 # 灯控小板按最大外形查
    for k in new:
        A=env.get(k,H[k]); q=[]
        for n,B in {**FX,**SF,**{j:H[j] for j in W if j!=k},'软排线':FB}.items():
            if k=='fpcb' and n=='软排线': continue
            a,b=bb(A),bb(B)
            if np.any(a[0]>b[1]+3) or np.any(b[0]>a[1]+3): continue
            v=(A^B).volume()
            if v>.02 and not(k=='ksd' and n=='hs1'): out.append((k,n,round(v,2)))
            q.append((round(A.min_gap(B,3.),2),n))
        near[k]=sorted(q)[:3]
    return out,near
out,near=bad_boards(); print('小板相撞:',out or '无'); [print('  ',k,'最近',v) for k,v in near.items()]
G=Grid([-72.4,-72.4,2.4],[72.4,72.4,36.4])
for v in (*FX.values(),*SF.values(),*(H[k] for k in W if k not in ROT),FB): G.add(v)
rr=np.hypot(G.X,G.Y); G.zone|=((rr<48.4)&(G.Z>21.9))|((rr<18.4)&(G.Z>20.2))|((rr<26.0)&(G.Z>20.6))|((rr<7.5)&(G.Z>8.5)&(G.Z<17))|(rr>70.9)|(G.Z<5.0)|(G.Z>33.9)
a0=math.radians(110); fx,fy=math.cos(a0),math.sin(a0); u=G.X*fx+G.Y*fy; v=-G.X*fy+G.Y*fx; G.zone|=(np.abs(v)<4.6)&(u>43.0)&(u<52.8)&(G.Z>18.6)&(G.Z<29.0)
ax,ay,az=36.,29.5,16.; da=np.sqrt(np.clip(np.abs(G.X-ax)-9,0,None)**2+np.clip(np.abs(G.Y-ay)-3.2,0,None)**2+np.clip(np.abs(G.Z-az)-1.5,0,None)**2); G.ex+=(6*np.clip(1-da/12,0,1)).astype(np.float32)
G.ex+=(1.2*((np.abs(G.X)<13)&(np.abs(G.Y)<13.5)&(G.Z<13.5))).astype(np.float32); G.done(); print('格子',G.n,round(time.time()-t0,1),'s')
order=['P15','P5','MOT','AUD','ENC','MIC','RAD','LED','I2C']; res={}; fail=[]
for w in sorted([w for w in WL if w['id']<=NB and w['note']!='板上短接'],key=lambda w:('esp.' in w['a']+w['b'],order.index(w['g']),w['id'])):       # 先走不碰主控的，主控的 26 根最后绕着它们走
    r=AWG[w['awg']][1]/2; (a,da_),(b,db_)=pw(W,w['a']),pw(W,w['b']); P=G.route(a,da_,b,db_,r)
    if P is None: fail.append((w['id'],w['a'],w['b'])); continue
    Q=smooth(G,P,r); G.stamp(Q,r); res[w['id']]=Q
print('底座走通',len(res),'根；没走通:',fail or '无',round(time.time()-t0,1),'s')
old=json.load(open('out/routes.json')); import wires as WO; out={}                                   # 月亮里的线没变，沿用整机版
for w in WL:
    if w['id']>NB: o=next(x for x in WO.W if x['a']==w['a'] and x['b']==w['b']); out[w['id']]=old[str(o['id'])]
for i,Q in res.items():
    r=AWG[WL[i-1]['awg']][1]/2; mid=resample(Q,.5); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(mid,axis=0),axis=1))]; k=(s>6)&(s<s[-1]-6); d=G.samp(G.dist,mid[k]) if k.any() else np.array([9.]); out[i]=dict(pts=np.round(Q,2).tolist(),L=round(length(Q),1),clear=round(float(d.min()-r),2))
json.dump(out,open('out/routes_p.json','w'))
base={**{k:H[k] for k in W if k not in ROT},**FX,**SF,'软排线':FB}; B={k:bb(v) for k,v in base.items()}; Tb={i:tube(Q,AWG[WL[i-1]['awg']][1]/2*.97) for i,Q in res.items()}; bx={i:bb(t) for i,t in Tb.items()}; bad=[]
hit=lambda a,b,A,B_: 0 if np.any(A[0]>B_[1]) or np.any(B_[0]>A[1]) else (a^b).volume()
for i in Tb:
    for k,v in base.items():
        q=hit(Tb[i],v,bx[i],B[k])
        if q>.25: bad.append((round(q,2),i,WL[i-1]['a'],WL[i-1]['b'],'×',k,np.round(bb(Tb[i]^v).mean(0),1).tolist()))
for i,j in itertools.combinations(Tb,2):
    q=hit(Tb[i],Tb[j],bx[i],bx[j])
    if q>.8: bad.append((round(q,2),i,j,'线碰线',WL[i-1]['a'],WL[j-1]['a'],np.round(bb(Tb[i]^Tb[j]).mean(0),1).tolist()))
print('穿模:',*(sorted(bad,reverse=True,key=lambda r:r[0]) or ['无']),sep='\n  '); un=under_esp(W,res,[w for w in WL if w['id']<=NB]); print('接主控的线',sum('esp.' in w['a']+w['b'] for w in WL),'根；从主控板底下走的:',un or '没有'); bad+=list(un)
for i in range(1,PR.NSTRIP+5): w=WL[i-1]; o=out.get(i); print(f"{i:3d} {w['a']:>12} → {w['b']:<10} {w['cn']}{w['awg']} 走线 {o['L'] if o else '—'} 净距 {o['clear'] if o else '—'}")
print(round(time.time()-t0,1),'s'); sys.exit(1 if fail or bad else 0)
