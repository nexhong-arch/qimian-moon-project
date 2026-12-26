"""分电板的“下单和焊接”页。用法 board_page.py <输出文件夹>。线来自 view/geo.json（跟展示页、接线表同一份），焊盘位置来自 board.json，图来自 ../board/（从打板文件画的）"""
import base64, html, json, math, re, sys
from pathlib import Path
OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True); E=html.escape
G=json.load(open('../view/geo.json')); B=json.load(open('board.json')); IMG=Path('../board')
NAME=dict(esp='主控',foc='电机驱动板',pdin='取电板',pd1='C1 快充板',c2='C2 口板',c3='C3 口板',ntc='测温头',amp='功放板',oled='小屏幕')
CN={v:k for k,v in dict(红='#d7263d',黑='#1b1b1f',橙='#ff7a1a',黄='#ffd400',绿='#17b35a',蓝='#2b8cff',紫='#9b5de5',白='#f2f2f2',青='#19d3e6',粉='#ff5fa2',棕='#8a5a33',黄绿='#b7e34b').items()}
spare=lambda w: 70 if re.search(r'esp\.|foc\.|mic\.|spk\.',w['a']+w['b']) else 15
cut=lambda w: math.ceil((w['L']+spare(w))/5)*5                                              # 跟接线表同一个算法
ink=lambda c: '#fff' if sum(int(c[i:i+2],16)*k for i,k in((1,.3),(3,.59),(5,.11)))<140 else '#111418'
W={w['id']:w for w in G['wires'] if 'p' in w and 'psb.' in w['a']+w['b']}
from layout import PADS_
POS={PADS_[r]:(x,y) for r,_,x,y,*_ in B['pads']}
def ends(w):
    a,b=(w['a'],w['an']),(w['b'],w['bn'])
    if b[0].startswith('psb.'): a,b=b,a
    return a[0][4:],a[1],NAME[b[0].split('.')[0]],b[1]                                     # 板上的孔、板上的字、那头的模块、那头的脚
# ---------------------------------------------------------------- 焊线顺序
GRP=[('先焊这两根','15V 进线。焊完先做上面的“第一次通电”',[1,2]),('窗口旁','贴着长方形窗口的三个小焊盘，去取电板',[57,56,55]),('内排','离板子内沿最近的一排',[42,43,40,39,46]),('中排','',[48,47,45,44,41]),('外排','',[50,49,54,53,52,51]),('右边的粗线孔','圆孔接正，方孔接地',[13,14,11,12,9,10,5,6,3,4]),('电机','F2 旁边的两个大焊盘',[7,8])]
o=[i for *_,L in GRP for i in L]; assert sorted(o)==sorted(W) and len(o)==len(set(o))==33,(set(o)^set(W))
badge=lambda w: f'<b class="no" style="background:{w["col"]};color:{ink(w["col"])}">{w["id"]}</b>'
rows='';info={}
for t,s,L in GRP:
    rows+=f'<tr><td class="gh" colspan="5">{t}'+(f'<small>{s}</small>' if s else '')+'</td></tr>'
    for i in L:
        w=W[i]; _,on,m,far=ends(w); on=re.sub(r'^(窗口旁|内排|中排|外排) ','',on)
        rows+=f'<tr data-w="{i}"><td>{badge(w)}</td><td><strong>{E(on)}</strong></td><td>{m} <strong>{E(far)}</strong></td><td class="c"><i class="sw" style="background:{w["col"]}"></i>{CN[w["col"]]} {w["awg"]}</td><td class="n">{cut(w)}</td></tr>'
        info[str(i)]=f'{i} 号线：板上 {ends(w)[1]} → {m} {far}，{CN[w["col"]]}色 AWG{w["awg"]}，剪 {cut(w)} 毫米。{w["sig"]}'
# ---------------------------------------------------------------- 图
uri=lambda n: 'data:image/jpeg;base64,'+base64.b64encode((IMG/n).read_bytes()).decode()
def zone():
    k=30; X=lambda x:(x+14)*k; Y=lambda y:(68.5-y)*k; s=f'<svg class="zn" viewBox="0 0 1395 780" role="group" aria-label="焊线区放大图"><image href="{uri("焊线区.jpg")}" width="1395" height="780"/>'
    for i in o:
        w=W[i]; x,y=POS[ends(w)[0]]; assert 0<X(x)<1395 and 0<Y(y)<780
        s+=f'<g class="pd" data-w="{i}" tabindex="0" role="button" aria-label="{E(info[str(i)])}"><circle cx="{X(x):.0f}" cy="{Y(y):.0f}" r="27" fill="{w["col"]}"/><text x="{X(x):.0f}" y="{Y(y)+1:.0f}" fill="{ink(w["col"])}">{i}</text></g>'
    return s+'</svg>'
