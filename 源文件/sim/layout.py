"""分电板、灯带、散热片、测温头，以及所有模块在整机里的位置。rev=1：第一版外形里的摆法；rev=2：红蓝对抗后的摆法"""
import math, numpy as np, sys
sys.path.insert(0,'../build')
from modules import M, Mod, add, E, B, D, esp_joints, ESP_CAP
import wires
import moon_cad as MC
rad=math.radians
def pol(r,a): return r*math.cos(rad(a)), r*math.sin(rad(a))
def q(m,mat,r,a,lr,lt,z0,z1,tag=None):     # 极坐标摆的方块：lr 径向长，lt 切向长
    x,y=pol(r,a); m.p.append(('q',mat,round(x,3),round(y,3),lr,lt,round(a,2),round(z0,3),round(z1,3),tag)); return m
def pad(m,name,r,a,lab=None,d=(0,0,1),big=False,t=1.6):
    x,y=pol(r,a); m.c('gold',x,y,2.4 if big else 1.9,t,t+.05).c('tin',x,y,2.0 if big else 1.5,t+.05,t+.7).pin(name,x,y,t+.6,d); m.t(lab or name,*pol(r-2.4 if r>58 else r+2.4,a),t+.02,1.05,a+90 if 0 else a-90); return m
# ------------------------------------------------------------------ 分电板（要打样）：弧形，弦长 <100 mm；借中层板的三颗螺钉压住
PSB_A=(60.5,148.8); PSB_R=(49.6,68.2)
def psb():
    m=add(Mod('psb','弧形分电板',D,'要打样：入口保护 + 三路检测开关 + 灯控 + 排线座',8)); m.T=1.6; T=1.6
    m.p.append(('a','pcb_navy',PSB_R[0],PSB_R[1],PSB_A[0],PSB_A[1],0,T,'pcb'))
    m.k['cut']=[('c',58.0,135,9.6),('c',64.6,66,3.4),('c',64.6,114,3.4),('c',64.6,142,3.4),('s',55.4,90,7.0,14.6),('s',50.0,110,3.0,10.4)]     # 立柱、三颗螺钉孔、走线窗、排线缺口
    m.k['keep']=[('c',64.6,66,7.2),('c',64.6,114,7.2),('c',64.6,142,7.2)]
    a=110.0; q(m,'plastic_white',55.2,a,5.4,11.4,T,T+2.5,'zif'); q(m,'dark',52.9,a,1.3,11.0,T+1.2,T+2.55); q(m,'dark',52.35,a,.2,6.6,T+.6,T+1.0)
    for i,n in enumerate(('G2','V2','LED','TX','V1','G1')):       # 6 芯：地 5V 灯- 数据 5V 地；左右对称，插反也不短路
        x,y=pol(52.2,a); t=(i-2.5)*1.0; tx,ty=-math.sin(rad(a)),math.cos(rad(a)); m.pin('f'+n,x+t*tx,y+t*ty,T+.8,(-math.cos(rad(a)),-math.sin(rad(a)),0))
    P=lambda n,r,an,lab=None,big=False: pad(m,n,r,an,lab,big=big)
    # 入口 15V（从走线窗上来）：保险 → 瞬态管 → 100µF
    P('VIN',61.0,86.4,'15V',True); P('VIG',61.0,93.2,'GND',True); q(m,'fuse',65.6,82.0,3.4,6.6,T,T+1.4,'fuse'); q(m,'chip',65.6,90.0,2.7,4.4,T,T+2.2,'tvs')
    P('VM',61.4,99.4,'VM'); P('VMG',61.4,102.4,'GND'); q(m,'fuse',65.7,99.6,2.4,4.4,T,T+1.1,'ptc'); q(m,'chip',65.4,105.6,2.8,1.4,T,T+1.1,'qled'); q(m,'ceramic',61.6,106.4,.8,1.6,T,T+.5)
    x,y=pol(62.6,122.4); m.ecap(x,y,8.0,6.2); x,y=pol(62.8,75.6); m.ecap(x,y,8.0,6.2); x,y=pol(64.5,129.8); m.ecap(x,y,6.3,5.4)
    # 逐口检测（INA3221 + 三只 0.05Ω）、q1=C1 高边开关、q3/lim=C3/C2 各一只限流开关（短路时只关自己那一路）
    q(m,'chip',56.4,100.4,4.0,4.0,T,T+.9,'ina')
    q(m,'shunt',51.8,119.2,3.0,3.2,T,T+.7,'sh1'); q(m,'chip',55.8,119.2,3.0,3.2,T,T+1.1,'q1'); q(m,'shunt',51.8,123.4,3.0,3.2,T,T+.7,'sh3'); q(m,'chip',55.8,123.4,1.6,2.9,T,T+1.1,'q3'); q(m,'shunt',51.9,128.4,3.0,3.6,T,T+.7,'sh2'); q(m,'chip',55.6,127.4,1.6,2.9,T,T+1.1,'lim')
    # 右头：给三个口、主控、功放的功率焊点
    for n,r,an,l in (('C1P',51.0,62.4,'C1+'),('C1G',53.7,62.4,'GND'),('C3O',56.4,62.4,'C3+'),('C3OG',59.1,62.4,'GND'),('C2O',51.0,65.4,'C2+'),('C2OG',53.7,65.4,'GND'),('E5',56.4,65.3,'5V'),('EG',59.1,65.3,'GND'),('A5',51.0,68.4,'5V'),('AG',53.7,68.3,'GND')): P(n,r,an,l)
    # 信号焊点两排 + 屏、测温头
    for i,n in enumerate(('3V3','RTX','LPWM','EN2','EN3')): P(n,50.9,71.6+2.9*i,n)
    for i,n in enumerate(('EN1','SDA','SCL','TH1','TH2')): P(n,53.5,70.7+2.66*i,n)
    for i,n in enumerate(('O3','OG','OSCL','OSDA')): P(n,56.4,70.6+2.65*i,('3V3','GND','SCL','SDA')[i])
    P('NT1',59.0,81.4,'NTC') if False else P('NT1',56.4,81.4,'NTC'); P('NT1G',59.2,82.0,'GND')
    P('HSCL',50.8,90.0,'SCL'); P('HSDA',50.8,93.2,'SDA'); P('H3',50.8,96.4,'3V3'); P('NT2',51.0,143.2,'NTC2'); P('NT2G',51.0,140.4,'GND')
    # 左头：降压板
    P('B5P',53.6,146.7,'15V',True); P('B5G',57.0,146.9,'GND',True); P('5VIG',60.4,147.1,'GND',True); P('5VI',64.0,147.2,'5V入',True)
    m.t('栖眠 分电板',*pol(51.2,134.6),T+.02,1.1,134.6-90); m.heat={'sh1':.12,'sh2':.12,'sh3':.12,'q1':.1,'q3':.1,'qled':.02,'pcb':.42}
    return m
