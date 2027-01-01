"""原理图排版（三张 A3，单位 10 mil，y 向上）。元件和网络以四块板的 parts_out.json 为准，这里只决定画在哪、怎么连。
sch.py          本地核对（每个脚的网络、线有没有误碰、有没有漏）
sch.py draw     清空图页后画进嘉立创 EDA，再把位号/数值摆到合适的位置"""
import sys,json,math,os
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H]
PJ=json.load(open(H+'/board/parts.json')); GS=PJ['geo']['s']; PK=PJ['parts']; BRD={}
for b in('main','front','inlet','moon'):
    for p in json.load(open(f'{H}/{b}/parts_out.json'))['parts']: assert p['ref'] not in BRD,p['ref']; BRD[p['ref']]=dict(p,board=b)
OWN={'TP':'测试点 圆 1.5'}; PINS={'TP':{'1':(-20,0)}}; BOX={'TP':(-10,-10,10,10)}
ALT={'RT1':'10kΩ 热敏','C1':'10u/50V','C2':'10u/50V','C3':'10u/50V','C30':'10u/50V','C9':'22u/25V','C10':'22u/25V','C11':'22u/25V','F2':'0.35A 自恢复','F101':'4A 保险丝','CE1':'100u/35V','CE2':'220u/10V','C301':'220u/10V',
 'J1':'6P 1.0mm 排线座','J301':'6P 1.0mm 排线座','J2':'PH2.0 8P 进线','J102':'PH2.0 8P 到主板','J3':'XH2.54 2P 去快充模块','J4':'XH2.54 4P 去前插口板','J203':'XH2.54 4P 到主板','J5':'PH2.0 2P 喇叭','J6':'MX1.25 2P 测温头','J7':'PH2.0 3P 电机','J8':'MX1.25 4P 编码器','J9':'MX1.25 4P 屏','J10':'MX1.25 5P 麦克风','J302':'PH2.0 4P 雷达','J303':'MX1.25 2P 灯1','J304':'MX1.25 2P 灯2','J305':'MX1.25 2P 灯3','J306':'MX1.25 2P 灯4',
 'J101':'Type-C 进线口','J201':'Type-C C2 口','J202':'Type-C C3 口','D3':'绿灯 3.3V','FB1':'磁珠','FB2':'磁珠','SW1':'复位','SW2':'BOOT','R301':'100Ω','U101':'HUSB238','U10':'ESP32-S3-WROOM-1-N8R2','U9':'MAX98357A'}
for k,p in PK.items():
    if p.get('sym') in GS: g=GS[p['sym']]; PINS[k]={q['pinNumber']:(q['x'],q['y']) for q in g['pins']}; b=g['bodyBBox']; BOX[k]=(b['minX'],-b['maxY'],b['maxX'],-b['minY'])
BOX['L_33']=(-16.5,-4.5,16.5,7); BOX['FB']=(-17.4,-4.8,17.4,5)
PG=[]; C=WI=FL=TX=RC=NC=None; GN='GND'
def page(name,gnd='GND'):
    global C,WI,FL,TX,RC,NC,GN
    q=dict(name=name,C={},WI=[],FL=[],TX=[],RC=[],NC=[]); PG.append(q); C,WI,FL,TX,RC,NC=(q[k] for k in('C','WI','FL','TX','RC','NC')); GN=gnd
def ground(n):
    global GN; GN=n
def tf(x,y,rot,mir):
    if mir: x=-x
    c,s={0:(1,0),90:(0,1),180:(-1,0),270:(0,-1)}[rot%360]; return x*c-y*s,x*s+y*c
def comp(ref,x,y,rot=0,mir=False,name=None,lab='r'):
    """lab: 位号和数值写哪：r 右 l 左 t 上 b 下 ic 上下分开"""
    assert ref not in C,ref; k=BRD[ref]['key']; C[ref]=dict(ref=ref,key=k,x=x,y=y,rot=rot%360,mir=mir,name=name,lab=lab)
    for n in PINS[k]:
        if n not in BRD[ref]['nets']: NC.append((ref,n))
    return ref
def pin(ref,n): c=C[ref]; x,y=PINS[c['key']][str(n)]; u,v=tf(x,y,c['rot'],c['mir']); return (c['x']+u,c['y']+v)
def P_(p): return pin(*p.split('.')) if isinstance(p,str) else p
def wire(*pts,net=None,seg=0):
    """折线；点可以写 'U1.8'；('h',x) 横走到那一列，('v',y) 竖走到那一行。seg=网络名写在第几段"""
    o=[]
    for p in pts:
        if isinstance(p,tuple) and p[0]=='h': o.append((p[1],o[-1][1]))
        elif isinstance(p,tuple) and p[0]=='v': o.append((o[-1][0],p[1]))
        else: o.append(P_(p))
    for a,b in zip(o,o[1:]): assert a[0]==b[0] or a[1]==b[1],f'斜线 {pts} {a}->{b}'
    WI.append([o,net,seg]); return o
def gnd(p,rot=0): p=P_(p); FL.append(('g',GN,p[0],p[1],rot))
def pwr(net,p,rot=0): p=P_(p); FL.append(('p',net,p[0],p[1],rot))
def text(x,y,s,size=None): TX.append((x,y,s,size))
def box(x0,y0,x1,y1,title): RC.append((x0,y0,x1-x0,y1-y0)); text(x0+8,y1-22,title,14)
def two(ref,x,ytop,g=True,lab='r',up='1'):
    """竖着放两脚元件：up 那只脚朝上、在 ytop；另一脚接地"""
    L=abs(PINS[BRD[ref]['key']]['1'][0]); comp(ref,x,ytop-L,270 if up=='1' else 90,lab=lab); g and gnd(f'{ref}.{"2" if up=="1" else "1"}')
