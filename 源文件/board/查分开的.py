"""查“分开打板”的文件，不联网，约半分钟。
每块板：铜皮从打板文件反推回来，连没断、没短；跟已经查过的拼板逐层比，图形一样；外形闭合；没有留下邮票孔；元件清单和坐标跟拼板的对得上。
有带工艺边的那份（文件夹叫“……-带工艺边”，或者在命令最后写 主板带边）就再查：边宽、缝宽、连接位、邮票孔、定位孔、对位点、边条的铜，全从打板文件里量，不看画边框的脚本。
用法：python -B 查分开的.py <主板文件夹> <分开打板文件夹> [主板带边]"""
import os,re,sys,csv,math,tempfile,zipfile,io,contextlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
H=Path(__file__).resolve().parent; D=H/'设计'; sys.path[:0]=[str(H),str(D),str(D/'lib')]
import gerb, panel as PN
from shapely.geometry import Point,Polygon,LineString
NAME={'main':'1-主板','inlet':'2-进线板','moon':'3-月亮板','front':'4-前插口板'}
SETS=[('main','1-主板',int('主板带边' in sys.argv)),('inlet','2-进线板',0),('moon','3-月亮板',0),('front','4-前插口板',0)]      # 板、文件夹、带不带工艺边
MORE=[('main','1-主板-带工艺边',1),('inlet','2-进线板-带工艺边',1)]                                       # 平时没有，有就一起查
LAY={'Gerber_TopLayer.GTL':'顶层铜','Gerber_InnerLayer1.G1':'内层1','Gerber_InnerLayer2.G2':'内层2','Gerber_BottomLayer.GBL':'底层铜','Gerber_TopSolderMaskLayer.GTS':'顶层开窗','Gerber_BottomSolderMaskLayer.GBS':'底层开窗','Gerber_TopPasteMaskLayer.GTP':'钢网','Gerber_TopSilkscreenLayer.GTO':'正面字','Gerber_BottomSilkscreenLayer.GBO':'背面字'}
def geo(p): g=gerb.parse(open(p,encoding='utf-8').read())[0]; return Polygon() if g is None else g      # 背面没有要露铜的地方，那层就是空的
def net(a):
    """一块板的连通、短路、间距：借 查打板文件 用的同一套算法，只把范围换成这一块"""
    b,d,rail=a; import gchk4 as G; allp=G.pads; own={q['ref'] for q in PN.O[b]['parts']}; G.PNL.PANEL=rings(d)[0] if rail else PN.BO[b]; keep=[p for p in allp() if p[0] in own]; G.pads=lambda: keep
    class One:                                                                # 这里已经在子进程里，解析就不再开进程
        def __init__(s,*_): pass
        def __enter__(s): return s
        def __exit__(s,*_): return False
        def map(s,f,L): return map(f,L)
    G.ProcessPoolExecutor=One; o=io.StringIO()
    with contextlib.redirect_stdout(o): r=G.main(d)
    return d,{k:r[k] for k in('断','短','缺','间距','离边','焊盘','网络')}
def rings(d):
    """外形文件 → (整张的形状, 每一圈, 都闭合)。最大的一圈是外框，别的是铣穿的缝"""
    R=[]
    for m in re.finditer(r'X(-?\d+)Y(-?\d+)D0([12])\*',open(f'{d}/Gerber_BoardOutlineLayer.GKO',encoding='utf-8').read()):
        q=(int(m[1])/1e5,int(m[2])/1e5)
        if m[3]=='2': R.append([q])
        else: R[-1].append(q)
    P=sorted((Polygon(r) for r in R),key=lambda q:-q.area); g=P[0]
    for q in P[1:]: g=g.difference(q)
    return g,P,all(r[0]==r[-1] and len(r)>3 for r in R) and all(q.is_valid and P[0].contains(q) for q in P[1:])
def same(a):
    """跟拼板比同一层：板子范围里差多少（带工艺边的把差在哪也带回来），板子外面有什么"""
    b,d,rail,n,pan,p=a; g=geo(p); w=geo(pan); z=PN.BO[b]; w=w.intersection(z.buffer(.001)); q=g.intersection(z.buffer(.001)); x=q.symmetric_difference(w); return d,n,round(x.area,4),g.difference(z.buffer(.001)) if rail else round(g.difference(z).area,3),x if rail else None
