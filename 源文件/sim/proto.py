"""样机版：不做弧形分电板，用一块条形洞洞板 + 几块现成小件代替。这里是样机的唯一数据源：
洞洞板每个孔、每只保险、每根线、每块板摆在哪。焊接图、接线表、走线、三维页都读这里。
洞洞板：元件面朝上看，5 条铜（A–E，从上到下），每条 12 孔（1–12，从左到右），孔距 2.54。同一条铜上的孔全通，除非中间刮断。"""
import math, numpy as np
from layout import *
import wires as WO, ffc
AWG,RHO,C=WO.AWG,WO.RHO,WO.C
NC,NR,PITCH=12,5,2.54; ROWS='ABCDE'; BL,BW,BT=31.0,14.2,1.6                                  # 锯好以后的长、宽、厚
CUTS=['D5']                                                                                  # 这个孔的位置把铜条刮断
FUSE=dict(F1=dict(a='A6',b='B6',hold=.4,v=60,dia=7.4,h=12.7,name='0.4A 自恢复保险',buy='60V 0.4A，搜 JK60-040 或 RXEF040',to='电机',R=(.40,1.29)),
          F2=dict(a='E1',b='D1',hold=2.5,v=16,dia=8.9,h=12.8,name='2.5A 自恢复保险',buy='16V 2.5A，搜 RGEF250；圆片直径 8.9 以内',to='C2 口',R=(.02,.06)),
          F3=dict(a='E6',b='D6',hold=1.1,v=30,dia=7.4,h=14.2,name='1.1A 自恢复保险',buy='30V 1.1A，搜 JK30-110 或 RUEF110',to='月亮',R=(.07,.20)))
RAIL={'A':'15V','B':'电机 15V（过保险）','C':'地','D1':'C2 口 5V（过保险）','D6':'月亮 5V（过保险）','E':'5V'}
def hole(h): r,c=h[0],int(h[1:]); return (c-(NC+1)/2)*PITCH,(2-ROWS.index(r))*PITCH
# ------------------------------------------------------------------ 新模块
m=add(Mod('strip','洞洞板（代替分电板）',D,'条形洞洞板，锯成 5 条×12 孔，约 31×14 mm',4)); m.T=BT; m.bc('pcb_tan',0,0,BL,BW,0,BT,'pcb')
for r in ROWS:
    y=hole(r+'1')[1]; xs=[-BL/2+.3,BL/2-.3]; cut=sorted(hole(k)[0] for k in CUTS if k[0]==r); e=[xs[0]]+[v for x in cut for v in(x-1.7,x+1.7)]+[xs[1]]
    for a,b in zip(e[::2],e[1::2]): m.b('copper',a,b,y-1.0,y+1.0,-.05,0)
USED=[]
def use(h):
    if h in USED: raise SystemExit('孔 '+h+' 用了两次')
    USED.append(h); x,y=hole(h); m.c('tin',x,y,1.9,-1.15,-.05); return x,y
for k,f in FUSE.items():                                                                      # 保险丝：两只脚插进两个孔，留 5 mm 腿再扳平
    (xa,ya),(xb,yb)=use(f['a']),use(f['b']); y0=(ya+yb)/2                                       # 两只脚在同一列、相邻两条；本体顺着板子长边往右躺
    for x,y in((xa,ya),(xb,yb)): m.c('tin',x,y,.7,BT,BT+6.4).b('tin',x,x+2.6,y-.35,y+.35,BT+5.7,BT+6.4)
    m.p.append(('o','ptc_y',round(xa+1.5+f['h']/2,3),round(y0,3),f['h'],f['dia'],BT+4.6,BT+7.7,'ptc'))