def tp(ref,x,y,side='u',lab='r'):
    dx,dy,rot={'r':(20,0,0),'l':(-20,0,180),'u':(0,20,90),'d':(0,-20,270)}[side]; comp(ref,x+dx,y+dy,rot,name={'TP1':'测 15V','TP2':'测 地','TP3':'测 5V','TP4':'测 3.3V'}[ref],lab=lab)
def lead(p,x,net): wire(p,('h',x),net=net)                                        # 引脚横着拉出一小段，写上网络名
def loop(ref,a,b,x,ytop,ybot,rot=0):
    """插座的两只固定脚（a 上 b 下）从右/左侧绕一圈接地"""
    wire(f'{ref}.{a}',('v',ytop),('h',x),('v',ybot),('h',pin(ref,b)[0]),f'{ref}.{b}'); gnd((x,ybot),rot)
# ############################################################ 第 1 页 供电
page('1 供电')
box(20,790,465,1150,'1  进线插头：15V 和 USB 数据（来自进线板）'); r=1070
comp('J2',130,985,0,True,lab='l')
wire('J2.1',('h',160),('v',1050),('h',115),'J2.10'); gnd((160,1050),90); wire('J2.8',('h',160),('v',915),('h',115),'J2.9'); gnd((115,915))
wire('J2.2',('h',190),('v',r),('h',285),('h',360),('h',425)); pwr('15V',(425,r)); wire('J2.7',('h',250)); pwr('15V',(250,960)); two('CE1',285,r); tp('TP1',360,r)
for n,t in(('3','SDA'),('4','USB_P'),('5','USB_N'),('6','SCL')): lead('J2.'+n,225,t)
tp('TP2',360,970); gnd((360,970)); text(35,845,'第一次通电：先用电脑的 USB 口（只有 5V）插进线口，量 5V 和 3.3V 正常，'); text(35,832,'再换快充头（15V）。SDA/SCL 用来读进线板上取电芯片谈到了多少伏。')
# ---- 降压
box(475,790,1345,1150,'2  板上降压：15V 变 5V（TPS56836，最大 8A）')
comp('U1',820,960,lab='ic'); pwr('15V',(495,r)); wire((495,r),('h',510),('h',555),('h',605),('h',655),('h',700),('h',755),('v',975),'U1.8')
two('C1',510,r); two('C2',555,r); two('C3',605,r); two('C4',655,r)
comp('R4',700,1050,270); comp('R5',700,930,270,lab='l'); wire('R4.2','R5.1'); gnd('R5.2'); wire('R5.1',('h',735),'U1.1',net='BK_EN',seg=0); two('C8',735,950,lab='l')
comp('R3',765,870,270); wire('U1.12',('h',765),'R3.1',net='BK_MODE',seg=1); gnd('R3.2')
comp('C6',820,1040,0,lab='t'); wire('U1.5',('h',765),('v',1040),'C6.1',net='BK_SS',seg=2); gnd('C6.2',90)
comp('C5',910,1040,0,lab='t'); wire('U1.7',('h',885),('v',1040),'C5.1',net='BOOT',seg=1); comp('L1',985,975,0,lab='t'); wire('U1.6',('h',940),'L1.1',net='SW'); wire('C5.2',('h',940),('v',975))
RX=1035; wire('L1.2',('h',RX),('h',RX+45),('h',1120),('h',1165),('h',1210),('h',1255),('h',1310))
comp('R1',RX,955,90); comp('R2',RX,915,270); gnd('R2.2'); wire('U1.2',('h',890),('v',935),'R2.1',net='BK_FB',seg=2); two('C7',RX+45,975,g=False,up='2'); wire('C7.1',('v',935),'R2.1')
wire('U1.3',('h',880),('v',920),('v',905)); wire('U1.9',('h',880)); gnd((880,905))
two('C9',1120,975); two('C10',1165,975); two('C11',1210,975); two('CE2',1255,975); pwr('5V',(1310,975)); wire((1310,975),(1310,935)); tp('TP3',1310,935,'d')
text(490,815,'启动门槛 4.1～4.4V：接电脑的 5V 口也能开机（降压几乎直通）。反馈电阻从 5V 整层取样。')
# ---- 3.3V
box(1355,790,1635,1150,'3  3.3V（主控、屏、麦克风）'); comp('U7',1460,1040,180,True,lab='b')
pwr('5V',(1375,1050)); wire((1375,1050),('h',1390),'U7.3'); two('C40',1390,1050,lab='l'); wire('U7.1',('h',1410),('v',1000)); gnd((1410,1000))
wire('U7.4',('h',1510),('h',1530),('h',1560),('h',1590),('h',1620)); wire('U7.2',('h',1405),('v',1085),('h',1510),('v',1040)); two('C41',1530,1040); pwr('3V3',(1620,1040)); tp('TP4',1560,1040)
comp('R28',1590,1010,270); wire('R28.1',(1590,1040)); comp('D3',1590,930,90,lab='l'); wire('R28.2','D3.2',net='LED_A'); gnd('D3.1')
# ---- C1
box(20,430,620,780,'4  C1 口：15V 限流开关和测电流（TPS259474L）'); comp('U2',310,620,0,True,lab='ic')
pwr('15V',(45,645)); comp('RS1',100,645,0,lab='t'); wire((45,645),'RS1.1'); wire('RS1.2',('h',160),'U2.5',net='C1_S',seg=1); two('C12',160,645,lab='l')
comp('R6',195,710,180,lab='t'); wire('U2.9',('h',225),('v',710),'R6.1',net='C1_ILM',seg=1); gnd('R6.2',270)
two('C15',200,570,lab='l'); wire('U2.10',('h',200),'C15.1',net='C1_TMR',seg=1); gnd('U2.8',270)
comp('J3',585,660,lab=(614,704,9)); wire('U2.6',('h',450),('h',500),'J3.1',net='C1P'); two('C13',450,665); two('D2',500,665)
wire('J3.2',('h',550),('v',620),('h',590),'J3.3'); wire('J3.4',('v',700),('h',610),('v',620),('h',590)); gnd((590,620))
wire('U2.2',('h',405),('v',615),(415,615)); wire('U2.4',(405,615)); gnd((415,615),90)
two('C14',425,585); wire('U2.7','C14.1',net='C1_DVDT')
wire('U2.1',('h',400),('v',515),(470,515),net='EN1',seg=2); two('R7',400,515)
# ---- C2、C3
def port(ox,u,ci,rp,en,sset,rs,s,p,co,title,xe):
    box(ox,430,ox+(495 if ox<1000 else 500),780,title); cx,cy=ox+190,640; comp(u,cx,cy,90,lab='ic')
    pwr('5V',(ox+30,630)); wire((ox+30,630),('h',ox+75),f'{u}.5'); two(ci,ox+75,630)
    wire((ox+45,715),('h',ox+110),('h',ox+140),('v',650),f'{u}.4',net=en); two(rp,ox+110,715)
    wire(f'{u}.3',('h',ox+235),('v',715),('h',ox+280),net=f'{p[:2]}_SET',seg=2); two(sset,ox+280,715); wire(f'{u}.2',('h',ox+250)); gnd((ox+250,640),90)
    comp(rs,ox+295,600,0,lab='t'); wire(f'{u}.1',('h',ox+235),('v',600),f'{rs}.1',net=s,seg=2); wire(f'{rs}.2',('h',ox+350),(ox+xe,600),net=p,seg=1); two(co,ox+350,600)