def edge(b,d,S):
    """工艺边逐条量。尺寸规矩来自嘉立创：边宽 ≥5，缝 ≥1.6（画的 2），邮票孔 0.6、孔边距 0.35–0.40、一组 5–8 个，定位孔 2.0，对位点铜 1.0 开窗 2.0、离边 ≥3.85、3 毫米内没有别的铜，边条的铜离孔、离边 ≥0.5"""
    import bd; from shapely.ops import unary_union; e=[]; T=[]; z=PN.BO[b]; P,R,ok=rings(d); O=R[0]; x0,y0,x1,y1=O.bounds; W,H_=x1-x0,y1-y0; say=lambda c,s:c or e.append(s); ln=lambda g:[k for k in(g.geoms if hasattr(g,'geoms') else [g]) if k.length>.3]
    say(ok and P.geom_type=='Polygon','外形没闭合，或者断成几块'); r=((W*H_-O.area)/(4-math.pi))**.5; say(1<=r<=2,f'外角圆 {r:.2f}'); say(min(W,H_)>=70,f'小于 70×70：{W}×{H_}'); say(z.difference(P).area<.01,f'板子缺了一块 {z.difference(P).area:.3f}')
    X=[k for k in getattr(P.difference(z.buffer(.002)),'geoms',[P.difference(z.buffer(.002))]) if k.area>.05]; say(len(X)==1,f'边条断成 {len(X)} 块'); X=unary_union(X); from shapely.ops import linemerge; cts=z.boundary.intersection(X.buffer(.006)); cts=linemerge(cts) if cts.geom_type=='MultiLineString' else cts; ct=ln(cts); say(len(ct)==4,f'连接位 {len(ct)} 处'); say(all(5<=k.length<=6.8 for k in ct),f'连接位宽 {[round(k.length,2) for k in ct]}')
    tab=unary_union([k.buffer(3.2) for k in ct]); far=[z.boundary.interpolate(i*.1) for i in range(int(z.boundary.length*10))]; gap=min(q.distance(X) for q in far if q.distance(unary_union(ct))>3); say(gap>=1.99,f'缝只有 {gap:.2f}'); slot=R[1:]; say(len(slot)==4 and min(q.area for q in slot)>5,f'铣穿的缝 {[round(q.area,2) for q in slot]}'); step=min(math.dist(u,v) for q in R for c in [list(q.exterior.coords)] for u,v in zip(c,c[1:])); say(step>.004,f'外形线太碎 {step:.4f}'); thin=max(q.difference(q.buffer(-.8).buffer(.805)).area for q in slot); say(thin<.4,f'缝里有铣刀进不去的地方 {thin:.2f}')
    rim=min(W-(max(q.bounds[2] for q in slot)-min(q.bounds[0] for q in slot)),H_-(max(q.bounds[3] for q in slot)-min(q.bounds[1] for q in slot)))/2; ew=[min(q.bounds[0] for q in slot)-x0,min(q.bounds[1] for q in slot)-y0,x1-max(q.bounds[2] for q in slot),y1-max(q.bounds[3] for q in slot)]; say(min(ew)>=4.999,f'边宽 {ew}')
    N=gerb.drill(open(f'{d}/Drill_NPTH_Through.DRL',encoding='utf-8').read()); bite=[h for h in N if h[2]==.6 and z.boundary.distance(Point(h[:2]))<.01]; tool=[h for h in N if h[2]==2.0]; own=[h for h in N if h not in bite and h not in tool]
    G=[[h for h in bite if k.distance(Point(h[:2]))<.02] for k in ct]; say(len(bite)==20 and all(len(q)==5 for q in G),f'邮票孔 {len(bite)} {[len(q) for q in G]}'); gp=[math.dist(u[:2],v[:2])-.6 for q in G for q in [sorted(q)] for u,v in zip(q,q[1:])]; say(all(.349<=v<=.4 for v in gp),f'邮票孔边距 {min(gp):.3f}–{max(gp):.3f}'); web=min(P.boundary.distance(Point(h[:2]))-.3 for h in bite); say(web>.15,f'邮票孔离缝 {web:.2f}')
    say(len(tool)==4 and all(abs(min(h[0]-x0,x1-h[0],h[1]-y0,y1-h[1])-2.5)<.01 for h in tool),f'定位孔 {tool}'); cx,cy=(x0+x1)/2,(y0+y1)/2; odd=lambda L:any(min(math.dist((2*cx-u[0],2*cy-u[1]),v[:2]) for v in L)>4 for u in L); say(odd(tool),'定位孔转半圈看不出来')
    cu={L:S[n] for L,n in enumerate(('Gerber_TopLayer.GTL','Gerber_InnerLayer1.G1','Gerber_InnerLayer2.G2','Gerber_BottomLayer.GBL'),1)}; PL=lambda g:[k for k in(g.geoms if hasattr(g,'geoms') else [g]) if k.geom_type=='Polygon' and k.area>1e-3]; mk=[k for k in PL(cu[1]) if k.area<1]; rail={L:[k for k in PL(g) if k.area>1] for L,g in cu.items()}; op=PL(S['Gerber_TopSolderMaskLayer.GTS'])
    say(len(mk)==4 and all(abs(math.sqrt(k.area/math.pi)*2-1)<.02 for k in mk),f'对位点的铜 {len(mk)}'); say(len(op)==4 and all(abs(math.sqrt(k.area/math.pi)*2-2)<.03 for k in op) and all(min(k.centroid.distance(m.centroid) for m in mk)<.002 for k in op),'对位点开窗不对'); C=[(k.centroid.x,k.centroid.y) for k in mk]; say(odd(C),'对位点转半圈看不出来'); of=min(min(x-x0,x1-x,y-y0,y1-y) for x,y in C); say(of>=3.849,f'对位点离外边 {of:.2f}')
    al=unary_union([k for L in rail.values() for k in L]+[geo(f'{d}/{n}').intersection(z) for n in('Gerber_TopLayer.GTL','Gerber_TopSolderMaskLayer.GTS','Gerber_TopSilkscreenLayer.GTO')]+[Point(h[:2]).buffer(h[2]/2) for h in N]); kp=min(al.distance(Point(c)) for c in C); say(kp>=2.98,f'对位点旁边 {kp:.2f} 就有东西')
    say(all(S[n].intersection(X).area<.001 for n in('Gerber_TopPasteMaskLayer.GTP','Gerber_TopSilkscreenLayer.GTO','Gerber_BottomSilkscreenLayer.GBO','Gerber_BottomSolderMaskLayer.GBS')),'边条上有多余的钢网、字或开窗'); rc=[k for L in rail.values() for k in L]; say(all(len(v) for v in rail.values()),'有一层边条没铺铜'); ce=min(k.distance(P.boundary) for k in rc); ch=min(k.distance(Point(h[:2]))-h[2]/2 for k in rc for h in tool+bite); say(ce>=.49 and ch>=.49,f'边条的铜离边 {ce:.2f}、离孔 {ch:.2f}')
    B=[(p['ref'],PN.TG(b,bd.Part(p['ref'],p['key'],{},p['x'],p['y'],p['rot']).body())) for p in PN.O[b]['parts'] if p['key']!=bd.TP]; near=sorted((round(g.distance(X),2),r) for r,g in B); say(near[0][0]>.1,f'元件碰到边条 {near[:3]}')
    zone=unary_union([k.buffer(.62,cap_style=2) for k in ct]); lost=0
    for n in LAY:
        w=S['差',n]; lost=max(lost,w.area); say(w.difference(zone).area<.02,f'{LAY[n]} 板子里面跟拼板不一样')
    print(f'    工艺边：整张 {W:g}×{H_:g}，边宽 {" / ".join(f"{v:.1f}" for v in ew)}（左下右上），外角圆 {r:.1f}；缝 {gap:.2f}；连接位 {len(ct)} 处，邮票孔 {len(bite)} 个、孔边距 {min(gp):.2f}；定位孔 {len(tool)} 个；对位点 {len(mk)} 个，离外边 {of:.2f}、{kp:.1f} 毫米内没有别的；边条的铜离边 {ce:.2f}、离孔 {ch:.2f}；元件离边条最近 {near[0][1]} {near[0][0]}、{near[1][1]} {near[1][0]}；板子里的图形'+('跟拼板一样' if lost<.02 else f'只在连接位旁边退了 {lost:.1f} 平方毫米地铜'))
    return e,own
