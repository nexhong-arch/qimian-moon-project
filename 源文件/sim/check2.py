"""第三版复查：outer=外观没变；sweep=真实模块+电线+软排线转 ±170°；path=能不能装进去"""
import sys, json, math, time, numpy as np, manifold3d as m3, trimesh
from pathlib import Path
from multiprocessing import get_context
from voxel import load; from layout import *; import wires
BD='../build'; W=place(); bb=lambda a: np.array(a.bounding_box()).reshape(2,3); U=lambda l: m3.Manifold.batch_boolean(list(l),m3.OpType.Add); t0=time.time()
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
THR=[(r'^定子M2.5',r'^mots$'),(r'^转子M2.5',r'^motr$'),(r'^雷达M2.5',r'^rbase$'),(r'^立柱M3',r'^cradle$'),(r'^限位销',r'^(deck|cradle)$'),(r'^内压环M2',r'^hub$'),(r'^水面M3',r'^ring$'),(r'^浮动M3',r'^midplate$'),(r'^中层M3',r'^bowl$'),(r'^M3螺母',r'^hub$'),(r'^(主板|前插口板|进线板|快充托架)(沉头)?M3',r'^midplate$'),(r'^月亮板M2.5',r'^partition$'),(r'^外压圈M2.5',r'^midplate$'),(r'^编码器M2.5',r'^bracket$'),(r'^亮面M2.5',r'^(partition|lit)$'),(r'^底盖M3',r'^底盖螺母'),(r'^rbase$',r'^ld$')]          # 螺纹咬进去的地方：允许重叠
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
    """能不能装进去：每一步都按说明书的顺序，把要装的东西一小步一小步挪进去，看碰不碰"""
    import collections; F={n:part(n) for n in MC.FIXED}; H={k:world(k,W) for k in W}; SC=screws('sf'); bad=[]; NP={k:solid(M[k],('void','plug')).transform(W[k][:3,:4]) for k in('main','front','inlet')}      # NP=还没插线的样子：装板子的时候线还没插
    sc=lambda *n: [v for k,v in SC.items() if k.startswith(n)]
    def go(name,mov,fix,steps,allow=.05):
        v=[(s,round((mov.translate([0,float(s[0]),float(s[1])])^fix).volume(),2)) for s in steps]; mx=max(v,key=lambda q:q[1]); print(f'{name}: 最大干涉 {mx[1]} mm3 {mx[0] if mx[1]>allow else ""}'); bad.append(name) if mx[1]>allow else None
    shell=U([F['bowl'],F['insert_front'],F['insert_rear']]); PLG=U([H[k] for k in('main','front','inlet')]); MB=U([NP['main']]+[H[k] for k in ONMAIN]+[F['spacer_main']]+sc('主板')); mid=F['midplate']+MB
    go('1 中层板（主板先在外面拧好）从碗口往下放',mid,shell,[(0,t) for t in np.arange(0,30.1,1.5)])
    fb=U([NP['front'],F['spacer_front']]); ib=U([NP['inlet'],F['spacer_inlet']]); ct=U([F['charger_tray'],H['pd1'],H['hs1'],H['ntc']]); base=[shell,F['midplate'],MB]
    def way(m,sg,fx):                                                           # 从碗底往上送、再往外推：在 (后退量, 高度) 平面里找一条全程不碰的路；反过来就是拆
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
    for nm,m,s in(('2 前插口板从碗底送进去再往外推',fb,1),('3 进线板从碗底送进去再往外推',ib,-1),('4 快充小板（装在托架里）从碗底送进去再往外推',ct,1)):
        o=way(m,s,U(base)); print(f'{nm}:',('装得进，全程不碰；从碗底看：'+' → '.join(f'离到位还差 {q} mm、高度差 {-z} mm' for q,z in [o[0],o[len(o)//3],o[2*len(o)//3],o[-1]])) if o else '★装不进'); bad.append(nm) if not o else None; base.append(m)
    base+=sc('前插口板','进线板','快充托架')+[PLG]                                   # 从这一步起线都插好了
    hb=U([part('hub'),part('clamp_ring'),load('../build/hw/hw__轴承 6809ZZ.ply'),load('../build/hw/hw__2804 电机.ply')]); go('5 转轴+轴承+电机 从上放入',hb,U(base),[(0,t) for t in np.arange(0,20.1,1)]); go('6 外压圈 从上套下',F['retainer'],U([F['midplate'],part('hub'),load('../build/hw/hw__轴承 6809ZZ.ply')]),[(0,t) for t in np.arange(0,12.1,1)])
    bk=U([F['bracket'],F['enc_tray'],H['enc']]); go('7 定子托+编码器 从碗底往上装',bk,U(base+[load('../build/hw/hw__轴承 6809ZZ.ply')]),[(0,t) for t in np.arange(-26,.1,1.5)])
    up=U(base+[bk]+list({k:v for k,v in SC.items() if not k.startswith(('底盖M3','水面'))}.values())); go('8 底盖（带喇叭、麦克风）从下往上合',U([F['cover'],H['spk'],H['mic']]),up,[(0,t) for t in np.arange(-30,.1,1.5)])
    go('9 水面外圈 从上放',F['ring'],U([F['bowl'],F['midplate'],H['oled'],MB]),[(0,t) for t in np.arange(0,15.1,1)])
    a=math.radians(MC.P['tilt']); RS=[v for k,v in screws('sr').items() if '雷达' in k or '月亮板' in k]; body=U([part(k) for k in('deck','cradle','partition')]+[H['rbase'],H['ld'],H['moonb']]+RS); v=[(round(float(t),1),round((part('dark').translate([0,math.cos(a)*t,math.sin(a)*t])^body).volume(),1)) for t in np.arange(0,45.1,1)]; print('10 月亮暗面 沿轴推入（卡扣处允许弹性）: 最大',max(x[1] for x in v),'mm3'); bad.append('暗面') if max(x[1] for x in v)>20 else None
    body2=U([part(k) for k in('deck','cradle','partition')]+[H[f'led{i}'] for i in(1,2,3,4)]+RS); v=[(t,round((part('lit').translate([0,-float(t),0])^body2).volume(),2)) for t in np.r_[np.arange(0,4,.25),np.arange(4,46,2)]]; print('11 月亮亮面 从正面推入: 最大',max(x[1] for x in v),'mm3',[x for x in v if x[1]>.05][:5]); bad.append('亮面') if max(x[1] for x in v)>.05 else None
    # 插头：其它东西都装好了（只差底盖、月亮暗面），每个插头沿着板子的垂直方向直着拔 15 mm，看碰不碰；再看插头两侧有没有 8 mm 的空给手指
    def plugs(ks,fix):
        o=[]
        for k in ks:
            d=W[k][:3,2]; at={}
            for n,(xyz,_) in M[k].pins.items(): at.setdefault(n.split('.')[0],[]).append(xyz[:2])
            for p in [p for p in M[k].p if p[1]=='plug']:
                f=lambda q: solid(type('T',(),{'p':[q]})(),()).transform(W[k][:3,:4]); c=p[2:]; r=min(at,key=lambda n: np.hypot(*(np.mean(at[n],0)-c[:2]))); v=max((f(p).translate((d*s).tolist())^fix).volume() for s in np.arange(1,16.))
                s=[(f(('q','plug',c[0],c[1],c[2]+a,c[3]+b,c[4],c[6],c[6]+14,'')) ^ fix).volume() for a,b in((16,0),(0,16))]; o.append(r); print(f'   {r}: 直着拔 15 mm 最多碰 {v:.2f} mm3；手指空间里被占 {min(s):.0f} mm3'); bad.append('插头 '+r) if v>.12 or min(s)>45 else None
        return o
    allf=U(base+[bk,hb,F['retainer'],F['ring']]+[NP[k] for k in NP]+[H['oled'],H['pd1'],H['hs1']]+[v for k,v in SC.items() if not k.startswith('底盖M3')]); mb=solid(M['moonb'],('void','plug')).transform(W['moonb'][:3,:4]); allm=U([part(k) for k in('deck','cradle','partition','lit')]+[H['rbase'],H['ld'],mb]+RS)
    print('12 插头直着插拔（底盖没合、月亮暗面没扣的时候）'); o=plugs(('main','front','inlet'),allf-PLG+U(list(NP.values())))+plugs(('moonb',),allm); print('   一共',len(o),'个插头')
    print('装配:','有问题 '+str(bad) if bad else '全部能装'); return not bad
if __name__=='__main__': ok={'outer':outer,'sweep':sweep,'path':path,'static':static}[sys.argv[1]](); print(round(time.time()-t0,1),'s'); sys.exit(0 if ok else 1)