m.heat={'pcb':1.0}
def P(name,h): x,y=use(h); m.c('tin',x,y,1.3,BT,BT+.35); m.pin(name,x,y,BT+.3,(0,0,1))
# 孔位分配：往前、往降压板走的线靠左，往后走的靠右；同一去向的正负挨着
PADS=dict(A2='IN',A4='KSD',A12='PD', B10='VM', C1='BOG',C2='BIG',C3='LG',C4='C1G',C5='C2G',C6='EG',C7='AG',C9='VMG',C10='MG',C12='PDG', D3='C2',D10='MOON', E2='BO',E4='E5',E5='A5')
for h,n in PADS.items(): P(h,h)
for r,lab in (('A','15V'),('C','GND'),('E','5V')): m.t(lab,-BL/2+.1,hole(r+'1')[1]+1.35,BT+.02,1.0,0,'#5b4636')
def mini():
    m=add(Mod('mini','5V 降压板 MINI560',B,'卖家标 30×18×5.5，7–20V 进，5V 4A；焊点位置按板上印的字为准',4)); m.pcb('pcb_blue',30,18,1.2); m.ind(1.0,0,8.6,4.0); m.b('chip',-7.6,-4.4,-1.6,1.6,1.3,2.2,'pwr')
    for x,y,k in((-8.6,5.2,'1206'),(-8.6,-5.2,'1206'),(9.2,4.6,'1206'),(9.2,0,'1206'),(9.2,-4.6,'1206')): m.r(x,y,1,k)
    for n,x,y in(('IN+',-13.2,3.2),('IN-',-13.2,-3.2),('OUT+',13.2,3.2),('OUT-',13.2,-3.2)): m.c('gold',x,y,2.6,1.2,1.25).c('tin',x,y,2.1,1.25,2.0).pin(n,x,y,1.8,(0,0,1)); m.t(n,x,y+2.6 if y>0 else y-2.6,1.22,1.1)
    m.heat={'pwr':.6,'pcb':.4}
def fpcb():
    m=add(Mod('fpcb','排线转接板（底座这头）',B,'和月亮里那块一样：6P 1.0 转 2.54',2)); m.pcb('pcb_white2',17.5,26); m.bc('plastic_white',0,-9.6,11.2,5.4,1.6,4.1,'zif').bc('dark',0,-12.0,11.0,1.3,2.9,4.15).bc('dark',0,-12.4,6.6,.2,2.2,2.6)
    for i,n in enumerate(('G1','V1','LED','TX','V2','G2')): x=(i-2.5)*2.54; m.c('gold',x,9.6,1.9,1.6,1.66).c('tin',x,9.6,1.7,1.66,2.3).pin(n,x,9.6,2.2,(0,.6,.8)); m.t(('GND','5V','LED-','TX0','5V','GND')[i],x,6.6,1.62,1.25,90,'#333')
def mos():
    m=add(Mod('mos','灯控小板（MOS 管）',B,'按 30×17×7 留的位；买到的小一点也行',4)); m.pcb('pcb_red',30,17,1.6); m.b('chip',-1.6,1.6,-1.2,1.2,1.7,2.7,'fet'); m.r(-6,0,1,'0805').r(-9,0,1,'0805')
    for n,x,y in(('SIG',-12.6,2.5),('GND',-12.6,-2.5),('LED-',12.6,2.5),('V+',12.6,-2.5)): m.c('gold',x,y,2.4,1.6,1.65).c('tin',x,y,2.0,1.65,2.3).pin(n,x,y,2.1,(0,0,1)); m.t(n,x*.72,y,1.62,1.3)
    m.bc('void_env',0,0,30,17,0,7) if False else None; m.heat={'fet':1.0}
def ksd():
    m=add(Mod('ksd','温控开关 KSD9700 70℃',B,'20×7.6×3.7，常闭；自带两根线',3)); m.T=0; m.bc('steel',0,0,20,7.6,0,3.7,'body'); m.t('70℃',0,0,3.72,2.2,0,'#333'); m.pin('a',-10,1.6,1.8,(-1,0,0)).pin('b',-10,-1.6,1.8,(-1,0,0)); m.heat={'body':1.0}
mini(); fpcb(); mos(); ksd()
# ------------------------------------------------------------------ 摆在哪
POS=dict(strip=(-56.0,4.4,20.0),mini=(-55.0,18.5,26.2,74.0),fpcb=(-.2,59.2,25.0,4.0),mos=(-1.8,-58.2,24.8,0.0),ksd=(-17.6,-36.9,7.4,2.1))
DROP=('psb','ntc','ntcb','bk5')
def place_p():
    W=place(2); [W.pop(k) for k in DROP]; x,y,z=POS['strip']; W['strip']=T(x,y,z,-90,flip=True); x,y,z,a=POS['mini']; W['mini']=T(x,y,z,a+180); x,y,z,a=POS['fpcb']; W['fpcb']=T(x,y,z,a-90); x,y,z,a=POS['mos']; W['mos']=T(x,y,z,a); x,y,z,a=POS['ksd']; W['ksd']=T(x,y,z,a); return W