P={}
for q in B['parts']: P.setdefault(q[0],(q[2],q[3]))
def front():
    k=18; X=lambda x:(x+67.95)*k; Y=lambda y:(69.2-y)*k; mid=lambda *r:(sum(P[i][0] for i in r)/len(r),sum(P[i][1] for i in r)/len(r)); s=f'<svg viewBox="-40 -100 1919 1202" role="img" aria-label="分电板正面，标出各部分"><image href="{uri("正面.jpg")}" x="0" y="0" width="1839" height="1102"/><g class="lb">'
    # (字, 指到哪, 字放哪, 对齐, 线从字的哪边出)
    for t,p,(tx,ty),an,(lx,ly) in [('4A 总保险',P['F1'],(1290,-42),'middle',(1290,-28)),('防浪涌',P['D1'],(1040,-42),'middle',(1060,-28)),('储能电容',mid('CE2','CE3'),(1640,-42),'middle',(1610,-28)),
        ('C1 开关',P['U2'],(330,190),'end',(342,178)),('5V 断开点',P['JP1'] if 'JP1' in P else (-54.6,34.2),(150,500),'middle',(165,515)),('5V 降压',mid('U1','L1'),(560,985),'start',(550,972)),('测温点',P['RT1'],(560,860),'start',(550,848)),('外接降压的备用孔',(-51.8,29.6),(560,735),'start',(550,723)),
        ('C2、C3 开关',mid('U3','U4'),(790,615),'start',(780,602)),('软排线座',P['J1'],(890,500),'start',(925,460)),('测电流',P['U5'],(1090,440),'start',(1082,424)),('焊线区',(19,50.2),(1400,560),'middle',(1420,522))]:
        x,y=X(p[0]),Y(p[1]); s+=f'<path d="M{lx},{ly}L{x:.0f},{y:.0f}"/><circle cx="{x:.0f}" cy="{y:.0f}" r="9"/><text x="{tx}" y="{ty}" text-anchor="{an}">{t}</text>'
    return s+'</g></svg>'
back=f'<svg viewBox="0 0 1839 1102" role="img" aria-label="分电板背面"><image href="{uri("背面.jpg")}" width="1839" height="1102"/></svg>'
# ---------------------------------------------------------------- 文字
BOM=json.load(open(IMG/'board_info.json')); SIZE=f'{BOM["w"]}×{BOM["h"]}'; NP=BOM['parts']; NK=BOM['kinds']
li=lambda L: ''.join(f'<li>{x}</li>' for x in L); tr=lambda L: ''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in L)
OPTS=[('层数','4 层',''),('尺寸',SIZE+' 毫米','上传后自己会认出来，对一下'),('板厚','1.6 毫米',''),('数量','5 片','最少就是这么多'),('表面处理','沉金','三颗芯片的脚很密，沉金更平，好焊'),('过孔','盖油',''),('铜厚','外层 1 oz，内层 0.5 oz','就是默认的'),('最细的线、最小的孔','线宽和间距 0.12 毫米，过孔 0.3 毫米','四层板的常规能力之内'),('贴片','经济型，只贴正面','片数选最少的那档'),('颜色','随意','装进去看不到')]
LOOK=['<b>三颗大电解电容别让换型号。</b>现在选的是 C5138965，高 5.4 毫米。最高只能到 5.9；同规格常见的是 7.7 高，会顶到上面的水面外圈。',
 f'<b>元件都匹配上了。</b>一共 {NK} 种、{NP} 个。12 月 26 日查过，全都有货。',
 '<b>贴片预览里的方向。</b>对照上面的正面图，看 U1、U2、U5 的圆点，D1、D2 的横线，三颗大电容的 + 号。',
 '<b>JP1 和接线的焊点都是空的。</b>这是对的，留给你自己焊。']
