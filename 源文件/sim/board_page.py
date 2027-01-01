"""主板的“下单和装机”页。用法 board_page.py <输出文件夹> [分开 [主板带边]]。写了“分开”就出四块板各下一单的那份，图里去掉拼板的边框，正反面两张图另存在“图片”里；四块都不带工艺边（12-31 定的）。再写“主板带边”是另一种说法：主板自己带一圈边，打板文件也要用 分开打板.py 出带边的那种，平时不用。线来自 wires.py（跟展示页、接线表同一份），插座位置来自 ../board/panel.json（画板数据），图来自 ../board/（从打板文件和元件三维外形画的）"""
import base64, html, json, math, sys
from pathlib import Path
import wires
OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True); E=html.escape; IMG=Path('../board'); P=json.load(open(IMG/'panel.json')); CAB=wires.CAB; AT=P['at']
MARK={'J1':'月亮排线','J2':'后进线','J3':'C1快充板','J4':'前插口','J5':'喇叭','J6':'测温','J7':'电机','J8':'编码器','J9':'屏','J10':'麦克风','J302':'雷达','J303':'灯1','J304':'灯2','J305':'灯3','J306':'灯4','J102':'接主板','J203':'接主板','J301':'接主板'}
SEP=len(sys.argv)>2 and sys.argv[2]=='分开'; EDGE=SEP and '主板带边' in sys.argv[3:]; b64=lambda b: 'data:image/jpeg;base64,'+base64.b64encode(b).decode()
uri=lambda n: b64((IMG/n).read_bytes())
VB='0 0 1984 1904'
if SEP:                                                                       # 把拼板图里的边框、连接位抹掉，只留四块板
    import io; from PIL import Image, ImageDraw; D=(IMG/'设计').resolve(); sys.path[:0]=[str(D),str(D/'lib')]; import os; os.environ['BD']=str(D/'main'); import panel as PN, bd; from shapely.ops import unary_union
    K=1984/PN.W; CROP=(3.6,5.6,95.6,90.9); VB=f'{CROP[0]*K:.0f} {(PN.HH-CROP[3])*K:.0f} {(CROP[2]-CROP[0])*K:.0f} {(CROP[3]-CROP[1])*K:.0f}'
    def body(b): return [PN.TG(b,bd.Part(q['ref'],q['key'],{},q['x'],q['y'],q['rot']).body()) for q in PN.O[b]['parts'] if q['key']!=bd.TP]
    SHAPE={b:unary_union([PN.BO[b],*(g for g in body(b) if g.difference(PN.BO[b]).area>1)]).buffer(.03) for b in PN.PL}
    def clean(n,bg,back=False,box=None,wide=None,q=86,only=None):
        im=Image.open(IMG/n).convert('RGB'); fx=(lambda x:(PN.W-x)*K) if back else (lambda x:x*K); fy=lambda y:(PN.HH-y)*K; d=ImageDraw.Draw(im); shp=PN.BO if back else SHAPE
        for i,(b,(x,y,dr)) in enumerate(PN.TABP):                             # 邮票孔在板边留下的半个圆，补成旁边的颜色
            ux,uy=PN.TB.DIR[dr]; hs=PN.TB.holes((x,y,dr)); c=im.getpixel((round(fx(hs[0][0]-ux*.62)),round(fy(hs[0][1]-uy*.62))))
            for hx,hy in hs: d.ellipse([fx(hx)-.36*K,fy(hy)-.36*K,fx(hx)+.36*K,fy(hy)+.36*K],fill=c)
        s=3; m=Image.new('L',(im.width*s,im.height*s),0); e=ImageDraw.Draw(m)
        for g in ([shp[only]] if only else shp.values()):
            for k in (g.geoms if hasattr(g,'geoms') else [g]): e.polygon([(fx(x)*s,fy(y)*s) for x,y in k.exterior.coords],fill=255)
        im=Image.composite(im,Image.new('RGB',im.size,bg),m.resize(im.size,Image.LANCZOS)); x0,y0,x1,y1=box or CROP
        if box or wide: im=im.crop(tuple(round(v) for v in((min(fx(x0),fx(x1)),fy(y1),max(fx(x0),fx(x1)),fy(y0)))))
        if wide: im=im.resize((wide,round(im.height*wide/im.width)),Image.LANCZOS)
        o=io.BytesIO(); im.save(o,'JPEG',quality=q); return b64(o.getvalue())
    def framed(b,wide=1030,q=84):
        """带工艺边的一块：板子还是那张图里的，边条、孔、对位点照打板文件画，再标出剪哪里、掰哪里"""
        import rail as RL; f=RL.frame(b); x0,y0,x1,y1=f.box; ML,MT,s=15,8,2; w,h=round((x1-x0+2*ML)*K),round((y1-y0+2*MT)*K); fx=lambda x:(x-x0+ML)*K; fy=lambda y:(y1+MT-y)*K; big=Image.new('RGB',(w*s,h*s),'#ffffff'); d=ImageDraw.Draw(big); pt=lambda r:[(fx(x)*s,fy(y)*s) for x,y in r.coords]
        def dot(d,p,r,c,s=1): d.ellipse([(fx(p[0])-r*K)*s,(fy(p[1])-r*K)*s,(fx(p[0])+r*K)*s,(fy(p[1])+r*K)*s],fill=c)
        d.polygon(pt(f.panel.exterior),fill='#6f8579'); [d.polygon(pt(g.exterior),fill='#8aa395') for g in f.cu]; [d.polygon(pt(g.exterior),fill='#ffffff') for g in f.slot]
        for g in f.tool: dot(d,g,1,'#ffffff',s)
        for g in f.mark: dot(d,g,1,'#b9b07f',s); dot(d,g,.5,'#d9a441',s)
        big=big.resize((w,h),Image.LANCZOS); src=Image.open(IMG/'正面-贴好.jpg').convert('RGB'); m=Image.new('L',(src.width*3,src.height*3),0); [ImageDraw.Draw(m).polygon([(x*K*3,(PN.HH-y)*K*3) for x,y in g.exterior.coords],fill=255) for g in (SHAPE[b].geoms if hasattr(SHAPE[b],'geoms') else [SHAPE[b]])]
        big.paste(src,(round((ML-x0)*K),round((y1+MT-PN.HH)*K)),m.resize(src.size,Image.LANCZOS)); d=ImageDraw.Draw(big); [dot(d,g,.3,'#ffffff') for g in f.bite]
        o=io.BytesIO(); big.resize((wide,round(h*wide/w)),Image.LANCZOS).save(o,'JPEG',quality=q); L=''; ym=(y0+y1)/2; e=RL.E
        for x,a,tx in((x0,'end',x0-2.4),(x1-e,'start',x1+2.4)): L+=f'<path d="M{fx(x-1.4):.0f},{fy(ym):.0f}H{fx(x+e+1.4):.0f}"/><text x="{fx(tx):.0f}" y="{fy(ym):.0f}" text-anchor="{a}">1 剪断</text>'
        for x,y,dr in f.tabs: up=dr=='u'; L+=f'<path d="M{fx(x-3.6):.0f},{fy(y):.0f}H{fx(x+3.6):.0f}"/><text x="{fx(x):.0f}" y="{fy(y1+3.4 if up else y0-3.4):.0f}" text-anchor="middle">2 掰断</text>'
        return f'<svg class="ed" viewBox="0 0 {w} {h}" role="img" aria-label="带工艺边的主板：先把左右两条边各剪断一处，再沿四排小孔把上下两条边掰下来"><image href="{b64(o.getvalue())}" width="{w}" height="{h}"/><g class="hp">{L}</g></svg>',f