def bom(p):
    from openpyxl import load_workbook
    R=[['' if c is None else str(c).strip() for c in r] for r in load_workbook(p).active.iter_rows(values_only=True)]; h=R[0]; o={}; bad=[]
    for r in R[1:]:
        L=[x for x in r[h.index('Designator')].split(',') if x]
        if not L: continue
        if int(float(r[h.index('Quantity')]))!=len(L): bad.append(('数量',L))
        for x in L:
            if x in o: bad.append(('重复',x))
            o[x]=(r[h.index('Supplier Part')],r[h.index('Manufacturer Part')],r[h.index('Footprint')])
    return h,o,bad,sum(1 for r in R[1:] if r[h.index('Designator')])
def pos(p): return {r[0]:tuple(r[1:]) for r in list(csv.reader(open(p,encoding='utf-8-sig',newline='')))[1:] if r}
def main(src,dst):
    src,dst=Path(src),Path(dst); SETS.extend(s for s in MORE if (dst/s[1]).is_dir()); t=tempfile.mkdtemp(); os.environ['BD']=str(D/'main'); gerb.unzip(str(src/'主板-打板文件.zip'),t+'/pan'); bad=[]
    for b,n,_ in SETS:
        z=zipfile.ZipFile(dst/n/f'{n}-打板文件.zip'); z.testzip() and bad.append(n+' 压缩包坏了'); gerb.unzip(str(dst/n/f'{n}-打板文件.zip'),f'{t}/{n}')
    with ProcessPoolExecutor(6) as ex:
        A=ex.map(net,[(b,f'{t}/{n}',r) for b,n,r in SETS]); S=list(ex.map(same,[(b,n,r,m,f'{t}/pan/{m}',f'{t}/{n}/{m}') for b,n,r in SETS for m in LAY],chunksize=3)); A={k.rsplit('/',1)[1]:v for k,v in A}
    hh,B0,_,_=bom(src/'主板-元件清单.xlsx'); P0=pos(src/'主板-贴片坐标.csv'); allb={}; allp={}
    for b,n,rail in SETS:
        r=A[n]; e=[]; z=PN.BO[b]; des={q['ref'] for q in PN.O[b]['parts'] if q['ref'] in P0}; s=[x for x in S if x[0]==n]
        for k in('断','短','缺'): r[k] and e.append(f'{k}：{r[k][:5]}')
        r['间距']<.12 and e.append(f'不同的线太近 {r["间距"]}'); r['离边']<.2 and e.append(f'铜离板边太近 {r["离边"]}'); own=None; sil=[]
        H_={k:gerb.drill(open(f'{t}/{n}/{f}',encoding='utf-8').read()) if os.path.exists(f'{t}/{n}/{f}') else [] for k,f in dict(pth='Drill_PTH_Through.DRL',via='Drill_PTH_Through_Via.DRL',npth='Drill_NPTH_Through.DRL').items()}
        if rail: sil=[(LAY[m],round(o.area,3)) for _,m,_,o,_ in s if '字' in LAY[m] and o.area>.01]; X,own=edge(b,f'{t}/{n}',{**{m:o for _,m,_,o,_ in s},**{('差',m):w for _,m,_,_,w in s}}); e+=X
        else:
            d=[(LAY[m],x) for _,m,x,_,_ in s if x>.02]; d and e.append(f'图形跟拼板不一样 {d}'); cu=[(LAY[m],y) for _,m,_,y,_ in s if y>.001 and '层' in LAY[m] and '开窗' not in LAY[m]]; cu and e.append(f'铜出了板 {cu}'); own=H_['npth']; sil=[(LAY[m],y) for _,m,_,y,_ in s if '字' in LAY[m] and y>.01]
            o=geo(f'{t}/{n}/Gerber_BoardOutlineLayer.GKO'); ok=o.geom_type=='Polygon' and len(o.interiors)==1; w=.254/2; q=Polygon(o.interiors[0]).buffer(w,join_style=2) if ok else z; x=q.symmetric_difference(z).area; (not ok or x>1.2) and e.append(f'外形不对 {x:.2f}')
        dot=[l for f in('Drill_PTH_Through.DRL','Drill_PTH_Through_Via.DRL','Drill_NPTH_Through.DRL') if os.path.exists(f'{t}/{n}/{f}') for l in open(f'{t}/{n}/{f}',encoding='utf-8').read().split('\n') if l.startswith('X') and re.sub(r'[XY]-?\d+\.\d+|G85','',l.strip())]; dot and e.append(f'钻孔坐标没写小数点，别的软件会读错 {dot[:3]}')
        cut=[h for L in(H_['pth'],H_['via'],own) for h in L if (Point(h[:2]) if len(h)<4 else LineString([h[:2],h[3:]])).buffer(h[2]/2).distance(z.boundary)<.3 or not z.contains(Point(h[:2]))]; cut and e.append(f'有孔压在板边上 {cut[:3]}')
        sc=sorted((round(h[0],2),round(h[1],2)) for h in own if abs(h[2]-PN.O[b]['hole']*2)<.01); want=sorted((round(x,2),round(y,2)) for x,y in(PN.T(b,*s_) for s_ in PN.O[b]['screw'])); sc!=want and e.append(f'螺丝孔对不上 {sc} {want}')
        h,Bq,bb,kinds=bom(dst/n/f'{n}-元件清单.xlsx'); Pq=pos(dst/n/f'{n}-贴片坐标.csv'); h!=hh and e.append('清单表头变了'); bb and e.append(f'清单 {bb[:3]}'); set(Bq)!=des and e.append(f'清单多/少 {set(Bq)^des}'); set(Pq)!=des and e.append(f'坐标多/少 {set(Pq)^des}')
        [e.append(f'{k} 跟拼板的不一样') for k in des if Bq.get(k)!=B0.get(k) or Pq.get(k)!=P0.get(k)]; g=z.bounds
        if n in NAME.values(): allb.update(Bq); allp.update(Pq)
        print(f'{n}：{g[2]-g[0]:.1f}×{g[3]-g[1]:.1f}；{r["焊盘"]} 个焊盘、{r["网络"]} 组连线；线距最小 {r["间距"] if r["间距"]<9 else "0.15 以上"}，铜离边最小 {r["离边"]:.2f}；孔 {len(H_["pth"])+len(H_["via"])}+{len(H_["npth"])}；{kinds} 种 {len(Bq)} 个元件；字伸出板边 {sil or "没有"} → '+('★'+'；'.join(e) if e else '通过')); bad+=[n+' '+x for x in e]
    q=dst/'元件清单-中文版.xlsx'
    if q.exists():                                                            # 给人看的那份：一块板一页，位号、立创编号、型号要跟上传的清单一样
        from openpyxl import load_workbook
        w=load_workbook(q); e=[] if w.sheetnames==list(NAME.values()) else ['标签页不对']
        for n in w.sheetnames if not e else []:
            R=[['' if c is None else str(c) for c in r] for r in w[n].iter_rows(values_only=True)]; k=next(i for i,r in enumerate(R) if r[0]=='序号'); h=R[k]; o={}; c=lambda r,x:r[h.index(x)]
            for r in R[k+1:]:
                if not r[0]: continue
                L=c(r,'位号').split('、'); (len(L)!=int(c(r,'数量')) or not all(r)) and e.append(f'{n} 第 {r[0]} 行'); o.update({x:(c(r,'立创编号'),c(r,'型号')) for x in L})
            o!={x:v[:2] for x,v in bom(dst/n/f'{n}-元件清单.xlsx')[1].items()} and e.append(n+' 跟上传的清单不一样')
        print('中文清单：'+('★'+'；'.join(e) if e else '四页都跟上传的清单对得上')); bad+=['中文清单 '+x for x in e]
    (allb!=B0 or allp!=P0) and bad.append('四份合起来跟原来的清单或坐标不一样'); print(f'四份合计 {sum(A[n]["焊盘"] for n in NAME.values())} 个焊盘、{len(allb)} 个元件，跟拼板'+('一样' if allb==B0 and allp==P0 else '★不一样'))
    print('★有问题：'+'；'.join(bad) if bad else '全部通过'); return 1 if bad else 0
if __name__=='__main__': sys.exit(main(*sys.argv[1:3]))
