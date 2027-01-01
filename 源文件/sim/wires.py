"""总接线表：哪根插头线从哪个插座到哪儿，里面每一芯是什么。唯一数据源——走线、电路仿真、网页、打印的接线表都读这里。
线 = 一整根买来的带插头的线（CAB）；芯 = 线里的一根细线（W）。
组: P15=15V 供电  P5=5V 供电  USB=数据  AUD=声音  MIC=麦克风  MOT=电机  ENC=编码器  RAD=雷达  LED=灯  I2C=总线  NTC=测温"""
AWG={18:(.823,2.3),20:(.518,1.8),22:(.326,1.6),24:(.205,1.35),26:(.129,1.1),28:(.081,.95),30:(.051,.75)}      # 截面 mm², 含皮外径 mm（成品端子线的 PVC 皮比硅胶线厚一点）
RHO=0.0178                                                                                                           # Ω·mm²/m
C=dict(r='#d7263d',k='#1b1b1f',o='#ff7a1a',y='#ffd400',g='#17b35a',b='#2b8cff',v='#9b5de5',w='#f2f2f2',c='#19d3e6',p='#ff5fa2',n='#8a5a33',l='#b7e34b')
W=[]; CAB={}
BUY=dict(L4=150,L9=150,L10=150)                                              # 买多长（毫米），没写的都是 100；喇叭和麦克风长在底盖上，留长一点，底盖能翻开
def cab(no,name,kind,a,b,solder,where,note=''):
    """solder = 另一头还要自己焊几个点；0 = 两头都是插的"""
    CAB[no]=dict(no=no,name=name,kind=kind,a=a,b=b,solder=solder,where=where,note=note,buy=BUY.get(no,100)); globals()['_c']=no