# ---------------------------------------------------------------- 每根线：插哪、另一头、买什么
C={}
for k,c in CAB.items():
    a=c['a'].split(' ')[1]; b=c['b'].split(' ')[-1] if c['b'].split(' ')[-1] in('J102','J203') else ''
    C[k]=dict(a=a,b=b,s=c['solder'],an=c['a'],bn=c['b'],kind=c['kind'],buy=c['buy'],name=c['name'])
C['排']=dict(a='J1',b='J301',s=0,an='主板 J1',bn='月亮板 J301',kind='6 芯软排线（FFC），1.0 间距，JS10A-06P-300-4-8，立创编号 C2857569',buy=300,name='月亮排线')
FAR=dict(L3='C1 快充小板的 IN+、IN-',L4='喇叭两个焊片',L5='测温头（自带插头）',L6='电机三根线，随便接',L7='AS5600 小板的 GND、VCC、SCL、SDA',L8='0.91 寸屏的 GND、VCC、SCL、SDA',L9='圆形麦克风的 5 个脚，再把 L/R 和 GND 连起来',L10='雷达底板的针：J17 的 5V、GND，J16 的 TX0、GND',L11='第 1 段灯带的 +、-',L12='第 2 段灯带',L13='第 3 段灯带',L14='第 4 段灯带')
assert set(C)-{'排'}==set(CAB) and sum(c['s'] for c in C.values())==29
GRP=[('先插这一根','第一次通电只要它',['L1']),('底座里其余的','C1 的 L3 最后插',['L2','L4','L5','L6','L7','L8','L9','L3']),('底座到月亮','',['排']),('月亮里','跟着月亮转',['L10','L11','L12','L13','L14'])]
assert sorted(i for *_,L in GRP for i in L)==sorted(C)
rows='';info={}
for t,s,L in GRP:
    rows+=f'<tr><td class="gh" colspan="4">{t}'+(f'<small>{s}</small>' if s else '')+'</td></tr>'
    for i in L:
        c=C[i]; far=f'{c["bn"]}<small>印着“{MARK[c["b"]]}”</small>' if c['b'] else E(FAR[i])
        end='插' if not c['s'] else f'<b>焊 {c["s"]} 点</b>'; kind=c['kind'].replace('一头插头、一头焊','一头插头')
        rows+=f'<tr data-w="{i}"><td><b class="no{" s" if c["s"] else ""}">{i}</b></td><td><strong>{c["an"]}</strong><small>印着“{MARK[c["a"]]}”</small></td><td class="s">{far}<small>{end}</small></td><td>{E(kind)}<small>{c["buy"]} 毫米</small></td></tr>'
        info[i]=f'{"软排线" if i=="排" else i}：{c["an"]}（印“{MARK[c["a"]]}”） → '+(f'{c["bn"]}（印“{MARK[c["b"]]}”）' if c['b'] else FAR[i])+('，两头都是插的。' if not c['s'] else f'，那头要焊 {c["s"]} 个点。')
