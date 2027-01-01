"""把要上传的“主板-元件清单.xlsx”整理成给人看的中文版。
数量、位号、型号、品牌、立创编号都从上传的那份里取；这里只写名称、参数、封装、用在哪里。
用法：python -I -B 中文元件清单.py <主板文件夹>              四块拼一张的
      python -I -B 中文元件清单.py <分开打板文件夹> 分开     四块板分开下单的，一块板一个标签页
要有 openpyxl"""
import sys,re,os,zipfile,shutil
from openpyxl import load_workbook,Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side

# 立创编号: (类别, 名称, 参数, 封装, 用在哪里)。用在哪里是照原理图的连线写的
T=[
('C2913204','芯片','主控模块','ESP32-S3，8MB Flash、2MB PSRAM，自带天线','模块，25.5×18 mm','总控：联网，读雷达和麦克风，管灯、电机和三个充电口'),
('C910544','芯片','喇叭功放','I²S 数字输入，D 类，5V 接 4Ω 时 3.2W','TQFN-16，3×3 mm','推喇叭'),
('C231942','芯片','电机驱动','三相无刷，最高 36V、2.5A','HTSSOP-28','带动转月亮的电机'),
('C33894461','芯片','5V 降压','输入 4.5～28V，最大 8A','VQFN-10，3×3 mm','把 15V 变成 5V，供 C2 口、C3 口、月亮板、功放和 3.3V 稳压'),
('C435835','芯片','3.3V 稳压','输入最高 18V，最大 1.2A','SOT-223','把 5V 变成 3.3V，供主控、小屏幕、麦克风和角度传感器'),
('C7471904','芯片','取电芯片','USB-C PD，3～25V','DFN-10，3×3 mm','跟充电头要 15V'),
('C2864845','芯片','电子保险开关','2.7～23V，最大 5.5A，限流可调','VQFN-10，2×2 mm','C1 快充口的 15V 开关，限流约 2.2A'),
('C55136','芯片','限流开关','2.4～5.5V，限流可调','SOT-23-5','U3 管 C2 口，U4 管 C3 口，U6 管月亮板的 5V'),
('C181255','芯片','电压电流测量','三路，最高 26V，I²C','QFN-16，4×4 mm','量 C1 口、C2 口、C3 口的电压和电流'),
('C7519','芯片','USB 防静电管','5.25V，3.5pF','SOT-23-6','保护进线口的 USB 数据线'),

('C165948','插座','Type-C 母座','16 脚，5A，卧式','贴片','J101 背面进线口，J201 前面 C2 口，J202 前面 C3 口'),
('C49166879','插座','软排线座','6 芯，翻盖，上下两面都有触点','贴片，脚距 1.0 mm','主板 J1 到月亮板 J301 的软排线'),
('C2845457','插座','PH2.0 插座','8 芯，2A','贴片，脚距 2.0 mm','进线板 J102 到主板 J2'),
('C7429682','插座','XH2.54 插座','4 芯，3A','贴片，脚距 2.5 mm','主板 J4 到前插口板 J203'),
('C7429680','插座','XH2.54 插座','2 芯，3A','贴片，脚距 2.5 mm','接 C1 快充板'),
('C7429698','插座','PH2.0 插座','2 芯，2A','贴片，脚距 2.0 mm','接喇叭'),
('C7429699','插座','PH2.0 插座','3 芯，2A','贴片，脚距 2.0 mm','接电机'),
('C7429700','插座','PH2.0 插座','4 芯，2A','贴片，脚距 2.0 mm','接雷达'),
('C7430473','插座','MX1.25 插座','2 芯，1A','贴片，脚距 1.25 mm','J6 接测温头，J303～J306 接四段灯带'),
('C7430475','插座','MX1.25 插座','4 芯，1A','贴片，脚距 1.25 mm','J8 接角度传感器，J9 接小屏幕'),
('C7430476','插座','MX1.25 插座','5 芯，1A','贴片，脚距 1.25 mm','接麦克风'),

('C17700166','电源和保护','电感','3.3µH ±20%，12.5A','8.8×8.2 mm','5V 降压'),
('C99551','电源和保护','保险丝','4A，125V，烧断要换','2410','进线总保险'),
('C438898','电源和保护','自恢复保险','0.35A，30V','1206','电机供电；电机卡住或短路时先断它'),
('C19077538','电源和保护','防浪涌管','18V，400W','SMA','挡住进线上的电压尖峰'),
('C8598','电源和保护','肖特基二极管','40V，1A','SOD-123','C1 口断开时吸掉反向尖峰'),
('C14709','电源和保护','磁珠','120Ω@100MHz，2A','0603','喇叭两根线上各一个，减少干扰'),
('C20917','电源和保护','MOS 管','N 沟道，30V，5.7A','SOT-23','灯带的开关和调光'),

('C720477','其他','按键','按下导通，3.9×3 mm，高 2 mm','贴片，4×3 mm','SW1 复位，SW2 下载（BOOT）'),
('C965804','其他','绿色指示灯','翠绿光，525 nm','0603','3.3V 正常就亮'),
('C525660','其他','测温电阻','10kΩ ±1%，B 值 3435','0603','量 5V 降压芯片旁边的温度'),

('C5138965','电容','铝电解电容','100µF ±20%，35V','直径 6.3，高 5.4 mm','15V 储能'),
('C2833309','电容','铝电解电容','220µF ±20%，10V','直径 6.3，高 5.4 mm','CE2 主板 5V 储能，C301 月亮板 5V 储能'),
('C12891','电容','贴片电容','22µF ±10%，25V，X5R','1206','5V 降压的输出'),
('C45783','电容','贴片电容','22µF ±20%，25V，X5R','0805','C16～C21 在 C2 口、C3 口、月亮板三路开关的进出两头，C41 在 3.3V 稳压输出，C42 在主控旁边'),
('C13585','电容','贴片电容','10µF ±10%，50V，X5R','1206','C1～C3 在 5V 降压的输入，C30 在电机驱动的供电'),
('C19702','电容','贴片电容','10µF ±10%，10V，X5R','0603','C23 在测量芯片旁，C36 在功放旁，C40 在 3.3V 稳压输入，C201 在前面 C2 口，C202 在前面 C3 口'),
('C15849','电容','贴片电容','1µF ±10%，50V，X5R','0603','C13 在 C1 口开关的输出，C101 在取电芯片旁'),
('C52923','电容','贴片电容','1µF ±10%，25V，X5R','0402','主控的上电复位'),
('C92361','电容','贴片电容','470nF ±10%，25V，X5R','0402','电机驱动芯片内部的 3.3V'),
('C307331','电容','贴片电容','100nF ±10%，50V，X7R','0402','芯片供电脚旁边的滤波；另外 C5、C6 配 5V 降压，C32 配电机驱动，C24、C25 配测温'),
('C15195','电容','贴片电容','10nF ±10%，50V，X7R','0402','C8 在 5V 降压的启动脚，C15 定 C1 口的过流延时，C33 配电机驱动'),
('C1531','电容','贴片电容','2.2nF ±10%，50V，X7R','0402','让 C1 口慢慢上电'),
('C1530','电容','贴片电容','220pF ±10%，50V，X7R','0402','喇叭两根线上各一个，减少干扰'),
('C1546','电容','贴片电容','100pF ±5%，50V，C0G','0402','5V 降压的反馈'),

('C7467249','电阻','采样电阻','50mΩ ±1%，1W','1206','量电流用：RS1 量 C1 口，RS2 量 C2 口，RS3 量 C3 口'),
('C25077','电阻','贴片电阻','10Ω ±1%，1/16W','0402','串在取电芯片的供电上'),
('C25092','电阻','贴片电阻','22Ω ±1%，1/16W','0402','USB 数据线上各一个'),
('C25076','电阻','贴片电阻','100Ω ±1%，1/16W','0402','灯带 MOS 管的控制脚'),
('C25104','电阻','贴片电阻','330Ω ±1%，1/16W','0402','R13 串在调光线上，R15 串在雷达数据线上'),
('C11702','电阻','贴片电阻','1kΩ ±1%，1/16W','0402','串在雷达数据线上，月亮板这头'),
('C25867','电阻','贴片电阻','1.5kΩ ±1%，1/16W','0402','R6 定 C1 口的限流，R22 接功放的静音脚'),
('C25890','电阻','贴片电阻','3.3kΩ ±1%，1/16W','0402','定 C2 口、C3 口的限流，各约 2A'),
('C25900','电阻','贴片电阻','4.7kΩ ±1%，1/16W','0402','R11 让 C3 口默认关着，其余四个是 I²C 上拉'),
('C25905','电阻','贴片电阻','5.1kΩ ±1%，1/16W','0402','定月亮板的限流，约 1.3A'),
('C25744','电阻','贴片电阻','10kΩ ±1%，1/16W','0402','R2、R3 配 5V 降压，R18、R19 配测温，R20、R21 配电机驱动，R23 配复位，R28 配指示灯'),
('C54831','电阻','贴片电阻','14kΩ ±1%，1/16W','0402','定取电电压：15V'),
('C25768','电阻','贴片电阻','22kΩ ±1%，1/16W','0402','R103 定取电电流：3A；R201～R204 告诉手机 C2 口、C3 口最多 1.5A'),
('C23153','电阻','贴片电阻','39kΩ ±1%，1/10W','0603','和 R4 一起定 5V 降压在多少伏启动'),
('C25798','电阻','贴片电阻','75kΩ ±1%，1/16W','0402','和 R2 一起定 5V 的电压'),
('C25741','电阻','贴片电阻','100kΩ ±1%，1/16W','0402','R4 配 R5；R7、R9 让 C1 口、C2 口默认关着；R302 让灯默认关着'),
]
# 几块板都用到的元件，分开下单时“用在哪里”按板子写；没列的照上面那张表
PART={
'C15849':{'1-主板':'C1 口开关的输出','2-进线板':'取电芯片旁'},
'C19702':{'1-主板':'C23 在测量芯片旁，C36 在功放旁，C40 在 3.3V 稳压输入','4-前插口板':'C201 在 C2 口，C202 在 C3 口'},
'C2833309':{'1-主板':'5V 储能','3-月亮板':'5V 储能'},
'C49166879':{'1-主板':'软排线，接月亮板 J301','3-月亮板':'软排线，接主板 J1'},
'C2845457':{'1-主板':'接进线板 J102','2-进线板':'接主板 J2'},
'C7429682':{'1-主板':'接前插口板 J203','4-前插口板':'接主板 J4'},
'C7430473':{'1-主板':'接测温头','3-月亮板':'接四段灯带'},
'C25741':{'1-主板':'R4 配 R5；R7、R9 让 C1 口、C2 口默认关着','3-月亮板':'让灯默认关着'},
'C165948':{'2-进线板':'背面的进线口','4-前插口板':'J201 是 C2 口，J202 是 C3 口'},
'C25768':{'2-进线板':'定取电电流：3A','4-前插口板':'告诉手机 C2 口、C3 口最多 1.5A'},
}
FOUR=['1-主板','2-进线板','3-月亮板','4-前插口板']
H=[('序号',6),('类别',13),('名称',15),('参数',31),('数量',6),('位号',25),('在哪块板',22),('用在哪里',46),('型号',25),('品牌',13),('封装',22),('立创编号',12)]
NOTE=['四块板拼成一张，数量按一张算。位号是三位数的：1 开头在进线板，2 开头在前插口板，3 开头在月亮板；其余都在主板上。',
      '写“C1 口”“C2 口”“C3 口”的是三个充电口；单写 C1、C2、C3 的是电容的位号。',
      '上传嘉立创用另一份“主板-元件清单.xlsx”，别传这份。插座（J 开头）不要换型号，换了买的线插不上。',
      '小屏幕、喇叭、电机、灯带、插头线这些不焊在板上的，不在这张表里。']
