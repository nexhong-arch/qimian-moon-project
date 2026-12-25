"""样机的图：洞洞板正面/背面、1:1 贴纸、每一步的接线图、模块小图。全部从 proto.py 的孔位、焊点、线生成 SVG，不手画。"""
import math, re, html
import proto as PR
from proto import M, W, ROWS, NC, NR, CUTS, FUSE, PADS, JUMP, hole
MAT={k:v for k,v in re.findall(r"(\w+):\['(#[0-9a-fA-F]{6})'",open('../view/page/geom.js',encoding='utf-8').read())}; MAT.update(pcb_tan='#d3a86a',ptc_y='#e8b13a',gold2='#dcb65c',void='#ffffff')
NAME=dict(strip='洞洞板',esp='主控 ESP32',spk='喇叭',mic='麦克风',foc='电机驱动板',pdin='取电板',pd1='C1 快充板',c2='C2 口板',enc='角度传感器',mots='电机',mini='降压板 MINI560',amp='功放板',oled='小屏幕',rbase='雷达底板',ld='雷达天线',fpcb='转接板（底座）',fpcm='转接板（月亮）',mos='灯控小板',ksd='温控开关',led1='灯带 1（最下）',led2='灯带 2',led3='灯带 3',led4='灯带 4（最上）',hs1='散热片')
PIN={'mini.IN+':'IN+','mini.IN-':'IN-','mini.OUT+':'OUT+','mini.OUT-':'OUT-','fpcb.G1':'1 号孔（地）','fpcb.V1':'2 号孔（5V）','fpcb.LED':'3 号孔（灯-）','fpcb.TX':'4 号孔（数据）','fpcb.V2':'5 号孔（5V）','fpcb.G2':'6 号孔（地）','fpcm.G1':'1 号孔（地）','fpcm.V1':'2 号孔（5V）','fpcm.TX':'3 号孔（数据）','fpcm.LED':'4 号孔（灯-）','fpcm.V2':'5 号孔（5V）','fpcm.G2':'6 号孔（地）',
 'mos.SIG':'SIG','mos.GND':'GND','mos.LED-':'OUT-','ksd.a':'一根线','ksd.b':'另一根线','pdin.V+':'V+','pdin.G':'G','esp.5Vin':'5Vin','esp.GND':'GND 左下角','esp.GNDr':'GND 右上角','esp.GNDr2':'GND 右倒数第 2','esp.GNDr3':'GND 右下角','esp.3V3':'3V3 左上第 1','esp.3V3b':'3V3 左上第 2',
 'rbase.J17_5V':'J17 5V','rbase.J17_GND':'J17 GND','rbase.J16_TX0':'J16 TX0','rbase.J16_GND':'J16 GND','foc.VM':'V+','foc.GNDP':'V+ 旁的 G','foc.GND2':'GND 上排','foc.nFT':'nFT','mots.U':'U','mots.V':'V','mots.W':'W','amp.OUT+':'喇叭 +','amp.OUT-':'喇叭 -','spk.+':'+','spk.-':'-'}
for i in range(1,5): PIN.update({f'led{i}.+R':'右端 +',f'led{i}.-R':'右端 -',f'led{i}.+L':'左端 +',f'led{i}.-L':'左端 -'})
SH={**{f'{k}.{n}':t for k in('fpcb','fpcm') for n,t in(('G1','地'),('V1','5V'),('LED','灯-'),('TX','数据'),('V2','5V'),('G2','地'))},'esp.GND':'GND','esp.GNDr':'GND','esp.GNDr2':'GND','esp.GNDr3':'GND','esp.3V3':'3V3','esp.3V3b':'3V3','foc.GNDP':'G','foc.GND2':'GND','amp.OUT+':'+','amp.OUT-':'-','rbase.J17_5V':'5V','rbase.J17_GND':'GND','rbase.J16_TX0':'TX0','rbase.J16_GND':'GND','ksd.a':'线','ksd.b':'线',**{f'esp.{i}':str(i) for i in range(49)},**{f'led{i}.{q}R':q for i in range(1,5) for q in '+-'}}
POSX={'mots.U':(17.4,6.4),'mots.V':(17.4,0),'mots.W':(17.4,-6.4),'spk.+':(-7,35),'spk.-':(7,35)}
DIRX={**{f'{k}.{n}':(0,-1) for k in('fpcb','fpcm') for n in('G1','V1','LED','TX','V2','G2')},'rbase.J17_5V':(1,0),'rbase.J17_GND':(1,0),'rbase.J16_TX0':(0,-1),'rbase.J16_GND':(1,0)}
def pin(e): k,n=e.split('.',1); return PIN.get(e) or (f'{n} 号脚' if k=='esp' and n.isdigit() else n)
E=lambda s: html.escape(str(s)); f=lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')
def ink(c): r,g,b=(int(c[i:i+2],16) for i in(1,3,5)); return '#fff' if .299*r+.587*g+.114*b<150 else '#111'
# ------------------------------------------------------------------ 模块俯视图（mm，y 朝上）
def shade(c,k): r,g,b=(int(c[i:i+2],16) for i in(1,3,5)); q=lambda v: max(0,min(255,round(v*k))); return f'#{q(r):02x}{q(g):02x}{q(b):02x}'
def art(k,texts=True,hide=()):
    m=M[k]; o=[]; P=[p for p in m.p if p[1] not in('gold2',) and p[0]!='a' and not(p[0]=='m')]
    top=lambda p: {'b':7,'c':6,'q':8,'p':3,'y':3,'o':7}[p[0]]
    for p in sorted(P,key=lambda p:p[top(p)] if p[0] not in('y','p') else p[3]+p[4]/2 if p[0]=='y' else p[3]+p[5]/2):
        if p[1]=='void_env': continue
        c=MAT.get(p[1],'#888'); st=f'fill="{c}" stroke="{shade(c,.62)}" stroke-width=".12"'
        if p[1]=='void': st='fill="#fff" stroke="#777" stroke-width=".12"'
        if p[0]=='b': x0,x1,y0,y1=p[2:6]; o.append(f'<rect x="{f(x0)}" y="{f(-y1)}" width="{f(x1-x0)}" height="{f(y1-y0)}" {st}/>')
        elif p[0]=='c':
            x,y,d=p[2:5]; d0=p[8] if len(p)>8 else 0
            o.append(f'<circle cx="{f(x)}" cy="{f(-y)}" r="{f(d/2)}" {st}/>' if not d0 else f'<path fill-rule="evenodd" d="M{f(x-d/2)} {f(-y)}a{f(d/2)} {f(d/2)} 0 1 0 {f(d)} 0a{f(d/2)} {f(d/2)} 0 1 0 {f(-d)} 0M{f(x-d0/2)} {f(-y)}a{f(d0/2)} {f(d0/2)} 0 1 0 {f(d0)} 0a{f(d0/2)} {f(d0/2)} 0 1 0 {f(-d0)} 0" {st}/>')
        elif p[0]=='p': cx,_,w,_,y0,y1=p[2:8]; o.append(f'<rect x="{f(cx-w/2)}" y="{f(-y1)}" width="{f(w)}" height="{f(y1-y0)}" rx=".8" {st}/>')
        elif p[0]=='y': x,_,d,y0,y1=p[2:7]; o.append(f'<rect x="{f(x-d/2)}" y="{f(-y1)}" width="{f(d)}" height="{f(y1-y0)}" {st}/>')
        elif p[0]=='o': cx,cy,a,b=p[2:6]; o.append(f'<ellipse cx="{f(cx)}" cy="{f(-cy)}" rx="{f(a/2)}" ry="{f(b/2)}" {st}/>')
    if texts:
        for t,x,y,z,s,r,c,fl in m.txt:
            if any(abs(x-u)<(1.6 if abs(y-v)>1.2 else 3.4) and abs(y-v)<3.6 for u,v in hide): continue                # 这个焊点旁边已经写了大字，板上的小字就不画
            o.append(f'<text x="{f(x)}" y="{f(-y)}" font-size="{f(s*1.05)}" fill="{c}" text-anchor="middle" dominant-baseline="central"'+(f' transform="rotate({f(-r)} {f(x)} {f(-y)})"' if r else '')+f'>{E(t)}</text>')
    return ''.join(o)
