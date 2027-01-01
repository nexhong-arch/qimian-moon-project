"""把“物料清单.csv”里还要买的挑出来，整理成买东西用的表：先买什么、照什么搜、哪几样手上已经有。
规格、数量、注意都从 物料清单.csv 里取；这里只写“照这个搜”和“接哪块板”。
用法：python -I -B 要买的清单.py <物料清单.csv> <还要买的东西.xlsx>        要有 openpyxl"""
import sys,csv,re,collections
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side

# (物料清单里的名称, 照这个搜, 接哪块板, 注意；None = 用物料清单里的那句)
NOW=[
('软排线','立创商城搜 C2857569；淘宝搜“FFC 软排线 1.0mm 6P 300mm”','1 和 3','同向、反向都能用。多买几根，折坏了有得换。装之前要折两道 45°'),
('PH2.0 8 芯','PH2.0 8P 双头端子线 反向 100mm','1 和 2',None),
('XH2.54 4 芯','XH2.54 4P 双头端子线 反向 100mm','1 和 4',None),
('XH2.54 2 芯','XH2.54 2P 单头端子线 100mm','1','接 C1 快充板。快充板没买之前用不到'),
('PH2.0 2 芯','PH2.0 2P 单头端子线 150mm','1',None),
('PH2.0 3 芯','PH2.0 3P 单头端子线 100mm','1',None),
('MX1.25 4 芯','MX1.25 4P 单头端子线 100mm','1',None),
('MX1.25 5 芯','MX1.25 5P 单头端子线 150mm','1',None),
('PH2.0 4 芯','PH2.0 4P 转杜邦母头 散头 150mm','3',None),
('MX1.25 2 芯','MX1.25 2P 单头端子线 100mm','3',None),
('小屏幕','淘宝 item.taobao.com/item.htm?id=45571941191，选“不焊针”。搜的话：0.91 寸 OLED 128×32 IIC 4 针','1','链接里这款对过了，尺寸、孔的顺序、电压都对得上。买别家的，板子要 38×12，四个孔要是 GND、VCC、SCL、SDA'),
('C1 快充板','先别买，还没找到放得下的','1','底座里只留了 32×20×8 毫米。看得到尺寸的现成板都在 48×21.6 左右，往里多伸十几毫米，会顶到喇叭。没装它，别的照常用'),
('散热片','铝散热片 14×14×6','贴在快充板上','跟快充板一起买'),
('导热垫','导热硅胶垫 1mm','贴在快充板上','跟快充板一起买'),
('测温头','NTC 10K 3435 测温头 MX1.25 2P','1','跟快充板一起买。买不到带插头的，就再买一根 MX1.25 2P 单头线，自己焊 2 个点'),
('热缩管','热缩管 1.5 2 3 毫米','',None),
('高温胶带','聚酰亚胺高温胶带','',None),
('充电头','45W PD 充电头','2','看标签上有没有 15V 3A。用小的也能监测，但三个充电口会自动关掉'),
('充电线','C 对 C 数据线 3A','2',None)]
LATER=[('轴承','6809ZZ 轴承'),('硅胶套','硅胶管 内径3 外径6'),('硅胶脚垫','硅胶脚垫 直径8 厚2.5'),('铜箔胶带','铜箔胶带 20mm 导电'),('PETG','PETG 耗材'),('PLA','PLA 耗材 普通白、象牙白')]
F='Arial'; INK='14213D'; thin=Side(style='thin',color='D9DEE5')
width=lambda s: sum(2 if ord(c)>0x2e7f or c in '“”～×' else 1 for c in s)
def lines(s,w):                                  # 估一格要几行
    n,x=1,0
    for t in re.findall(r'[A-Za-z0-9.\-+/@]+|.',s):
        k=width(t)
        if x+k>w: n+=1; x=0
        x+=k
    return n
