"""所有电子模块的精细模型（单位 mm）。每个模块用小方块/圆柱拼出来，同一份数据给：干涉检查、走线、发热、网页三维。
局部坐标：电路板在 XY 平面，板底 z=0，元件朝 +z。pins = 焊线点(位置, 出线方向)。
状态：现有=你手上的实物；待买=有公开尺寸的候选；要做=需要打样的板
"""
import math
class Mod:
    def __init__(s,key,title,status,src,mass,**k): s.key,s.title,s.status,s.src,s.mass=key,title,status,src,mass; s.p=[]; s.pins={}; s.txt=[]; s.heat={}; s.k=k
    # ---- 基本体
    def b(s,m,x0,x1,y0,y1,z0,z1,tag=None): s.p.append(('b',m,round(x0,3),round(x1,3),round(y0,3),round(y1,3),round(z0,3),round(z1,3),tag)); return s
    def bc(s,m,cx,cy,lx,ly,z0,z1,tag=None): return s.b(m,cx-lx/2,cx+lx/2,cy-ly/2,cy+ly/2,z0,z1,tag)
    def c(s,m,x,y,d,z0,z1,tag=None,d0=0): s.p.append(('c',m,round(x,3),round(y,3),round(d,3),round(z0,3),round(z1,3),tag,round(d0,3))); return s     # 竖直圆柱 / 圆环
    def cy(s,m,x,z,d,y0,y1,tag=None): s.p.append(('y',m,round(x,3),round(z,3),round(d,3),round(y0,3),round(y1,3),tag)); return s         # 沿 y 的圆柱
    def pill(s,m,cx,cz,w,h,y0,y1,tag=None): s.p.append(('p',m,round(cx,3),round(cz,3),w,h,round(y0,3),round(y1,3),tag)); return s         # 沿 y 的胶囊形（USB-C 外壳）
    def t(s,text,x,y,z,size,rot=0,col='#e8e8e8',flip=0): s.txt.append((text,round(x,2),round(y,2),round(z,2),size,rot,col,flip)); return s
    def pin(s,name,x,y,z,d=(0,0,1)): s.pins[name]=((round(x,3),round(y,3),round(z,3)),d); return s
    # ---- 常用件
    def pcb(s,m,w,l,t=1.6,cx=0,cy=0): s.T=t; return s.bc(m,cx,cy,w,l,0,t,'pcb')
    def hole(s,x,y,d=3.2,t=None): t=t or s.T; s.c('gold',x,y,d+1.6,t,t+0.04); return s.c('void',x,y,d,-0.02,t+0.06)
    def r(s,x,y,rot=0,k='0603',m='ceramic',z=None):
        L,W,H={'0402':(1,.5,.35),'0603':(1.6,.8,.5),'0805':(2,1.25,.75),'1206':(3.2,1.6,1.0),'2512':(6.4,3.2,.7),'SMA':(4.3,2.6,2.1)}[k]; z=s.T if z is None else z
        if rot: L,W=W,L
        s.bc(m,x,y,L*(.62 if not rot else 1),W*(1 if not rot else .62),z,z+H); return s.bc('tin',x,y,L,W,z,z+H*.92) if m!='chip' else s
    def ic(s,x,y,w,l,h=1.0,legs=0,side='x',m='chip',z=None):
        z=s.T if z is None else z; s.bc(m,x,y,w,l,z+.1,z+h); s.c('mark',x-w/2+.7,y+l/2-.7,.5,z+h,z+h+.02)
        if legs:
            for i in range(legs):
                q=(i-(legs-1)/2)*((l if side=='x' else w)-.6)/max(legs-1,1)
                if side=='x': s.bc('tin',x-w/2-.4,y+q,.9,.35,z,z+.35); s.bc('tin',x+w/2+.4,y+q,.9,.35,z,z+.35)
                else: s.bc('tin',x+q,y-l/2-.4,.35,.9,z,z+.35); s.bc('tin',x+q,y+l/2+.4,.35,.9,z,z+.35)
        return s
    def usbc(s,x,ymouth,sgn=-1,zc=None,L=7.35):       # 口朝 sgn*y
        zc=s.T+1.6 if zc is None else zc; a,b=sorted((ymouth,ymouth-sgn*L)); s.pill('steel',x,zc,8.94,3.2,a,b,'usb'); mo=sorted((ymouth+sgn*.02,ymouth-sgn*5.4)); s.pill('dark',x,zc,8.34,2.56,*mo); q=sorted((ymouth-sgn*.8,ymouth-sgn*5.4)); s.b('plastic_black',x-3.34,x+3.34,*q,zc-.35,zc+.35); q=sorted((ymouth-sgn*1.2,ymouth-sgn*4.6))
        return s.b('gold',x-2.9,x+2.9,*q,zc-.38,zc+.38)
    def hdr(s,n,x,y,axis='y',pitch=2.54,m='plastic_yellow',z=None,down=True,plen=6.0,tail=True):   # 直排针；down=针在板下
        T=s.T; h=2.5
        for i in range(n):
            q=(i-(n-1)/2)*pitch; px,py=(x,y+q) if axis=='y' else (x+q,y)
            if down: s.bc('gold',px,py,.64,.64,-h-plen,T+1.0); s.c('tin',px,py,1.7,T,T+.55)
            else: s.bc('gold',px,py,.64,.64,-1.0,T+h+plen); s.c('tin',px,py,1.7,-.55,0)
        L=n*pitch; lx,ly=(2.5,L) if axis=='y' else (L,2.5)
        return s.bc(m,x,y,lx,ly,-h,0) if down else s.bc(m,x,y,lx,ly,T,T+h)
    def fhdr(s,n,x,y,axis='y',pitch=2.54,h=8.5,z=None):
        L=n*pitch; lx,ly=(2.5,L) if axis=='y' else (L,2.5); z=s.T if z is None else z; s.bc('plastic_black',x,y,lx,ly,z,z+h)
        for i in range(n):
            q=(i-(n-1)/2)*pitch; px,py=(x,y+q) if axis=='y' else (x+q,y); s.bc('dark',px,py,.9,.9,z+h,z+h+.03)
        return s
    def jst(s,n,x,y,rot=0,pitch=2.0,h=6.0,m='plastic_white',d=4.5,z=None):   # 立式插座 PH/XH；rot=0 针沿 x
        z=s.T if z is None else z; L=n*pitch+1.9; lx,ly=(L,d) if not rot else (d,L); s.bc(m,x,y,lx,ly,z,z+h); s.bc('dark',x,y,lx-1.2,ly-1.4,z+h,z+h+.03)
        for i in range(n):
            q=(i-(n-1)/2)*pitch; px,py=(x+q,y) if not rot else (x,y+q); s.bc('tin',px,py,.5,.5,z+h-3.0,z+h+.05)
        return s
    def ecap(s,x,y,d,h,z=None): z=s.T if z is None else z; s.bc('plastic_black',x,y,d+.4,d+.4,z,z+.9); s.c('alu',x,y,d,z+.6,z+h); return s.b('dark',x-d*.33,x+d*.33,y+d*.20,y+d*.36,z+h,z+h+.02)
    def ind(s,x,y,a,h,z=None): z=s.T if z is None else z; s.bc('ferrite',x,y,a,a,z,z+h); return s.c('ferrite2',x,y,a*.72,z+h,z+h+.05)