BD=['主板','进线板','前插口板','月亮板']
def board(r): n=re.search(r'\d+',r)[0]; return BD[int(n[0])] if len(n)==3 else BD[0]
def key(r): m=re.match(r'([A-Z]+)(\d+)',r); return m[1],int(m[2])
def brand(s):
    p=re.findall(r'[(（]([^)）]*)[)）]',s); return '/'.join(p) if p else s
def width(s): return sum(2 if ord(c)>0x2e7f or c in '“”～×' else 1 for c in s)
def lines(s,w):                                  # 估一格要几行，行高照它给
    n,x=1,0
    for t in re.findall(r'[A-Za-z0-9.\-+/@]+|.',s):
        k=width(t)
        if x+k>w: n+=1; x=0
        x+=k
    return n
def source(p):
    ws=load_workbook(p).active; R=[[('' if c is None else str(c)).strip() for c in r] for r in ws.iter_rows(values_only=True)]
    h=R[0]; return {r[h.index('Supplier Part')]:dict(zip(h,r)) for r in R[1:] if r[h.index('Supplier Part')]}
F='Arial'; thin=Side(style='thin',color='D9DEE5'); mid=Side(style='medium',color='8A97A8')
def fill(ws,title,note,H,rows):                  # 写一张表，rows 里每行按 H 的列排好；返回合计个数
    ws['A1']=title; ws['A1'].font=Font(name=F,size=15,bold=True,color='14213D'); ws.row_dimensions[1].height=27
    for i,s in enumerate(note,2): ws.cell(i,1,s).font=Font(name=F,size=10.5,color='46536A'); ws.row_dimensions[i].height=17
    h=len(note)+3; ws.row_dimensions[h-1].height=17
    for c,(t,w) in enumerate(H,1):
        x=ws.cell(h,c,t); x.font=Font(name=F,size=11,bold=True,color='FFFFFF'); x.fill=PatternFill('solid',start_color='1F3A5F'); x.alignment=Alignment(horizontal='center' if t in('序号','数量') else 'left',vertical='center'); ws.column_dimensions[x.column_letter].width=w
    ws.row_dimensions[h].height=24
    for i,row in enumerate(rows):
        r=h+1+i; last=i+1==len(rows) or rows[i+1][1]!=row[1]
        for c,v in enumerate(row,1):
            x=ws.cell(r,c,v); x.font=Font(name=F,size=10.5,bold=c==3,color='14213D'); x.alignment=Alignment(horizontal='center' if c in(1,5) else 'left',vertical='center',wrap_text=True); x.border=Border(bottom=mid if last else thin)
        ws.row_dimensions[r].height=8+15*max(lines(str(v),H[c][1]-1.5) for c,v in enumerate(row))
    a,b=h+1,h+len(rows); r=b+1; ws.cell(r,3,'合计'); ws.cell(r,4,f'{len(rows)} 种'); ws.cell(r,5,f'=SUM(E{a}:E{b})')
    for c in range(1,len(H)+1): x=ws.cell(r,c); x.font=Font(name=F,size=11,bold=True,color='14213D'); x.fill=PatternFill('solid',start_color='E8EDF3'); x.alignment=Alignment(horizontal='center' if c==5 else 'left',vertical='center')
    ws.row_dimensions[r].height=24; ws.freeze_panes=ws.cell(h+1,4); ws.auto_filter.ref=f'A{h}:{ws.cell(h,len(H)).column_letter}{b}'; ws.sheet_view.showGridLines=False; ws.sheet_view.zoomScale=100
    ws.page_setup.orientation='landscape'; ws.page_setup.paperSize=9; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=0; ws.sheet_properties.pageSetUpPr.fitToPage=True; ws.print_title_rows=f'{h}:{h}'; ws.page_margins.left=ws.page_margins.right=0.4; ws.page_margins.top=ws.page_margins.bottom=0.5; ws.oddFooter.center.text='第 &P 页，共 &N 页'
    return sum(x[4] for x in rows)
