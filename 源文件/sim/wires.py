"""总接线表：每一根线的两端、线规、颜色、正常电流和峰值。唯一数据源——走线、电路仿真、网页、打印的接线表都读这里。
组: P15=15V 供电  P5=5V 供电  AUD=声音  MIC=麦克风  MOT=电机  ENC=编码器  RAD=雷达  LED=灯  CTL=控制  I2C=总线  NTC=测温"""
AWG={18:(.823,2.3),20:(.518,1.8),22:(.326,1.35),24:(.205,1.2),26:(.129,1.0),28:(.081,.85),30:(.051,.70)}      # 截面 mm², 含皮外径 mm（铁氟龙/薄皮硅胶线）
RHO=0.0178                                                                                                           # Ω·mm²/m
C=dict(r='#d7263d',k='#1b1b1f',o='#ff7a1a',y='#ffd400',g='#17b35a',b='#2b8cff',v='#9b5de5',w='#f2f2f2',c='#19d3e6',p='#ff5fa2',n='#8a5a33',l='#b7e34b')
W=[]
def w(a,b,g,awg,col,sig,i,pk=None,note=''): W.append(dict(id=len(W)+1,a=a,b=b,g=g,awg=awg,col=C[col],sig=sig,i=i,pk=pk if pk is not None else i,note=note))
# ---- 15 V
w('pdin.V+','psb.VIN','P15',22,'r','15V 总进线',1.35,3.0); w('pdin.G','psb.VIG','P15',22,'k','总地',1.35,3.0)
w('psb.C1P','pd1.IN+','P15',22,'r','C1 口供电',1.45,1.6,'分电板先测电流再送出，主控可以关断'); w('psb.C1G','pd1.IN-','P15',22,'k','地',1.45,1.6)
w('psb.C3O','c3.VBUS','P5',22,'o','C3 口 5V',.5,1.5,'给耳机等小件，声明 1.5A'); w('psb.C3OG','c3.GND','P5',22,'k','地',.5,1.5)
w('psb.B5P','bk5.VIN','P15',22,'r','5V 降压进线',.55,1.7); w('psb.B5G','bk5.GND','P15',22,'k','地',.55,1.7)
w('psb.VM','foc.VM','P15',24,'r','电机供电',.12,.6,'经过 0.35A 自恢复保险'); w('psb.VMG','foc.GNDP','P15',24,'k','地',.12,.6)
# ---- 5 V
w('bk5.VOUT','psb.5VI','P5',20,'o','5V 总线',1.4,4.6); w('bk5.GNDo','psb.5VIG','P5',20,'k','地',1.4,4.6)
w('psb.E5','esp.5Vin','P5',22,'o','主控 5V',.12,.40); w('psb.EG','esp.GND','P5',22,'k','地',.12,.40)
w('psb.A5','amp.VIN','P5',22,'o','功放 5V',.12,1.25); w('psb.AG','amp.GND','P5',22,'k','地',.12,1.25)
w('psb.C2O','c2.VBUS','P5',22,'o','C2 口 5V',1.0,1.5,'给手表/耳机，声明 1.5A'); w('psb.C2OG','c2.GND','P5',22,'k','地',1.0,1.5)
# ---- 声音
w('esp.7','amp.BCLK','AUD',28,'y','I²S 位时钟',.001); w('esp.8','amp.LRC','AUD',28,'g','I²S 左右',.001); w('esp.9','amp.DIN','AUD',28,'b','I²S 数据',.001)
w('amp.OUT+','spk.+','AUD',24,'v','喇叭 +',.25,.8,'两根拧成一对'); w('amp.OUT-','spk.-','AUD',24,'w','喇叭 -',.25,.8)
# ---- 麦克风
w('esp.3V3','mic.VDD','MIC',28,'p','3.3V',.001); w('esp.GNDr3','mic.GND','MIC',28,'k','地',.001); w('mic.L/R','mic.GND','MIC',28,'k','左声道选择（接地）',.0,.0,'板上短接')
w('esp.4','mic.SCK','MIC',28,'y','I²S 位时钟',.001); w('esp.5','mic.WS','MIC',28,'g','I²S 左右',.001); w('esp.6','mic.SD','MIC',28,'b','I²S 数据',.001)
# ---- 电机
w('mots.U','foc.U','MOT',24,'y','电机 U 相',.12,.5); w('mots.V','foc.V','MOT',24,'g','电机 V 相',.12,.5); w('mots.W','foc.W','MOT',24,'b','电机 W 相',.12,.5)
w('esp.18','foc.IN1','MOT',28,'y','PWM U',.001); w('esp.17','foc.IN2','MOT',28,'g','PWM V',.001); w('esp.10','foc.IN3','MOT',28,'b','PWM W',.001,None,'从 16 号脚挪开：16 是雷达')
w('esp.15','foc.EN','MOT',28,'w','使能',.001,None,'板上 10k 拉低：没跑程序时电机不通电'); w('foc.nFT','esp.11','MOT',28,'p','故障回报',.001); w('esp.GNDr2','foc.GND2','MOT',28,'k','信号地',.002)
# ---- 编码器（独占一路 I²C）
w('esp.3V3','enc.VCC','ENC',28,'p','3.3V',.007); w('esp.GND','enc.GND','ENC',28,'k','地',.007); w('esp.12','enc.SDA','ENC',28,'b','I²C-A 数据',.001); w('esp.13','enc.SCL','ENC',28,'y','I²C-A 时钟',.001)
# ---- 雷达、灯
w('psb.RTX','esp.16','RAD',28,'c','雷达数据 → 主控',.001,None,'保留你现有的 16 号脚'); w('esp.47','psb.LPWM','LED',28,'l','灯调光',.001)
# ---- 控制和测温
w('esp.40','psb.EN1','CTL',28,'g','C1 开关',.001); w('esp.39','psb.EN3','CTL',28,'g','C3 开关',.001); w('esp.38','psb.EN2','CTL',28,'g','C2 开关',.001)
w('esp.42','psb.SDA','I2C',28,'b','I²C-B 数据',.001); w('esp.41','psb.SCL','I2C',28,'y','I²C-B 时钟',.001); w('esp.3V3b','psb.3V3','I2C',26,'p','3.3V',.03)
w('psb.TH1','esp.1','NTC',28,'n','充电区温度',.0001); w('psb.TH2','esp.2','NTC',28,'n','5V 降压板温度',.0001); w('ntc.a','psb.NT1','NTC',30,'n','测温头',.0001); w('ntc.b','psb.NT1G','NTC',30,'k','测温头地',.0001)
w('ntcb.a','psb.NT2','NTC',30,'n','降压板测温头',.0001); w('ntcb.b','psb.NT2G','NTC',30,'k','测温头地',.0001)
# ---- 屏
w('psb.O3','oled.VCC','I2C',28,'p','屏 3.3V',.013,.026); w('psb.OG','oled.GND','I2C',28,'k','地',.013,.026); w('psb.OSCL','oled.SCL','I2C',28,'y','I²C-B 时钟',.001); w('psb.OSDA','oled.SDA','I2C',28,'b','I²C-B 数据',.001)
# ---- 取电板 I²C
w('pdin.SCL','psb.HSCL','I2C',28,'y','I²C-B 时钟',.001); w('pdin.SDA','psb.HSDA','I2C',28,'b','I²C-B 数据',.001); w('pdin.3V','psb.H3','I2C',28,'p','I²C 上拉电源',.001)
NB=len(W)
# ---- 月亮里（跟着转）
w('fpcm.V1','rbase.J17_5V','P5',24,'o','雷达 5V',.14,.60); w('fpcm.G1','rbase.J17_GND','P5',24,'k','地',.14,.60)
w('rbase.J16_TX0','fpcm.TX','RAD',28,'c','雷达数据',.001,None,'只听不说：雷达 RX0 不接'); w('rbase.J16_GND','fpcm.G2','RAD',28,'k','地',.001)
w('fpcm.V2','led1.+R','LED',26,'o','灯 +',.10,.40); w('fpcm.LED','led1.-R','LED',26,'l','灯 -（调光）',.10,.40)
for i,s in ((1,'R'),(2,'L'),(3,'R')):
    e='R' if s=='L' else 'L'