M={}
def add(m): M[m.key]=m; return m
E='现有'; B='待买'; D='要做'
# ------------------------------------------------------------------ 1 主控 YD-ESP32-23（厂家图 27.94x57.15，带天线 63.39；针距 25.4）
m=add(Mod('esp','ESP32-S3 主控板',E,'厂家尺寸图 + 实拍 N8R2',11)); L=57.15; m.pcb('pcb_black',27.94,L); y0=-L/2; m.k['ref']='YD-ESP32-23 / N8R2'
LEFT=['3V3','3V3b','RST','4','5','6','7','15','16','17','18','8','3','46','9','10','11','12','13','14','5Vin','GND']; RIGHT=['GNDr','TX','RX','1','2','42','41','40','39','38','37','36','35','0','45','48','47','21','20','19','GNDr2','GNDr3']
for side,names in ((-1,LEFT),(1,RIGHT)):
    m.hdr(22,side*12.7,0,'y',down=True,plen=6.0)
    for i,n in enumerate(names): y=(21/2-i)*2.54; m.pin(n,side*12.7,y,-4.2,(-side,0,0)); m.t(n.rstrip('br23') if n in('3V3b','GNDr','GNDr2','GNDr3') else n,side*10.6,y,1.62,1.25,0 if side<0 else 0)
