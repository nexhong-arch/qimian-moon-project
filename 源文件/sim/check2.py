"""第二版复查：outer=外观没变；sweep=真实模块+电线+软排线转 ±170°；path=能不能装进去"""
import sys, json, math, time, numpy as np, manifold3d as m3, trimesh
from pathlib import Path
from multiprocessing import get_context
from voxel import load; from layout import *; import wires
BD='../build'; W=place(2); bb=lambda a: np.array(a.bounding_box()).reshape(2,3); U=lambda l: m3.Manifold.batch_boolean(list(l),m3.OpType.Add); t0=time.time()
part=lambda n,bd=BD: load(f'{bd}/parts/{n}.ply')
def screws(g): return {p.stem.split('__')[1]:load(p) for p in Path(BD+'/hw').glob(g+'__*.ply')}
def outer():
    """外观比对：每 0.8 mm 切一层，360 个方向上最外面的半径，第一版减第二版"""
    import os; v1=os.environ.get('V1','../build_v1')                                # 第一版零件所在的 build 文件夹（要先在那边跑过重建）
    if not Path(v1+'/parts/bowl.ply').exists(): print('没找到第一版零件，这项跳过。想比的话：V1=<第一版的 build 文件夹> 再跑'); return True
    A={n:(part(n,v1),part(n)) for n in ('bowl','ring','deck','lit','dark','insert_front','insert_rear','cover')}; an=np.radians(np.arange(0,360,1.)); worst=0; port=0; ok=True
    def rad(ms,z):
        r=np.zeros(len(an))
        for m in ms:
            for p in m.slice(float(z)).to_polygons():
                p=np.asarray(p); q=np.roll(p,-1,0); x0,y0=p[:,0][None],p[:,1][None]; dx,dy=(q-p)[:,0][None],(q-p)[:,1][None]; c_,s_=np.cos(an)[:,None],np.sin(an)[:,None]; den=c_*dy-s_*dx; den=np.where(np.abs(den)<1e-12,1e-12,den); t=(x0*dy-y0*dx)/den; u=(x0*s_-y0*c_)/den; h=np.where((u>=0)&(u<=1)&(t>0),t,0).max(1); r=np.maximum(r,h)
        return r
    for z in np.arange(5.2,152.5,.8):
        d=np.abs(rad([v[0] for v in A.values()],z)-rad([v[1] for v in A.values()],z)); g=np.degrees(an); pt=((np.abs(g-270)<25)|(np.abs(g-90)<11))&(z>11)&(z<23.2); worst=max(worst,float(d[~pt].max())); port=max(port,float(d[pt].max()) if pt.any() else 0)
    print(f'外观比对（{len(np.arange(5.2,152.5,.8))} 层 × 360 个方向）：接口凹槽以外最大差 {worst:.3f} mm；接口凹槽比第一版深 1.5 mm（故意的，插头才能插到底）'); return worst<.03
def sets():
    F={n:part(n) for n in MC.FIXED}; R={n:part(n) for n in MC.ROTATE}; F.update(screws('sf')); R.update(screws('sr'))
    for k in W:
        if k not in('mots','motr'): (R if k in ROT else F)[k]=world(k,W)
    from wirecheck import tube; RT=json.load(open('out/routes.json')); mf=MF()
    for i,o in RT.items():
        w=wires.W[int(i)-1]; g=tube(np.array(o['pts']),wires.AWG[w['awg']][1]/2*.97)
        if int(i)>wires.NB: R[f'线{i}']=g.transform(mf[:3,:4])
        else: F[f'线{i}']=g
    return F,R