FIRST=['看板子：U1、U2、U5 的脚之间没有连锡，JP1 的两半中间有缝。','万用表打到通断档，下面三处都不该一直响：<b>15V IN</b> 圆孔对方孔、备用孔 <b>5V</b> 对 <b>GND</b>、<b>JP1</b> 两半之间。响一下就停是电容在充电，没事。','只焊 1、2 号线，另一头接取电板。取电板先改好跳线、量过是 15V。能限流的电源更好，设 15V、0.3A。','上电，量 JP1 <b>靠大电感 L1 的那一半</b> 对 GND：应该是 5.0–5.2V。','断电，等 10 秒。用焊锡把 JP1 两半连成一整片，锡要厚，全机的 5V 都从这里过。','再上电，量备用孔 <b>5V</b>：5.0–5.2V。这时 C1、C2、C3 三个圆孔都是 0V，因为主控没接，本来就关着。','断电，焊剩下的线。']
BAD='<b>要是降压不对：</b>JP1 别焊。买一块 15V 转 5V、5A 的降压板，进线接备用孔的 15V 和 GND，出线接 5V 和 GND，板上别的功能照样能用。'
FIT=['分电板用 3 颗 M3×12 锁在中层板上，跟中层板一起放进碗里。','<b>大电感 L1 和碗壁之间塞一条 6 毫米厚、14×4 的导热垫</b>，顶到碗壁的铜箔上。不塞，这一头会热 7–11 °C。','软排线：掀开 J1 的翻盖，把排线插到底，再压下翻盖。座子两面都有触点，正反都能接。排线插头那一段的厚度要 0.3 毫米。','三颗大电容离上面的水面外圈只剩约 2 毫米，线别从它们上面跨过去。']
PINS=[('C1 开关','EN1 → 40 号脚，高电平开'),('C2 开关','EN2 → 38 号脚，高电平开'),('C3 开关','EN3 → 39 号脚，高电平开。这只脚一上电自带上拉，板上 R11 已经压住它，程序里别再打开内部上拉'),('灯调光','LPWM → 47 号脚，高电平亮，用 20 kHz'),('雷达数据','RTX → 16 号脚'),('测电流、小屏幕、取电板','SDA → 42 号脚，SCL → 41 号脚。测电流芯片 INA3221 的地址是 0x40，1、2、3 路就是 C1、C2、C3，采样电阻都是 50 毫欧'),('C1 板的温度','TH1 → 1 号脚'),('板上降压的温度','TH2 → 2 号脚')]
def volt(t): r=10*math.exp(3435*(1/(t+273.15)-1/298.15)); return f'{3.3*r/(r+10):.2f} V'                     # 10k、B 3435，上面串 10k 到 3.3V
NTC=[('C1 快充板（TH1）','60 °C',volt(60),'46 °C',volt(46)),('板上降压（TH2）','65 °C',volt(65),'52 °C',volt(52))]
DONE=['从打板文件反推回铜皮和孔：44 组连线，没断、没短；不同的线之间最近 0.12 毫米。','嘉立创EDA 自带的查错：0 处。',f'{NK} 种元件的编号、方向、位置跟设计对得上；钢网开口跟焊盘对得上。','每颗芯片的脚位、降压部分的取值，都照芯片手册对过。对出一处毛病，已经改掉：主控 39 号脚一上电自带上拉，原来的 R11（100 kΩ）压不住，C3 口会在程序跑起来之前自己通电；换成了 4.7 kΩ。','放进整机三维模型：不碰任何零件，离会转的部分至少 5.6 毫米。','发热：真实一夜降压芯片约 67 °C，两个 5V 口一直顶格时靠测温点断开，最热约 87 °C。']
TODO=['板子没打样，没通过电。上面的温度、电压都是算出来的。','降压的效率、纹波、对雷达的干扰，要实测。','三个口的限流值要实测。算出来 C1 约 2.2 A（15V），C2、C3 约 2.1 A（5V）。','没有懂电路的人审过。下单前最好拿“分电板-原理图.pdf”找人看一眼。','程序还没写：现在机器里的程序不认识这块板。']
T=Path('../view/page/board.html').read_text(encoding='utf-8')
for k,v in dict(SIZE=SIZE,NP=str(NP),NW=str(len(W)),FRONT=front(),BACK=back,ZONE=zone(),OPTS=tr(OPTS),LOOK=li(LOOK),FIRST=li(FIRST),BAD=BAD,ROWS=rows,FIT=li(FIT),PINS=tr(PINS),NTC=tr(NTC),DONE=li(DONE),TODO=li(TODO),INFO=json.dumps(info,ensure_ascii=False)).items(): assert '{{'+k+'}}' in T,k; T=T.replace('{{'+k+'}}',v)
assert '{{' not in T; f=OUT/'分电板-下单和焊接.html'; f.write_text(T,encoding='utf-8'); print(f.name,round(f.stat().st_size/1024),'KB；线',len(W),'根；测温',NTC)