m.b('esp_can',-9,9,L/2-19.3,L/2-.4,1.6+.8,1.6+3.1,'soc').b('pcb_black',-9,9,L/2-19.3,L/2+6.24,1.6,1.6+.8,'ant').b('gold',-7.5,7.5,L/2+1.2,L/2+1.7,2.4,2.44).b('gold',-7.5,-7,L/2+1.2,L/2+5.4,2.4,2.44).b('gold',-4.5,-4,L/2+1.2,L/2+5.4,2.4,2.44).b('gold',-1.5,-1,L/2+1.2,L/2+5.4,2.4,2.44).b('gold',1.5,2,L/2+1.2,L/2+5.4,2.4,2.44).b('gold',4.5,5,L/2+1.2,L/2+5.4,2.4,2.44)
m.t('ESP32-S3-N8R2',0,L/2-7.5,4.72,1.7,0,'#4a4a4a').t('YD-ESP32',0,-10,1.62,1.4)
m.usbc(-5.95,y0-.3,-1).usbc(6.0,y0-.3,-1)
m.ic(-3.7,y0+28.5,3.6,6.6,1.7).bc('tin',.4,y0+28.5,1.6,3.4,1.6,1.9); m.r(-4.6,y0+34,0,'1206','tant').r(-4.6,y0+23.4,0,'1206')
m.bc('plastic_white',-5.2,y0+18.3,5,5,1.6,3.2).c('lens',-5.2,y0+18.3,3.6,3.2,3.26)
for i in range(3): m.r(-7.7+2.6*i,y0+12.8,1,'SMA','chip'); m.r(2.9+2.7*i,y0+20,1,'0805','led_r' if i==0 else 'ceramic')
for y in (y0+28.4,y0+33.5): m.bc('steel',5.2,y,4,3,1.6,3.0).c('plastic_black',5.2,y,1.9,3.0,3.6)
m.ic(6.6,y0+13.3,4.6,4.6,.9,5,'y')
m.heat={'soc':1.0}
ESP_CAP=dict(x=-6.4,z=-2.75,d=5.2,y0=-21.5,y1=-10.0)                                          # 22 µF 电容：躺在板子背面、两排针中间，两只脚接 5Vin 和 GND
def esp_joints(W):
    """主控的针脚怎么焊。正式版和样机各拿自己的接线表来叫一次：用到的脚都套上热缩管，线从板子外侧出，再放上那颗 22 µF。返回 脚 → 焊在上面的线号
    不往板子底下走：两根套了热缩管的脚之间太窄，线穿不出来，底下还有托板子的柱子"""
    m=M['esp']; m.p=[q for q in m.p if q[1] not in('sleeve','cap_can')]; J={}
    for x in W:
        for e in(x['a'],x['b']):
            if e.startswith('esp.'): J.setdefault(e[4:],[]).append(x)
    for n,ws in J.items():
        (x,y,z),_=m.pins[n]; s=1 if x>0 else -1; od=2.5 if len(ws)>1 else 2.2 if ws[0]['awg']<=24 else 1.9
        m.c('sleeve',x+s*min(.25,1.27-od/2),y,od,-8.45,-2.6); m.pins[n]=((x,y,z),(s,0,0))
    c=ESP_CAP; m.cy('cap_can',c['x'],c['z'],c['d'],c['y0'],c['y1']); return {n:[x['id'] for x in ws] for n,ws in J.items()}
# ------------------------------------------------------------------ 2 雷达底板（实拍按四个安装孔校正）u:0-72 v:0-42 -> x=v-21 , y=u-36
m=add(Mod('rbase','雷达底板 ANDAR V2.0',E,'实拍四孔校正 + 厂家原理图',14)); m.pcb('pcb_black',42,72)
U=lambda u:u-36; Vv=lambda v:v-21.0
for u in(5.5,67.7):
    for v in(3.5,38.5): m.hole(Vv(v),U(u),3.2)