port(630,'U3','C16','R9','EN2','R8','RS2','C2_S','C2P','C17','5  C2 口：5V 限流开关和测电流（SY6280）',425)
port(1135,'U4','C18','R11','EN3','R10','RS3','C3_S','C3P','C19','6  C3 口：5V 限流开关和测电流（SY6280）',430)
comp('J4',1605,600,lab=(1628,698,9)); wire((1565,600),'J4.3'); wire('J4.2',('h',1575),('v',665),('h',1500),net='C2P',seg=2); wire('J4.1',('h',1585),('v',690),('h',1615),'J4.5'); gnd((1585,690),270); wire('J4.4',('h',1580),('v',545),('h',1615),'J4.6'); gnd((1580,545))
# ---- 测电流
box(20,20,430,420,'7  测电流（INA3221，三路）'); comp('U5',225,230,lab='ic')
wire('U5.1',('h',125),('v',265),('h',70),net='C3P',seg=2); wire('U5.2',('h',70),net='C3_S'); wire('U5.3',('h',60),('v',205)); gnd((60,205)); q=130
wire('U5.4',('h',110),('v',q)); wire((40,q),('h',55),('h',95),(110,q)); pwr('3V3',(40,q)); two('C22',55,q); two('C23',95,q)
wire('U5.17',('v',325),('h',135)); gnd((135,325)); wire('U5.16',('v',345)); pwr('3V3',(210,345)); wire('U5.15',('v',345),('h',290),net='C2_S',seg=1); wire('U5.14',('v',325),('h',290),net='C2P',seg=1)
wire('U5.12',('h',330),('v',265)); pwr('15V',(330,265)); wire('U5.11',('h',385),net='C1_S')
wire('U5.5',('v',145),('h',185),('v',135)); gnd((185,135)); wire('U5.7',('v',105),('h',345),net='SDA',seg=1); wire('U5.6',('v',75),('h',385),net='SCL',seg=1)
two('R16',345,145,g=False); wire('R16.1',('v',155),(365,155)); two('R17',385,115,g=False); wire('R17.1',('v',155),(365,155)); pwr('3V3',(365,155))
# ---- 月亮
box(440,20,920,420,'8  月亮：限流供电、调光、雷达数据（6 芯软排线）'); comp('U6',565,330,90,lab='ic')
pwr('5V',(460,320)); wire((460,320),('h',480),('h',515),'U6.5'); wire('U6.4',('h',515),('v',320)); two('C20',480,320)
wire('U6.3',('h',610),('v',375),('h',670),net='M_SET',seg=2); two('R12',670,375); wire('U6.2',('h',625)); gnd((625,330),90)
wire('U6.1',('h',610),('v',285),('h',690),('h',780),net='5V_MOON',seg=2); two('C21',690,285)
comp('J1',870,180,lab=(862,252,6)); wire((780,285),('v',215),('h',825),('v',195),'J1.2'); wire('J1.5',('h',825),('v',130),('h',760),net='5V_MOON',seg=2)
wire('J1.1',('h',840),('v',245),(875,245)); wire('J1.8',(875,245),(905,245)); gnd((905,245)); wire('J1.6',('h',840),('v',115),(875,115)); wire('J1.7',(875,115)); gnd((875,115))
comp('R13',685,185,180,lab='t'); wire('R13.2',('h',600),net='LPWM'); wire('R13.1','J1.3',net='LPWM_M'); comp('R15',685,95,180,lab='t'); wire('R15.2',('h',600),net='RTX'); wire('J1.4',('h',745),('v',95),'R15.1',net='RTX_M',seg=0)
box(930,205,1635,420,'9  说明')
for i,t in enumerate(('15V 只走三处：C1 口、电机、降压；降压出来的 5V 给 C2、C3、月亮、功放和 3.3V。','C1 限流约 2.2A，C2、C3 各约 2A，月亮约 1.3A：哪一路短路就只断哪一路，主控不掉电。','','月亮那根 6 芯软排线两头装反，只会把第 3、4 芯（调光、雷达数据）对调：','不会烧坏，在程序里把两个引脚换过来就好。','','两头带插头的 8 芯线、4 芯线装反也不短路：15V 对 15V、地对地。')): t and text(945,370-16*i,t)
# ############################################################ 第 2 页 主控和外设
page('2 主控和外设')
box(20,560,690,1150,'1  主控 ESP32-S3-WROOM-1-N8R2：直接焊在主板上'); comp('U10',440,900,lab=(0,0,0,360,1047,3,392,1047,3))
wire('U10.1',('h',335),('v',1070),('h',540),('v',960),'U10.41'); wire((540,960),('v',940),'U10.40'); gnd((540,1070),90)
wire('U10.2',('h',300),('v',1060),('h',250),('h',205),('h',160)); pwr('3V3',(160,1060)); two('C42',250,1060); two('C43',205,1060,lab='l')
wire('U10.3',('h',250),('h',200),('h',140),net='ESP_EN',seg=0); two('C44',250,920); comp('SW1',200,890,270,lab='l'); gnd('SW1.2'); comp('R23',140,940,90); pwr('3V3','R23.2')
for n,t in((4,'MIC_SCK'),(5,'MIC_WS'),(6,'MIC_SD'),(7,'I2S_BCLK'),(8,'M_EN'),(9,'RTX'),(10,'M_IN2'),(11,'M_IN1'),(12,'I2S_LRC'),(13,'IO19'),(14,'IO20')): lead(f'U10.{n}',285,t)
for n,t in((39,'TH1'),(38,'TH2'),(35,'SDA'),(34,'SCL'),(33,'EN1'),(32,'EN3'),(31,'EN2')): lead(f'U10.{n}',585,t)
wire('U10.27',('h',620),net='BOOT0'); comp('SW2',620,780,270); gnd('SW2.2')
for i,(n,t) in enumerate(((17,'I2S_DIN'),(18,'M_IN3'),(19,'M_FLT'),(20,'SDA_A'),(21,'SCL_A'))): wire(f'U10.{n}',('v',740-15*i),('h',320),net=t,seg=1)
for i,(n,t) in enumerate(((24,'LPWM'),(23,'IO21'))): wire(f'U10.{n}',('v',740-15*i),('h',540),net=t,seg=1)
for r,y,a,c in(('R24',760,'IO19','USB_N'),('R25',720,'IO20','USB_P')): comp(r,150,y,180,lab='t'); wire(f'{r}.1',('h',225),net=a); wire(f'{r}.2',('h',75),net=c)
text(35,655,'USB 数据线去进线插口：盖着壳子也能从后面的 Type-C 口烧录。'); text(35,640,'引脚分配跟第二版的样机图一样。'); text(35,625,'模组是 8MB Flash、2MB PSRAM，和手上那块实测的容量一致。')
# ---- 测温
box(700,880,1230,1150,'2  测温（热敏电阻，10k 分压）'); T=1040
def th(x,Rr,Cc,net): wire((x-65,T),(x,T),(x+45,T),net=net); comp(Rr,x,T+20,270); pwr('3V3',f'{Rr}.1'); two(Cc,x+45,T)
th(795,'R18','C24','TH1'); comp('J6',930,1035,lab=(945,1080,6)); wire((840,T),'J6.1'); wire('J6.2',('h',895),('v',990),('h',945),'J6.3'); wire('J6.4',('v',1075),('h',965),('v',990),('h',945)); gnd((945,990))
th(1075,'R19','C25','TH2'); two('RT1',1180,T); wire((1120,T),'RT1.1'); text(730,915,'测温头 1：插头引出，贴在 C1 快充板旁边'); text(1010,915,'测温头 2：在板上，挨着降压芯片')
# ---- 功放
box(700,550,1230,870,'3  功放（MAX98357A）：直接焊在主板上'); comp('U9',930,740,lab='ic')
wire('U9.1',('h',850),('v',795),('h',775),net='I2S_DIN',seg=2); wire('U9.3',('h',830)); gnd((830,755),270)
wire('U9.4',('h',850),('v',730),(795,730),net='AMP_SD',seg=2); comp('R22',775,730,180,lab='t'); wire('R22.2',('h',710),net='IO21')
wire('U9.8',('h',850),('v',690),('h',815),('h',775),(735,690)); wire('U9.7',('h',850),('v',705)); two('C37',815,690); two('C36',775,690,lab='l'); pwr('5V',(735,690)); gnd('U9.17')
wire('U9.16',('h',1005),('v',795),('h',1085),net='I2S_BCLK',seg=2); wire('U9.15',('h',1015)); gnd((1015,765),90); wire('U9.14',('h',1005),('v',740),('h',1085),net='I2S_LRC',seg=2)
wire('U9.11',('h',1030)); gnd((1030,725),90); comp('FB2',1085,695,0,lab='t'); comp('FB1',1085,625,0,lab='t'); wire('U9.10',('h',1015),('v',695),'FB2.1',net='AMP-',seg=2); wire('U9.9',('h',1005),('v',625),'FB1.1',net='AMP+',seg=2)
comp('J5',1200,650,180,True,lab=(1216,695,9)); wire('FB1.2',('h',1130),('h',1170),('v',645),'J5.1',net='SPK+',seg=1); wire('FB2.2',('h',1150),('h',1170),('v',655),'J5.2',net='SPK-',seg=0); two('C38',1130,625,lab='l'); two('C39',1150,695,lab='l')
wire('J5.3',('v',690),('h',1225),('v',605),('h',1210),'J5.4'); gnd((1210,605))
text(712,825,'增益脚悬空＝9dB；IO21 拉高才出声，复位时自动静音。')
# ---- 插座
def mx4(j,x,y,sc,sd,x3,xc,xd):
    comp(j,x,y,lab=(x+8,y+65,6)); wire(f'{j}.1',('h',x-35),('v',y+60),('h',x+10)); loop(j,6,5,x+45,y+60,y-45); wire(f'{j}.2',('h',x3)); pwr('3V3',(x3,y+10)); lead(f'{j}.3',xc,sc); lead(f'{j}.4',xd,sd)