def w(a,b,g,awg,col,sig,i,pk=None,note=''): W.append(dict(id=len(W)+1,a=a,b=b,g=g,awg=awg,col=C[col],sig=sig,i=i,pk=pk if pk is not None else i,note=note,cab=_c))
# ================= 底座：9 根 =================
cab('L1','进线','PH2.0 8 芯，两头都带插头（1 脚对 1 脚）','主板 J2','进线板 J102',0,'底座')
a,b='inlet.J102.','main.J2.'
w(a+'1',b+'1','P15',24,'k','地',.68,1.5); w(a+'2',b+'2','P15',24,'r','15V',.68,1.5,'15V 和地各走两芯，每芯最多 1.5A，插头每脚能走 2A')
w(a+'3',b+'3','I2C',24,'b','I²C-B 数据',.001,None,'主控问取电芯片：现在拿到几伏'); w(a+'4',b+'4','USB',24,'w','USB D+',.001,None,'插电脑时用来写程序'); w(a+'5',b+'5','USB',24,'g','USB D-',.001); w(a+'6',b+'6','I2C',24,'y','I²C-B 时钟',.001)
w(a+'7',b+'7','P15',24,'r','15V',.68,1.5); w(a+'8',b+'8','P15',24,'k','地',.68,1.5)
cab('L2','前插口','XH2.54 4 芯，两头都带插头（1 脚对 1 脚）','主板 J4','前插口板 J203',0,'底座')
a,b='main.J4.','front.J203.'
w(a+'1',b+'1','P5',22,'k','地',.75,1.5); w(a+'2',b+'2','P5',22,'o','C2 口 5V',1.0,1.5,'给手表/耳机，声明 1.5A'); w(a+'3',b+'3','P5',22,'o','C3 口 5V',.5,1.5,'给耳机等小件，声明 1.5A'); w(a+'4',b+'4','P5',22,'k','地',.75,1.5)
cab('L3','C1 快充','XH2.54 2 芯，一头插头、一头焊','主板 J3','C1 快充小板',2,'底座')
w('main.J3.1','pd1.IN+','P15',22,'r','C1 口供电 15V',1.45,1.6,'主板先测电流再送出，主控可以关断'); w('main.J3.2','pd1.IN-','P15',22,'k','地',1.45,1.6)
cab('L4','喇叭','PH2.0 2 芯，一头插头、一头焊','主板 J5','喇叭',2,'底座','喇叭要是自带 PH2.0 插头就不用焊')
w('main.J5.1','spk.+','AUD',24,'v','喇叭 +',.25,.8); w('main.J5.2','spk.-','AUD',24,'w','喇叭 -',.25,.8)
cab('L5','测温头','MX1.25 2 芯，买带插头的测温头就不用焊','主板 J6','C1 散热片旁的测温头',0,'底座')
w('main.J6.1','ntc.a','NTC',30,'n','测温头',.0001); w('main.J6.2','ntc.b','NTC',30,'k','测温头地',.0001)
cab('L6','电机','PH2.0 3 芯，一头插头、一头焊','主板 J7','2804 电机',3,'底座','三根随便接，转反了程序里换')
w('main.J7.1','mots.U','MOT',24,'y','电机 U 相',.12,.5); w('main.J7.2','mots.V','MOT',24,'g','电机 V 相',.12,.5); w('main.J7.3','mots.W','MOT',24,'b','电机 W 相',.12,.5)
cab('L7','角度传感器','MX1.25 4 芯，一头插头、一头焊','主板 J8','AS5600 小板',4,'底座')
w('main.J8.1','enc.GND','ENC',28,'k','地',.007); w('main.J8.2','enc.VCC','ENC',28,'p','3.3V',.007); w('main.J8.3','enc.SCL','ENC',28,'y','I²C-A 时钟',.001); w('main.J8.4','enc.SDA','ENC',28,'b','I²C-A 数据',.001)
cab('L8','小屏幕','MX1.25 4 芯，一头插头、一头焊','主板 J9','0.91 寸屏',4,'底座','和角度传感器的线一模一样，插反了只是都没反应，不会烧')
w('main.J9.1','oled.GND','I2C',28,'k','地',.013,.026); w('main.J9.2','oled.VCC','I2C',28,'p','3.3V',.013,.026); w('main.J9.3','oled.SCL','I2C',28,'y','I²C-B 时钟',.001); w('main.J9.4','oled.SDA','I2C',28,'b','I²C-B 数据',.001)
cab('L9','麦克风','MX1.25 5 芯，一头插头、一头焊','主板 J10','圆形麦克风',6,'底座','第 6 个点是把麦克风上的 L/R 和 GND 连起来')
w('main.J10.1','mic.VDD','MIC',28,'p','3.3V',.001); w('main.J10.2','mic.GND','MIC',28,'k','地',.001); w('mic.L/R','mic.GND','MIC',28,'k','左声道选择（接地）',.0,.0,'板上短接')
w('main.J10.3','mic.SCK','MIC',28,'y','I²S 位时钟',.001); w('main.J10.4','mic.WS','MIC',28,'g','I²S 左右',.001); w('main.J10.5','mic.SD','MIC',28,'b','I²S 数据',.001)
NB=len(W)
# ================= 月亮里：5 根（跟着转） =================
cab('L10','雷达','PH2.0 4 芯，另一头是杜邦母头，直接插在雷达板的针上','月亮板 J302','雷达底板 J17、J16',0,'月亮')
w('moonb.J302.1','rbase.J17_5V','P5',26,'o','雷达 5V',.14,.60); w('moonb.J302.2','rbase.J17_GND','P5',26,'k','地',.14,.60); w('moonb.J302.3','rbase.J16_TX0','RAD',26,'c','雷达数据',.001,None,'只听不说：雷达 RX0 不接'); w('moonb.J302.4','rbase.J16_GND','RAD',26,'k','地',.001)
for i in(1,2,3,4):
    cab(f'L{10+i}',f'灯带 {i}','MX1.25 2 芯，一头插头、一头焊',f'月亮板 J{302+i}',f'第 {i} 段灯带',2,'月亮','四根一样长，随便插')
    w(f'moonb.J{302+i}.1',f'led{i}.+R','LED',28,'o','灯 +',.025,.10); w(f'moonb.J{302+i}.2',f'led{i}.-R','LED',28,'l','灯 -（调光）',.025,.10)
FFC=[('G','地',.12,.5),('V','5V',.12,.5),('PWM','灯的调光信号',.001,.001),('TX','雷达数据',.001,.001),('V','5V',.12,.5),('G','地',.12,.5)]       # 6 芯软排线：两头各一对 5V 和地，左右对称
if __name__=='__main__':
    from layout import *; Wp=place(); pins={}
    for x in W:
        for e in(x['a'],x['b']): pw(Wp,e); pins.setdefault(e,[]).append(x['id'])
    print(len(CAB),'根线（底座',sum(c['where']=='底座' for c in CAB.values()),'月亮',sum(c['where']=='月亮' for c in CAB.values()),'）+ 1 条软排线；芯数 底座',NB-1,'月亮',len(W)-NB,'；自己焊的点',{k:c['solder'] for k,c in CAB.items() if c['solder']},'共',sum(c['solder'] for c in CAB.values()))
    print('一个点接多根:',{k:v for k,v in pins.items() if len(v)>1}); import boards; NET={f"{'moonb' if b=='moon' else b}.{p['ref']}.{k}":v[2] for b in('main','front','inlet','moon') for p in boards.BD_[b]['parts'] if 'pin' in p for k,v in p['pin'].items()}
    for x in W:                                                                    # 表里写的信号要和画板数据里插座脚的网络对得上
        n=[NET.get(e) for e in(x['a'],x['b'])]; print(f"  {x['id']:2d} {x['cab']:4s}{x['a']:14s}{n[0] or '-':9s}→ {x['b']:14s}{n[1] or '-':8s} {x['sig']}")