m.usbc(Vv(26.6),U(-1.9),-1)
m.hdr(2,Vv(35.0),U(3.9),'x' if False else 'y',down=False,m='plastic_black',plen=5.5); m.pin('J17_GND',Vv(35.0),U(3.9-1.27),1.6+4.6,(1,0,0)).pin('J17_5V',Vv(35.0),U(3.9+1.27),1.6+4.6,(1,0,0))
m.fhdr(4,Vv(34.0),U(35.6),'x',h=2.5); 
for i,n in enumerate(('J16_3V3','J16_TX0','J16_RX0','J16_GND')): x=Vv(30.2+2.54*i); m.bc('gold',x,U(35.6),.64,.64,4.1,10.0); m.pin(n,x,U(35.6),1.6+5.2,(0,-1,0)); m.t(n[4:],x,U(32.4),1.62,1.2,90)
m.t('GND',Vv(32.8),U(2.9),1.62,1.3,90).t('5V',Vv(32.8),U(6.3),1.62,1.3,90)
m.hdr(3,Vv(27.8),U(38.3),'x',down=False,m='plastic_black').hdr(3,Vv(37.2),U(38.9),'x',down=False,m='plastic_black')
for a in((11.2,5.6,3),(20.6,6.2,3)): m.hdr(a[2],Vv(a[1]),U(a[0]+2.5),'y',down=False,m='plastic_black')
for v in(10.6,13.2): m.hdr(6,Vv(v),U(18.2),'y',down=False,m='plastic_black')
m.bc('plastic_black',Vv(11.9),U(11.9),5.2,2.4,4.2,10.2).bc('plastic_black',Vv(11.9),U(20.3),5.2,2.4,4.2,10.2).bc('plastic_black',Vv(5.6),U(13.0),2.4,5.2,4.2,10.2)
m.hdr(2,Vv(3.3),U(33.6),'y',down=False,m='plastic_black').hdr(3,Vv(3.3),U(44.5),'y',down=False,m='plastic_black').hdr(2,Vv(14.6),U(33),'y',down=False,m='plastic_black').hdr(2,Vv(11.0),U(3.4),'x',down=False,m='plastic_black')
m.fhdr(11,Vv(22.8),U(46.7),'x').fhdr(9,Vv(7.1),U(59.6),'y').fhdr(8,Vv(40.2),U(55.6),'y',h=8.5).fhdr(9,Vv(24.0),U(51.2),'x',h=4.6).fhdr(8,Vv(23.9),U(54.4),'x',pitch=2.0)
m.ic(Vv(24.6),U(17.8),4.2,4.2,.9,6,'y'); m.b('chip',Vv(22.4),Vv(26.4),U(25.0),U(30.8),1.7,3.3,'ldo').b('tin',Vv(26.4),Vv(28.9),U(26.4),U(29.4),1.6,1.9)
for i in range(5): m.bc('tin',Vv(21.7),U(25.6+1.2*i),1.4,.5,1.6,1.9)
for u,v,k in((17.8,20,'0603'),(18.9,20,'0603'),(22,18.4,'0805'),(26,19,'0603'),(27.4,18.8,'0603'),(28.7,19,'0603'),(33.4,19.5,'1206'),(32,26.2,'0603'),(23,26,'0603'),(11,25.2,'0603'),(10,29,'0603'),(17,31,'0805'),(19,31,'0603'),(15.3,34.6,'1206'),(13.7,28,'0603'),(15.4,28.6,'0603')): m.r(Vv(v),U(u),0 if k!='1206' else 1,k)
m.r(Vv(31.8),U(29.2),1,'0805','led_g'); m.t('ANDAR',Vv(11.6),U(35),1.62,3.4,90).t('V2.0',Vv(36.8),U(20.5),1.62,2.6,90).t('ADTE210400XXNAC',Vv(40.4),U(21),1.62,2.2,90)
m.heat={'ldo':1.0}
# ------------------------------------------------------------------ 3 雷达天线板 LD6002  23x25x1.0（规格书 5.1）；针排在 y=-11.29
m=add(Mod('ld','HLK-LD6002 天线板',E,'规格书 V1.1 第 4-5 页',4)); m.pcb('pcb_green',23,25,1.0)
m.b('gold2',-11.3,2.0,-4.2,8.4,1.0,1.03).b('gold2',-1.4,11.3,2.6,12.4,1.0,1.03) if False else None
m.b('ant_cu',-11.2,-1.6,-7.4,4.6,1.0,1.03).b('ant_cu',-2.4,8.9,5.0,12.3,1.0,1.03)
m.b('ant_sub',-10.2,-4.2,-5.4,2.2,1.03,1.05).b('ant_sub',-1.0,7.4,6.2,11.4,1.03,1.05)
for x,y in((-7.2,-2.6),(-7.2,-.5)): m.bc('gold',x,y,1.7,1.0,1.05,1.09,'rx')
for x,y in((1.9,8.0),(4.4,8.0)): m.bc('gold',x,y,1.0,1.7,1.05,1.09,'tx')
for x in(-10.25,10.25): m.hole(x,11.25,1.5)
for i,n in enumerate(('3V3','GND','P19','TX2','AIO1','SCL0','TX0','RX0')): x=(i-3.5)*2.0; m.bc('gold',x,-11.29,.5,.5,-7.5,1.8).c('tin',x,-11.29,1.3,1.0,1.4); m.t(n,x,-9.3,1.02,.9,90)
m.bc('plastic_black',0,-11.29,16,2.0,-2.0,0); m.ic(-1.5,-.5,7,7,-1.3+1.0 if False else 1.0) if False else None
m.b('chip',-4.6,2.4,-4.6,2.4,-1.2,0,'rf').b('chip',4,9,5.5,10.5,-1.7,0).b('steel',-2,2,-8.4,-6.2,-1.0,0)
for x,y in((-8,-6),(-8,-3),(-8,0),(5,-5),(6.5,-6),(8,-3),(4,-7.4),(-6,4),(-3,5)): m.bc('ceramic',x,y,1.6,.8,-.6,0)
m.t('HLK-LD6002',5.4,.4,1.02,1.5); m.heat={'rf':1.0}
# ------------------------------------------------------------------ 4 功放 MAX98357A 紫板
def ampmod(key,trim):
    m=add(Mod(key,'MAX98357A 功放板',E,'实拍：7 针排针在背面、绿端子在正面',4 if not trim else 2.5)); m.pcb('pcb_purple',19.4,17.8)
    if not trim: m.hdr(7,0,-7.2,'x',down=True,plen=6.0)
    for i,n in enumerate(('LRC','BCLK','DIN','GAIN','SD','GND','VIN')):
        x=(i-3)*2.54; m.c('gold',x,-7.2,1.9,1.6,1.65).pin(n,x,-7.2,2.2,(0,-1,0)); m.t(n,x,-4.7,1.62,1.1,90)
        if trim: m.c('tin',x,-7.2,1.6,1.65,2.3)
    for j,n in((-1,'OUT+'),(1,'OUT-')):
        m.pin(n,j*1.27,7.2,2.2,(0,1,0)); m.t('+' if j<0 else '-',j*4.0,7.0,1.62,2.2)
        if trim: m.c('gold',j*1.27,7.2,1.9,1.6,1.65).c('tin',j*1.27,7.2,1.6,1.65,2.3)
    if not trim: m.bc('term_green',0,6.4,5.9,6.4,1.6,8.8); [m.c('steel',j*1.27,6.4,1.9,8.8,8.9) for j in(-1,1)]
    m.r(-5,0,0,'0805').r(5,0,0,'0805').r(-5,2.4).r(5,2.4).r(-4,-2.4).r(4,-2.4); m.t('MAX98357A',0,3.9,1.62,1.2); m.b('chip',-1.5,1.5,-2.1,.9,1.7,2.4,'amp'); m.heat={'amp':1.0}; return m
