"""一块板：软件里真实的铜（铺铜结果＋线＋孔＋焊盘）→ 连通、间距、离边、孔距，并和离线模拟比"""
import sys,json,os
H=os.path.dirname(os.path.abspath(__file__)); B=sys.argv[1]; os.environ['BD']=H+'/'+B; sys.path[:0]=[H+'/lib',H,H+'/lib']
import panel as PNL
import edacu as E
from shapely.geometry import Point,LineString,Polygon
from shapely.ops import unary_union
from shapely import affinity
from chk import *
from finish import final; BNAME=sys.argv[1]
K=.0254; a,tx,ty=PNL.PL[BNAME]; back=lambda g: affinity.rotate(affinity.translate(g,-tx,-ty),-a,origin=(0,0)); zone=PNL.BO[BNAME].buffer(.9)
b=json.load(open('back_lines.json')); cu={L:{} for L in(1,2,3,4)}; add=lambda L,n,g: cu[L].setdefault(n,[]).append(g)
for (l,n),gs in E.poured('poured.json').items():
    for g in gs:
        if g.intersects(PNL.BO[BNAME]): add(E.EL[l],n,back(g).buffer(.1,quad_segs=6) if g.area/max(g.length,1e-9)>.0 and not any(g is x[2] for x in E.SPOKE) else back(g))
seg=[]; via=[]
for s in b['seg']:
    g=LineString([(s[2]*K,s[3]*K),(s[4]*K,s[5]*K)])
    if zone.contains(g): g=back(g); seg.append((E.EL[s[1]],s[0],g,s[6]*K)); add(E.EL[s[1]],s[0],g.buffer(s[6]*K/2,quad_segs=6))
for v in b['via']:
    q=Point(v[1]*K,v[2]*K)
    if zone.contains(q): q=back(q); via.append((v[0],q.x,q.y,v[4]*K,v[3]*K)); [add(L,v[0],q.buffer(v[4]*K/2,quad_segs=8)) for L in cu]
for p in PARTS:
    for n,net,g,q in p.pads(): [add(L,net or f'~{p.ref}.{n}',g) for L in((1,2,3,4) if q['hole'] else (1,))]
cu={L:{n:unary_union(g).buffer(0) for n,g in d.items()} for L,d in cu.items()}
con=connect(cu,via); op={n:g for n,g in con.items() if len(g)>1}; cl=clearance(cu,.12); ed=edges(cu,.28); ho=holes(via,cu)
print(f'[{BNAME}] 线 {len(seg)} 孔 {len(via)} 网络 {len(con)}；断开 {len(op)}；间距<0.12 {len(cl)}；离边<0.28 {len(ed)}；孔距问题 {len(ho)}')
for n,g in op.items(): print('  断开',n,' | '.join(','.join(sorted(x)[:8]) for x in sorted(g,key=len,reverse=True))[:300])
for x in cl[:8]+ed[:8]+ho[:8]: print('  ',x)
tr,ve,_=final(); em,_=emulate(tr,ve)
for L in(1,2,3,4):
    rows=[]
    for n in set(cu[L])|set(em[L]):
        x,y=cu[L].get(n,Polygon()),em[L].get(n,Polygon()); d1,d2=x.difference(y.buffer(.05)).area,y.difference(x.buffer(.05)).area
        if d1+d2>.4: rows.append((n,round(x.area,1),round(y.area,1),'软件多',round(d1,2),'软件少',round(d2,2)))
    if rows: print('  层',L,sorted(rows,key=lambda r:-r[4]-r[6])[:6])