box(1240,920,1635,1150,'4  屏插座（0.91 寸，I2C）'); mx4('J9',1530,1035,'SCL','SDA',1390,1430,1430); text(1255,940,'屏、INA3221、进线板的取电芯片共用这组 I2C。')
box(1240,660,1635,910,'5  编码器插座（单独一组 I2C）'); mx4('J8',1530,800,'SCL_A','SDA_A',1435,1360,1300); comp('R26',1360,820,270); pwr('3V3','R26.1'); comp('R27',1300,810,270); pwr('3V3','R27.1')
text(1255,692,'屏和编码器的插头一样、线序也一样：'); text(1255,679,'插反了不会坏，只是读不到，对调即可。')
box(1240,400,1635,650,'6  麦克风插座（数字麦克风，I2S）'); comp('J10',1530,530,lab=(1538,595,6)); wire('J10.1',('h',1405)); pwr('3V3',(1405,550)); wire('J10.2',('h',1380)); gnd((1380,540))
for n,t in((3,'MIC_SCK'),(4,'MIC_WS'),(5,'MIC_SD')): lead(f'J10.{n}',1430,t)
loop('J10',7,6,1575,590,480); text(1255,420,'麦克风小板上的 L/R 脚在小板那头接地。')
# ---- 电机
box(20,20,690,550,'7  电机驱动（MS8313，三相）：直接焊在主板上'); comp('U8',380,290,lab='b')
comp('F2',110,480,180,lab='t'); pwr('15V',(55,480)); wire((55,480),'F2.2'); wire('F2.1',('h',170),('h',225),('h',285),(330,480)); pwr('VM',(330,480)); two('C30',170,480); two('C31',225,480); two('C34',285,480)
comp('C33',215,360,270,lab='l'); wire('U8.1',('h',285),('v',375),'C33.1',net='CP1',seg=2); wire('U8.2','C33.2',net='CP2')
comp('C32',165,315,270,lab='l'); wire('U8.3','C32.1',net='VCP'); wire('U8.4',('h',215),('v',295),'C32.2'); wire('C32.2',('h',115)); pwr('VM',(115,295))
for n,t in((5,'OUT1'),(8,'OUT2'),(9,'OUT3')): lead(f'U8.{n}',240,t)
wire('U8.6',('h',300),('v',300)); wire('U8.7',('h',300),('v',300)); gnd((300,300),270)
wire('U8.11',('h',200)); pwr('VM',(200,255)); wire('U8.10',('h',290),('v',245),'U8.12'); wire((290,245),('v',235),'U8.13'); wire((290,235),('v',225),'U8.14'); wire((290,225),('v',205)); gnd((290,205))
comp('J7',90,190,0,True,lab=(90,240,6))
for n,t in((1,'OUT1'),(2,'OUT2'),(3,'OUT3')): lead(f'J7.{n}',170,t)
loop('J7',4,5,55,235,145)
wire('U8.28',('h',465),('v',400),('h',380),'U8.29'); gnd((465,400),90)
for n,t in((27,'M_IN1'),(25,'M_IN2'),(24,'M_EN'),(23,'M_IN3'),(22,'M_EN')): lead(f'U8.{n}',540,t)
wire('U8.26',('h',640),net='M_EN'); two('R20',640,335); gnd('U8.20',90)
wire('U8.18',('h',570),net='M_FLT'); comp('R21',570,275,270); pwr('3V3','R21.1'); wire('U8.17',('h',470),('v',235)); wire('U8.16',('h',600)); pwr('3V3',(600,235))
wire('U8.15',('h',520),net='V3P3'); comp('C35',520,205,180); gnd('C35.2')
text(35,60,'三个使能脚并在一起，由 IO15 控制；程序没跑起来时 R20 拉低，电机不通电。'); text(35,47,'F2 是 0.35A 自恢复保险：电机卡住或短路时先断它。')
# ############################################################ 第 3 页 三块小板
page('3 三块小板','GND_I')
def usbc(ref,x,y,V,lab='ic'):
    """Type-C 座：引脚朝右；地和外壳脚绕左边一圈"""
    comp(ref,x,y,0,True,lab='b'); X=x+35; L=x-50
    wire(f'{ref}.A1B12',('h',X+10),('v',y+80),('h',L),('v',y-25)); wire(f'{ref}.4',('h',L)); 
    for i,n in enumerate((3,2,1)): wire((L,y-25-10*i),('v',y-35-10*i),f'{ref}.{n}')
    wire((L,y-55),('v',y-75)); wire(f'{ref}.B1A12',('h',X+10),('v',y-75),('h',L)); gnd((L,y-75))