def box(k):
    X=[];Y=[]
    for p in M[k].p:
        if p[0]=='b': X+=p[2:4]; Y+=p[4:6]
        elif p[0]=='c': X+=[p[2]-p[4]/2,p[2]+p[4]/2]; Y+=[p[3]-p[4]/2,p[3]+p[4]/2]
        elif p[0]=='p': X+=[p[2]-p[4]/2,p[2]+p[4]/2]; Y+=p[6:8]
        elif p[0]=='o': X+=[p[2]-p[4]/2,p[2]+p[4]/2]; Y+=[p[3]-p[5]/2,p[3]+p[5]/2]
    return min(X),max(X),min(Y),max(Y)
def thumb(k): x0,x1,y0,y1=box(k); g=1; return f'<svg viewBox="{f(x0-g)} {f(-y1-g)} {f(x1-x0+2*g)} {f(y1-y0+2*g)}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{E(NAME[k])}">{art(k)}</svg>'
# ------------------------------------------------------------------ 洞洞板大图（一个孔距 = 60）
G=60; RC=dict(A='#e2483d',B='#c2557e',C='#4b4f57',D1='#f08a24',D6='#f08a24',E='#f0691c')
BYH={}
for w_ in W:
    for e,o_ in((w_['a'],w_['b']),(w_['b'],w_['a'])):
        if e.startswith('strip.'): BYH[e[6:]]=(w_,o_)