FOLD=dict(r=58.5,a=110.0,dir=4.0)                                                            # 软排线从 110° 的缝上来，往外折平，再斜折一次，插进转接板
def ffc_boxes():
    q=np.array(pol(FOLD['r'],110.0)); u=np.array([math.cos(rad(FOLD['dir'])),math.sin(rad(FOLD['dir']))]); m1=np.array(pol(56.2,110.0)); end=np.array(POS['fpcb'][:2])-u*13.0; L=float(np.linalg.norm(end-q)); m2=(q+end)/2
    b=lambda p,a,l,w,z,h: m3.Manifold.cube([l,w,h],True).translate([0,0,h/2]).rotate([0,0,a]).translate([float(p[0]),float(p[1]),z])
    return b(m1,110,11.6,7,25.1,.8)+b(m2,FOLD['dir'],L+3,7,25.1,.8)
# ------------------------------------------------------------------ 每一根线（样机编号）
W=[]
def w(a,b,g,awg,col,sig,i,pk=None,note='',step=''): W.append(dict(id=len(W)+1,a=a,b=b,g=g,awg=awg,col=C[col],cn=dict(r='红',k='黑',o='橙',y='黄',g='绿',b='蓝',v='紫',w='白',c='青',p='粉',n='棕',l='黄绿')[col],sig=sig,i=i,pk=pk if pk is not None else i,note=note,step=step))
S1,S2,S3,S4,S5='1 取电和降压','2 主控、功放','3 月亮和灯','4 电机','5 充电口（最后加）'
w('pdin.V+','strip.A12','P15',22,'r','15V 总进线',2.3,3.0,'取电板先单独量到 15V 再焊这根',S1); w('pdin.G','strip.C12','P15',22,'k','总地',2.3,3.0,'',S1)
w('strip.A2','mini.IN+','P15',22,'r','降压板进线',.72,1.3,'',S1); w('strip.C2','mini.IN-','P15',22,'k','地',.72,1.3,'',S1)
w('mini.OUT+','strip.E2','P5',20,'o','5V 总线',2.0,3.7,'线芯粗，孔紧就用 1.2 的钻头扩一下',S1); w('mini.OUT-','strip.C1','P5',20,'k','地',2.0,3.7,'',S1)
w('strip.E4','esp.5Vin','P5',22,'o','主控 5V',.12,.40,'',S2); w('strip.C6','esp.GND','P5',22,'k','地',.12,.40,'',S2)
w('strip.E5','amp.VIN','P5',22,'o','功放 5V',.12,1.25,'',S2); w('strip.C7','amp.GND','P5',22,'k','地',.12,1.25,'',S2)
w('strip.D10','fpcb.V1','P5',24,'o','月亮 5V',.24,1.0,'已过 1.1A 保险；转接板上两个 5V 孔用短线连起来',S3); w('strip.C10','fpcb.G1','P5',24,'k','地',.24,1.0,'转接板上两个 GND 孔用短线连起来',S3)
w('strip.C3','mos.GND','P5',24,'k','地',.10,.40,'',S3); w('esp.47','mos.SIG','LED',28,'l','灯调光',.001,None,'灯控小板的信号脚，可能印着 SIG、PWM 或 IN',S3); w('mos.LED-','fpcb.LED','LED',24,'l','灯 -（调光）',.10,.40,'灯控小板的输出负极，可能印着 OUT- 或 LED-',S3)
w('fpcb.TX','esp.16','RAD',28,'c','雷达数据 → 主控',.001,None,'保留你现有的 16 号脚',S3)
w('strip.B10','foc.VM','P15',24,'r','电机供电',.12,.6,'已过 0.4A 保险',S4); w('strip.C9','foc.GNDP','P15',24,'k','地',.12,.6,'',S4)
w('strip.A4','ksd.a','P15',22,'r','C1 供电（先过温控开关）',1.45,1.6,'温控开关自带的线够长就直接用它的',S5); w('ksd.b','pd1.IN+','P15',22,'r','C1 供电',1.45,1.6,'',S5); w('strip.C4','pd1.IN-','P15',22,'k','地',1.45,1.6,'',S5)
w('strip.D3','c2.VBUS','P5',22,'o','C2 口 5V',1.0,1.5,'已过 2.5A 保险；CC1、CC2 各用 22k 接到这里',S5); w('strip.C5','c2.GND','P5',22,'k','地',1.0,1.5,'',S5)
NSTRIP=len(W)
w('esp.3V3b','oled.VCC','I2C',28,'p','屏 3.3V',.013,.026,'',S2); w('esp.GNDr','oled.GND','I2C',28,'k','地',.013,.026,'',S2); w('esp.41','oled.SCL','I2C',28,'y','I²C-B 时钟',.001,None,'',S2); w('esp.42','oled.SDA','I2C',28,'b','I²C-B 数据',.001,None,'',S2)
CN={v:k for k,v in C.items()}
for x in WO.W:                                                                              # 其余照整机接线表：声音、麦克风、电机、角度传感器、月亮里
    if x['g'] in('AUD','MIC','MOT','ENC') and x['id']<=WO.NB: w(x['a'],x['b'],x['g'],x['awg'],CN[x['col']],x['sig'],x['i'],x['pk'],x['note'],S4 if x['g'] in('MOT','ENC') else S2)