box(20,745,1635,1150,'1  进线板：Type-C 进线口、保险丝、防浪涌、PD 取电芯片（向充电头要 15V）'); usbc('J101',110,930,'VBUS'); r=1070
wire('J101.A4B9',('h',165),('v',r),('h',225),net='VBUS',seg=2); comp('F101',245,r,0,lab='t'); wire('J101.B4A9',('h',225),net='VBUS')
for n,t in(('A5','I_CC1'),('B7','I_DN'),('A6','I_DP'),('A7','I_DN'),('B6','I_DP'),('B5','I_CC2')): lead('J101.'+n,225,t)
wire('F101.2',('h',335),('h',420),('h',575)); two('D101',335,r); pwr('15V_I',(420,r)); comp('R101',595,r,0,lab='t')
comp('U102',420,890,lab='ic')
for n,t in((1,'I_DP'),(3,'I_DN')): lead(f'U102.{n}',300,t)
for n,t in((6,'I_DP'),(4,'I_DN')): lead(f'U102.{n}',540,t)
gnd('U102.2',270); text(300,800,'USB 数据线的防静电管')
comp('U101',770,930,lab=(0,0,0,740,962,3,768,962,3)); wire('R101.2',('h',690),('v',950),'U101.1',net='PD_VIN',seg=0); wire((690,r),('h',735)); two('C101',735,r)
for n,t in((4,'I_CC1'),(5,'I_CC2')): lead(f'U101.{n}',655,t)
gnd('U101.11'); wire('U101.9',('h',940),net='PD_ISET'); two('R103',940,940); wire('U101.8',('h',870),net='PD_VSET'); two('R102',870,930)
wire('U101.7',('h',835),('v',860),('h',905),net='I_SCL',seg=2); wire('U101.6',('h',820),('v',840),('h',905),net='I_SDA',seg=2)
text(655,765,'R102 定电压（14k＝15V），R103 定电流（22k＝3A）；主控还能通过 I2C 读谈到的电压。')
comp('J102',1330,940,lab=(1420,1020,9))
wire('J102.1',('h',1305),('v',1015),('h',1345)); wire('J102.10',(1345,1015)); wire((1345,1015),('h',1420),('v',865),('h',1345),'J102.9'); wire('J102.8',('h',1305),('v',865),('h',1345)); gnd((1420,865))
wire('J102.2',('h',1200)); pwr('15V_I',(1200,965)); wire('J102.7',('h',1160)); pwr('15V_I',(1160,915))
for n,t in((3,'I_SDA'),(4,'I_DP'),(5,'I_DN'),(6,'I_SCL')): lead(f'J102.{n}',1235,t)
text(1160,790,'一根 8 芯成品插头线到主板 J2：两根 15V、两根地、USB 数据和 I2C。'); text(1160,776,'线两头装反也不会短路：15V 对 15V、地对地，只是信号对调。')
# ---- 前插口板
ground('GND_F'); box(20,455,1150,735,'2  前插口板：C2、C3 两个 5V 口')
def out(ref,ox,c,ra,rb,cc):
    V=c+'P_F'; y=560; r=680; usbc(ref,ox+90,y,V); X=ox+125
    wire(f'{ref}.A4B9',('h',X+30),('v',r),('h',ox+240),('h',ox+300),('h',ox+365),(ox+425,r),net=V,seg=5); two(cc,ox+365,r)
    comp(ra,ox+240,y+45,90); wire(f'{ref}.A5',('h',ox+240),net=c+'_CC1'); wire(f'{ra}.2',(ox+240,r))
    comp(rb,ox+300,y-15,90); wire(f'{ref}.B5',('h',ox+300),net=c+'_CC2'); wire(f'{rb}.2',(ox+300,r))
    wire(f'{ref}.B7',('h',X+15),('v',y+5),('v',y-5),('v',y-15),f'{ref}.B6'); wire(f'{ref}.A6',('h',X+15),('h',ox+215),net=c+'_D',seg=1); wire(f'{ref}.A7',('h',X+15)); wire(f'{ref}.B4A9',('h',ox+215),net=V)