ampmod('amp0',False); ampmod('amp',True)
# ------------------------------------------------------------------ 5 喇叭 3070 腔体喇叭（实拍外形；阻抗、功率没有标记）
m=add(Mod('spk','3070 腔体喇叭',E,'实拍外形，阻抗未标',45)); m.T=17; m.b('spk_body',-14.6,14.6,-35,35,0,17,'body')
for s in(-1,1):
    for q in(-1,1): m.c('spk_body',s*11.6,q*32.0,5.8,0,3.0) if False else None
m.p.append(('o','rubber',0.0,-6.0,24.5,36.0,-.02,.6,'surround')); m.p.append(('o','cone',0.0,-6.0,19.0,30.0,-.06,.2,'cone')); m.c('rubber',0,-6,10,-.12,.1)
m.pin('+',-3.2,35,13.5,(0,1,0)).pin('-',3.2,35,13.5,(0,1,0)); m.bc('dark',0,34.9,12,.4,11.8,15.4); m.heat={'body':1.0}
# ------------------------------------------------------------------ 6 圆形 I2S 麦克风（六针，芯片未确认；声孔朝下）
m=add(Mod('mic','圆形 I²S 麦克风',E,'六针圆板，芯片型号未确认',1)); m.T=1.6; m.c('pcb_black',0,0,14.0,0,1.6,'pcb'); m.bc('steel',0,0,4.72,3.76,1.6,2.6,'mems'); m.c('void',0,0,1.0,-.05,1.7)
for i,n in enumerate(('L/R','WS','SCK')): x=(i-1)*2.54; m.pin(n,x,5.08,2.4,(0,1,0)).c('tin',x,5.08,1.7,1.6,2.4); m.t(n,x,3.1,1.62,.9)
for i,n in enumerate(('SD','VDD','GND')): x=(i-1)*2.54; m.pin(n,x,-5.08,2.4,(0,-1,0)).c('tin',x,-5.08,1.7,1.6,2.4); m.t(n,x,-3.4,1.62,.9)
m.heat={'mems':1.0}
# ------------------------------------------------------------------ 7 SimpleFOC Mini（MS8313）26.6x21，四孔 23.1x17.7
m=add(Mod('foc','SimpleFOC Mini 驱动板',E,'卖家图纸 26.6×21',8)); m.pcb('pcb_blue',26.6,21)
for x in(-11.55,11.55):
    for y in(-8.85,8.85): m.hole(x,y,2.0)
