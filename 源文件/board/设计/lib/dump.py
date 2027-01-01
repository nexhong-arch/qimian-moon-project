"""把一块板的元件和网络存成 json，给电路图、拼板、清单用"""
from bd import *
json.dump(dict(board=os.path.basename(BD),gnd=GNDNET,parts=[dict(ref=p.ref,key=p.key,x=round(p.x,4),y=round(p.y,4),rot=round(p.rot,3),label=p.label,nets=p.nets) for p in PARTS],outline=[[round(a,4),round(b,4)] for a,b in BASE.exterior.coords],screw=SCREW,hole=HOLE,head=HEAD),open(BD+'/parts_out.json','w'),ensure_ascii=False)
