"""主控 ESP32 怎么接：针脚面大图（翻过来看）、两张侧面图、按脚排的表。脚的位置、线、柱子、卡扣、电容都从 proto.py 和零件模型里拿，不手填"""
import html
import proto as PR, proto_draw as DR
from proto import M, W, ESP, ECAP
E=html.escape; f=DR.f; ink=DR.ink
SN=dict(strip='洞洞板',amp='功放',mic='麦克风',oled='屏幕',foc='驱动板',enc='角度',mos='灯控',fpcb='转接板')                       # 图上写短名
TIP=dict((('strip.'+h),h) for h in PR.PADS); TIP.update({'fpcb.TX':'4 号孔','foc.GND2':'GND'})
PIN=M['esp'].pins; ROW=lambda n: round(10.5-PIN[n][0][1]/2.54); LEFT=sorted((n for n in PIN if PIN[n][0][0]<0),key=ROW); RIGHT=sorted((n for n in PIN if PIN[n][0][0]>0),key=ROW)
assert len(LEFT)==len(RIGHT)==22 and LEFT[0]=='3V3' and LEFT[-1]=='GND' and RIGHT[0]=='GNDr' and RIGHT[-1]=='GNDr3'
silk=lambda n: 'GND' if n.startswith('GND') else '3V3' if n.startswith('3V3') else n
def far(i): w=W[i-1]; return w['b'] if w['a'].startswith('esp.') else w['a']
def lab(i): e=far(i); k,n=e.split('.',1); return f'{SN[k]} {TIP.get(e,n)}'
HOLD=dict(post=((-3.,3.,10.,18.),(-3.,3.,-24.,-16.)),clip=(-7.0,-1.4))                              # 底盖上托板子的柱子、两侧卡扣（主控自己的坐标）；下面 check() 拿零件模型核对
def back():
    """针脚面：天线朝上，左右跟元件面相反。一个脚距 = 20"""
    k=20/2.54; X=lambda x:-x*k; Y=lambda y:-y*k; o=[]; top=[]; L=57.15/2
    R=lambda x0,x1,y0,y1,st,rx=0: f'<rect x="{f(min(X(x0),X(x1)))}" y="{f(Y(y1))}" width="{f(abs(x1-x0)*k)}" height="{f((y1-y0)*k)}" rx="{rx}" {st}/>'
    o.append(R(-9,9,L-2,L+6.24,'fill="#dde3ea" stroke="#59616c" stroke-width="1.2"',2)+f'<text x="0" y="{f(Y(L+3.2))}" class="eo">天线</text>')
    for x in(-5.95,6.0): o.append(R(x-4.47,x+4.47,-L-.9,-L+1,'fill="#c3cad3" stroke="#59616c" stroke-width="1.2"',3))
    o.append(R(-13.97,13.97,-L,L,'fill="#f1f4f8" stroke="#2c323a" stroke-width="1.8"',4)+f'<text x="0" y="{f(Y(-L)+17)}" class="eo">USB 口</text>')
    for x0,x1,y0,y1 in HOLD['post']: o.append(R(x0,x1,y0,y1,'fill="#dcd3c1" stroke="#a08c70" stroke-width="1" stroke-dasharray="4 3"',2)+f'<text x="0" y="{f(Y((y0+y1)/2)-8)}" class="eo">柱子</text><text x="0" y="{f(Y((y0+y1)/2)+8)}" class="eo">顶这里</text>')
    for s in(-1,1): a,b=HOLD['clip']; o.append(R(s*14.3,s*16.6,a,b,'fill="#dcd3c1" stroke="#a08c70" stroke-width="1"',2)+f'<text x="{f(-s*141)}" y="{f(Y((a+b)/2))}" class="eo" style="text-anchor:{"end" if s>0 else "start"}">卡扣，别走线</text>')
    for s in(-1,1): o.append(R(s*12.7-1.25,s*12.7+1.25,-27.94,27.94,'fill="#f4d477" stroke="#b08a1e" stroke-width=".8"'))
    c=ECAP; cx=X(c['x']); y1,y0=Y(c['y0']),Y(c['y1']); r=c['d']/2*k; px=X(-12.7); a,b=Y(PIN['5Vin'][0][1]),Y(PIN['GND'][0][1])                      # 电容：长脚走 14 和 5Vin 中间，短脚走 5Vin 和 GND 中间
    o.append(f'<path d="M{f(cx+9)} {f(y1)}V{f(a-10)}H{f(px-9)}L{f(px-3)} {f(a-3)}M{f(cx-9)} {f(y1)}V{f(b-10)}H{f(px-9)}L{f(px-3)} {f(b-3)}" fill="none" stroke="#6b737e" stroke-width="2.2" stroke-linejoin="round"/><rect x="{f(cx-r)}" y="{f(y0)}" width="{f(2*r)}" height="{f(y1-y0)}" rx="4" fill="#39414c" stroke="#16181c" stroke-width="1"/><rect x="{f(cx-r+3)}" y="{f(y0+1)}" width="6" height="{f(y1-y0-2)}" fill="#c9d0d8"/><text x="{f(cx+4)}" y="{f((y0+y1)/2)}" class="eo" style="fill:#fff" transform="rotate(-90 {f(cx+4)} {f((y0+y1)/2)})">22 µF</text><text x="{f(cx)}" y="{f(a-13)}" class="eo" style="font-weight:700;font-size:15px;fill:#b3261e">+</text>')
    for names,s in((LEFT,1),(RIGHT,-1)):                                                            # s=1：画在右边（正面看是左边）
        for n in names:
            y=Y(PIN[n][0][1]); use=ESP.get(n); x=s*12.7*k; o.append(f'<text x="{f(s*86)}" y="{f(y+.5)}" class="en{"" if use else " u"}" text-anchor="{"end" if s>0 else "start"}">{silk(n)}</text>')
            for j,i in enumerate(sorted(use or [])):
                w=W[i-1]; two=len(use)>1; yy=y+(0 if not two else (-20 if n=='3V3' else 20) if (j==0)==(n=='3V3') else 0); p=f'M{f(x)} {f(y)}H{f(s*134)}' if yy==y else f'M{f(x)} {f(y)}C{f(s*118)} {f(y)} {f(s*108)} {f(yy)} {f(s*128)} {f(yy)}H{f(s*134)}'
                o.append(f'<g class="wr" data-w="{i}"><path d="{p}" fill="none" stroke="#1d1f23" stroke-width="5" stroke-linecap="round"/><path d="{p}" fill="none" stroke="{w["col"] if w["col"]!="#1b1b1f" else "#4a4d55"}" stroke-width="3.1" stroke-linecap="round"/></g>')
                top.append(f'<g class="hd" data-w="{i}" tabindex="0" role="button" aria-label="{i} 号线，{silk(n)} 接{E(lab(i))}"><circle class="dot" cx="{f(s*134)}" cy="{f(yy)}" r="9.2" fill="{w["col"]}" stroke="#16181c" stroke-width="1.4"/><text x="{f(s*134)}" y="{f(yy+.6)}" class="n2" fill="{ink(w["col"])}">{i}</text><text x="{f(s*148)}" y="{f(yy+.5)}" class="el" text-anchor="{"start" if s>0 else "end"}">{E(lab(i))}</text></g>')
            top.append(f'<rect x="{f(x-3.6)}" y="{f(y-3.6)}" width="7.2" height="7.2" fill="{"#d79a1c" if use else "#cfd4db"}" stroke="{"#4d3700" if use else "#8b929c"}" stroke-width="1"/>')
    top.append('<text x="232" y="-287" class="eh" text-anchor="end">正面看，这排在左边</text><text x="-232" y="-287" class="eh">正面看，这排在右边</text><text x="148" y="-252" class="eo" style="text-anchor:start">这个脚焊两根</text><text x="148" y="252" class="eo" style="text-anchor:start">这个脚焊两根</text>')
    return f'<svg class="dia espb" viewBox="-234 -300 468 566" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="主控针脚面，每个脚接哪根线">{"".join(o)}{"".join(top)}</svg>'