out('J201',30,'C2','R201','R202','C201'); out('J202',490,'C3','R203','R204','C202')
comp('J203',1060,560,lab=(1070,632,6)); lead('J203.2',965,'C2P_F'); lead('J203.3',965,'C3P_F'); wire('J203.1',('h',1035),('v',625),('h',1070)); wire('J203.4',('h',1035),('v',505),('h',1070)); loop('J203',5,6,1105,625,505)
text(735,470,'两个 22k 告诉对方“最多 1.5A”；D+、D- 短在一起，老设备也能充。')
# ---- 月亮板
ground('GND_M'); box(20,20,930,445,'3  月亮板：调光管、储能电容、雷达和灯的插头'); d=145
comp('J301',110,165+d,0,True,lab=(110,232+d,6)); wire('J301.1',('h',145),('v',225+d),('h',105),'J301.8'); gnd((145,225+d),90); wire('J301.6',('h',145),('v',105+d),('h',105),'J301.7'); gnd((105,105+d))
for n,t in((2,'5V_M'),(3,'LPWM_R'),(4,'RTX_R'),(5,'5V_M')): lead(f'J301.{n}',220,t)
pwr('5V_M',(275,200+d)); two('C301',275,195+d); wire((275,200+d),(275,195+d))
comp('R301',410,170+d,0,lab='t'); lead('R301.1',340,'LPWM_R'); wire('R301.2',('h',465),('h',500),net='LED_G',seg=0); two('R302',465,170+d,lab='l'); comp('Q301',520,170+d); gnd('Q301.2'); wire('Q301.3',('v',215+d),('h',610),net='LED-',seg=1)
comp('J302',790,160+d,lab=(800,212+d,6)); wire('J302.1',('h',735)); pwr('5V_M',(735,170+d)); wire('J302.4',('h',755),('v',105+d),('h',800)); wire('J302.2',('h',755),('v',140+d)); loop('J302',6,5,830,205+d,105+d)
comp('R303',670,150+d,180,lab='t'); wire('R303.1','J302.3',net='RTX_S'); lead('R303.2',590,'RTX_R')
for i,x in enumerate((130,340,550,760)):
    j=f'J30{3+i}'; y=130; comp(j,x,y,lab=(x+10,y+41,6)); wire(f'{j}.1',('h',x-35)); pwr('5V_M',(x-35,y+5)); lead(f'{j}.2',x-75,'LED-'); loop(j,4,3,x+35,y+35,y-35)
