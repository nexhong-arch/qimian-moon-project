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
# ------------------------------------------------------------------ 分电板（正式版）：外形、元件、焊点、印字都来自真实的板子设计（board.json，由 分电板/设计脚本/to_model.py 导出）；借中层板的三颗螺钉压住
import json, os
BD_=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'board.json'))); PSB_A=tuple(BD_['A']); PSB_R=tuple(BD_['R'])
PADS_=dict(W1='VIN',W2='VIG',W3='VM',W4='VMG',W5='C1P',W6='C1G',W7='C3O',W8='C3OG',W9='E5',W10='EG',W11='A5',W12='AG',W13='C2O',W14='C2OG',W15='3V3',W16='RTX',W17='LPWM',W18='EN2',W19='EN3',W20='EN1',W21='SDA',W22='SCL',W23='TH1',W24='TH2',W25='O3',W26='OG',W27='OSCL',W28='OSDA',W29='NT1',W30='NT1G',W32='S15',W33='SG1',W34='S5',W35='SG2',W36='HSCL',W37='HSDA',W38='H3')
BUCK_={'U1','L1','C1','C2','C3','C4','C5','C6','C7','C8','C9','C10','C11','R1','R2','R3','R4','R5'}                       # 板上那一小块 5V 降压，单独算一个模块，方便看它的温度
def _put(m,q,T):
    ref,mat,x,y,l,w,rot,z0,z1=q
    if mat=='can': m.c('alu',x,y,l,T+z0,T+z1); m.p.append(('q','dark',x,y,1.5,4.6,round((math.degrees(math.atan2(y,x)))%360,2),T+z1,T+z1+.02,None))
    else: m.p.append(('q',mat,x,y,l,w,rot,round(T+z0,3),round(T+z1,3),'chip' if ref=='U1' else None))
def psb():
    T=BD_['T']; m=add(Mod('psb','弧形分电板',D,'四层板，自己画的：保险 + 三路检测开关 + 板上 5V 降压 + 灯控 + 排线座',11)); m.T=T
    m.p.append(('a','pcb_navy',PSB_R[0],PSB_R[1],PSB_A[0],PSB_A[1],0,T,'pcb')); m.k['cut']=[tuple(c) for c in BD_['cut']]; m.k['keep']=[('c',64.6,a,7.2) for a in(66,114,142)]
    for q in BD_['parts']:
        if q[0] not in BUCK_ and q[0]!='RT1': _put(m,q,T)
    a=110.0
    for i,n in enumerate(('G2','V2','LED','TX','V1','G1')):       # 6 芯：地 5V 灯- 数据 5V 地；左右对称，插反也不短路
        x,y=pol(52.2,a); t=(i-2.5)*1.0; tx,ty=-math.sin(rad(a)),math.cos(rad(a)); m.pin('f'+n,x+t*tx,y+t*ty,T+.8,(-math.cos(rad(a)),-math.sin(rad(a)),0))
    for ref,net,x,y,rot,kind,_ in BD_['pads']:
        n=PADS_[ref]; th=kind in('W_TH','W_TG'); sq=kind in('W_TG','W_SG'); w,h=(1.9,1.9) if th else (1.7,1.1 if kind=='W_SS' else 1.5); m.p.append(('q','gold',x,y,w,h,rot,T,T+.05,None)) if sq or not th else m.c('gold',x,y,1.9,T,T+.05)
        if ref in('W32','W33','W34','W35'): m.c('dark',x,y,1.1,T+.05,T+.06); continue                                      # 备用孔，平时空着
        m.p.append(('q','tin',x,y,w-.4,h-.4,rot,T+.05,T+.65,None)); m.pin(n,x,y,T+.6,(0,0,1))
        if th: m.c('tin',x,y,1.5,-.7,0)                                                                                     # 过孔背面的焊锡，板底离中层板只有 1 mm，露头不超过 0.8
    for t,x,y,h,r in BD_['txt']: m.t(t,x,y,T+.02,1.05*h/.8 if h<1 else h*1.1,r)
    m.heat={'pcb':1.0}; return m
psb()
m=add(Mod('bk5','5V 降压（在分电板上）',D,'TPS56836 + 3.3 µH 电感，15V 转 5.1V',3)); m.T=BD_['T']
for q_ in BD_['parts']:
    if q_[0] in BUCK_: _put(m,q_,m.T)
m.heat={'chip':1.0}
U1_=Mod('u1','降压芯片',D,'TPS56836',.1); U1_.T=BD_['T']; [_put(U1_,q_,U1_.T) for q_ in BD_['parts'] if q_[0]=='U1']           # 发热计算要单独知道芯片在哪
m=add(Mod('ntcb','板上测温电阻 RT1',D,'10k 3435，焊在降压芯片旁边',.1)); m.T=BD_['T']
for q_ in BD_['parts']:
    if q_[0]=='RT1': _put(m,q_,m.T)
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
        f=-MOUTH; W['esp']=T(*MC.ESP_C); W['spk']=T(-33.4,2.3,4.5); W['mic']=T(*MC.MIC,5.0); r,a=MC.AMP_POS; W['amp']=T(*pol(r,a),24.7,a); W['bk5']=T(0,0,25.0); W['enc']=T(0,0,8.15,90)
    W['pd1']=T(-17,f+16.0,Pz-3.2); W.update(pd3=T(17,f+16.0,Pz-3.2)) if rev<2 else W.update(c3=T(17,f+10.75,Pz+3.2,flip=True)); W['c2']=T(0,f+10.75,Pz+3.2,flip=True); W['pdin']=T(0,-f-12.25,Pz+3.2,flip=True)
    W['foc']=T(*MC.FOC); W['mots']=T(0,0,16.5); W['motr']=T(0,0,16.5); W['psb']=T(0,0,25.0)
    zo=MC.P['oled_z']; W['oled']=L([(1,0,0),(0,0,1),(0,-1,0)],(0,-67.7,zo)) if rev<2 else L([(-1,0,0),(0,0,-1),(0,-1,0)],(0,-67.7,zo))
    W['hs1']=T(-17,-48.0,Pz-3.2-7.0); W['ntc']=T(-8.7,-48.0,11.1)
    if rev>1: W['ntcb']=T(0,0,25.0)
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
