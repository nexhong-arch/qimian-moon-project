"""贴片文件核对（四块板拼一张）：元件清单、坐标、钢网、阻焊，全部对照设计。asm4.py <清单.xlsx> <坐标.xlsx> <gerber目录> [输出坐标.csv]"""
import sys,csv,math,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/lib',H+'/lib']; os.environ['BD']=H+'/main'
import xl,gerb,bd,panel as PNL
from shapely.ops import unary_union
from shapely.geometry import Point
bomf,posf,gd=sys.argv[1:4]; bad=[]; A=[]
for b in PNL.PL:
    for q in PNL.O[b]['parts']: A.append((b,bd.Part(q['ref'],q['key'],q['nets'],q['x'],q['y'],q['rot'])))
real={p.ref:(b,p) for b,p in A if p.key!=bd.TP}; own={p.ref:(b,p) for b,p in A if p.key==bd.TP}
R=list(xl.read(bomf).values())[0]; hd={v:k for k,v in R[0].items()}; B={}; rows=0
for r in R[1:]:
    d=r.get(hd['Designator'],'').strip()
    if not d: continue
    rows+=1; L=[x.strip() for x in d.split(',')]
    if int(float(r[hd['Quantity']]))!=len(L): bad.append(('数量不符',d))
    for x in L: B[x]=(r[hd['Supplier Part']],r[hd['Manufacturer Part']])
if set(B)!=set(real): bad.append(('清单多/少',sorted(set(B)-set(real)),sorted(set(real)-set(B))))
for k,(b,p) in real.items():
    if k in B and B[k][0]!=bd.LIB[p.key]['c']: bad.append(('料号不符',k,B[k],bd.LIB[p.key]['c']))
print('元件清单',rows,'种',len(B),'个；设计里要贴的',len(real))
R=list(xl.read(posf).values())[0]; hp={v:k for k,v in R[0].items()}; mm=lambda s: float(s.replace('mm','')); P={}
for r in R[1:]:
    d=r.get(hp['Designator'],'').strip()
    if d: P[d]=(mm(r[hp['Mid X']]),mm(r[hp['Mid Y']]),r[hp['Layer']],float(r[hp['Rotation']]),mm(r[hp['Pad X']]),mm(r[hp['Pad Y']]))
mx=0; far=[]
for k,(b,p) in real.items():
    if k not in P: bad.append(('坐标缺',k)); continue
    x,y,l,a,px,py=P[k]; X,Y=PNL.T(b,p.x,p.y); d=math.hypot(x-X,y-Y); mx=max(mx,d); ro=PNL.rot(b,p.rot); da=(a-ro+180)%360-180
    if d>.05: far.append((k,round(d,2)))
    if abs(da)>.2: bad.append(('角度',k,a,ro))
    if l!='T': bad.append(('层',k,l))
    f=p.pads()[0]; q=min(math.hypot(px-PNL.TG(b,g).centroid.x,py-PNL.TG(b,g).centroid.y) for n,_,g,_ in p.pads())
    if q>.1: bad.append(('1 脚位置',k,round(q,3)))
print('坐标对上',len(real),'个；最大中心差',round(mx,3),'；封装中心定义不同的',far)
f=lambda n: gerb.parse(open(f'{gd}/{n}').read())[0]; paste,mt,mb=f('Gerber_TopPasteMaskLayer.GTP'),f('Gerber_TopSolderMaskLayer.GTS'),f('Gerber_BottomSolderMaskLayer.GBS'); allp=[]; lo=9; hi=0
for k,(b,p) in real.items():
    for n,net,g,q in p.pads():
        g=PNL.TG(b,g)
        if mt.intersection(g).area/g.area<.98: bad.append(('阻焊没开',k,n,round(mt.intersection(g).area/g.area,2)))
        a=paste.intersection(g.buffer(.06)).area/g.area; allp.append(g)
        if q['hole']: continue
        lo=min(lo,a); hi=max(hi,a)
        if a<.35 or a>1.25: bad.append(('钢网开窗比例',k,n,round(a,2)))
print('钢网开窗/焊盘',round(lo,2),'–',round(hi,2),'；钢网总开窗',round(paste.area,1),'mm²，落在焊盘外的',round(paste.difference(unary_union(allp).buffer(.08)).area,4))
for k,(b,p) in own.items():
    for n,net,g,q in p.pads():
        g=PNL.TG(b,g)
        if paste.intersection(g).area>.002: bad.append(('测试点上有锡膏',k))
        if mt.intersection(g).area/g.area<.97: bad.append(('测试点阻焊没开',k))
for x,y in PNL.FID:
    q=Point(x,y); o=mt.intersection(q.buffer(1.4)).area; print('  光学点',(x,y),'开窗直径',round(2*math.sqrt(o/math.pi),2),'锡膏',round(paste.intersection(q.buffer(1)).area,3)); 
    if abs(2*math.sqrt(o/math.pi)-2)>.06 or paste.intersection(q.buffer(1)).area>.002: bad.append(('光学点',x,y))
print('背面钢网：','没有（元件都在正面）' if not os.path.exists(gd+'/Gerber_BottomPasteMaskLayer.GBP') else '有'); print('结论','通过' if not bad else '★',bad[:20])
if len(sys.argv)>4:
    w=csv.writer(open(sys.argv[4],'w',newline='',encoding='utf-8-sig')); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for k in sorted(real,key=lambda s:(''.join(c for c in s if c.isalpha()),int(''.join(c for c in s if c.isdigit())))): x,y,l,a,_,_=P[k]; b_,p_=real[k]; sl=abs((a+45)%90-45)>1; X_,Y_=PNL.T(b_,p_.x,p_.y); (print('  斜放的',k,'软件给的中心',(round(x,2),round(y,2)),'→ 按设计中心',(round(X_,2),round(Y_,2))) if sl else None); x,y=(X_,Y_) if sl else (x,y); w.writerow([k,f'{x:.3f}mm',f'{y:.3f}mm',l,f'{a:g}'])
    print('写出',sys.argv[4])      # 斜放的件（软排线座）软件按外框算中心，会偏；改用设计里的中心，和同型号正放的那只算法一致