for r,row in enumerate((('GND2','EN','IN3','IN2','IN1'),('3V3','GND','nFT','nSP','nRT'))): 
    y=7.4-2.54*r; m.hdr(5,-1.6,y,'x',down=False,m='plastic_black',plen=5.6)
    for i,n in enumerate(row): x=-1.6+(i-2)*2.54; m.pin(n,x,y,1.6+3.7,(0,1,0) if r==0 else (0,1,0))
m.bc('chip',-4.6,-.6,9.7,4.4,1.7,2.8,'drv').c('mark',-8.6,-1.8,.6,2.8,2.82)
for i in range(14): m.bc('tin',-4.6-4.2+i*.65,-.6-2.7,.28,1.0,1.6,1.9).bc('tin',-4.6-4.2+i*.65,-.6+2.7,.28,1.0,1.6,1.9)
m.ecap(7.6,-2.2,8.0,6.4)
for i,n in enumerate(('U','V','W')): x=-9.0+i*2.54; m.c('gold',x,-8.4,1.9,1.6,1.66).pin(n,x,-8.4,1.9,(0,-1,0)); m.t(n,x,-6.4,1.62,1.2)
for i,n in enumerate(('VM','GNDP')): x=4.2+i*3.5; m.c('gold',x,-8.4,2.2,1.6,1.66).pin(n,x,-8.4,1.9,(0,-1,0)); m.t('V+' if i==0 else 'G',x,-6.9,1.62,1.2)
for x,y in((9,5.6),(10.6,5.6),(9,7.2),(-10.6,3.4),(-10.6,5)): m.r(x,y)
m.t('SimpleFOC mini',4.2,3.5,1.62,1.1); m.heat={'drv':1.0}
# ------------------------------------------------------------------ 8 AS5600 编码器小板（按 23x23 常见板；实物要量）
m=add(Mod('enc','AS5600 编码器板',E,'常见 23×23 板，实物要量',2)); m.pcb('pcb_white',23,23); m.ic(0,0,4,5,1.55,4,'x'); m.hole(-8.5,8.5,3).hole(8.5,8.5,3).hole(-8.5,-8.5,3).hole(8.5,-8.5,3)
for i,n in enumerate(('VCC','GND','SDA','SCL')): x=(i-1.5)*2.54; m.c('gold',x,-10.0,1.9,1.6,1.66).pin(n,x,-10.0,1.9,(0,-1,0)); m.t(n,x,-7.6,1.62,1.1,90)
m.r(-5,3).r(5,3).r(5,-2); m.t('AS5600',0,5.6,1.62,1.6,0,'#333')
# ------------------------------------------------------------------ 9 2804 电机（规格书）——定子/转子分开，转子跟月亮转。局部 z=0 = 定子底面(磁环侧)，向上
m=add(Mod('mots','2804 电机 定子',E,'规格书 A0 第 4 页',19)); m.T=0; m.c('motor_blk',0,0,34.5,0,4.0,'stator',11.5).c('copper',0,0,28,4.2,11.0,'coil',13).c('steel',0,0,13,4,11.4,'post',8.2)
for i in range(4): a=math.radians(45+90*i); m.c('dark',9.5*math.cos(a),9.5*math.sin(a),2.5,-.02,0.05)
for i,n in enumerate(('U','V','W')): m.pin(n,15.6,(i-1)*1.7,2.2,(1,0,0))
m.heat={'coil':1.0}
m=add(Mod('motr','2804 电机 转子+磁环',E,'规格书 A0 第 4 页',18,rot=1)); m.T=0; m.c('motor_blk2',0,0,34.5,4.3,15,'rotor',31.8).c('motor_blk2',0,0,34.4,12.2,15,'cap',5.6).c('steel',0,0,8.0,-1.0,12.2,'shaft',6.5).c('magnet',0,0,12,-4.5,-1.2,'mag',5.5)
# ------------------------------------------------------------------ 10 入口取电板 HUSB238 24.5x20.2（厂家页尺寸），装机时翻面
m=add(Mod('pdin','PD 取电板 HUSB238',B,'Adafruit 5807：24.5×20.2×4.9',3)); m.pcb('pcb_black',20.2,23.4,1.6,0,-.55); m.usbc(0,12.25,1)
m.ic(0,1.2,3,3,.8); m.r(-6,1).r(6,1).r(-6,3).r(6,3).r(-6,-1).r(6,-1).r(0,-3,0,'1206').r(-7,6).r(7,6)
for i,n in enumerate(('V+','G','SCL','SDA','3V')): x=(2-i)*3.4; m.c('gold',x,-10.0,2.0,1.6,1.66).c('tin',x,-10.0,1.7,1.66,2.2).c('tin',x,-10.0,1.7,-.55,0).pin(n,x,-10.0,-.75,(0,1,0)); m.t(n,x,-7.6,1.62,1.3)
m.t('15V',-6.6,-5.2,1.62,1.4); m.heat={'pcb':1.0}
# ------------------------------------------------------------------ 11 单口 PD 小板 32x20x8（市售 8–32V 入、20W）
def pdb(key,title):
    m=add(Mod(key,title,B,'市售 20W 小板：32×20×8',7)); m.pcb('pcb_black',20,30.8,1.6,0,.6); m.usbc(0,-16.0,-1)
    m.ind(-4.6,3.4,7.3,4.4); m.b('chip',3.0,8.0,.8,5.6,1.7,3.2,'pwr'); m.ecap(4.6,-5.0,6.3,5.6); m.ecap(-5.6,11.0,5.0,5.4) if False else None
    for x,y,k in((-7,-6,'1206'),(-4,-6,'1206'),(6,8.4,'0805'),(3.6,8.4,'0805'),(-1.6,9.6,'1206'),(8,-1.6,'0603'),(8,9.6,'0603')): m.r(x,y,1,k)
    for i,n in enumerate(('IN+','IN-')): x=(-1,1)[i]*4.6; m.c('gold',x,14.0,3.0,1.6,1.66).c('tin',x,14.0,2.4,1.66,2.4).c('tin',x,14.0,2.0,-.7,0).pin(n,x,14.0,2.3,(0,1,0)); m.t(n,x,11.6,1.62,1.3)
    m.heat={'pwr':.55,'pcb':.45}; m.t('PD 20W',0,-9.2,1.62,1.6); return m
