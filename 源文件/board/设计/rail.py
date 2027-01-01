"""单块板的工艺边：贴片机夹板子用的边框，贴完掰掉。坐标跟拼板一样，板子一点不挪。
照嘉立创的《工艺边设计规范》《MARK点》《SMT工艺规范目录》画（2026-12-28 看的）：
  四面都有边，宽 5 毫米以上；缝宽 2 毫米；整张不小于 70×70 毫米；外角圆 R1.5
  连接位 5 毫米宽，一排 5 个 0.6 的邮票孔，孔边距 0.35，孔心压在板边线上（尺寸在 lib/tabs.py）
  定位孔 4 个，直径 2，圆心离外边 2.5；对位点 4 个，铜 1.0、开窗 2.0，圆心离外边 3.85，3 毫米内什么都没有。孔和点各有一个错开 5 毫米，放反了看得出来
  边条四层都铺铜，离板边、定位孔 0.5 毫米；连接位里不铺"""
import re
from shapely.geometry import box,Point,Polygon
from shapely.ops import unary_union
import panel as PN, tabs as TB
E=5.0; GAP=2.0; RO=1.5; RI=1.0; TOOL_D=2.0; MK=1.0; MKO=2.0; CLR=.5; KEEP=3.0; MILL=.8       # MILL：铣刀半径，内角磨不出比它更尖的
# gap：左、下、右、上的缝；least：整张至少多大；more：原来的连接位以外再加的（拼板坐标 x、y、朝外），那里板内的铜要退 0.6；mark：对位点离左边、右边多远，最后一个错开 5
SPEC={'main':dict(gap=(GAP,GAP,GAP,GAP),least=(70,70),more=[],mark=(20,14)),
      'inlet':dict(gap=(GAP,GAP,GAP,3.0),least=(72,72),more=[(70.2,22.0,'l')],mark=(16,16))}    # 进线板平时不带边，留着尺寸备查。它的充电口伸出板边 1.1，上面的缝放宽到 3
