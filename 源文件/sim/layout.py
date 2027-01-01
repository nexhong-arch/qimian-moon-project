"""灯带、散热片、测温头，以及所有模块在整机里的位置。四块自己画的板在 boards.py"""
import math, numpy as np, sys
sys.path.insert(0,'../build')
from modules import M, Mod, add, E, B, D
from boards import U1_
import wires
import moon_cad as MC
rad=math.radians
def pol(r,a): return r*math.cos(rad(a)), r*math.sin(rad(a))
def q(m,mat,r,a,lr,lt,z0,z1,tag=None):     # 极坐标摆的方块：lr 径向长，lt 切向长
    x,y=pol(r,a); m.p.append(('q',mat,round(x,3),round(y,3),lr,lt,round(a,2),round(z0,3),round(z1,3),tag)); return m
# ------------------------------------------------------------------ 灯带四段（9.5 宽，5V 假设；22 颗）；局部 x 沿灯带，y 沿宽度，z 朝亮面
LEDW=[min(50.0,math.sqrt(55.5**2-(abs(z)+4.75)**2)) for z in MC.LED_ROWS]
for i,w in enumerate(LEDW):
    m=add(Mod(f'led{i+1}',f'灯带第 {i+1} 段',E,'实物宽 9.5，电压未确认，按 5V 暖白算',2,rot=1)); m.T=.4; m.bc('led_pcb',0,0,2*w,9.5,0,.4,'pcb'); xs=np.arange(-w+5,w-4,16.6); xs=xs-xs.mean(); m.k['n']=len(xs)
    for x in xs: m.bc('plastic_white',x,0,2.8,3.5,.4,1.2,'led').bc('led_on',x,0,2.2,2.9,1.2,1.23,'lit').bc('chip',x+5.4,0,2.0,1.25,.4,.9); 
    for s in(-1,1):
        for j,n in enumerate(('+','-')): y=(1-2*j)*2.6; m.bc('gold',s*(w-1.9),y,3.0,2.2,.4,.45); m.pin(f'{n}{"L" if s<0 else "R"}',s*(w-1.9),y,.9,(0,0,1)); m.t(n,s*(w-4.6),y,.42,1.6,0,'#555')
    m.heat={'pcb':1.0}
# ------------------------------------------------------------------ 散热片、测温头、配重
def hs(key,title):
    m=add(Mod(key,title,B,'市售铝散热片 14×14×6 + 1 mm 导热垫',4)); m.T=0; m.b('alu',-7,7,-7,7,4.4,6.0,'base')
    for i in range(6): x=-6.5+i*13/5; m.b('alu',x-.5,x+.5,-7,7,0,4.4,'base' if i==0 else 'fin')
    m.b('silpad',-7,7,-7,7,6.0,7.0,'padt'); return m
hs('hs1','C1 散热片')
m=add(Mod('ntc','测温头 NTC 10k',B,'环氧小黑头 3435',.3)); m.T=0; m.c('chip',0,0,2.4,0,2.6,'bead').pin('a',1.2,-.6,1.3,(1,0,0)).pin('b',1.2,.6,1.3,(1,0,0))
# ------------------------------------------------------------------ 位置
def T(x,y,z,rz=0,flip=False,rx=None):
    R=np.eye(4); c,s=math.cos(rad(rz)),math.sin(rad(rz)); R[:2,:2]=[[c,-s],[s,c]]; F=np.diag([-1,1,-1,1.]) if flip else np.eye(4); A=R@F; A[:3,3]=[x,y,z]; return A