SHORT={'mini.IN+':'IN+','mini.IN-':'IN-','mini.OUT+':'OUT+','mini.OUT-':'OUT-','pdin.V+':'取电+','pdin.G':'取电-','ksd.a':'温控','pd1.IN-':'C1口','c2.VBUS':'C2口','c2.GND':'C2口','esp.5Vin':'主控','esp.GND':'主控','amp.VIN':'功放','amp.GND':'功放','foc.VM':'电机','foc.GNDP':'电机','fpcb.V1':'月亮','fpcb.G1':'月亮','mos.GND':'灯控'}
SOL='''<defs><pattern id="sol" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#dfe3e7"/><rect width="3" height="7" fill="#b9c0c7"/></pattern></defs>'''
def board(back=False):
    X=lambda c: (NC+1-c if back else c)*G; Y=lambda r: (r+1)*G; o=[]; wd=(NC+1)*G; hd=(NR+1)*G; x0,y0=18,14
    o.append(f'<rect x="{x0}" y="{y0}" width="{wd-2*x0}" height="{hd-2*y0}" rx="7" fill="{"#c9975a" if back else "#dcb882"}" stroke="#8a6a3e" stroke-width="1.5"/>')
    seg=[('A',1,12),('B',1,12),('C',1,12),('D1',1,4),('D6',6,12),('E',1,12)]
    for k,a,b in seg:
        r=ROWS.index(k[0]); xa,xb=sorted((X(a),X(b))); y=Y(r); cutL=k=='D6'; cutR=k=='D1'
        ea=xa-(26 if not((cutL and not back) or (cutR and back)) else 22); eb=xb+(26 if not((cutR and not back) or (cutL and back)) else 22)
        if back: o.append(f'<rect x="{ea}" y="{y-23}" width="{eb-ea}" height="46" fill="#d98b52" stroke="#a35f2c" stroke-width="1"/>'); o.append(f'<rect x="{ea+3}" y="{y-20}" width="{eb-ea-6}" height="40" fill="url(#sol)" opacity=".55"/>' if k in 'ACE' else '')
        else: o.append(f'<rect x="{ea}" y="{y-23}" width="{eb-ea}" height="46" fill="{RC[k]}" opacity=".20"/><rect x="{ea}" y="{y-23}" width="{eb-ea}" height="46" fill="none" stroke="{RC[k]}" stroke-width="1.2" stroke-dasharray="5 4" opacity=".75"/>')
    for r in range(NR):
        for c in range(1,NC+1):
            h=ROWS[r]+str(c); x,y=X(c),Y(r)
            if h in CUTS: continue
            o.append(f'<circle cx="{x}" cy="{y}" r="6.5" fill="#fff" stroke="#6d5535" stroke-width="1.4"/>')
    for h in CUTS:
        x,y=X(int(h[1:])),Y(ROWS.index(h[0])); o.append(f'<g class="cut"><circle cx="{x}" cy="{y}" r="17" fill="#fff" stroke="#d0021b" stroke-width="2.5"/><path d="M{x-9} {y-9}L{x+9} {y+9}M{x+9} {y-9}L{x-9} {y+9}" stroke="#d0021b" stroke-width="3.4" stroke-linecap="round"/><text x="{x}" y="{y+31}" class="hl" fill="#b00018">刮断</text></g>')
    if not back:
        for k,v in FUSE.items():                                                            # 保险：先画躺平后的样子（虚线），再画两只脚
            (r1,c1),(r2,c2)=((ROWS.index(v[q][0]),int(v[q][1:])) for q in 'ab'); x=X(c1); s=G/2.54; yc=(Y(r1)+Y(r2))/2; L=v['h']*s; Dd=v['dia']*s; o.append(f'<g class="fz"><ellipse cx="{f(x+1.5*s+L/2)}" cy="{f(yc)}" rx="{f(L/2)}" ry="{f(Dd/2)}" fill="#e8b13a" fill-opacity=".20" stroke="#a87400" stroke-width="1.8" stroke-dasharray="7 5"/></g>')
    for h,(w,oth) in BYH.items():
        x,y=X(int(h[1:])),Y(ROWS.index(h[0])); c=w['col']; lab=SHORT[oth]
        o.append(f'<g class="hd" data-w="{w["id"]}" tabindex="0" role="button" aria-label="{w["id"]} 号线 {h} 孔 接{E(NAME[oth.split(".")[0]])}">'+(f'<circle cx="{x}" cy="{y}" r="20" fill="#cfd4da" stroke="#7d858e" stroke-width="1.4"/>' if back else '')+f'<circle class="dot" cx="{x}" cy="{y}" r="15.5" fill="{c}" stroke="#222" stroke-width="1.6"/><text x="{x}" y="{y+.8}" class="num" fill="{ink(c)}">{w["id"]}</text>'+(f'<text x="{x}" y="{y+29}" class="hl">{E(lab)}</text>' if not back else '')+'</g>')
    for k,v in FUSE.items():
        for q in 'ab':
            h=v[q]; x,y=X(int(h[1:])),Y(ROWS.index(h[0])); o.append(f'<g class="hd fz" data-f="{k}"><rect x="{x-15.5}" y="{y-13}" width="31" height="26" rx="6" fill="#f3c24a" stroke="#7a5600" stroke-width="1.6"/><text x="{x}" y="{y+.8}" class="num" fill="#3b2a00">{k}</text></g>')
    for c in range(1,NC+1): o.append(f'<text x="{X(c)}" y="-1" class="ax">{c}</text>')
    lab=dict(A='15V',B='电机',C='地',D='',E='5V')
    for r,q in enumerate(ROWS): o.append(f'<text x="4" y="{Y(r)}" class="ax b" text-anchor="end">{q}</text>'); o.append(f'<text x="{wd-6}" y="{Y(r)}" class="rail">{lab[q]}</text>')
    dl,dr=('月亮 5V','C2 口 5V') if back else ('C2 口 5V','月亮 5V'); o.append(f'<text x="{wd-6}" y="{Y(3)-8}" class="rail s">左 {dl[:-3]}</text><text x="{wd-6}" y="{Y(3)+10}" class="rail s">右 {dr[:-3]}</text>')
    if not back: o.append(f'<circle cx="{x0+9}" cy="{y0+9}" r="5" fill="#111"/>')
    else: o.append(f'<circle cx="{wd-x0-9}" cy="{y0+9}" r="5" fill="none" stroke="#111" stroke-width="1.6" stroke-dasharray="3 2"/>')
    return f'<svg class="bd {"back" if back else "front"}" viewBox="-26 -22 {wd+92} {hd+52}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="洞洞板{"背面" if back else "正面"}">{SOL if back else ""}{"".join(o)}</svg>'