def sheet(wb,name,title,note,H,rows):
    ws=wb.create_sheet(name); ws['A1']=title; ws['A1'].font=Font(name=F,size=15,bold=True,color=INK); ws.row_dimensions[1].height=27
    for i,s in enumerate(note,2): ws.cell(i,1,s).font=Font(name=F,size=10.5,color='46536A'); ws.row_dimensions[i].height=17
    h=len(note)+3; mid={'买了','数量','接哪块板'}
    for c,(t,w) in enumerate(H,1):
        x=ws.cell(h,c,t); x.font=Font(name=F,size=11,bold=True,color='FFFFFF'); x.fill=PatternFill('solid',start_color='1F3A5F'); x.alignment=Alignment(horizontal='center' if t in mid else 'left',vertical='center'); ws.column_dimensions[x.column_letter].width=w
    ws.row_dimensions[h].height=24
    for i,row in enumerate(rows,h+1):
        for c,v in enumerate(row,1):
            x=ws.cell(i,c,v); x.font=Font(name=F,size=10.5,bold=H[c-1][0]=='名称',color=INK); x.border=Border(bottom=thin); x.alignment=Alignment(horizontal='center' if H[c-1][0] in mid else 'left',vertical='center',wrap_text=True)
        ws.row_dimensions[i].height=8+15*max(lines(str(v),H[c][1]-1.5) for c,v in enumerate(row))
    ws.freeze_panes=ws.cell(h+1,[t for t,_ in H].index('名称')+2); ws.sheet_view.showGridLines=False
    ws.page_setup.orientation='landscape'; ws.page_setup.paperSize=9; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=0; ws.sheet_properties.pageSetUpPr.fitToPage=True; ws.print_title_rows=f'{h}:{h}'
    print(name,len(rows),'行')
def main(src,out):
    R=list(csv.DictReader(open(src,encoding='utf-8-sig',newline=''))); num=lambda q: int(q) if q.isdigit() else q
    buy=[r for r in R if r['状态'] in('要买','自备')]; by=collections.defaultdict(list)
    for r in buy: by[r['名称']].append(r)
    screw=collections.Counter()
    for r in buy:
        if r['分类']=='螺丝': screw[r['名称']]+=int(r['数量'])
    named={t[0] for t in NOW}|{t[0] for t in LATER}; have={r['名称'] for r in buy if r['分类']!='螺丝'}
    assert named==have,('物料清单和这里对不上',named^have); assert all(len(by[n])==1 for n in named)
    one=lambda n: by[n][0]; wb=Workbook(); wb.remove(wb.active)
    sheet(wb,'先买这些','还要买的东西 · 先买这些',['跟打板一起买，板子到了就能接上试。1 是主板，2 是进线板，3 是月亮板，4 是前插口板。','PH2.0、XH2.54、MX1.25 是三种不同的插头，照着字买，别混。MX1.25 不是 GH1.25。线很便宜，每种可以多买一根备用。'],
        [('买了',6),('名称',15),('规格',40),('数量',9),('照这个搜',38),('接哪块板',13),('用在哪',24),('注意',50)],
        [['',n,one(n)['规格'],num(one(n)['数量']),s,b,one(n)['装在哪'],one(n)['注意'] if note is None else note] for n,s,b,note in NOW])
    sheet(wb,'装外壳时再买','还要买的东西 · 装外壳时再买',['板子通电没问题、外壳打印好了再买，不急。'],[('买了',6),('名称',15),('规格',34),('数量',11),('照这个搜',34),('用在哪',20),('注意',56)],
        [['',n,one(n)['规格'],num(one(n)['数量']),s,one(n)['装在哪'],one(n)['注意']] for n,s in LATER]+
        [['',n,'不锈钢',q,(lambda a:f'{a[0]} {a[1]}螺丝' if len(a)==2 else n)(n.split(' ')) if '螺母' not in n else n.replace(' ',' 六角'),'、'.join(dict.fromkeys(re.split('，',r['注意'])[0] for r in by[n])),''] for n,q in screw.items()])
    sheet(wb,'手上已经有的','这些不用买，照着点一遍，少哪样补哪样',['“先看一眼”那列写的，装之前先量或先试。'],[('有没有',8),('名称',26),('规格',46),('数量',8),('先看一眼',58)],
        [['',r['名称'],r['规格'],num(r['数量']),r['注意']] for r in R if r['状态']=='已有'])
    wb.properties.creator='掬月'; wb.properties.title='还要买的东西'; wb.save(out); print('写好了',out.split('/')[-1],'螺丝螺母共',sum(screw.values()))
main(*sys.argv[1:3])