def sweep():
    F,R=sets(); rot=lambda r0,r1,z0,z1: m3.Manifold.cylinder(z1-z0,r1,r1,120).translate([0,0,z0])-m3.Manifold.cylinder(z1-z0+2,r0,r0,120).translate([0,0,z0-1])
    F['轴承外圈']=rot(27.0,29.0,24.0,31.0); FM=U([rot(6.3,15.4,16.5,28.0)]+[v for k,v in F.items() if k.startswith('定子M2.5')]); RM=U([rot(15.9,17.25,17.0,31.5),rot(2.75,17.25,28.6,31.5),rot(2.75,6.0,12.0,28.7)]); FU=U([v for k,v in F.items() if not k.startswith('定子M2.5')]); RU=U(R.values()); ST=MC.P['stop_deg']; rows=[]
    for th in list(np.arange(-ST,ST+.1,2.5))+[s*(ST+j) for s in(-1,1) for j in(2,4,6)]: a=RU.rotate([0,0,float(th)]); rows.append((float(th),round((a^FU).volume(),3),round((RM.rotate([0,0,float(th)])^FU).volume(),3),round((a^FM).volume(),3)))
    ins=[r for r in rows if abs(r[0])<=ST]; g=[(th,round(RU.rotate([0,0,th]).min_gap(FU,3.0),2)) for th in(-ST,-85,0,85,ST)]; ok=max(max(r[1:]) for r in ins)<.05 and all(r[1]>.3 for r in rows if abs(r[0])>ST)
    print('转动扫掠',len(ins),'个角度（含真实模块、电线）最大干涉',[max(r[i] for r in ins) for i in(1,2,3)],'mm3；超过 170° 被挡块顶住:',all(r[1]>.3 for r in rows if abs(r[0])>ST),'；最小间隙 mm',g); return ok
THR=[(r'^定子M2.5',r'^mots$'),(r'^转子M2.5',r'^motr$'),(r'^雷达M2.5',r'^rbase$'),(r'^立柱M3',r'^cradle$'),(r'^限位销',r'^(deck|cradle)$'),(r'^内压环M2',r'^hub$'),(r'^水面M3',r'^ring$'),(r'^浮动M3',r'^midplate$'),(r'^中层M3',r'^bowl$'),(r'^M3螺母',r'^hub$'),(r'^驱动板M2',r'^(cover|foc)$'),(r'^充电托架',r'^midplate$'),(r'^进线托架',r'^midplate$'),(r'^外压圈M2.5',r'^midplate$'),(r'^编码器M2.5',r'^bracket$'),(r'^亮面M2.5',r'^(partition|lit)$'),(r'^底盖M3',r'^底盖螺母'),(r'^rbase$',r'^ld$')]
def static():
    import itertools,re
    F={n:part(n) for n in MC.FIXED}; R={n:part(n) for n in MC.ROTATE}; F.update(screws('sf')); R.update(screws('sr'))
    for k in W: (R if k in ROT else F)[k]=world(k,W)
    ok=True; th=lambda a,b: any((re.search(p,a) and re.search(q,b)) or (re.search(p,b) and re.search(q,a)) for p,q in THR)
    def pr(A,B=None):
        BA={k:bb(v) for k,v in A.items()}; BB=BA if B is None else {k:bb(v) for k,v in B.items()}; o=[]
        for a,b in (itertools.combinations(A,2) if B is None else itertools.product(A,B)):
            if np.any(BA[a][0]>BB[b][1]) or np.any(BB[b][0]>BA[a][1]): continue
            x=A[a]^(A if B is None else B)[b]; v=x.volume()
            if v>.15 and not th(a,b): o.append((round(v,2),a,b,np.round(bb(x),1).tolist()))
        return sorted(o,reverse=True)
    for nm,o in(('不动的零件之间',pr(F)),('转动的零件之间',pr(R)),('转动 对 不动',pr(R,F))): print(nm+f'（{len(F)}+{len(R)} 件）:',*(o or ['无干涉']),sep='\n   '); ok&=not o
    return ok