# ---------------------------------------------------------------- 插线图
k=1984/P['W']; X=lambda x:x*k; Y=lambda y:(P['H']-y)*k
def top():
    s=f'<svg class="zn" viewBox="{VB}" role="group" aria-label="插线图"><image href="{clean("正面-贴好.jpg","#e9edf2") if SEP else uri("正面-贴好.jpg")}" width="1984" height="1904"/>'; g=''
    for i in [i for *_,L in GRP for i in L]:
        c=C[i]; e=[AT[r] for r in(c['a'],c['b']) if r]
        if len(e)==2: s+=f'<path class="jn" data-j="{i}" d="M{X(e[0][2]):.0f},{Y(e[0][3]):.0f}L{X(e[1][2]):.0f},{Y(e[1][3]):.0f}"/>'
        for q in e: w=62 if len(i)<3 else 80; x,y=X(q[2]),Y(q[3]); g+=f'<g class="pd{" s" if c["s"] else ""}" data-w="{i}" tabindex="0" role="button" aria-label="{E(info[i])}"><rect x="{x-w/2-6:.0f}" y="{y-34:.0f}" width="{w+12}" height="68" rx="34"/><text x="{x:.0f}" y="{y+2:.0f}">{i}</text></g>'
    return s+g+'</svg>'
