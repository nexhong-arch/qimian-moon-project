"""接线表和物料清单。线的数据来自 view/geo.json（跟展示页同一份），螺钉数量从零件模型里数，打印用料来自切片结果。用法 tables.py <输出文件夹>"""
import csv, json, math, re, sys, collections
from pathlib import Path
from layout import MC
import wires
OUT=Path(sys.argv[1]); G=json.load(open('../view/geo.json')); CAB=wires.CAB
NAME=dict(spk='喇叭',mic='麦克风',pd1='C1 快充小板',ntc='测温头',enc='角度传感器',mots='电机',oled='小屏幕',rbase='雷达底板',led1='灯带 1',led2='灯带 2',led3='灯带 3',led4='灯带 4',main='主板',inlet='进线板',front='前插口板',moonb='月亮板')
COL={v:k for k,v in dict(红='#d7263d',黑='#1b1b1f',橙='#ff7a1a',黄='#ffd400',绿='#17b35a',蓝='#2b8cff',紫='#9b5de5',白='#f2f2f2',青='#19d3e6',粉='#ff5fa2',棕='#8a5a33',黄绿='#b7e34b').items()}
amp=lambda x: '信号' if x<.005 else (f'{x:.2f}'.rstrip('0').rstrip('.') if x>=.01 else '0.01')
def save(name,head,rows):
    with open(OUT/name,'w',newline='',encoding='utf-8-sig') as f: w=csv.writer(f); w.writerow(head); w.writerows(rows)
    print(name,len(rows),'行')
MARK={'J1':'月亮排线','J2':'后进线','J3':'C1快充板','J4':'前插口','J5':'喇叭','J6':'测温','J7':'电机','J8':'编码器','J9':'屏','J10':'麦克风','J302':'雷达','J303':'灯1','J304':'灯2','J305':'灯3','J306':'灯4'}          # 板上印的字，和画板一致
sock=lambda e: re.fullmatch(r'(main|inlet|front|moonb)\.(J\d+)\.(\d+)',e)
# ------------------------------------------------------------------ 接线表：一芯一行，按插头线排
R=[]; bad=[]
for w in G['wires']:
    c=CAB[w['cab']]; a,b,an,bn=w['a'],w['b'],w['an'],w['bn']
    if not sock(a) or (sock(b) and not a.startswith('main')): a,b,an,bn=(b,a,bn,an) if sock(b) else (a,b,an,bn)          # 主板（月亮板）那头统一写在左边
    A,B=sock(a),sock(b); short='p' not in w
    if not short and not A: bad.append(w['id'])
    if A and B and A[3]!=B[3]: bad.append((w['id'],'两头脚号不一样'))
    left=f"{NAME[a.split('.')[0]]} {A[2]}" if A else NAME[a.split('.')[0]]; right=f"{NAME[b.split('.')[0]]} {B[2]}" if B else NAME[b.split('.')[0]]
    R.append([w['cab'],c['name'],MARK.get(A[2],'') if A else '',left,f'第 {A[3]} 脚' if A else an,right,f'第 {B[3]} 脚' if B else bn,w['sig'],'焊' if short or not B and c['solder'] else '插','—' if short else COL[w['col']],amp(w['i']),amp(w['pk']),'板上把这两个点连起来' if short else w['note'],w['id']])