Q=11; Z=lambda z: z*Q
def pin_side(x,up): s=-1 if up else 1; return f'<rect x="{f(x-13.75)}" y="{f(min(0,s*27.5))}" width="27.5" height="27.5" fill="#f4d477" stroke="#b08a1e"/><rect x="{f(x-3.5)}" y="{f(min(s*27.5,s*Z(8.5)))}" width="7" height="{f(Z(6))}" fill="#d79a1c" stroke="#4d3700" stroke-width=".8"/>'
def wire_side(x,up,done):
    """从外侧来的线：贴着塑料条拐过去，铜丝挨着针脚往针尖方向；done=套好热缩管"""
    s=-1 if up else 1; d=-1 if x<0 else 1; h=s*36; xi=x+d*6.2; o=f'<path d="M{f(d*204)} {h}H{f(xi+d*7)}" stroke="#1d1f23" stroke-width="11" /><path d="M{f(d*204)} {h}H{f(xi+d*7)}" stroke="#2b8cff" stroke-width="8.6"/><path d="M{f(xi+d*7)} {h}Q{f(xi)} {h} {f(xi)} {h+s*7}V{f(s*80)}" fill="none" stroke="#c9742f" stroke-width="4.6" stroke-linecap="round"/>'
    if done: o+=f'<rect x="{f(min(x-d*7,x+d*13))}" y="{f(min(s*31,s*90))}" width="20" height="59" rx="4" fill="#59616c" fill-opacity=".88" stroke="#16181c"/>'
    else: o+=f'<path d="M{f(x-d*6)} {f(s*46)}Q{f(x-d*7)} {f(s*64)} {f(x-d*4)} {f(s*80)}H{f(xi+d*2)}Q{f(xi+d*6)} {f(s*64)} {f(xi+d*4)} {f(s*46)}Z" fill="#cfd6de" fill-opacity=".82" stroke="#7d858e"/>'
    return o