psb()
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
hs('hs1','C1 散热片'); hs('hs3','C3 散热片')
m=add(Mod('ntc','测温头 NTC 10k',B,'环氧小黑头 3435',.3)); m.T=0; m.c('chip',0,0,2.4,0,2.6,'bead').pin('a',-.6,0,2.6,(0,0,1)).pin('b',.6,0,2.6,(0,0,1))
m=add(Mod('ntcb','降压板测温头 NTC 10k',B,'环氧小黑头 3435',.3)); m.T=0; m.c('chip',0,0,2.4,0,2.6,'bead').pin('a',-.6,0,2.6,(0,0,1)).pin('b',.6,0,2.6,(0,0,1))
esp_joints(wires.W)                                                                          # 主控针脚：热缩管、出线方向（样机在 proto.py 里换成自己的）
# ------------------------------------------------------------------ 位置
def T(x,y,z,rz=0,flip=False,rx=None):
    R=np.eye(4); c,s=math.cos(rad(rz)),math.sin(rad(rz)); R[:2,:2]=[[c,-s],[s,c]]; F=np.diag([-1,1,-1,1.]) if flip else np.eye(4); A=R@F; A[:3,3]=[x,y,z]; return A
def MF():
    a=rad(MC.P['tilt']); R=np.eye(4); R[1:3,1:3]=[[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]; R[2,3]=MC.P['zc']; return R
def L(cols,o): A=np.eye(4); A[:3,:3]=np.array(cols,float).T; A[:3,3]=o; return A
def ringpos(r,a,z,out=True): x,y=pol(r,a); return T(x,y,z,a-90 if out else a+90)          # 局部 +y 朝外(True)/朝里
MOUTH=65.2                                                                  # USB 母座口面（离接口片底 0.1）
def place(rev=2,dy_radar=None):
    dy_radar=(0.7 if rev>1 else 0.0) if dy_radar is None else dy_radar
    W={}; mf=MF(); Pz=MC.P['zport']
    if rev<2:
        f=-65.6; W['esp']=T(36,0,13.7); W['spk']=T(-33.4,0,4.5); W['mic']=T(18,-34,5.0); W['amp0']=ringpos(57.9,7.5,24.2,True); W['bk5']=ringpos(58.0,-18.5,24.7,False); W['enc']=T(0,0,7.35)
    else:
        f=-MOUTH; W['esp']=T(*MC.ESP_C); W['spk']=T(-33.4,2.3,4.5); W['mic']=T(*MC.MIC,5.0); r,a=MC.AMP_POS; W['amp']=T(*pol(r,a),24.7,a); r,a=MC.BK_POS; W['bk5']=T(*pol(r,a),24.7,a); W['enc']=T(0,0,8.15,90)
    W['pd1']=T(-17,f+16.0,Pz-3.2); W.update(pd3=T(17,f+16.0,Pz-3.2)) if rev<2 else W.update(c3=T(17,f+10.75,Pz+3.2,flip=True)); W['c2']=T(0,f+10.75,Pz+3.2,flip=True); W['pdin']=T(0,-f-12.25,Pz+3.2,flip=True)
    W['foc']=T(*MC.FOC); W['mots']=T(0,0,16.5); W['motr']=T(0,0,16.5); W['psb']=T(0,0,25.0)
    zo=MC.P['oled_z']; W['oled']=L([(1,0,0),(0,0,1),(0,-1,0)],(0,-67.7,zo)) if rev<2 else L([(-1,0,0),(0,0,-1),(0,-1,0)],(0,-67.7,zo))
    W['hs1']=T(-17,-48.0,Pz-3.2-7.0); W['ntc']=T(-8.7,-48.0,11.1)
    if rev>1: W['ntcb']=W['bk5']@T(-5,3,2.72)
    b=mf@L([(-1,0,0),(0,0,1),(0,1,0)],(0,4.2+dy_radar,-7.0)); W['rbase']=b; W['ld']=b@T(2.9,29.7,1.6+8.5+2.0)
    W['fpcm']=mf@L([(-1,0,0),(0,0,1),(0,1,0)],(33.4,2.7,1.5))
    for i,z in enumerate(MC.LED_ROWS): W[f'led{i+1}']=mf@L([(1,0,0),(0,0,1),(0,-1,0)],(0,-1.2,z))
    return W
ROT={'rbase','ld','fpcm','led1','led2','led3','led4','motr'}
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
