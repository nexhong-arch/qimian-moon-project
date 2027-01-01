"""所有电子模块的精细模型（单位 mm）。每个模块用小方块/圆柱拼出来，同一份数据给：干涉检查、走线、发热、网页三维。
局部坐标：电路板在 XY 平面，板底 z=0，元件朝 +z。pins = 焊线点(位置, 出线方向)。
状态：现有=你手上的实物；待买=有公开尺寸的候选；要做=自己画的板（见 boards.py）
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
# ------------------------------------------------------------------ 2 雷达底板（实拍按四个安装孔校正）u:0-72 v:0-42 -> x=v-21 , y=u-36
m=add(Mod('rbase','雷达底板 ANDAR V2.0',E,'实拍四孔校正 + 厂家原理图',14)); m.pcb('pcb_black',42,72)
U=lambda u:u-36; Vv=lambda v:v-21.0
for u in(5.5,67.7):
    for v in(3.5,38.5): m.hole(Vv(v),U(u),3.2)
m.usbc(Vv(26.6),U(-1.9),-1)
m.hdr(2,Vv(35.0),U(3.9),'x' if False else 'y',down=False,m='plastic_black',plen=5.5); m.bc('plug',Vv(35.0),U(3.9),2.5,5.04,4.12,18.1,'plug').pin('J17_GND',Vv(35.0),U(3.9-1.27),18.1,(0,0,1)).pin('J17_5V',Vv(35.0),U(3.9+1.27),18.1,(0,0,1))                    # 杜邦母头 14 长，直接插在针上
m.fhdr(4,Vv(34.0),U(35.6),'x',h=2.5); 
for i,n in enumerate(('J16_3V3','J16_TX0','J16_RX0','J16_GND')): x=Vv(30.2+2.54*i); m.bc('gold',x,U(35.6),.64,.64,4.1,10.0); m.pin(n,x,U(35.6),18.1,(0,0,1)); m.bc('plug',x,U(35.6),2.5,2.5,4.12,18.1,'plug') if n in('J16_TX0','J16_GND') else None; m.t(n[4:],x,U(32.4),1.62,1.2,90)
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
# ------------------------------------------------------------------ 11 单口 PD 小板 32x20x8（市售 8–32V 入、20W）
def pdb(key,title):
    m=add(Mod(key,title,B,'市售 20W 小板：32×20×8',7)); m.pcb('pcb_black',20,30.8,1.6,0,.6); m.usbc(0,-16.0,-1)
    m.ind(-4.6,3.4,7.3,4.4); m.b('chip',3.0,8.0,.8,5.6,1.7,3.2,'pwr'); m.ecap(4.6,-5.0,6.3,5.6); m.ecap(-5.6,11.0,5.0,5.4) if False else None
    for x,y,k in((-7,-6,'1206'),(-4,-6,'1206'),(6,8.4,'0805'),(3.6,8.4,'0805'),(-1.6,9.6,'1206'),(8,-1.6,'0603'),(8,9.6,'0603')): m.r(x,y,1,k)
    for i,n in enumerate(('IN+','IN-')): x=(-1,1)[i]*4.6; m.c('gold',x,14.0,3.0,1.6,1.66).c('tin',x,14.0,2.4,1.66,2.4).c('tin',x,14.0,2.0,-.7,0).pin(n,x,14.0,2.3,(0,1,0)); m.t(n,x,11.6,1.62,1.3)
    m.heat={'pwr':.55,'pcb':.45}; m.t('PD 20W',0,-9.2,1.62,1.6); return m
pdb('pd1','C1 口 PD 小板')
# ------------------------------------------------------------------ 14 0.91 屏 38x12
m=add(Mod('oled','0.91 寸 OLED 屏',B,'通用 38×12 模块',3)); m.pcb('pcb_blue',38,12,1.2); m.b('glass',-15,15,-5.75,5.75,1.2,2.6,'glass').b('oled_on',-11.2,11.2,-2.2,3.4,2.6,2.63,'act')
for i,n in enumerate(('GND','VCC','SCL','SDA')): y=(1.5-i)*2.54; m.c('gold',-17.2,y,1.8,1.2,1.24).c('tin',-17.2,y,1.6,-.6,0).pin(n,-17.2,y,-.5,(0,0,-1))
m.heat={'pcb':1.0}
import boards                                                                 # 自己画的四块板