def save(wb,out,title,tot):                      # 合计是公式，把算好的数一起存进去，预览里才看得到
    wb.properties.creator='掬月'; wb.properties.title=title; tmp=out+'.tmp'; wb.save(tmp)
    with zipfile.ZipFile(tmp) as z, zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as o:
        for f in z.namelist():
            t=z.read(f); k=re.fullmatch(r'xl/worksheets/sheet(\d+)\.xml',f)
            if k: n=tot[int(k[1])-1]; u=re.sub(rb'(<f>SUM\([^<]*\)</f>)<v\s*/>|(<f>SUM\([^<]*\)</f>)<v></v>',lambda m:(m[1] or m[2])+b'<v>%d</v>'%n,t); assert u!=t; t=u
            o.writestr(f,t)
    os.remove(tmp)
def refs(s): r=sorted(s['Designator'].split(','),key=key); assert len(r)==int(s['Quantity']),s; return r
def main(d):
    S=source(os.path.join(d,'主板-元件清单.xlsx')); assert len(S)==len(T)==len({t[0] for t in T}) and set(S)=={t[0] for t in T},'两份清单的种类对不上'; rows=[]
    for i,(code,kind,name,par,pk,use) in enumerate(T):
        s=S[code]; ref=refs(s); by=[(b,sum(board(r)==b for r in ref)) for b in BD]; by=[x for x in by if x[1]]; where=by[0][0] if len(by)==1 else '，'.join(f'{b} {n}' for b,n in by)
        rows.append([i+1,kind,name,par,int(s['Quantity']),'、'.join(ref),where,use,s['Manufacturer Part'],brand(s['Manufacturer']),pk,code])
    wb=Workbook(); ws=wb.active; ws.title='主板元件清单'; n=fill(ws,'掬月主板 · 元件清单（中文版）',NOTE,H,rows)
    save(wb,os.path.join(d,'主板-元件清单-中文版.xlsx'),'掬月主板元件清单（中文版）',[n]); print('写好了 主板-元件清单-中文版.xlsx',len(T),'种',n,'个')