assert not bad,bad
n=collections.Counter(r[0] for r in R); assert len(n)==14 and sum(n.values())==47
assert sum(1 for r in R if r[8]=='焊')==sum(c['solder'] for c in CAB.values())==29,'焊点数对不上'
for i,(k,s,i0,pk) in enumerate(wires.FFC): R.append(['软排线','底座到月亮',MARK['J1'],'主板 J1',f'第 {i+1} 脚','月亮板 J301',f'第 {i+1} 脚',s,'插','—',amp(i0),amp(pk),'6 芯是同一根扁线；左右对称排，插反也不会烧' if i==0 else '',f'排{i+1}'])
save('接线表.csv',['线','接什么','板上印的字','主板（月亮板）这头','脚','另一头','脚或焊点','信号','焊还是插','画面里的颜色（买来的不一定一样，认脚号）','平时电流 A','最大电流 A','备注','画面里的芯号'],R)
# ------------------------------------------------------------------ 物料清单
S=collections.Counter()
for k in list(MC.screws_fix())+list(MC.screws_rot()): S[re.sub(r'-\d+$','',k)]+=1
scr=[('M3×6 圆头','主板M3x6','主板到中层板，隔着印的垫片'),('M3×6 圆头','前插口板M3x6','前插口板'),('M3×6 圆头','进线板M3x6','进线板'),('M3×6 圆头','快充托架M3x6','C1 快充托架'),('M3×6 沉头','快充托架沉头M3x6','C1 快充托架中间那颗，必须沉头'),('M3×6 沉头','底盖M3x6','底盖'),('M3×8 圆头','限位销 M3x8','限位销'),('M3×8 沉头','立柱M3x8','中隔板到月座立柱'),('M3×10 圆头','中层M3x10','中层板到碗'),('M3×10 圆头','M3x10','月座到转轴套'),('M3×14 圆头','水面M3x14','水面外圈，从下往上'),('M3×16 圆头','浮动M3x16','电机浮动托，套硅胶套'),('M2.5×5 圆头','转子M2.5x5','电机转子，拧进电机别超过 3 mm'),('M2.5×5 圆头','月亮板M2.5x5','月亮板到中隔板'),('M2.5×6 圆头','定子M2.5x6','电机定子，拧进电机别超过 4 mm'),('M2.5×8 圆头','外压圈M2.5x8','轴承外压圈'),('M2.5×8 圆头','亮面M2.5x8','月亮亮面，从背后锁'),('M2.5×10 圆头','编码器M2.5x10','角度传感器托'),('M2.5×12 圆头','雷达M2.5x12','雷达底板，穿过印的垫柱'),('M2×8 沉头','内压环M2x8','轴承内压环'),('M3 螺母','底盖螺母','底盖'),('M3 螺母','M3螺母','转轴套里')]
used={k for _,k,_ in scr}|{'雷达垫柱'}; assert set(S)==used,(set(S)^used)
P=[]; A=lambda c,n,s,q,st,note,wh='': P.append([c,n,s,q,st,note,wh])
seg=[round(2*min(50.,math.sqrt(55.5**2-(abs(z)+4.75)**2))) for z in MC.LED_ROWS]
have='已有'; buy='要买'
A('要打样的','四块板：主板、进线板、月亮板、前插口板','四层，1.6 厚，元件由厂家贴好，一块板下一单','各 1','画好了，没下单','主控、功放、电机驱动、5V 降压、取电、三路开关、灯的开关全在上面，你不用焊。厂家最少做 5 张，可以只贴 2 张。怎么下单看“主板/分开打板”里那一页','中层板下面、月亮里')
A('要买的模块','C1 快充板','单 C 口 PD 20W，32×20×8 以内，12–24V 进',1,buy,'20W 时效率要 95% 以上，到货先单独测；差几个点，板子热几十度','正面 C1')
A('要买的模块','小屏幕','0.91 寸 OLED，128×32，I²C，38×12',1,buy,'','碗壁薄窗后面')
A('要买的模块','测温头','NTC 10k，B 值 3435，小黑头，带 MX1.25 2P 插头',1,buy,'买不到带插头的，就再买一根 MX1.25 2P 单头线，自己焊 2 个点','C1 快充板的散热片旁边')
A('要买的模块','散热片','铝 14×14×6',1,buy,'配 1 mm 导热垫','C1 快充板下面')
A('已有，装进去','雷达','HLK‑LD6002 + ANDAR V2.0 底板',1,have,'从 J17 进 5V 时，别再插它自己的 USB','月亮，暗面一侧')
A('已有，装进去','喇叭','3070 腔体喇叭',1,have,'背面没标阻抗：先用万用表量，4–8 Ω 才接','底盖')
A('已有，装进去','麦克风','圆形六针 I²S 板 Ø14',1,have,'芯片型号没确认，还没验证过收音','底盖')
A('已有，装进去','电机','2804 无刷电机，带磁环',1,have,'还没稳定转起来过','中层板下面')
A('已有，装进去','角度传感器','AS5600 小板',1,have,'板子大小要量；磁环表面到芯片 0.7 mm，装好后看读数再垫片微调','电机正下方')
A('已有，装进去','暖白灯带','宽 9.5，剪成 4 段：'+' / '.join(map(str,seg))+' mm 以内（从下到上）',1,have,'电压没确认；这里按 5V、一共 2W 算。先接 5V 试亮再剪','月亮，亮面一侧')
A('已有，这一版不装','主控板、功放板、电机驱动板','YD-ESP32-23、MAX98357A 紫色板、SimpleFOC Mini','各 1',have,'同样的芯片已经在主板上了。留着，主板没到之前可以先在桌上调程序','')
A('自备','充电头','USB‑C PD 45W，带 15V 3A 这一档',1,'自备','用小的也能监测，但三个充电口会自动关掉','')
A('自备','充电线','C 对 C，3A 以上',1,'自备','','背面')
grp=collections.OrderedDict()
for k,c in CAB.items(): grp.setdefault((c['kind'],c['buy']),[]).append(k)
for (kind,L),ks in grp.items():
    if ks==['L5']: continue                                                                                                  # 测温头自带
    fam,rest=kind.split('，',1); q='；'.join(dict.fromkeys(CAB[k]['note'] for k in ks if CAB[k]['note'] and k not in('L8','L11','L12','L13','L14')))
    extra={'L7':'屏和角度传感器用同一种线，插反了只是都没反应，不会烧','L1':'买之前问一句：要 1 脚对 1 脚的（店家多半叫“反向”）。买错不会烧，只是写不了程序、读不到电压','L2':'同样要 1 脚对 1 脚的。买错不会烧，只是 C2、C3 对调','L10':'杜邦母头要散的（1P×4），别要连成一排的'}.get(ks[0],'')
    A('插头线',fam,rest+f'，{L} mm 长',len(ks),buy,'；'.join(x for x in(extra,q) if x),'、'.join(f"{k} {CAB[k]['name']}" for k in ks))