polys=lambda g:[q for q in(g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>1e-6]
rnd=lambda b,r:b.buffer(-r,join_style=2).buffer(r,quad_segs=16)
class Frame: pass
def frame(b):
    s=SPEC[b]; g=PN.BO[b]; x0,y0,x1,y1=g.bounds; gl,gb,gr,gt=s['gap']; I=(x0-gl,y0-gb,x1+gr,y1+gt)                                # I：内框
    ax=max(0,s['least'][0]-(I[2]-I[0]+2*E))/2; ay=max(0,s['least'][1]-(I[3]-I[1]+2*E))/2
    X0,Y0,X1,Y1=[round(v,2) for v in(I[0]-E-ax,I[1]-E-ay,I[2]+E+ax,I[3]+E+ay)]
    f=Frame(); f.b=b; f.box=(X0,Y0,X1,Y1); f.size=(round(X1-X0,2),round(Y1-Y0,2)); hole=rnd(box(*I),RI); f.rail=rnd(box(X0,Y0,X1,Y1),RO).difference(hole); f.more=s['more']
    f.tabs=[t for k,t in PN.TABP if k==b]+s['more']; f.bars=[]
    for t in f.tabs:                                                                     # 从板边伸到边条里 0.4
        for ln in [i*.05 for i in range(16,1200)]:
            if TB.bar(t,ln,over=-(ln-.05)).within(f.rail.buffer(.01)): f.bars.append(TB.bar(t,ln+.4)); break
        else: raise SystemExit(f'连接位没接上 {b} {t}')
    cut=hole.difference(unary_union([g,*f.bars]).buffer(.0005).buffer(-.0005)); nook=cut.difference(cut.buffer(-MILL).buffer(MILL,quad_segs=12)).intersection(unary_union(f.bars).buffer(MILL+.3))
    cut=cut.difference(nook.buffer(.001)); f.slot=[q.simplify(.002) for q in polys(cut.buffer(-.02,join_style=2).buffer(.02,join_style=2)) if q.area>1]          # 连接位根部铣刀进不去，会留圆角，照实画；板子自己的外形不动
    out=rnd(box(X0,Y0,X1,Y1),RO).simplify(.002); f.panel=Polygon(out.exterior,[q.exterior for q in f.slot]); f.bite=[h for t in f.tabs for h in TB.holes(t)]; assert f.panel.is_valid and all(not q.interiors for q in f.slot)
    a,c=s['mark']; f.tool=[(X0+6,Y0+2.5),(X1-6,Y0+2.5),(X0+6,Y1-2.5),(X1-11,Y1-2.5)]; f.mark=[(X0+a,Y0+3.85),(X1-c,Y0+3.85),(X0+a,Y1-3.85),(X1-c-5,Y1-3.85)]
    for p,r in [(p,TOOL_D/2+.5) for p in f.tool]+[(p,KEEP) for p in f.mark]: assert Point(p).buffer(r).disjoint(unary_union(f.bars)) and Point(p).buffer(r).disjoint(g),('孔或对位点太靠近板子、连接位',p)
    c=f.rail.buffer(-CLR,join_style=2).difference(unary_union([*(Point(p).buffer(TOOL_D/2+CLR,quad_segs=24) for p in f.tool),*(Point(p).buffer(KEEP,quad_segs=32) for p in f.mark),*(q.buffer(.3,join_style=2) for q in f.bars)]))
    f.cu=[q for q in polys(c.buffer(-.6).buffer(.6,quad_segs=8)) if q.area>2]; f.cu=[k for q in f.cu for k in _open(q)]
    return f
def _open(q):
    """带内圈的铜皮从圈中间切开，免得不同软件对内圈的读法不一样"""
    if not q.interiors: return [q]
    x=Polygon(q.interiors[0]).centroid.x; a=q.bounds; return [k for s in(box(a[0]-1,a[1]-1,x-.15,a[3]+1),box(x+.15,a[1]-1,a[2]+1,a[3]+1)) for p in polys(q.intersection(s)) for k in _open(p)]
F=lambda v:round(v*1e5)
def _ring(r):
    p=[(F(x),F(y)) for x,y in r.coords]; p=[q for i,q in enumerate(p) if i==0 or q!=p[i-1]]; assert p[0]==p[-1] and len(p)>3; return [f'G01X{p[0][0]}Y{p[0][1]}D02*',*(f'G01X{x}Y{y}D01*' for x,y in p[1:])]
def _add(t,ad,L):
    """光圈加在表头末尾，图形加在文件末尾"""
    i=t.index('G75*'); t=t[:i]+ad+t[i:]; assert t.count('M02*')==1 and t.rstrip().endswith('M02*'); k=t.rindex('M02*'); pol=re.findall(r'%LP([DC])\*%',t[:k]); return t[:k]+('%LPD*%\n' if pol and pol[-1]=='C' else '')+'\n'.join(L)+'\nM02*\n'
_dots=lambda f:[f'G01X{F(x)}Y{F(y)}D03*' for x,y in f.mark]
def copper(t,f,top):
    L=[]
    for z in f.more: L+=['%LPC*%','G36*',*_ring(TB.zone(z).exterior),'G37*','%LPD*%']                         # 新加的连接位：板边那条铜先退开
    for q in f.cu: L+=['G36*',*_ring(q.exterior),'G37*']
    return _add(t,f'%ADD200C,{MK:.4f}*%\n' if top else '',L+(['G54D200*',*_dots(f)] if top else []))
def opening(t,f): return _add(t,f'%ADD201C,{MKO:.4f}*%\n',['G54D201*',*_dots(f)])
def outline(f,name):
    r=[f.panel.exterior,*sorted(f.panel.interiors,key=lambda k:-Polygon(k).area)]
    return '\n'.join(['G04 Layer: BoardOutlineLayer*',f'G04 {name}: outer frame first, then the milled slots*','G04 Dimensions in millimeters*','%FSLAX45Y45*%','%MOMM*%','%ADD10C,0.254*%','G75*','G54D10*',*(x for k in r for x in _ring(k)),'M02*',''])
def npth(t,f):
    """不镀铜孔：原来的留着，加上邮票孔和定位孔，按直径重新编号"""
    K={}; T={}; cur=None
    for l in t.split('\n'):
        l=l.strip(); m=re.fullmatch(r'T(\d+)C([\d.]+)',l); n=re.fullmatch(r'T(\d+)',l)
        if m: T[m[1]]=float(m[2])
        elif n: cur=T[n[1]]
        elif l.startswith('X'): K.setdefault(cur,[]).append(l)
    num=lambda v:re.sub(r'(\.\d+?)0+$',r'\1',f'{v:.4f}'); c=lambda p:f'X{num(p[0])}Y{num(p[1])}'             # 小数点一定要写：“65”没有小数点，有的软件会读成 6500 毫米
    K.setdefault(TB.HD,[]).extend(map(c,f.bite)); K.setdefault(TOOL_D,[]).extend(map(c,f.tool)); d=sorted(K)
    return '\n'.join([*(l for l in t.split('\n') if l.startswith((';TYPE',';Layer',';EasyEDA'))),'M48','METRIC,LZ,0000.00000',*(x for i,k in enumerate(d,1) for x in(f';Hole size {i} = {k:.5f} METRIC',f'T{i:02d}C{k:.5f}')),'%','G05','G90',*(x for i,k in enumerate(d,1) for x in(f'T{i:02d}',*K[k])),'M30',''])
if __name__=='__main__':
    for b in SPEC:
        f=frame(b); p=f.panel; print(f'{b}：{f.size[0]:g}×{f.size[1]:g}，外框 {f.box}，{p.geom_type}，镂空 {len(p.interiors)} 处、占 {100*sum(Polygon(k).area for k in p.interiors)/Polygon(p.exterior).area:.0f}%；连接位 {[(round(x,1),round(y,1),d) for x,y,d in f.tabs]}；边条的铜 {len(f.cu)} 块 {[round(q.area) for q in f.cu]}')