text(35,45,'灯带分四段，每段一根两芯插头线；雷达的 TX0 经 R303 和主板 R15 两道串联电阻回到 IO16。')
box(1160,205,1635,735,'4  怎么下单')
for i,t in enumerate(('四块板拼成一张四层板一起做，收到后沿邮票孔掰开。','零件都在一面，由工厂贴好；不用自己焊任何贴片。','','板子之间只用成品插头线：','  进线板 → 主板：PH2.0 8 芯，两头带插头','  主板 → 前插口板：XH2.54 4 芯，两头带插头','  主板 → 月亮板：1.0mm 6 芯软排线','','三块小板的位号用百位数字区分：','  1xx 进线板，2xx 前插口板，3xx 月亮板')): t and text(1175,680-18*i,t)

# ============================================================ 网络符号直接压在脚上时，垫一小段线
def stubs(q):
    pp={pin(r,n) for r in q['C'] for n in PINS[q['C'][r]['key']]}
    for i,(t,net,x,y,rot) in enumerate(q['FL']):
        if (x,y) in pp:
            dx,dy={('g',0):(0,-5),('g',90):(5,0),('g',180):(0,5),('g',270):(-5,0),('p',0):(0,5)}[(t,rot)]; q['FL'][i]=(t,net,x+dx,y+dy,rot); q['WI'].append([[(x,y),(x+dx,y+dy)],None,0])
def use(q):
    global C,WI,FL,TX,RC,NC
    C,WI,FL,TX,RC,NC=(q[k] for k in('C','WI','FL','TX','RC','NC'))
for q in PG: use(q); stubs(q)
# ------------------------------------------------------------------ 本地核对
def split_all():
    """把 T 形相接处的线段拆开（软件要求接点必须是线段端点），返回每根线拆好的点列"""
    ends=set()
    for o,_,_ in WI: ends|=set(o)
    for ref in C:
        for n in PINS[C[ref]['key']]: ends.add(pin(ref,n))
    for f in FL: ends.add((f[2],f[3]))
    out=[]
    for o,net,sg in WI:
        r=[o[0]]; mp=[]
        for i,(a,b) in enumerate(zip(o,o[1:])):
            on=[p for p in ends if p!=a and p!=b and (a[0]==b[0]==p[0] and min(a[1],b[1])<p[1]<max(a[1],b[1]) or a[1]==b[1]==p[1] and min(a[0],b[0])<p[0]<max(a[0],b[0]))]
            on.sort(key=lambda p:abs(p[0]-a[0])+abs(p[1]-a[1])); st=len(r)-1; r+=on+[b]; mp.append((st,len(on)))
        out.append((r,net,mp[sg] if net else None))
    return out
def bbox(ref):
    c=C[ref]; x0,y0,x1,y1=BOX[c['key']]; q=[tf(x,y,c['rot'],c['mir']) for x in(x0,x1) for y in(y0,y1)]
    return min(u for u,_ in q)+c['x'],min(v for _,v in q)+c['y'],max(u for u,_ in q)+c['x'],max(v for _,v in q)+c['y']
def check():
    W=split_all(); par={}; off=[(r,c['x'],c['y']) for r,c in C.items() if c['x']%5 or c['y']%5]+[(t,x,y) for t,_,x,y,_ in FL if x%5 or y%5]+[p for o,_,_ in WI for p in o if p[0]%5 or p[1]%5]; assert not off,off
    def f(a):
        par.setdefault(a,a)
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for r,_,_ in W:
        for a,b in zip(r,r[1:]): par[f(a)]=f(b)
    pins={}; bad=[]
    for ref in C:
        for n in PINS[C[ref]['key']]: pins.setdefault(f(pin(ref,n)),[]).append((ref,n))
    names={}
    for r,net,_ in W:
        if net: names.setdefault(f(r[0]),set()).add(net)
    for t,net,x,y,_ in FL: names.setdefault(f((x,y)),set()).add(net)
    want={(r,n):net for r in C for n,net in BRD[r]['nets'].items()}; ncs=set(NC)
    for g,L in pins.items():
        if any(k in ncs for k in L):
            if len(L)>1 or names.get(g): bad.append(f'空脚接上了东西 {L} {names.get(g)}')
            continue
        nets={want[k] for k in L if k in want}; nm=names.get(g,set())
        if len(nets)!=1: bad.append(f'一组线上有几个网络 {L} {nets}')
        if nm-nets: bad.append(f'网络名不对 {L} 图上 {nm} 应为 {nets}')
        if not nm: bad.append(f'没写网络名 {L} {nets}')
    for g,nm in names.items():
        if g not in pins: bad.append(f'一段线没有接到脚 {g} {nm}')
    seg=[]
    for r,net,_ in W:
        for a,b in zip(r,r[1:]):
            seg.append((min(a,b),max(a,b)))
            if a==b: bad.append(f'零长度线 {a}')
            for ref in C:
                X0,Y0,X1,Y1=bbox(ref)
                if max(a[0],b[0])>X0+.6 and min(a[0],b[0])<X1-.6 and max(a[1],b[1])>Y0+.6 and min(a[1],b[1])<Y1-.6: bad.append(f'线压过 {ref} 的身体 {a}->{b} {net}')
    for s in set(seg):
        if seg.count(s)>1: bad.append(f'两段线重叠 {s}')
    bb=[(r,*bbox(r)) for r in C]
    for i,a in enumerate(bb):
        for b in bb[i+1:]:
            if a[1]<b[3]-1 and b[1]<a[3]-1 and a[2]<b[4]-1 and b[2]<a[4]-1: bad.append(f'元件叠在一起 {a[0]} {b[0]}')
    for a,b,w,h in RC:
        if a+w>935 and b<195: bad.append(f'方框压到标题栏 {(a,b,w,h)}')
    for r,x0,y0,x1,y1 in bb:
        if x1>935 and y0<195: bad.append(f'{r} 压到标题栏')
        if not any(x0>=a-1 and y0>=b-1 and x1<=a+w+1 and y1<=b+h+1 for a,b,w,h in RC): bad.append(f'{r} 不在任何方框里')
    return W,sorted(set(bad))