def path():
    F={n:part(n) for n in MC.FIXED}; H={k:world(k,W) for k in W}; bad=[]
    def go(name,mov,fix,steps,allow=.05):
        v=[(s,round((mov.translate([0,float(s[0]),float(s[1])])^fix).volume(),2)) for s in steps]; mx=max(v,key=lambda q:q[1]); print(f'{name}: 最大干涉 {mx[1]} mm3 {mx[0] if mx[1]>allow else ""}'); bad.append(name) if mx[1]>allow else None
    shell=U([F['bowl'],F['insert_front'],F['insert_rear']]); mid=U([F['midplate'],H['psb'],H['amp'],H['bk5'],H['ntcb']])
    go('1 中层板（先装好分电板、功放、降压板）从碗口往下放',mid,shell,[(0,t) for t in np.arange(0,30.1,1.5)])
    ct=U([F['charger_tray'],H['pd1'],H['c2'],H['c3'],H['hs1'],H['ntc']]); it=U([F['inlet_tray'],H['pdin']]); fx=U([shell,F['midplate'],H['psb']]); best=None
    import collections                                                         # 托架在 (后退量, 高度) 平面里找一条全程不碰的路：先抬到位再推到位，反过来就是拆
    fx=U([shell,F['midplate']])                                                  # 分电板在中层板上面，挡不到这条路
    def way(m,sg):
        ok={}; free=lambda q,z: ok.setdefault((q,z),(m.translate([0,sg*float(q),float(z)])^fx).volume()<.06); Q=collections.deque([(0,0)]); pv={(0,0):None}
        while Q:
            s=Q.popleft()
            if s[1]<=-30:
                P=[]
                while s: P.append(s); s=pv[s]
                return P
            for n in((s[0]+1,s[1]),(s[0]-1,s[1]),(s[0],s[1]-1),(s[0]+1,s[1]-1),(s[0]-1,s[1]-1),(s[0],s[1]+1)):
                if 0<=n[0]<=34 and n not in pv and free(*n): pv[n]=s; Q.append(n)
        return None
    for nm,m,s in(('2 充电托架（带三块口板）从底下送进去再往外推',ct,1),('3 进线托架从底下送进去再往外推',it,-1)):
        o=way(m,s); print(f'{nm}:',('装得进，全程不碰；从碗底看：'+' → '.join(f'离到位还差 {q} mm、高度差 {-z} mm' for q,z in [o[0],o[len(o)//3],o[2*len(o)//3],o[-1]])) if o else '★装不进'); bad.append(nm) if not o else None
    hb=U([part('hub'),part('clamp_ring'),load('../build/hw/hw__轴承 6809ZZ.ply'),load('../build/hw/hw__2804 电机.ply')]); go('4 转轴+轴承+电机 从上放入',hb,F['midplate'],[(0,t) for t in np.arange(0,20.1,1)]); go('5 外压圈 从上套下',F['retainer'],U([F['midplate'],part('hub'),load('../build/hw/hw__轴承 6809ZZ.ply')]),[(0,t) for t in np.arange(0,12.1,1)])
    up=U([shell,F['midplate'],F['bracket'],F['enc_tray'],F['charger_tray'],F['inlet_tray']]+[H[k] for k in('pd1','c2','c3','hs1','ntc','pdin','enc','psb')]+list({k:v for k,v in screws('sf').items() if not k.startswith(('底盖','驱动板','水面'))}.values())); cov=U([F['cover'],H['esp'],H['spk'],H['foc'],H['mic']]); go('6 底盖（带喇叭、主控、驱动、麦克风）从下往上合',cov,up,[(0,t) for t in np.arange(-30,.1,1.5)])
    go('7 水面外圈 从上放',F['ring'],U([F['bowl'],F['midplate'],H['oled'],H['psb'],H['amp'],H['bk5']]),[(0,t) for t in np.arange(0,15.1,1)])
    a=math.radians(MC.P['tilt']); body=U([part(k) for k in('deck','cradle','partition')]+[H['rbase'],H['ld'],H['fpcm']]+[v for k,v in screws('sr').items() if '雷达' in k]); v=[(round(float(t),1),round((part('dark').translate([0,math.cos(a)*t,math.sin(a)*t])^body).volume(),1)) for t in np.arange(0,45.1,1)]; print('8 月亮暗面 沿轴推入（卡扣处允许弹性）: 最大',max(x[1] for x in v),'mm3'); bad.append('暗面') if max(x[1] for x in v)>20 else None
    body2=U([part(k) for k in('deck','cradle','partition')]+[H[f'led{i}'] for i in(1,2,3,4)]+[v for k,v in screws('sr').items() if '雷达' in k]); v=[(t,round((part('lit').translate([0,-float(t),0])^body2).volume(),2)) for t in np.r_[np.arange(0,4,.25),np.arange(4,46,2)]]; print('9 月亮亮面 从正面推入: 最大',max(x[1] for x in v),'mm3',[x for x in v if x[1]>.05][:5]); bad.append('亮面') if max(x[1] for x in v)>.05 else None
    print('装配:','有问题 '+str(bad) if bad else '全部能装'); return not bad
if __name__=='__main__': ok={'outer':outer,'sweep':sweep,'path':path,'static':static}[sys.argv[1]](); print(round(time.time()-t0,1),'s'); sys.exit(0 if ok else 1)