def MF():
    a=rad(MC.P['tilt']); R=np.eye(4); R[1:3,1:3]=[[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]; R[2,3]=MC.P['zc']; return R
def L(cols,o): A=np.eye(4); A[:3,:3]=np.array(cols,float).T; A[:3,3]=o; return A
def ringpos(r,a,z,out=True): x,y=pol(r,a); return T(x,y,z,a-90 if out else a+90)          # 局部 +y 朝外(True)/朝里
MOUTH=65.2                                                                  # USB 母座口面（离接口片底 0.1）
def place(rev=3,dy_radar=0.7):
    """板子坐标 → 整机：主板、前后插口板元件朝下（X 不变、Y 反号），月亮板元件朝后（X 反号，Y = 月亮的 z）"""
    W={}; mf=MF(); Pz=MC.P['zport']; f=-MOUTH; W['main']=T(0,0,MC.MB_Z,180,flip=True)
    for k in('esp','amp','foc','bk5','ntcb'): W[k]=W['main']
    W['front']=W['inlet']=T(0,0,MC.FB_Z,180,flip=True); W['moonb']=mf@L([(-1,0,0),(0,0,1),(0,1,0)],(0,MC.MOON_Y,0))
    W['spk']=T(-33.4,2.3,4.5); W['mic']=T(*MC.MIC,5.0); W['enc']=T(0,0,8.15,90); W['pd1']=T(-17,f+16.0,Pz-3.2); W['mots']=T(0,0,16.5); W['motr']=T(0,0,16.5)
    W['oled']=L([(-1,0,0),(0,0,-1),(0,-1,0)],(0,-67.7,MC.P['oled_z'])); W['hs1']=T(-17,-48.0,Pz-3.2-7.0); W['ntc']=T(-8.7,-48.0,11.1)
    b=mf@L([(-1,0,0),(0,0,1),(0,1,0)],(0,4.2+dy_radar,-7.0)); W['rbase']=b; W['ld']=b@T(2.9,29.7,1.6+8.5+2.0)
    for i,z in enumerate(MC.LED_ROWS): W[f'led{i+1}']=mf@L([(1,0,0),(0,0,1),(0,-1,0)],(0,-1.2,z))
    return W
ROT={'rbase','ld','moonb','led1','led2','led3','led4','motr'}
ONMAIN=('esp','amp','foc','bk5','ntcb')                                                    # 长在主板上的几块
def pw(W,ref):      # 'esp.7' -> 世界坐标, 出线方向
    k,n=ref.split('.',1); p,d=M[k].pins[n]; A=W[k]; return (A@np.array([*p,1.]))[:3], A[:3,:3]@np.array(d,float)
# ------------------------------------------------------------------ 变成实体（manifold）
import manifold3d as m3
def solid(m,skip=('void',),min_vol=0.0):
    out=[]
    for p in m.p:
        t,mat=p[0],p[1]
        if mat in skip or mat in('mark','gold2'): continue
        if t=='b': x0,x1,y0,y1,z0,z1=p[2:8]; s=m3.Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
        elif t=='q': cx,cy,lr,lt,a,z0,z1=p[2:9]; s=m3.Manifold.cube([lr,lt,z1-z0]).translate([-lr/2,-lt/2,z0]).rotate([0,0,a]).translate([cx,cy,0])
        elif t=='c': x,y,d,z0,z1=p[2:7]; d0=p[8] if len(p)>8 else 0; s=m3.Manifold.cylinder(z1-z0,d/2,d/2,32); s=(s-m3.Manifold.cylinder(z1-z0+2,d0/2,d0/2,32).translate([0,0,-1])) if d0 else s; s=s.translate([x,y,z0])
        elif t=='y': x,z,d,y0,y1=p[2:7]; s=m3.Manifold.cylinder(y1-y0,d/2,d/2,24).rotate([-90,0,0]).translate([x,y0,z])
        elif t=='p': cx,cz,w,h,y0,y1=p[2:8]; r=h/2; s=m3.Manifold.batch_hull([m3.Manifold.cylinder(y1-y0,r,r,20).rotate([-90,0,0]).translate([cx+sg*(w/2-r),y0,cz]) for sg in(-1,1)])
        elif t=='o': cx,cy,a,b,z0,z1=p[2:8]; s=m3.Manifold.cylinder(z1-z0,.5,.5,40).scale([a,b,1]).translate([cx,cy,z0])
        elif t=='g': s=m3.CrossSection([np.asarray(q,float) for q in [p[2]]+list(p[6])],m3.FillRule.EvenOdd).extrude(p[4]-p[3]).translate([0,0,p[3]])                 # 任意形状的板，带孔
        elif t=='a':
            r0,r1,a0,a1,z0,z1=p[2:8]; n=60; an=np.radians(np.linspace(a0,a1,n)); poly=np.vstack([np.c_[r1*np.cos(an),r1*np.sin(an)],np.c_[r0*np.cos(an[::-1]),r0*np.sin(an[::-1])]]); s=m3.CrossSection([poly]).extrude(z1-z0).translate([0,0,z0])
            for c in m.k.get('cut',[]):
                x,y=pol(c[1],c[2]); w=m3.Manifold.cylinder(6,c[3]/2,c[3]/2,40).translate([x,y,z0-2]) if c[0]=='c' else m3.Manifold.cube([c[3],c[4],6]).translate([-c[3]/2,-c[4]/2,z0-2]).rotate([0,0,c[2]]).translate([x,y,0]); s=s-w
        out.append(s)
    r=m3.Manifold.batch_boolean(out,m3.OpType.Add)
    for p in m.p:
        if p[1]=='void': r=r-m3.Manifold.cylinder(p[6]-p[5]+4,p[4]/2,p[4]/2,24).translate([p[2],p[3],p[5]-3])
    return r
def world(k,W): return solid(M[k]).transform(W[k][:3,:4])