for a,b,s,i in (('led1','led2','R',.3),('led2','led3','R',.2),('led3','led4','R',.1)): w(f'{a}.+{s}',f'{b}.+{s}','LED',26,'o','灯 +',i/4,i); w(f'{a}.-{s}',f'{b}.-{s}','LED',26,'l','灯 -',i/4,i)
FFC=[('G','地',.24,1.0),('V','5V',.12,.5),('LED','灯 -',.10,.40),('TX','雷达数据',.001,.001),('V','5V',.12,.5),('G','地',.24,1.0)]       # 6 芯软排线，左右对称
if __name__=='__main__':
    from layout import *; Wp=place(2); pins={}
    for x in W:
        for e in(x['a'],x['b']): pw(Wp,e); pins.setdefault(e,[]).append(x['id'])
    print(len(W),'根线 +',len(FFC),'芯软排线；底座内',NB,'月亮内',len(W)-NB)
    print('一个焊点接多根:',{k:v for k,v in pins.items() if len(v)>1})
    used=sorted({e.split('.',1)[1] for x in W for e in(x['a'],x['b']) if e.startswith('esp.')}); print('主控用到的脚:',used)
    io=[u for u in used if u.isdigit()]; assert len(io)==len(set(io)); assert not set(io)&{'0','3','45','46','19','20','43','44','35','36','37','48'}, '用了不该用的脚'