def template(back=False):                                                                      # 1:1 贴纸：按 100% 打印，剪下来贴在板子上
    X=lambda c: ((NC+1-c if back else c)-(NC+1)/2)*2.54; Y=lambda r: (r-2)*2.54; o=[f'<rect x="{-PR.BL/2}" y="{-PR.BW/2}" width="{PR.BL}" height="{PR.BW}" fill="#fff" stroke="#000" stroke-width=".12"/>']
    for r in range(NR):
        for c in range(1,NC+1):
            h=ROWS[r]+str(c); x,y=X(c),Y(r)
            if h in CUTS: o.append(f'<path d="M{f(x-.8)} {f(y-.8)}l1.6 1.6m0 -1.6l-1.6 1.6" stroke="#000" stroke-width=".22"/>'); continue
            q=BYH.get(h); fz=next((k for k,v in FUSE.items() if h in(v['a'],v['b'])),None); o.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{1.08 if q or fz else .3}" fill="#fff" stroke="#000" stroke-width=".1"/>')
            if q or fz: o.append(f'<text x="{f(x)}" y="{f(y+.05)}" font-size="1.45" font-weight="700" text-anchor="middle" dominant-baseline="central">{q[0]["id"] if q else fz}</text>')
    return f'<svg class="tpl" width="{PR.BL+2}mm" height="{PR.BW+2}mm" viewBox="{-PR.BL/2-1} {-PR.BW/2-1} {PR.BL+2} {PR.BW+2}" xmlns="http://www.w3.org/2000/svg">{"".join(o)}</svg>'
