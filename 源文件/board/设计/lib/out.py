"""一块板的全部数据 → <板>/out.json：零件、线、孔、铺铜（先按板边和邮票孔裁好）、外形、螺丝孔"""
from chk import *
from finish import final
import copper as C
tr,vi,d=final(); inner=BASE.buffer(-.3).difference(unary_union(NOCU)) if NOCU else BASE.buffer(-.3); pours=[]
for i,(L,net,g,pr) in enumerate(C.POURS):
    q=g.intersection(inner)
    for k in polys(q):
        if k.area>.05: pours.append(dict(L=L,net=net,pr=pr,no=i,pts=[[round(a,4),round(b,4)] for a,b in k.simplify(.003).exterior.coords],hole=len(k.interiors)))
hit=[(k,n) for k,n,L,a,b,w in d['seg'] if any(z.intersects(LineString([a,b]).buffer(w/2+.25)) for z in NOCU)]+[p.ref+'.'+n for p in PARTS for n,_,g,_ in p.pads() if any(z.distance(g)<.25 for z in NOCU)]
json.dump(dict(board=os.path.basename(BD),gnd=GNDNET,parts=[dict(ref=p.ref,key=p.key,x=p.x,y=p.y,rot=p.rot,nets=p.nets,label=p.label) for p in PARTS],seg=[[n,L,a,b,w] for _,n,L,a,b,w in d['seg']],via=[v for v in d['via']],pours=pours,base=[list(c) for c in BASE.exterior.coords],screw=SCREW,hole=HOLE,head=HEAD),open(BD+'/out.json','w'),ensure_ascii=False)
print(os.path.basename(BD),'零件',len(PARTS),'线',len(d['seg']),'孔',len(d['via']),'铺铜',len(pours),'带洞的',sum(p['hole'] for p in pours),'离邮票孔太近的线/焊盘',hit)