if SEP: pics=''.join(f'<img data-p="{p}" src="{clean(n,"#ffffff",back,None,1500,80)}" alt="{t}"{" class=on" if p=="a" else ""}>' for p,n,back,t in(('a','正面-贴好.jpg',False,'元件都贴好以后的正面'),('b','正面-空板.jpg',False,'没贴元件的正面'),('c','背面.jpg',True,'背面，印着每个插座的脚名')))
else: pics=''.join(f'<img data-p="{p}" src="{uri(n)}" alt="{t}"{" class=on" if p=="a" else ""}>' for p,n,t in(('a','斜着看.jpg','元件都贴好以后，斜着看'),('b','正面-空板.jpg','没贴元件的正面'),('c','背面.jpg','背面，印着每个插座的脚名')))
# ---------------------------------------------------------------- 文字
SIZE=f'{P["W"]}×{P["H"]}'; NP=P['parts']; NK=P['kinds']; ST=json.load(open(IMG/'stock.json'))
li=lambda L: ''.join(f'<li>{x}</li>' for x in L); tr=lambda L: ''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in L)
UP=['<b>网页下单（推荐）</b>：在嘉立创的 PCB 下单页上传“主板-打板文件.zip”。勾上 SMT 贴片，再上传“主板-元件清单.xlsx”和“主板-贴片坐标.csv”。','<b>从软件里下单</b>也行：嘉立创EDA 专业版导入旁边的“主板-嘉立创工程.epro”，进“主板PCB”，点“下单 → PCB下单”。但软件自己算的坐标里，斜着放的 J1（月亮排线座）会偏 1.1 毫米，要在贴片预览里把它挪正；网页上传的坐标已经改好。']
OPTS=[('层数','4 层',''),('尺寸',SIZE+' 毫米','上传后自己会认出来，对一下'),('拼版','我已经拼好了，邮票孔','款数填 4。出货方式选“拼板 → 按客户资料出货”，小板总数填 20。问要不要加定位孔和 MARK 点，选不同意：都画好了'),('数量','5 张','最少就是这么多'),('板厚','1.6 毫米',''),('表面处理','无铅 OSP','不加钱，也够平；元件都由厂家贴，够用。想更保险就选沉金，多约 107 元'),('过孔','塞油','四层板默认就是它'),('铜厚','外层 1 oz，内层 0.5 oz','就是默认的'),('最细的线缝、最小的孔','0.127 毫米、0.3 毫米','四层板的常规能力之内'),('贴片','标准型，只贴正面','ESP32 模块怕潮，嘉立创只让它走标准型。最少可以只贴 2 张'),('颜色','随意','装进去看不到')]
LOOK=['<b>四块板之间要能看到镂空的缝。</b>预览图里要是连成一片，别付款，先问客服。','<b>插座的型号别让换。</b>J1–J10、J102、J203、J301–J306 换了型号，买的线就插不上。',f'<b>{NK} 种元件应该全部认出来，也都有货。</b>{ST["date"]}查过，最少的一种还有 {ST["min"]} 个。','<b>贴片预览里的方向。</b>对照上面的图，看芯片的圆点、三颗铝电容的黑边（负极），还有斜着的 J1 有没有对准焊盘。']
COST='12 月 26 日照嘉立创的计价页和收费表算：5 张裸板约 490 元（选沉金再加 107），贴片费约 1150–1300 元，元件一套约 70–100 元。加起来，贴 2 套约 1800–2100 元，贴满 5 套约 2000–2400 元，不含运费。贴片费是照收费表估的，登录以后页面报的价才算数。'
FIRST=['沿邮票孔掰开四块：两只手捏在孔的两边，折一下就断。毛边用锉刀磨掉。','看主板：U1、U2、U5、U9 的脚之间没有连锡。','万用表打到通断档，黑表笔放 <b>GND</b>，红表笔依次点 <b>15V、5V、3V3</b> 三个圆点，都不该一直响。响一下就停是电容在充电，没事。','只插 <b>L1</b>：主板 J2 到进线板 J102。别的都先别插。','用数据线把进线板接到电脑。主板上绿灯 D3 亮；量 5V 点有 4.6–5.0V，3V3 点有 3.3V。电脑应该认出一个串口；芯片里还没程序，它可能时有时无，按住“下载”再点一下“复位”就稳住了。','拔掉电脑，换 45W 充电头。量 15V 点有 15V 左右，5V 点有 5.0–5.2V，3V3 点有 3.3V。','都对，断电，再插别的线。C1 快充板最后插。']
BAD='<b>哪一步不对就停下来，拔电。</b>绿灯亮、电脑却认不出设备，先怀疑 L1 买成了另一种排法（见下面“买线”第一条）。闻到味道、芯片烫手，别再插第二次，把量到的数告诉我。'
WIRE=['<b>L1、L2 要“1 脚对 1 脚”的。</b>两头带插头的线有两种排法，店家多半把这种叫“反向”，叫法不统一，下单前问一句。买错不会烧：电源脚是左右对称排的，只是电脑认不出、C2 和 C3 对调。','L7 和 L8 的插头一样、脚也一样，插反了只是两个都没反应，对调就好。','L11–L14 四根一样，随便插。','L10 的杜邦母头要四个散的，别要连成一排的。','买来的线颜色不一定跟图上一样，认脚号。板子背面印着每个座的脚名，从三角标记那头数起。','插头有正反，对不上别硬按。拔的时候捏住插头，别拽线。','软排线：掀开翻盖，插到底，再压下翻盖。座子两面都有触点，正反都能接；装好后灯不亮、雷达也没数据，就把一头翻个面再插，不会烧。插头那一段厚 0.3 毫米，两头的硬片别超过 8 毫米，再长就弯不过来。']
FIT=['<b>主板</b>：元件朝下，背面隔着印的“主板垫片”贴在中层板下面，4 颗 M3×6。垫片在 5V 降压背后挖空了一块，那是散热用的，别塞东西。','<b>前插口板、进线板</b>：也是元件朝下，各隔一片垫片，各 3 颗 M3×6。先别拧死，插口对准外壳的口子再拧紧。','<b>C1 快充板</b>：放进托架，散热片朝下，测温头贴在散热片旁边。','先装板子，后插线。喇叭和麦克风在底盖上，线留了 150 毫米，底盖能翻开。','<b>月亮板</b>：2 颗 M2.5×5 锁在中隔板上。四段灯带、雷达的线都插它。']
PINS=[('C1、C2、C3 开关','EN1 → 40，EN2 → 38，EN3 → 39 号脚，高电平开。39 号脚一上电自带上拉，板上已经压住，程序里别再打开内部上拉'),('灯调光','47 号脚，高电平亮，用 20 kHz'),('雷达数据','16 号脚，只收不发'),('功放','BCLK → 7，LRC → 8，DIN → 9，开关 SD → 21（高电平响）'),('麦克风','SCK → 4，WS → 5，SD → 6'),('电机','IN1 → 18，IN2 → 17，IN3 → 10，EN → 15，报错 nFAULT → 11。驱动用 15V 供电，程序要把电机电压限在 1.5V 左右'),('角度传感器','SDA → 12，SCL → 13，单独一路 I²C，地址 0x36'),('屏、测电流、取电芯片','SDA → 42，SCL → 41。屏 0x3C，INA3221 0x40（1、2、3 路就是 C1、C2、C3，采样电阻 50 毫欧），HUSB238 0x08'),('测温','C1 快充板 TH1 → 1，主板降压 TH2 → 2'),('写程序','19、20 号脚走背后的充电口，插电脑就能写。写不进去时，按住“下载”再点一下“复位”')]
def volt(t): r=10*math.exp(3435*(1/(t+273.15)-1/298.15)); return f'{3.3*r/(r+10):.2f} V'                     # 10k、B 3435，上面串 10k 到 3.3V
NTC=[('C1 快充板（TH1）','60 °C，断开 C1',volt(60),'46 °C',volt(46)),('主板降压（TH2）','62 °C，断开 C2、C3，灯不超过 30%',volt(62),'50 °C',volt(50))]
DONE=['从打板文件反推回铜皮和孔：96 组连线，没断、没短；不同的线之间最近 0.127 毫米。','嘉立创EDA 自带的查错：0 处。',f'{NK} 种元件的编号、方向、位置、钢网开口都跟设计对得上。','每颗芯片的脚位、外围取值，都照芯片手册对过。','放进整机三维模型：122 个零件两两不碰，±170° 转一圈也不碰；按顺序装得进去。','插错、插反、买错排法都算过：不会烧。','发热：真实一夜降压芯片最热约 64 °C。三个口一直顶格、降压再差一点，靠测温点断开，芯片最热约 88 °C，旁边的塑料 58 °C。']
TODO=['板子没打样，没通过电。上面的温度、电压都是算出来的。','降压的效率、纹波、对雷达的干扰，要实测。','三个口的限流值要实测。算出来 C1 约 2.2 A（15V），C2 约 2.1 A、C3 约 2.1 A（5V）。','没有懂电路的人审过。下单前最好拿“主板-原理图.pdf”找人看一眼。','程序还没写：现在机器里的程序不认识这块板。','灯带的电压、喇叭的阻抗、麦克风的芯片型号，还等你量。']
T=Path('../view/page/board.html').read_text(encoding='utf-8'); NAMEF='主板-下单和装机.html'
if SEP:
    def rep(a,b): global T; assert T.count(a)==1,a[:60]; T=T.replace(a,b)
    NAMEF='下单和装机-分开打板.html'; WHO=[('main','1-主板','标准型','主控、功放、电机驱动、5V 降压都在它上面'),('inlet','2-进线板','经济型','背后的充电口，跟充电头要 15V'),('moon','3-月亮板','经济型','接雷达和四段灯带'),('front','4-前插口板','经济型','前面的 C2、C3 两个口')]; row=''
    if EDGE: EDP,EF=framed('main')
    for b,n,m,w in WHO:
        g=PN.BO[b].bounds; s=SHAPE[b].bounds; z=f'{g[2]-g[0]:.4g}×{g[3]-g[1]:.4g}'; row+=f'<tr><td><img class="th" src="{clean("正面-贴好.jpg","#ffffff",False,(s[0]-.6,s[1]-.6,s[2]+.6,s[3]+.6),200,82,b)}" alt=""></td><td><strong>{n}</strong><small>{w}</small></td><td>'+(f'{EF.size[0]:g}×{EF.size[1]:g}<small>连四周的边；板子本身 {z}</small>' if b=='main' and EDGE else z)+f'</td><td><strong>{m}</strong></td></tr>'
    COPY=lambda s: f'<span class="note" id="note">{s}</span><button type="button" class="cp" id="cp">复制这句话</button>'; SMALL='贴片选经济型：<a href="https://www.jlc.com/portal/server_guide_30669.html" target="_blank" rel="noopener">嘉立创写明经济型不用工艺边</a>。选成标准型就会要你加边。'
    if EDGE: SHIP=[('出货方式','主板：拼板 → 按客户资料出货<br>三块小板：单片','小板别选拼板，选了就没有特价'),('合计小板数量','5','只有主板那一单会问')]; RIM=f'''<h3>只有主板带一圈边框</h3><div class="two edg"><div><p>主板是异形的，又只能走标准型贴片，得有一圈边让机器夹着，厂家管它叫“工艺边”。这圈边已经画在打板文件里：四面各 5 毫米宽，带定位孔和 MARK 点，整张 {EF.size[0]:g}×{EF.size[1]:g}，照嘉立创的规范画的。</p>
<ol><li>出货方式选“拼板 → 按客户资料出货”，“合计小板数量”填 5。</li><li>弹窗问要不要加定位孔、MARK 点，选“同意添加”。文件里本来就有，不会重复加。</li><li><b>“确认生产稿”选“需要”，多 3 元。</b>开工前看一眼图：板子和边之间是空的，只有四处连着，就对了。</li><li><b>在“PCB订单备注”里贴上这句话：</b>{COPY('文件里已经画好工艺边、定位孔和 MARK 点，请直接按文件做。需要改动边条或连接点的话，请先发图给我确认。')}</li></ol></div>
<figure>{EDP}<figcaption class="cap">灰的这圈就是边框，到手以后去掉：先剪 1，再掰 2。</figcaption></figure></div>
<p class="tip"><b>另外三块不带边，按单片下。</b>{SMALL}</p>'''
    else: SHIP=[('出货方式','单片','四块都一样')]; RIM=f'''<h3>主板那一单，多做两步</h3><p>四块板的文件都不带边。主板装着 ESP32 模块，只能走标准型贴片，机器要夹着四周的一圈边才能贴，厂家管它叫“工艺边”。这圈边让嘉立创来加：下单页上写着，因为贴片需要，他们会帮你加工艺边和 MARK 点，不另外通知。</p>
<ol><li><b>在“PCB订单备注”里贴上这句话：</b>{COPY('这块板要做标准型 SMT 贴片，文件里没有画工艺边。请按贴片要求加上工艺边、MARK 点和定位孔，整张不小于 70×70 毫米，板子本身不要改。加好请先发图给我确认。')}</li><li><b>“确认生产稿”选“需要（确认2次，收费3元）”。</b>他们会先发图：四周多了一圈边、板子本身没变，再点确认。</li></ol>
<p class="tip"><b>万一客服说异形板这样加不了：</b>“出货方式”改选“拼板 → 嘉立创帮拼 → 非常规人工拼板”，示意图选“没有示意图”，“其他要求”里贴同一句话。页面上写的是 30 元一款。</p>
<p class="tip"><b>另外三块什么都不用加。</b>{SMALL}</p>
<h3>想从嘉立创EDA 里下单</h3><p>也行。导入“四块板-嘉立创工程.epro”，里面是四块单独的板，都不带边。打开要下的那张 PCB，点“下单 → PCB下单”，选项照上面填。到贴片那一步，坐标要换成文件夹里的“贴片坐标.csv”：软件自己算的坐标里，主板上斜着的 J1 会偏 1.1 毫米。</p>'''
    ORDER=f'''<section id="order"><h2>下单：四块板，下四单</h2>
<p>一个文件夹是一块板，里面三个文件，都要上传，别混着传。旁边的“元件清单-中文版.xlsx”是给你看的：每个元件叫什么、用在哪里，一块板一页。</p>
<div class="tw"><table><thead><tr><th></th><th>文件夹</th><th>尺寸（毫米）</th><th>贴片选哪种</th></tr></thead><tbody>{row}</tbody></table></div>
<p class="tip"><b>想稳一点，先下 1 和 2。</b>有这两块就能通电、写程序，喇叭、麦克风、屏、电机、C1 快充都能试。没问题再下 3 和 4，万一要改图也少花钱。</p>
<h3>每一单都这么走</h3><ol><li>在嘉立创的 PCB 下单页上传这块板的“打板文件.zip”，选项照下面的表填。</li><li>提交 PCB 订单，接着去下 SMT：上传同一个文件夹里的“元件清单.xlsx”和“贴片坐标.csv”。</li><li>按上面的表选标准型或经济型，只贴正面。贴片数量最少可以选 2 片。</li></ol>
<h3>PCB 选项</h3><div class="tw"><table class="op"><tbody>{tr([('板子层数','4 层',''),('板子数量','5 片','最少就是这么多'),('拼板款数','1',''),*SHIP,('成品板厚','1.6 毫米',''),('阻焊颜色','绿色','三块小板走经济型贴片，只能是绿色'),('阻焊覆盖','过孔塞油','四层板默认就是它'),('焊盘喷镀','无铅 OSP','不加钱，够用'),('铜厚','外层 1 盎司，内层 0.5 盎司','就是默认的'),('是否 SMT 贴片','需要','')])}</tbody></table></div>
{RIM}
<h3>付款前再看几件事</h3><ul>{{{{LOOK}}}}</ul><p class="cap">{{{{COST}}}}</p></section>'''
    i=T.index('<section id="order">'); j=T.index('<section id="first">'); T=T[:i]+ORDER+'\n'+T[j:]
    rep('掬月主板 · 下单和装机</title>','掬月主板 · 分开打板，下单和装机</title>'); rep('四块小板拼成一张下单，到手掰开就能用。','四块板分四单下，比拼成一张便宜。'); rep('取电都在这张板上','取电都在板上'); rep('原理图在“主板-原理图.pdf”。“主板-嘉立创工程.epro2”是工程备份，换了电脑可以在嘉立创EDA 专业版里导入。','旁边的“四块板-嘉立创工程.epro”要改图时用，在嘉立创EDA 专业版里导入。原理图“四块板-原理图.pdf”在“其他资料”里。')
    CSS='.edg{grid-template-columns:1.15fr 1fr;align-items:start}.edg figure{margin:0}.ed{display:block;width:100%;height:auto;max-width:520px;margin:0 auto}.hp path{stroke:var(--sol);stroke-width:12;stroke-dasharray:26 14;fill:none}.hp text{font-size:62px;font-weight:700;fill:var(--sol);dominant-baseline:central}.edg .cap{text-align:center;margin:4px 0 0}@media(max-width:820px){.edg{grid-template-columns:1fr}}@media(max-width:520px){.hp text{font-size:82px}}' if EDGE else ''
    rep('</style>',CSS+'.th{display:block;width:92px;height:auto}.tip{background:#eef4ff;border:1px solid #c6d8fb;border-radius:10px;padding:11px 14px;margin:14px 0}.note{display:block;margin:6px 0;padding:9px 12px;border-radius:8px;background:var(--soft);user-select:all}.cp{font:inherit;font-size:14.5px;padding:6px 14px;min-height:38px;border:1px solid var(--ink);border-radius:8px;background:#fff;cursor:pointer}@media(max-width:520px){.th{width:64px}}@media print{.cp{display:none}}\n</style>')
    rep('window.ready=1',"document.getElementById('cp').onclick=async e=>{const n=document.getElementById('note'),b=e.currentTarget;let ok=false;try{await navigator.clipboard.writeText(n.textContent);ok=true}catch(_){const r=document.createRange();r.selectNodeContents(n);const s=getSelection();s.removeAllRanges();s.addRange(r);try{ok=document.execCommand('copy')}catch(_){}}b.textContent=ok?'复制好了':'选中上面这句，按 ⌘C';setTimeout(()=>b.textContent='复制这句话',2500)};window.ready=1")
    LOOK=['<b>主板的预览图里要看到一圈边和镂空的缝。</b>板子和边连成一片的话，别付款，先问客服。' if EDGE else '<b>预览图里是一块单独的板。</b>四周没有边框，也没有成排的小孔。','<b>元件应该全部认出来。</b>主板 49 种 101 个，进线板 10 种 10 个，月亮板 8 种 11 个，前插口板 4 种 9 个。',LOOK[1],'<b>贴片预览里的方向。</b>对照上面的图，看芯片的圆点、铝电容的黑边（负极；主板两颗，月亮板一颗），还有主板上斜着的 J1 有没有对准焊盘。',f'<b>缺货就先停。</b>{ST["date"]}查的时候 {NK} 种都有货，最少的一种还有 {ST["min"]} 个。']
    COST='大概多少钱：12 月 26 日照嘉立创的收费表估过，四单都贴 2 套一共约 1300–1500 元，都贴 5 套约 1500–1800 元，不含运费。'+('主板带边以后要按拼板算，12 月 28 日下单页报的裸板是 181 元。' if EDGE else '12 月 31 日下单页上，主板裸板按单片报 160 元（5 片）。')+'登录以后页面报的价才算数。'
    FIRST[0]='先去掉主板四周的边：用斜口钳或小锯，把左右两条边各剪断一处；再捏住上面、下面那条边，沿小孔折下来。手别压在元件上。毛边用锉刀磨平，不然装不进去。三块小板没有边。' if EDGE else '主板到手要是带着一圈边（嘉立创贴片时加的），先去掉：沿小孔掰断，掰不动就用斜口钳剪。手别压在元件上。毛边用锉刀磨平，不然装不进去。另外三块没有边。'
    DONE.insert(1,'拆成四份以后逐块又查了一遍：连线、孔、外形、元件和坐标，都跟拼在一起的那份一样。'); 
    if EDGE: DONE.insert(2,'主板加了工艺边以后又量了一遍：边宽、缝、连接处、定位孔、MARK 点都合嘉立创的规范，板子里面一点没动；换另一套软件读，结果也一样。')
    else: DONE[DONE.index('嘉立创EDA 自带的查错：0 处。')]='嘉立创EDA 的工程也改成了四块单独的板：逐块查错都是 0 处；它自己出的打板文件跟这里要上传的逐层比过，图形、孔、元件都一样。'
    TODO[3]=TODO[3].replace('主板-原理图.pdf','四块板-原理图.pdf'); assert '四块板-原理图' in TODO[3]
    T=T.replace('{{UP}}','').replace('{{OPTS}}','')