# ------------------------------------------------------------------ 每一步的接线图
def rot(x,y,a): c,s=math.cos(math.radians(a)),math.sin(math.radians(a)); return x*c-y*s,x*s+y*c
class Dia:
    """画布宽 640。放模块：place(名, x, y, 每毫米几个单位, 转多少度)；线自动从焊点出来，先直走一小段到编号，再拐弯"""
    def __init__(s,h,title): s.h,s.title,s.mods,s.o,s.top,s.pos,s.used=h,title,{},[],[],{},{}
    def place(s,k,x,y,sc,a=0,name=None,at='t',nd=(0,0)):
        s.mods[k]=(x,y,sc,a); x0,x1,y0,y1=box(k) if k!='strip' else (-PR.BL/2,PR.BL/2,-PR.BW/2,PR.BW/2); C=[rot(u*sc,-v*sc,a) for u in(x0,x1) for v in(y0,y1)]; L,R,T,B=min(c[0] for c in C)+x,max(c[0] for c in C)+x,min(c[1] for c in C)+y,max(c[1] for c in C)+y; s.pos[k]=(L,R,T,B)
        if k=='strip': s.strip(x,y,sc)
        else: s.o.append((k,x,y,sc,a))
        nm=name or NAME[k]; q={'t':(x if at=='t' else 0,T-9,'middle'),'b':((L+R)/2,B+17,'middle'),'l':(L-8,(T+B)/2,'end'),'r':(R+8,(T+B)/2,'start'),'tl':(L,T-9,'start'),'tr':(R,T-9,'end'),'bl':(L,B+17,'start'),'br':(R,B+17,'end')}[at]; s.top.append(f'<text x="{f((q[0] if at!="t" else (L+R)/2)+nd[0])}" y="{f(q[1]+nd[1])}" class="mn" text-anchor="{q[2]}">{E(nm)}</text>'); return s
    def strip(s,x,y,sc):
        p=2.54*sc; o=[f'<rect x="{f(x-PR.BL/2*sc)}" y="{f(y-PR.BW/2*sc)}" width="{f(PR.BL*sc)}" height="{f(PR.BW*sc)}" rx="4" fill="#dcb882" stroke="#8a6a3e" stroke-width="1.2"/>']
        for k,a,b in(('A',1,12),('B',1,12),('C',1,12),('D1',1,4),('D6',6,12),('E',1,12)):
            r=ROWS.index(k[0]); xa,_=hole(k[0]+str(a)); xb,yy=hole(k[0]+str(b)); o.append(f'<rect x="{f(x+xa*sc-.42*p)}" y="{f(y-yy*sc-.38*p)}" width="{f((xb-xa)*sc+.84*p)}" height="{f(.76*p)}" fill="{RC[k]}" opacity=".22"/>')
        for r in ROWS:
            for c in range(1,NC+1):
                h=r+str(c); u,v=hole(h)
                if h in CUTS: o.append(f'<path d="M{f(x+u*sc-5)} {f(y-v*sc-5)}l10 10m0 -10l-10 10" stroke="#d0021b" stroke-width="2"/>'); continue
                o.append(f'<circle cx="{f(x+u*sc)}" cy="{f(y-v*sc)}" r="{f(.13*p)}" fill="{"#8d7a5e" if h in BYH or any(h in(z["a"],z["b"]) for z in FUSE.values()) else "#fff"}" stroke="#6d5535" stroke-width=".8"/>')
            o.append(f'<text x="{f(x-PR.BL/2*sc-7)}" y="{f(y-hole(r+"1")[1]*sc)}" class="ax" text-anchor="end">{r}</text>')
        for c in range(1,NC+1): o.append(f'<text x="{f(x+hole("A"+str(c))[0]*sc)}" y="{f(y-PR.BW/2*sc-7)}" class="ax">{c}</text>')
        s.o.append(''.join(o))
    def at(s,e):
        k,n=e.split('.',1); x,y,sc,a=s.mods[k]
        if k=='strip': u,v=hole(n); return x+u*sc,y-v*sc,None
        (px,py,_),_d=M[k].pins[n]; px,py=POSX.get(e,(px,py)); x0,x1,y0,y1=box(k); d=min(((x1-px),(1,0)),((px-x0),(-1,0)),((y1-py),(0,-1)),((py-y0),(0,1)),key=lambda q:q[0])[1]
        d=(0,-1) if k=='spk' else (1,0) if k=='mots' else DIRX.get(e,d)
        u,v=rot(px*sc,-py*sc,a); d=rot(*d,a); return x+u,y+v,(round(d[0],3),round(d[1],3))
    def wire(s,i,da=None,db=None,ka=None,kb=None,na=None,nb=None,la=1,lb=1,via=None,mid=0):
        """da/db：两头往哪个方向出；ka/kb：弯的软硬；na/nb：编号离焊点多远"""
        w=W[i-1]; A,B=s.at(w['a']),s.at(w['b']); s._w(w,A,B,da,db,ka,kb,na,nb,la,lb,via,mid)
    def _w(s,w,A,B,da,db,ka,kb,na,nb,la,lb,via=None,mid=0):
        D={'l':(-1,0),'r':(1,0),'u':(0,-1),'d':(0,1)}; da=D.get(da,da) or A[2]; db=D.get(db,db) or B[2]; dist=math.hypot(A[0]-B[0],A[1]-B[1]); ka=ka if ka is not None else max(24,min(130,.42*dist)); kb=kb if kb is not None else max(24,min(130,.42*dist))
        ends=[]
        for e,P,d,nn,ll in((w['a'],A,da,na,la),(w['b'],B,db,nb,lb)):
            st=e.startswith('strip.'); r=nn if nn is not None else (0 if st else 17); q=(P[0]+d[0]*r,P[1]+d[1]*r); ends.append((e,P,d,q,st,ll))
        a,b=ends; q1=(a[3][0]+a[2][0]*ka,a[3][1]+a[2][1]*ka); q2=(b[3][0]+b[2][0]*kb,b[3][1]+b[2][1]*kb); path=f'M{f(a[1][0])} {f(a[1][1])}L{f(a[3][0])} {f(a[3][1])}C{f(q1[0])} {f(q1[1])} {f(q2[0])} {f(q2[1])} {f(b[3][0])} {f(b[3][1])}L{f(b[1][0])} {f(b[1][1])}'
        if via:                                                                                 # 绕着走：经过几个点的圆滑曲线
            Q=[a[3],*via,b[3]]; T=[(a[2][0]*ka,a[2][1]*ka)]+[((Q[i+1][0]-Q[i-1][0])*.17*3,(Q[i+1][1]-Q[i-1][1])*.17*3) for i in range(1,len(Q)-1)]+[(-b[2][0]*kb,-b[2][1]*kb)]; path=f'M{f(a[1][0])} {f(a[1][1])}L{f(Q[0][0])} {f(Q[0][1])}'
            for i in range(len(Q)-1):
                L_=math.hypot(Q[i+1][0]-Q[i][0],Q[i+1][1]-Q[i][1]); lim=lambda v: (lambda n: (v[0]*min(1,L_*.62/n)/1,v[1]*min(1,L_*.62/n)/1) if n>1e-6 else v)(math.hypot(*v)); u,v=lim(T[i]),lim(T[i+1]); path+=f'C{f(Q[i][0]+u[0]*.6)} {f(Q[i][1]+u[1]*.6)} {f(Q[i+1][0]-v[0]*.6)} {f(Q[i+1][1]-v[1]*.6)} {f(Q[i+1][0])} {f(Q[i+1][1])}'
            path+=f'L{f(b[1][0])} {f(b[1][1])}'
        th={20:6.2,22:5.4,24:4.8,26:4.4,28:4.0}[w['awg']]; s.o.append(f'<g class="wr" data-w="{w["id"]}"><path d="{path}" fill="none" stroke="#1d1f23" stroke-width="{th}" stroke-linecap="round"/><path d="{path}" fill="none" stroke="{w["col"] if w["col"]!="#1b1b1f" else "#4a4d55"}" stroke-width="{th-1.9}" stroke-linecap="round"/></g>')
        if mid:                                                                                 # 两头挨得很近的线，只在中间写一个编号
            x_=(a[3][0]+3*q1[0]+3*q2[0]+b[3][0])/8; y_=(a[3][1]+3*q1[1]+3*q2[1]+b[3][1])/8; s.top.append(f'<g class="hd" data-w="{w["id"]}"><circle class="dot" cx="{f(x_)}" cy="{f(y_)}" r="9.6" fill="{w["col"]}" stroke="#16181c" stroke-width="1.4"/><text x="{f(x_)}" y="{f(y_+.6)}" class="n2" fill="{ink(w["col"])}">{w["id"]}</text></g>'); return
        for e,P,d,q,st,ll in ends:
            c=w['col']; k=e.split('.')[0]; s.used.setdefault(k,[]).append(M[k].pins[e.split('.',1)[1]][0][:2]) if not st else None; s.top.append(f'<g class="hd" data-w="{w["id"]}"><circle class="dot" cx="{f(q[0])}" cy="{f(q[1])}" r="9.6" fill="{c}" stroke="#16181c" stroke-width="1.4"/><text x="{f(q[0])}" y="{f(q[1]+.6)}" class="n2" fill="{ink(c)}">{w["id"]}</text></g>')
            if not st and ll:
                t=SH.get(e) or pin(e).split(' ')[0]; sc=s.mods[k][2]; ax=abs(d[0])>.5 or k=='esp'; d=d if k!='esp' else ((1,0) if P[0]>s.mods[k][0] else (-1,0)); off=(8 if k!='esp' else 7) if ll==1 else ll; x,y=P[0]-d[0]*off,P[1]-d[1]*off
                if ax: s.top.append(f'<text x="{f(x)}" y="{f(y+.5)}" class="pl" text-anchor="{"start" if d[0]<0 else "end"}">{E(t)}</text>')
                else: s.top.append(f'<text x="{f(x)}" y="{f(y)}" class="pl" text-anchor="{"start" if d[1]>0 else "end"}" transform="rotate(-90 {f(x)} {f(y)})">{E(t)}</text>')
    def mod(s,k,x,y,sc,a): return f'<g transform="translate({f(x)} {f(y)}) rotate({f(a)}) scale({f(sc)})">{art(k,hide=s.used.get(k,()))}</g>'
    def note(s,x,y,t,anchor='middle',cls='nt'): s.top.append(''.join(f'<text x="{f(x)}" y="{f(y+17*i)}" class="{cls}" text-anchor="{anchor}">{E(l)}</text>' for i,l in enumerate(t.split('\n')))); return s
    def raw(s,x): s.top.append(x); return s
    def svg(s): return f'<svg class="dia" viewBox="0 0 640 {s.h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{E(s.title)}">{"".join(o if isinstance(o,str) else s.mod(*o) for o in s.o)}{"".join(s.top)}</svg>'