def apart(d):
    S={n:source(os.path.join(d,n,n+'-元件清单.xlsx')) for n in FOUR}; assert set().union(*S.values())=={t[0] for t in T},'种类对不上'
    for c in {t[0] for t in T}: w=[n for n in FOUR if c in S[n]]; assert set(PART.get(c,w))==set(w) and (len(w)==1 or c in PART),('几块板都用的，要分开写用在哪里',c,w)
    wb=Workbook(); wb.remove(wb.active); tot=[]; K=[x for x in H if x[0]!='在哪块板']
    for n in FOUR:
        rows=[[kind,name,par,int(S[n][c]['Quantity']),'、'.join(refs(S[n][c])),PART.get(c,{}).get(n,use),S[n][c]['Manufacturer Part'],brand(S[n][c]['Manufacturer']),pk,c] for c,kind,name,par,pk,use in T if c in S[n]]
        note=[f'数量按一块板算。上传嘉立创用“{n}”文件夹里的“{n}-元件清单.xlsx”，别传这份。','插座（J 开头）不要换型号，换了买的线插不上。小屏幕、喇叭、电机、灯带、插头线这些不焊在板上的，不在表里。']
        if n=='1-主板': note.insert(1,NOTE[1])
        tot.append(fill(wb.create_sheet(n),f'{n[2:]} · 元件清单（中文版）',note,K,[[i,*r] for i,r in enumerate(rows,1)]))
        print(n,len(rows),'种',tot[-1],'个')
    save(wb,os.path.join(d,'元件清单-中文版.xlsx'),'掬月四块板的元件清单（中文版）',tot); print('写好了 元件清单-中文版.xlsx，一共',sum(tot),'个')
apart(sys.argv[1]) if sys.argv[2:]==['分开'] else main(sys.argv[1])
