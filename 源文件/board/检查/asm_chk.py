"""贴片文件核对：元件清单、坐标、钢网开窗、阻焊开窗，全部对照板子设计（place.py）。用法 asm_chk.py <清单.xlsx> <坐标.xlsx> <gerber 解压目录> [输出坐标.csv]"""
import sys, csv, math; import xl, gerb; sys.path.insert(0,'board')
from bd import *
from shapely.ops import unary_union
bomf,posf,gd=sys.argv[1:4]; bad=[]
real={p.ref:p for p in PARTS if p.key not in OWN and p.key in LIB}; own={p.ref:p for p in PARTS if p.ref not in real}
# 1 元件清单
R=list(xl.read(bomf).values())[0]; hd={v:k for k,v in R[0].items()}; B={}
for r in R[1:]:
    d=r.get(hd['Designator'],'').strip()
    if not d: continue
    L=[x.strip() for x in d.split(',')]
    if int(float(r[hd['Quantity']]))!=len(L): bad.append(('数量不符',d))
    for x in L: B[x]=(r[hd['Supplier Part']],r[hd['Manufacturer Part']])
if set(B)!=set(real): bad.append(('清单多/少',sorted(set(B)-set(real)),sorted(set(real)-set(B))))
for k,p in real.items():
    if k in B and B[k][0]!=LIB[p.key]['c']: bad.append(('料号不符',k,B[k],LIB[p.key]['c']))
print('元件清单',len(R)-1 if R[-1].get('A') else len([r for r in R[1:] if r.get(hd['Designator'])]),'行',len(B),'个元件；设计里要贴的',len(real))
# 2 坐标
R=list(xl.read(posf).values())[0]; hp={v:k for k,v in R[0].items()}; mm=lambda s: float(s.replace('mm','')); P={}
for r in R[1:]:
    d=r.get(hp['Designator'],'').strip()
    if d: P[d]=(mm(r[hp['Mid X']]),mm(r[hp['Mid Y']]),r[hp['Layer']],float(r[hp['Rotation']]),mm(r[hp['Pad X']]),mm(r[hp['Pad Y']]))
mx=0
for k,p in real.items():
    if k not in P: bad.append(('坐标缺',k)); continue
    x,y,l,a,px,py=P[k]; d=math.hypot(x-p.x,y-p.y); mx=max(mx,d); da=(a-p.rot+180)%360-180
    if d>.05: print('  中心和设计原点差',k,round(d,3),'（封装自己的中心定义）')
    if abs(da)>.2: bad.append(('角度',k,a,p.rot))
    if l!='T': bad.append(('层',k,l))
    q=min(math.hypot(px-g.centroid.x,py-g.centroid.y) for n,_,g,_ in p.pads() if n=='1')
    if q>(.1 if p.key=='U_EF' else .06): bad.append(('1 脚位置',k,round(q,3)))
print('坐标 对上',len(real),'个；最大中心差',round(mx,3))
# 3 钢网、阻焊
paste=gerb.parse(open(gd+'/Gerber_TopPasteMaskLayer.GTP').read())[0]; mt=gerb.parse(open(gd+'/Gerber_TopSolderMaskLayer.GTS').read())[0]; mb=gerb.parse(open(gd+'/Gerber_BottomSolderMaskLayer.GBS').read())[0]
allp=[]; lo=9; hi=0
for k,p in real.items():
    for n,net,g,q in p.pads():
        if q['hole']: continue
        a=paste.intersection(g.buffer(.06)).area/g.area; allp.append(g); lo=min(lo,a); hi=max(hi,a)
        if a<.35 or a>1.25: bad.append(('钢网开窗比例',k,n,round(a,2)))
        if mt.intersection(g).area/g.area<.98: bad.append(('阻焊没开',k,n,round(mt.intersection(g).area/g.area,2)))
print('钢网开窗/焊盘面积',round(lo,2),'–',round(hi,2),'；钢网总开窗',round(paste.area,2),'mm²，落在元件焊盘外的',round(paste.difference(unary_union(allp).buffer(.08)).area,4))
for k,p in own.items():
    for n,net,g,q in p.pads():
        if paste.intersection(g).area>.002: bad.append(('接线焊点上有锡膏',k))
        if mt.intersection(g).area/g.area<.97: bad.append(('接线焊点阻焊没开',k,round(mt.intersection(g).area/g.area,2)))
        if q['hole'] and mb.intersection(g).area/g.area<.97: bad.append(('孔背面阻焊没开',k))
print('手工焊点/孔',len(own),'个：都没有锡膏、都露铜' if not [b for b in bad if '接线' in b[0] or '孔背面' in b[0]] else '★')
print('背面有钢网吗：', '没有（元件都在正面）' if not __import__('os').path.exists(gd+'/Gerber_BottomPasteMaskLayer.GBP') else '有')
print('结论', '通过' if not bad else '★',bad[:20])
if len(sys.argv)>4:
    w=csv.writer(open(sys.argv[4],'w',newline='',encoding='utf-8-sig')); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for k in sorted(real,key=lambda s:(''.join(c for c in s if c.isalpha()),int(''.join(c for c in s if c.isdigit())))): x,y,l,a,_,_=P[k]; w.writerow([k,f'{x:.3f}mm',f'{y:.3f}mm',l,f'{a:g}'])
    print('写出',sys.argv[4])