def side_solder():
    b='<rect x="-99" y="17" width="198" height="35" rx="2" fill="#c3cad3" stroke="#59616c"/><rect x="-153.7" y="0" width="307.4" height="17.6" rx="2" fill="#2c323a"/><path d="M-204 53H204" stroke="#a9b1bb" stroke-width="1.6"/>'
    t='<text x="-200" y="-112" class="es" text-anchor="start">铜丝贴着针脚焊</text><text x="200" y="-112" class="es" text-anchor="end">再从针尖套热缩管</text><text x="-200" y="-14" class="et" style="text-anchor:start">线往外</text><text x="200" y="-14" class="et" style="text-anchor:end">线往外</text><text x="0" y="-40" class="et">背面朝上</text><text x="0" y="35" class="et">元件面朝下</text><path d="M112 -93.5H190" stroke="#b3261e" stroke-width="1.2" stroke-dasharray="4 3"/><text x="104" y="-93" class="et" style="text-anchor:end;fill:#b3261e">别高过针尖</text>'
    return f'<svg class="dia" viewBox="-204 -126 408 182" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="侧面看怎么焊">{b}{pin_side(-139.7,1)}{pin_side(139.7,1)}{wire_side(-139.7,1,0)}{wire_side(139.7,1,1)}{t}</svg>'
def side_fit():
    c=Z(8.7)+17.6; T=17.6                                                                             # 板子背面在 T，底盖上面在 c
    o=[f'<rect x="-204" y="{f(c)}" width="408" height="{f(Z(2.6))}" fill="#e3d6bf" stroke="#a08c70"/>',f'<rect x="-33" y="{T}" width="66" height="{f(c-T)}" fill="#dcd3c1" stroke="#a08c70"/>','<rect x="-99" y="-35" width="198" height="35" rx="2" fill="#c3cad3" stroke="#59616c"/>',f'<rect x="-153.7" y="0" width="307.4" height="{T}" rx="2" fill="#2c323a"/>',f'<g transform="translate(0 {T})">{pin_side(-139.7,0)}{pin_side(139.7,0)}{wire_side(-139.7,0,1)}</g>']
    y0=T+27.5; o.append(f'<rect x="{139.7-14}" y="{f(y0)}" width="28" height="{f(Z(14))}" fill="#b3261e" fill-opacity=".12" stroke="#b3261e" stroke-width="1.8" stroke-dasharray="6 4"/>')
    o.append(f'<path d="M-104 {T}V{f(c)}M-110 {T}H-98M-110 {f(c)}H-98" stroke="#16181c" stroke-width="1.3" fill="none"/><text x="-97" y="{f((T+c)/2)}" class="et" style="text-anchor:start;paint-order:stroke;stroke:#fff;stroke-width:4px;font-weight:700">8.7 毫米</text>')
    o.append(f'<text x="0" y="{f((T+c)/2)}" class="et">柱子</text><text x="-196" y="{f(c+15)}" class="et" style="text-anchor:start">底盖</text><text x="-200" y="{f(c+46)}" class="es" text-anchor="start">针尖离底盖只有 0.2 毫米</text><path d="M-139.7 {f(c+36)}V{f(c+3)}" stroke="#16181c" stroke-width="1.1"/><text x="114" y="{f(c+58)}" class="es" text-anchor="end" style="fill:#b3261e">杜邦头 14 毫米，放不下</text><text x="0" y="-18" class="et">元件面朝上</text>')
    return f'<svg class="dia" viewBox="-204 -40 408 {f(y0+Z(14)+44)}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="装好以后侧面看">{"".join(o)}</svg>'