WID={(w['a'],w['b']):w['id'] for w in W}
def wid(a,b): return WID[(a,b)]
def dias():
    out=[]; V=wid
    # 1 取电和降压
    d=Dia(430,'取电板、降压板接洞洞板').place('mini',96,272,6.4,90,at='b',nd=(6,32)).place('strip',404,272,11.6,at='b').place('pdin',508,92,5.6,0,at='l')
    d.wire(1,None,'u',30,40); d.wire(2,None,'u',46,70); d.wire(3,'u',None,70,60); d.wire(4,'l',None,60,60); d.wire(5,None,'d',60,50); d.wire(6,None,'d',70,60); out.append(('s1',d))
    # 2a 主控、功放、喇叭
    d=Dia(660,'主控、功放、喇叭').place('spk',170,82,2.0,180,at='l').place('amp',170,286,7.0,0,at='l').place('esp',500,250,5.7,0,at='t').place('strip',246,560,11.6,at='b')
    d.wire(7,'u',None,120,70,nb=38); d.wire(8,'u',None,110,60,nb=17); d.wire(9,'u',None,60,40,nb=17); d.wire(10,'u',None,60,40,nb=38)
    d.wire(V('esp.7','amp.BCLK'),None,None,90,90,nb=38); d.wire(V('esp.8','amp.LRC'),None,None,90,120,nb=17); d.wire(V('esp.9','amp.DIN'),None,None,60,60,nb=17); d.wire(V('amp.OUT+','spk.+'),None,None,14,14,17,16); d.wire(V('amp.OUT-','spk.-'),None,None,8,8,38,16)
    out.append(('s2',d))
    # 2b 麦克风、屏
    d=Dia(530,'麦克风、小屏幕').place('mic',92,214,8.2,0,at='l',nd=(48,-74)).place('esp',318,276,5.7,0,at='tr',nd=(64,24)).place('oled',540,372,4.6,0,at='b')
    d.wire(V('esp.3V3','mic.VDD'),None,None,60,120,17,38,via=[(196,196),(150,318)]); d.wire(V('esp.4','mic.SCK'),None,None,70,50,17,17); d.wire(V('esp.5','mic.WS'),None,None,60,70,38,38); d.wire(V('esp.6','mic.SD'),None,None,60,70,17,17,via=[(196,262),(120,356)]); d.wire(V('esp.GNDr3','mic.GND'),'d',None,40,80,24,17,via=[(300,500),(160,420)])
    d.wire(V('esp.3V3b','oled.VCC'),None,None,30,40,38,38,via=[(196,60),(320,26),(470,90),(446,300)]); d.wire(V('esp.GNDr','oled.GND'),None,None,60,50,17,17); d.wire(V('esp.41','oled.SCL'),None,None,60,50,38,17); d.wire(V('esp.42','oled.SDA'),None,None,40,60,17,38)
    out.append(('s2',d))
    # 3a 灯控小板、底座转接板
    d=Dia(640,'灯控小板、底座这头的转接板').place('strip',424,112,11.4,at='b',nd=(-120,0)).place('esp',112,350,4.9,0,at='t').place('mos',316,410,5.4,0,at='b').place('fpcb',538,470,6.8,0,at='b')
    d.wire(11,'d',None,90,60,nb=38); d.wire(12,'d',None,100,70,nb=17); d.wire(13,'d',None,60,50); d.wire(14,None,None,30,30); d.wire(15,None,None,50,60,nb=17); d.wire(16,None,None,20,50,38,17,via=[(604,400),(604,560),(480,614),(120,606),(22,520)])
    out.append(('s3',d))
    # 3b 月亮里
    d=Dia(700,'月亮里：转接板、雷达底板、灯带').place('rbase',112,250,4.3,0,at='b').place('fpcm',372,170,6.4,0,at='b')
    for i in range(4): d.place(f'led{4-i}',356,446+62*i,3.45,0,at='tl')
    m=lambda a,b,*r,**k: d.wire(V(a,b),*r,**k)
    m('fpcm.V1','rbase.J17_5V',None,None,60,50,38,38,via=[(268,110),(258,300)]); m('fpcm.G1','rbase.J17_GND',None,None,40,50,17,17,via=[(300,130),(292,330)]); m('rbase.J16_TX0','fpcm.TX',None,None,90,60,24,17); m('rbase.J16_GND','fpcm.G2',None,None,30,40,20,38,via=[(238,240),(228,60),(330,22)])
    m('fpcm.V2','led1.+R',None,None,40,30,17,38,via=[(470,100),(586,330),(594,590)]); m('fpcm.LED','led1.-R',None,None,40,30,38,17,via=[(480,64),(604,290),(612,620)])
    for i in(1,2,3): m(f'led{i}.+R',f'led{i+1}.+R','r','r',26,26,6,6,mid=1); m(f'led{i}.-R',f'led{i+1}.-R','r','r',58,58,6,6,mid=1)
    out.append(('s3',d))
    # 4a 电机驱动
    d=Dia(660,'电机驱动板、电机').place('foc',176,262,8.0,0,at='tl',nd=(-52,-14)).place('esp',508,246,5.7,0,at='t').place('mots',100,520,3.8,0,at='b').place('strip',440,560,10.4,at='b')
    d.wire(17,'u',None,90,60,nb=17); d.wire(18,'u',None,90,70,nb=17); [d.wire(V('mots.'+u,'foc.'+u),None,None,34,40,17,17+21*((i+1)%2)) for i,u in enumerate('UVW')]
    for a,b,n1,n2,k1,k2 in (('esp.18','foc.IN1',17,17,40,50),('esp.17','foc.IN2',38,38,40,60),('esp.10','foc.IN3',17,17,70,80),('esp.15','foc.EN',17,38,60,80)): d.wire(V(a,b),None,None,k1,k2,n1,n2)
    d.wire(V('foc.nFT','esp.11'),'u',None,110,80,62,38,la=20); d.wire(V('esp.GNDr2','foc.GND2'),None,None,30,60,17,17,via=[(612,300),(600,60),(420,28),(180,60)]); out.append(('s4',d))
    # 4b 角度传感器
    d=Dia(450,'角度传感器').place('enc',150,170,8.0,0,at='t').place('esp',470,236,5.5,0,at='t')
    d.wire(V('esp.3V3','enc.VCC'),None,None,60,120,17,38); d.wire(V('esp.GND','enc.GND'),None,None,90,90,17,17); d.wire(V('esp.12','enc.SDA'),None,None,60,70,17,38); d.wire(V('esp.13','enc.SCL'),None,None,60,50,38,17)
    out.append(('s4',d))
    # 5 充电口
    d=Dia(560,'C1 快充板、C2 口板').place('strip',372,116,11.6,at='b',nd=(120,0)).place('ksd',150,262,5.6,0,at='b').place('pd1',250,440,5.4,0,at='l').place('c2',500,430,7.0,0,at='r')
    d.wire(19,'l',None,30,30,nb=17,via=[(150,70),(40,170)]); d.wire(20,None,None,24,40,17,17,via=[(60,316),(160,330)]); d.wire(21,'d',None,60,60); d.wire(22,'d',None,60,70,nb=38); d.wire(23,'d',None,70,60,nb=17); out.append(('s5',d))
    return out