A('插头线','软排线','FFC，6 芯、1.0 间距、长 300 mm、宽 7；插头处厚 0.3，硬片 8 mm 以内。例如 JS10A-06P-300-4-8，立创编号 C2857569',1,buy,'两头的插座上下两面都有触点，“同向”“反向”都能用。装之前要折两道 45°，看“说明-先看.txt”第六节第 7 步','主板 J1 到月亮板 J301，在水面下的槽里转')
A('零件','轴承','6809ZZ，45×58×7',1,buy,'没到货前可以用打印的代用轴承试转','中层板')
A('零件','硅胶套','外径 6、内径 3、长 8',2,buy,'','电机浮动托')
A('零件','硅胶脚垫','直径 8、厚 2.5',8,buy,'','底盖')
A('零件','铜箔胶带','铜层 0.1 厚（薄的就贴两层），20 宽，约 1 米',1,buy,'只贴两处：碗内壁前半圈、底盖朝上那面的前部（避开散热缝、螺丝孔和麦克风）。离主控天线 25 mm 以上。铜箔导电，贴完盖一层高温胶带','碗内、底盖')
A('零件','高温胶带','宽 10–20',1,buy,'盖住铜箔、固定测温头','')
A('零件','热缩管','1.5、2、3 毫米','各一小段',buy,'套在焊点外面：喇叭、电机、灯带、C1 快充板','')
A('零件','导热垫','1 mm 厚，约 15×15',1,buy,'夹在 C1 快充板和散热片中间','')
tot=collections.Counter()
for n_,k,wh in scr: A('螺丝',n_,'',S[k],buy,wh,''); tot[n_]+=S[k]
A('螺丝','M2.5 螺母','',S['雷达M2.5x12'],buy,'雷达底板，螺母在灯那一面',''); tot['M2.5 螺母']+=S['雷达M2.5x12']                                 # 模型里跟螺钉画成一体，单独列
A('印出来的垫柱','雷达垫柱','3.7 mm（另印了 3.2、4.2 备着）',4,'打印','装好后哪种读数稳用哪种','雷达底板下')
g={j:round(json.load(open(f'../print/slice-summary-{j}.json'))['total_g']) for j in('PETG','PLA')}                       # print/切片检查.sh 切出来的
A('打印料','PETG','碗和里面的件',f"约 {g['PETG']} g",buy,'别用含碳纤维、金属粉的','')
A('打印料','PLA','月亮，普通白色和象牙白',f"约 {g['PLA']} g",buy,'暗面绝对不能用含碳纤维、金属粉的，会挡雷达','')
save('物料清单.csv',['分类','名称','规格','数量','状态','注意','装在哪'],P)
print('螺丝合计',dict(tot),'共',sum(tot.values())); print('插头线',sum(len(k) for k in grp.values()),'根（其中测温头自带 1 根），焊点',sum(c['solder'] for c in CAB.values()))