def ops():
    W,bad=check(); assert not bad,bad; A=[]
    for ref,c in C.items():
        o=dict(t='c',ref=ref,name=OWN.get(c['key']) or PK[c['key']]['name'],own=c['key'] in OWN,x=c['x'],y=c['y'],rot=c['rot'],mir=c['mir'])
        if c['name']: o['prop']={'Name':c['name']}
        A.append(o)
    for t,net,x,y,rot in FL: A.append(dict(t=t,net=net,x=x,y=y,rot=rot))
    par={}
    def f(k):
        par.setdefault(k,k)
        while par[k]!=k: k=par[k]
        return k
    for r,_,_ in W:
        for p,q in zip(r,r[1:]): par[f(p)]=f(q)
    G={}
    for w in W: G.setdefault(f(w[0][0]),[]).append(w)
    for ws in G.values():
        lab=next((w for w in ws if w[1]),None); L=[]
        for r,net,mp in ws:
            if lab is not None and r is lab[0]:   # 网络名写在第一段中点 → 把要写名字的那一段排在最前面
                st,n=mp; k=max(range(st,st+n+1),key=lambda i:abs(r[i+1][0]-r[i][0])+abs(r[i+1][1]-r[i][1])); L=[r[k:k+2]]+L+([r[:k+1]] if k else [])+([r[k+1:]] if k+2<len(r) else [])
            else: L.append(r)
        A.append(dict(t='w',line=[[v for p in q for v in p] for q in L],**({'net':lab[1]} if lab else {})))
    for x,y,w,h in RC: A.append(dict(t='r',x=x,y=y,w=w,h=h))
    for ref,n in NC: A.append(dict(t='nc',ref=ref,pin=n))
    return A
def label(ref,pid):
    c=C[ref]; X0,Y0,X1,Y1=bbox(ref); x,y=(X0+X1)/2,(Y0+Y1)/2
    if isinstance(c['lab'],tuple):
        q=c['lab']; d,n=((q[3],q[4],q[5]),(q[6],q[7],q[8])) if len(q)>3 else ((q[0],q[1]+9,q[2]),(q[0],q[1],q[2]))
    else: d,n={'r':((X1+4,y+1,3),(X1+4,y-8,3)),'l':((X0-4,y+1,9),(X0-4,y-8,9)),'t':((x,Y1+11,6),(x,Y1+2,6)),'b':((x,Y0-9,6),(x,Y0-18,6)),'ic':((X0,Y1+2,3),(X0,Y0-10,3)),'j':((X1+6,y+12,3),(X1+6,y+3,3))}[c['lab']]
    return dict(id=pid,ref=ref,val='={Value}' if c['key'] in('C_10U50','R_100') else None,des=d,name=n,txt=c['name'] if c['key'] in OWN else ALT.get(ref),hide=c['key'] in OWN or ref in ALT)
if __name__=='__main__':
    nb=0; seen=[]
    for q in PG:
        use(q); W,bad=check(); seen+=list(C); nb+=len(bad); print(q['name'],'元件',len(C),'线',len(W),'网络符号',len(FL),'空脚',len(NC)); [print('   ',b) for b in bad[:40]]
    miss=sorted(set(BRD)-set(seen)); dup=sorted({r for r in seen if seen.count(r)>1}); print('没画的',miss,'画重的',dup,'共',len(seen),'/',len(BRD)); print('本地核对：全部对得上' if not nb and not miss and not dup else f'还有 {nb} 处')
    if len(sys.argv)>1 and sys.argv[1]=='draw':
        assert not nb and not miss and not dup
        import run_js as J,pgids,time; M=json.load(open(H+'/made.json')); IDS={}
        for q in PG:
            if len(sys.argv)>2 and sys.argv[2] not in q['name']: continue
            use(q); n=q['name']; o=pgids.page(n); fr=M['frame'][n]; A=ops()
            v=J.run('sch_apply.js',{'pid':J.PID,'sch':'主板原理图','page':n,'clear':{'comp':[c[0] for c in o['comp']],'flag':[c[0] for c in o['flag'] if c[0]!=fr],'wire':o['wire'],'text':o['text'],'rect':o['rect']},'add':A},180)
            json.dump(v,open(f"{H}/sch_ids_{n[0]}.json",'w')); print(n,'画了',v['n'],'步，',v['ms'],'ms；出错',v['bad'],v['save']); time.sleep(1.2)
            L=[label(r,v['ids'][r]) for r in C]
            v=J.run('sch_style.js',{'doc':M['pg'][n],'comps':L,'texts':[dict(x=x,y=y,s=s,z=z,b=bool(z)) for x,y,s,z in TX]+[dict(x=l['name'][0],y=l['name'][1],a=l['name'][2],s=l['txt'],c='#0000ff' if l['ref'] in ALT else '#1a1a8c') for l in L if l['hide']]},180); print('  摆字',v); time.sleep(.6)