pdb('pd1','C1 口 PD 小板'); pdb('pd3','C3 口 PD 小板')
# ------------------------------------------------------------------ 12 中间口 Type-C 母座小板 21.5x12.5（要不带 5.1k 下拉的），装机时翻面
def cport(key,title):
    m=add(Mod(key,title,B,'通用 6 针母座板 21.5×12.5，要 22k 上拉、不带 5.1k 下拉',1.5)); m.pcb('pcb_red',12.5,20.4,1.6,0,.55); m.usbc(0,-10.75,-1)
    for i,n in enumerate(('GND','VBUS','CC1','CC2')): x=(i-1.5)*2.54; m.c('gold',x,8.6,1.9,1.6,1.66).c('tin',x,8.6,1.6,1.66,2.2).pin(n,x,8.6,2.2,(0,1,0)); m.t(n,x,6.3,1.62,1.0,90)
    m.r(-2.6,1.2,0,'0603').r(2.6,1.2,0,'0603'); m.t('22k',-2.6,2.8,1.62,1.0).t('22k',2.6,2.8,1.62,1.0); m.heat={'pcb':1.0}; return m
cport('c2','C2 口 5V 母座板'); cport('c3','C3 口 5V 母座板')
# ------------------------------------------------------------------ 13 5V 降压 17.8x17.8x8（按 D24V22F5 外形，MP2315 小板也放得下）
m=add(Mod('bk5','5V 5A 降压板',B,'D24V50F5 级：17.8×20.3×8.8',4)); m.pcb('pcb_green2',17.8,20.3); m.ind(1.6,3.4,7.6,5.2); m.b('chip',-7.0,-3.0,1.0,5.0,1.7,2.7,'pwr')
for x,y,k in((-5,7.8,'1206'),(-1.4,8.8,'1206'),(5.0,8.8,'1206'),(-6.6,-2.6,'0603'),(7.0,-1.6,'0603'),(-3.6,-2.8,'0603'),(1.4,-2.8,'1206')): m.r(x,y,0,k)
for i,n in enumerate(('EN','VIN','GND','GNDo','VOUT')): x=(i-2)*3.2; m.c('gold',x,-8.2,2.2,1.6,1.66).c('tin',x,-8.2,1.9,1.66,2.4).pin(n,x,-8.2,2.4,(0,-1,0)); m.t(n[:4],x,-5.9,1.62,1.0)
m.heat={'pwr':.6,'pcb':.4}
# ------------------------------------------------------------------ 14 0.91 屏 38x12
m=add(Mod('oled','0.91 寸 OLED 屏',B,'通用 38×12 模块',3)); m.pcb('pcb_blue',38,12,1.2); m.b('glass',-15,15,-5.75,5.75,1.2,2.6,'glass').b('oled_on',-11.2,11.2,-2.2,3.4,2.6,2.63,'act')
for i,n in enumerate(('GND','VCC','SCL','SDA')): y=(1.5-i)*2.54; m.c('gold',-17.2,y,1.8,1.2,1.24).c('tin',-17.2,y,1.6,-.6,0).pin(n,-17.2,y,-.5,(0,0,-1))
m.heat={'pcb':1.0}
# ------------------------------------------------------------------ 15 转动侧排线转接板 26x17.5（1.0 间距 6 芯 转 2.54）
m=add(Mod('fpcm','排线转接板（月亮里）',B,'市售 6P 1.0 转 2.54：26×17.5×4',2.5)); m.pcb('pcb_white2',17.5,26); m.bc('plastic_white',0,-9.6,11.2,5.4,1.6,4.1,'zif').bc('dark',0,-12.0,11.0,1.3,2.9,4.15).bc('dark',0,-12.4,6.6,.2,2.2,2.6)
for i,n in enumerate(('G1','V1','TX','LED','V2','G2')): x=(i-2.5)*2.54; m.c('gold',x,9.6,1.9,1.6,1.66).c('tin',x,9.6,1.7,1.66,2.3).pin(n,x,9.6,2.2,(0,1,0)); m.t(('GND','5V','TX0','LED-','5V','GND')[i],x,6.6,1.62,1.25,90,'#333'); m.pin('f'+n,(i-2.5)*1.0,-12.2,2.4,(0,-1,0))
m.ecap(-4.6,0,6.3,5.6); m.r(3.4,1.2,0,'0603'); m.t('1k',3.4,2.8,1.62,1.1,0,'#333')