def rows():
    """按脚从上往下，正面左边一排，再右边一排：(脚, 线号)"""
    return [(n,i) for n in LEFT+RIGHT for i in sorted(ESP.get(n,()))]
def check():
    """图和模型对一遍：柱子、卡扣的位置；每根主控线正好出现一次；电容不压柱子"""
    import re, numpy as np; from voxel import load; from layout import MC
    O=np.array(MC.ESP_C); cv=load('../build/parts/cover.ply'); P=[np.array(p) for p in cv.slice(O[2]-.3).to_polygons()]; B=[(p.min(0)-O[:2]).round(1).tolist()+(p.max(0)-O[:2]).round(1).tolist() for p in P]
    for x0,x1,y0,y1 in HOLD['post']: assert [x0,y0,x1,y1] in B,('柱子',x0,y0)
    a,b=HOLD['clip']; assert sum(q[1]==a and q[3]==b and min(abs(q[0]),abs(q[2]))>14 for q in B)==2,'卡扣'
    s=back(); ids=[int(i) for i in re.findall(r'<g class="hd" data-w="(\d+)"',s)]; want=sorted(w['id'] for w in W if 'esp.' in w['a']+w['b']); assert sorted(ids)==want and [i for _,i in rows()]!=want and sorted(i for _,i in rows())==want
    for m in re.finditer(r'data-w="(\d+)"[^>]*aria-label="[^"]*"><circle class="dot" cx="(-?[\d.]+)" cy="(-?[\d.]+)"',s):                       # 左右真的反过来了，高低跟脚对得上
        i,cx,cy=int(m[1]),float(m[2]),float(m[3]); n=next(n for n,v in ESP.items() if i in v); x,y,_=PIN[n][0]; assert (cx>0)==(x<0) and abs(cy+y*20/2.54)<(20.5 if len(ESP[n])>1 else .1),(i,n)
    import manifold3d as m3                                                                           # 文字里写的 8.7 和 0.2 毫米，从底盖模型上量
    top=max((cv^m3.Manifold.cube([3,3,O[2]-.1]).translate([O[0]+x,O[1]+y,0])).bounding_box()[5] for x in(-10,7) for y in(-14,-1,5)); tip=O[2]+min(q[6] for q in M['esp'].p if q[0]=='b' and q[1]=='gold'); assert round(O[2]-top,1)==8.7 and round(tip-top,1)==.2,(O[2]-top,tip-top)
    assert ECAP['x']+ECAP['d']/2<-3.0 and ECAP['z']-ECAP['d']/2>-8.0
    print('主控图：',len(want),'根线、',len(ESP),'个脚，位置和左右都跟模型一致；柱子',len(HOLD['post']),'根、卡扣 2 个对得上；板子离底盖',round(O[2]-top,2),'、针尖离底盖',round(tip-top,2),'毫米')
CSS='''.espb .en{font-size:12.5px;font-weight:700;fill:#16181c}.espb .en.u{font-weight:500;fill:#8d95a0}.espb .el{font-size:13.5px;font-weight:600;fill:#16181c}.dia .eo{font-size:11.5px;fill:#5b636e;text-anchor:middle}.dia .eh{font-size:13px;font-weight:600;fill:#3b424c}.dia .es{font-size:14px;font-weight:600;fill:#16181c}.dia .et{font-size:12.5px;fill:#4c545f;text-anchor:middle}'''
if __name__=='__main__': check()