NB=len(W)
for x in WO.W:
    if x['id']>WO.NB: w(x['a'],x['b'],x['g'],x['awg'],CN[x['col']],x['sig'],x['i'],x['pk'],x['note'],S3)
JUMP=[('fpcb.V1','fpcb.V2','两个 5V 孔'),('fpcb.G1','fpcb.G2','两个 GND 孔')]
# 已经发出去的剪线长度（毫米）。走线小改时不跟着变，免得照旧表剪好的线作废；proto_check.py 会查还够不够长
CUT0={1:160,2:190,3:85,4:90,5:65,6:65,7:190,8:195,9:195,10:200,11:140,12:140,13:110,14:170,15:185,16:160,
      17:155,18:165,19:125,20:110,21:155,22:170,23:175,24:175,25:180,26:170,27:170,28:130,29:125,30:120,31:190,32:190,
      33:160,34:125,36:140,37:135,38:145,39:130,40:125,41:120,42:140,43:135,44:155,45:135,46:155,47:175,48:110,49:115,
      50:105,51:110,52:95,53:100,54:75,55:75,56:85,57:80,58:40,59:40,60:40,61:40,62:45,63:45}
# ------------------------------------------------------------------ 主控的针脚怎么焊
# 线从板子外侧过来，贴着针脚焊，再从针尖套热缩管。不往板子底下走：两根套了热缩管的脚之间太窄，线穿不出来，底下还有托板子的柱子
ESP={}                                                                                       # 脚 → 焊在上面的线号
for x in W:
    for e in(x['a'],x['b']):
        if e.startswith('esp.'): ESP.setdefault(e[4:],[]).append(x['id'])
ECAP=dict(x=-6.4,z=-2.75,d=5.2,y0=-21.5,y1=-10.0)                                              # 22 µF 电容：躺在板子背面、两排针中间，两只脚接 5Vin 和 GND
def esp_joints():
    m=M['esp']
    for n,ids in ESP.items():
        (x,y,z),_=m.pins[n]; s=1 if x>0 else -1; od=2.5 if len(ids)>1 else 2.2 if W[ids[0]-1]['awg']<=24 else 1.9
        m.c('plastic_white',x+s*min(.25,1.27-od/2),y,od,-8.45,-2.6); m.pins[n]=((x,y,z),(s,0,0))
    m.cy('alu',ECAP['x'],ECAP['z'],ECAP['d'],ECAP['y0'],ECAP['y1'])
esp_joints(); assert sum(map(len,ESP.values()))==26 and len(ESP)==24
if __name__=='__main__':
    Wp=place_p(); print('线',len(W),'根（洞洞板',NSTRIP,'，底座共',NB,'，月亮里',len(W)-NB,'）；洞洞板用孔',len(USED),'/',NC*NR)
    for x in W:
        for e in(x['a'],x['b']): pw(Wp,e)
    st=[h for h in PADS if not any(e=='strip.'+h for x in W for e in(x['a'],x['b']))]; print('分了孔却没有线:',st or '无')
    io=[e.split('.')[1] for x in W for e in(x['a'],x['b']) if e.startswith('esp.')]; d=[u for u in io if u.isdigit()]; assert len(d)==len(set(d)); assert not set(d)&{'0','3','45','46','19','20','43','44','35','36','37','48'},'用了不该用的脚'; print('主控用到的脚',sorted(d,key=int),'；GND/3V3',[u for u in io if not u.isdigit()])