def overview():
    """整机怎么连：洞洞板在中间，电往两边分；主控的信号线另画。地线都回 C 条，不画"""
    o=[]; rl=[('A','15V','A'),('B','电机 15V','B'),('E','5V','E'),('Dl','D 左  C2 口 5V','D1'),('Dr','D 右  月亮 5V','D6'),('C','C  地','C')]; X0,X1=236,404; Y={}
    o.append('<rect x="226" y="58" width="188" height="282" rx="10" fill="#dcb882" stroke="#8a6a3e" stroke-width="1.4"/><text x="320" y="44" class="mn" text-anchor="middle">洞洞板</text>')
    for i,(k,t,c) in enumerate(rl): y=84+i*46; Y[k]=y; o.append(f'<rect x="{X0}" y="{y-16}" width="{X1-X0}" height="32" rx="5" fill="{RC[c]}"/><text x="320" y="{y+.5}" class="ov w">{k+"  " if k in "ABE" else ""}{t}</text>')
    def bx(x,y,w,t,sub='',h=38): o.append(f'<rect x="{x}" y="{y-h/2}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="#16181c" stroke-width="1.4"/><text x="{x+w/2}" y="{y-(7 if sub else 0)+.5}" class="ov">{t}</text>'+(f'<text x="{x+w/2}" y="{y+9.5}" class="ov s">{sub}</text>' if sub else ''))
    def ln(d,c,t='',x=0,y=0,arrow=1,w=4): o.insert(0,f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"'+(f' marker-end="url(#a{c[1:]})"' if arrow else '')+'/>'); o.append(f'<text x="{x}" y="{y}" class="ov s">{t}</text>') if t else None
    r,g,b='#d7263d','#f0691c','#2b6fe0'
    bx(14,84,122,'取电板','充电头给的 15V'); ln('M136 84H228',r)
    bx(14,150,122,'降压板','15V 变 5V'); ln(f'M236 {Y["A"]+9}H184V142H144',r); ln(f'M136 160H184V{Y["E"]}H228',g)
    bx(14,238,122,'温控开关','过热就断'); ln(f'M236 {Y["A"]-9}H206V226H144',r); bx(14,306,122,'C1 快充板','给手机'); ln('M75 257V280',r)
    bx(14,372,122,'C2 口板','给手表、耳机'); ln(f'M236 {Y["Dl"]}H194V372H144',g)
    bx(504,84,122,'电机驱动板','再到电机'); ln(f'M404 {Y["B"]}H452V84H496',r); bx(504,176,122,'主控 ESP32'); ln(f'M404 {Y["E"]}H496',g); bx(504,238,122,'功放板','再到喇叭'); ln(f'M404 {Y["E"]}H452V238H496',g)
    bx(504,306,122,'转接板（底座）','排线到月亮'); ln(f'M404 {Y["Dr"]}H438V306H496',g)
    o.append('<path d="M20 424H620" stroke="#cfd5dc" stroke-width="1.2"/><text x="20" y="444" class="ov s" text-anchor="start" style="text-anchor:start">主控出来的信号线</text>')
    bx(248,496,144,'主控 ESP32','',36)
    for x,y,t,q in ((6,482,'麦克风','4、5、6'),(6,538,'功放板','7、8、9'),(504,482,'电机驱动板','10、11、15、17、18'),(504,538,'角度传感器','12、13'),(148,566,'小屏幕','41、42'),(268,566,'灯控小板','47'),(388,566,'转接板','16 雷达数据')):
        w=130 if x in(6,504) else 104; bx(x,y,w,t,q+(' 号脚' if '雷达' not in q and q.count('、')<4 else ''))
    ln('M248 490H144',b,w=2.6); ln('M248 502H190V538H144',b,w=2.6); ln('M392 490H496',b,w=2.6); ln('M392 502H450V538H496',b,w=2.6); ln('M274 514V528H200V539',b,w=2.6); ln('M320 514V539',b,w=2.6); ln('M366 514V528H440V539',b,w=2.6)
    mk=''.join(f'<marker id="a{c[1:]}" markerWidth="10" markerHeight="10" refX="4" refY="4" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L9 4L0 8Z" fill="{c}"/></marker>' for c in(r,g,b))
    return f'<svg class="dia ovv" viewBox="0 20 640 576" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="整机怎么连"><defs>{mk}</defs>{"".join(o)}</svg>'
def plan(upper):
    """从上往下看，模块摆在哪。直接拿装好的三维模型投影"""
    import numpy as np; from layout import world, MC, pol
    Wp=PR.place_p(); ks=('mini','amp','fpcb','mos') if upper else ('strip','spk','esp','foc','mic','pd1','c2','pdin','ksd'); o=['<circle cx="0" cy="0" r="75.5" fill="#efe7da" stroke="#a08c70" stroke-width=".8"/><circle cx="0" cy="0" r="71" fill="#fbf8f2" stroke="#c9b99e" stroke-width=".5"/>']
    from voxel import load
    if upper:
        for poly in load('../build/parts/midplate.ply').project().to_polygons(): o.append('<path d="M'+'L'.join(f'{f(x)} {f(-y)}' for x,y in poly)+'Z" fill="#e3dccf" stroke="#b3a587" stroke-width=".35" fill-rule="evenodd"/>')
    new={'strip','mini','fpcb','mos','ksd'}
    for k in ks:
        P=world(k,Wp).project().to_polygons(); d=''.join('M'+'L'.join(f'{f(x)} {f(-y)}' for x,y in q)+'Z' for q in P); o.append(f'<path d="{d}" fill="{"#2f8cf0" if k in new else "#c6ccd4"}" fill-opacity="{.9 if k in new else 1}" stroke="#30353c" stroke-width=".4"/>')
    for k in ks:
        b=np.array(world(k,Wp).bounding_box()).reshape(2,3); c=(b[0]+b[1])/2; r=90 if (b[1]-b[0])[1]>(b[1]-b[0])[0]*1.25 else 0; t=NAME[k].replace(' ESP32','').replace(' MINI560',''); c=c+np.array({'pdin':(0,7.5,0),'foc':(0,-8,0),'pd1':(0,-7,0)}.get(k,(0,0,0))); r=0 if k in('pd1',) else r; t={'fpcb':'转接板','pd1':'C1 板'}.get(k,t); o.append(f'<text x="{f(c[0])}" y="{f(-c[1])}" class="pt{" w" if k in new else ""}"'+(f' transform="rotate(-90 {f(c[0])} {f(-c[1])})"' if r else '')+f'>{E(t)}</text>')
    o.append('<text x="0" y="83" class="pt">正面（充电口这边）</text><text x="0" y="-80" class="pt">背面（进线）</text>')
    return f'<svg class="plan" viewBox="-80 -86 160 174" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{"中层板上面" if upper else "中层板下面"}">{"".join(o)}</svg>'
CSS='''.bd text,.dia text{font-family:-apple-system,"PingFang SC","Microsoft YaHei",system-ui,sans-serif;dominant-baseline:central}.num{font-size:16px;font-weight:700;text-anchor:middle}.hl{font-size:16.5px;font-weight:600;text-anchor:middle;fill:#1c1a17}.ax{font-size:16px;fill:#5c5f66;text-anchor:middle}.ax.b{font-weight:700;font-size:19px;fill:#16181c}.rail{font-size:18px;font-weight:600;fill:#16181c}.rail.s{font-size:15px}.n2{font-size:11.5px;font-weight:700;text-anchor:middle}.mn{font-size:15px;font-weight:700;fill:#16181c;paint-order:stroke;stroke:#fff;stroke-width:4px}.pl{font-size:11.5px;font-weight:700;fill:#fff;paint-order:stroke;stroke:#101215;stroke-width:3px}.nt{font-size:13.5px;fill:#3b3f46}.ov{font-size:15px;font-weight:600;text-anchor:middle;fill:#111418}.ov.s{font-size:12px;font-weight:400;fill:#58616d}.ov.w{fill:#fff}.plan text{font-family:-apple-system,"PingFang SC","Microsoft YaHei",system-ui,sans-serif;dominant-baseline:central}.pt{font-size:4.6px;font-weight:600;text-anchor:middle;fill:#16181c}.pt.w{fill:#fff}'''
if __name__=='__main__':
    import sys; from pathlib import Path; out=Path(sys.argv[1]); out.mkdir(exist_ok=True,parents=True)
    h=['<!doctype html><meta charset="utf-8"><style>body{margin:16px;background:#fff;width:1300px}svg{display:block;width:100%;height:auto;margin:0 0 18px}.tpl{width:auto!important}',CSS,'</style>',board(),board(True),template(),template(True)]+['<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">']+[x.svg() for _,x in dias()]+[plan(1),plan(0),'</div>']+[f'<div style="display:flex;flex-wrap:wrap;gap:10px">'+''.join(f'<div style="width:150px">{thumb(k)}<small>{NAME[k]}</small></div>' for k in NAME)+'</div>']
    (out/'draw.html').write_text(''.join(h),encoding='utf-8'); print('写好',out/'draw.html')