for a,v in dict(NP=str(NP),PICS=pics,UP=li(UP),OPTS=tr(OPTS),LOOK=li(LOOK),COST=COST,FIRST=li(FIRST),BAD=BAD,TOP=top(),ROWS=rows,WIRE=li(WIRE),FIT=li(FIT),PINS=tr(PINS),NTC=tr(NTC),DONE=li(DONE),TODO=li(TODO),INFO=json.dumps(info,ensure_ascii=False)).items(): assert SEP and a in('UP','OPTS') or '{{'+a+'}}' in T,a; T=T.replace('{{'+a+'}}',v)
assert '{{' not in T; f=OUT/NAMEF; f.write_text(T,encoding='utf-8')
if SEP:                                                                       # 页面里的图另存一份，下单时好对照
    import re; (OUT/'图片').mkdir(exist_ok=True)
    for n,k in (('四块板-正面','data-p="a" src="'),('四块板-背面','data-p="c" src="'),*([('1-主板-带边框','<svg class="ed"[^>]*><image href="')] if EDGE else [])): (OUT/'图片'/f'{n}.jpg').write_bytes(base64.b64decode(re.search(k+r'data:image/jpeg;base64,([^"]+)',T)[1]))
print(f.name,round(f.stat().st_size/1024),'KB；线',len(C),'根；测温',NTC)
