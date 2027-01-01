"""6 芯软排线的完整三维路径。三段：固定端(主板排线座→板边兜一个滴水弯→钻上水槽)、槽里随角度滚动的一段、月亮端(跟着转)。
返回 [(中心点, 宽度方向)]，宽 7 mm、厚 0.3 mm"""
import math, numpy as np
from layout import MC, MF, pol
ZS=29.9                                                                   # 槽里带子中线高度（槽 24–34，带子 7 mm 宽）
rd=math.radians
def _arc(c,r,a0,a1,n): a=np.linspace(a0,a1,n); return np.c_[c[0]+r*np.cos(a),c[1]+r*np.sin(a)]
def outer(n=12):                                                          # (r,z) 平面里的折线，宽度方向 = 切向
    r1=MC.FFC_R1; zs=MC.MB_Z-1.6-1.0; rb=2.2; r0=38.2; ra=r0+rb; ru=(r1-ra)/2; zc=zs-rb                             # 座子口在半径 37.4；先平着出来，往下弯，再兜上去
    p=np.vstack([[[35.0,zs],[r0,zs]],_arc((r0,zc),rb,math.pi/2,0,n)[1:],_arc(((r1+ra)/2,zc),ru,math.pi,2*math.pi,2*n)[1:],[[r1,ZS-3.5]]])
    a=rd(MC.FFC_OUT); er=np.array([math.cos(a),math.sin(a),0]); et=np.array([-math.sin(a),math.cos(a),0]); return p[:,:1]*er+np.c_[0*p[:,0],0*p[:,0],p[:,1]], np.tile(et,(len(p),1))
def inner(n=26):                                                          # θ=0 的世界坐标；跟着月亮转
    a=rd(MC.FFC_IN); et=np.array([-math.sin(a),math.cos(a),0]); p0=np.array([*pol(35.2,MC.FFC_IN),ZS+3.5]); p1=np.array([*pol(34.45,MC.FFC_IN),38.2]); mf=MF(); q=(mf@np.array([33.4,MC.MOON_Y+2.6,-12.0,1.]))[:3]; up=(mf@np.array([0,0,1,0.]))[:3]; w1=(mf@np.array([-1.,0,0,0]))[:3]
    t=np.linspace(0,1,n)[:,None]; L=np.linalg.norm(q-p1); h00=2*t**3-3*t**2+1; h10=t**3-2*t**2+t; h01=-2*t**3+3*t**2; h11=t**3-t**2; H=h00*p1+h10*L*np.array([.0,.0,1.])+h01*q+h11*L*up
    s=(t*t*(3-2*t)); g0=math.atan2(et[1],et[0]); g1=math.atan2(w1[1],w1[0])%(2*math.pi); g=g0+(g1-g0)*s[:,0]; Wd=np.c_[np.cos(g),np.sin(g),0*g]
    return np.vstack([[p0],H]),np.vstack([[et],Wd])
def trough(theta,n=90):
    xy,(ai,ao)=MC.ribbon(theta,n); return np.c_[xy,np.full(len(xy),ZS)],np.tile([0,0,1.],(len(xy),1)),ai,ao
def rotz(P,th): c,s=math.cos(rd(th)),math.sin(rd(th)); return P@np.array([[c,s,0],[-s,c,0],[0,0,1]])
def strips(theta):
    """三段带子；折角处（45° 对折）中间各补一小块方片"""
    o,wo=outer(); i,wi=inner(); t,wt,ai,ao=trough(theta); i,wi=rotz(i,theta),rotz(wi,theta); return [(o,wo),(t,wt),(i,wi)],ai,ao
def length(): o,_=outer(); i,_=inner(); f=lambda P: float(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()); return dict(out=round(f(o)+3.5,1),slot=MC.FFC_LEN,moon=round(f(i)+3.5,1))
if __name__=='__main__':
    import manifold3d as m3, json, time, sys
    from pathlib import Path
    from voxel import load; from layout import *; import wires
    t0=time.time(); W=place(); BD='../build'
    def solidstrip(P,Wd,w=7.0,t=.3):
        S=[]
        for a,b,u,v in zip(P[:-1],P[1:],Wd[:-1],Wd[1:]):
            d=b-a; L=np.linalg.norm(d)
            if L<1e-6: continue
            q=[]; 
            for p,ww in((a,u),(b,v)): n=np.cross(d/L,ww); n/=np.linalg.norm(n); q+=[p+sx*ww*w/2+sy*n*t/2 for sx in(-1,1) for sy in(-1,1)]
            S.append(m3.Manifold.hull_points(np.array(q,np.float32)))
        return m3.Manifold.batch_boolean(S,m3.OpType.Add)
    fix={n:load(f'{BD}/parts/{n}.ply') for n in MC.FIXED}; rot={n:load(f'{BD}/parts/{n}.ply') for n in MC.ROTATE}
    for p in Path(BD+'/hw').glob('s?__*.ply'): (fix if p.stem.startswith('sf') else rot)['钉:'+p.stem.split('__')[1]]=load(p)
    for k in W: (rot if k in ROT else fix)[k]=world(k,W)
    from route import resample; from wirecheck import tube
    RT=json.load(open('out/routes.json')); mf=MF()
    for i,o in RT.items():
        w=wires.W[int(i)-1]; g=tube(np.array(o['pts']),wires.AWG[w['awg']][1]/2*.97)
        if int(i)>wires.NB: rot[f'线{i}']=g.transform(mf[:3,:4])
        else: fix[f'线{i}']=g
    bb=lambda a: np.array(a.bounding_box()).reshape(2,3)
    BF={k:bb(v) for k,v in fix.items()}; BR={k:bb(v) for k,v in rot.items()}; bad={}; worst=[]
    def hit(a,A,D,B,th,tag,skip=()):
        for k,v in D.items():
            if k in skip or np.any(A[0]>B[k][1]) or np.any(B[k][0]>A[1]): continue
            q=(a^v).volume()
            if q>.05: bad.setdefault((tag,k),[]).append((th,round(q,2),np.round(bb(a^v),1).tolist()))
    print('长度 mm',length(),'合计',round(sum(length().values())))
    for th in (-170,-120,-60,0,60,120,170):
        S,ai,ao=strips(th); worst.append((th,round(ai),round(ao))); (o,wo),(t,wt),(i,wi)=S
        if th==0: s=solidstrip(o,wo); hit(s,bb(s),fix,BF,th,'固定端',('main',))
        s=solidstrip(t,wt); hit(s,bb(s),fix,BF,th,'槽里'); ro={k:v.rotate([0,0,th]) for k,v in rot.items() if BR[k][0][2]<36}; hit(s,bb(s),ro,{k:bb(v) for k,v in ro.items()},th,'槽里-转动件')
    i,wi=inner(); s=solidstrip(i,wi); hit(s,bb(s),rot,BR,0,'月亮端',('moonb',)); print('里圈/外圈盘绕角度',worst); print('碰撞:',*( [f'{k} {v[:2]}' for k,v in bad.items()] or ['无']),sep='\n  '); print(round(time.time()-t0,1),'s'); sys.exit(1 if bad else 0)
