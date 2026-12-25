"""逐层检查：哪一层出现了下面没有东西托着的新小块；以及每层悬出最多多少"""
import sys, numpy as np, trimesh, shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
from overhang import oriented
def layers(m,h=0.16):
    zs=np.arange(0.1,m.bounds[1,2]-0.02,h); S=m.section_multiplane([0,0,0],[0,0,1],zs); out=[]
    for z,s in zip(zs,S): out.append((z,unary_union([p.buffer(0) for p in s.polygons_full]) if s is not None else Polygon()))
    return out
if __name__!="__main__": sys.argv=sys.argv[:1]
fail=0
for n in sys.argv[1:]:
    m=oriented(n); L=layers(m); bad=[]; prev=None
    for z,p in L:
        if prev is not None and not p.is_empty:
            for g in (p.geoms if hasattr(p,'geoms') else [p]):
                if g.area>0.05 and g.intersection(prev).area<0.02*min(g.area,1.0): c=g.centroid; bad.append((round(float(z),2),round(g.area,2),round(c.x,1),round(c.y,1)))
        prev=p
    print(f'{n:13s} {len(L):4d} 层  悬空起头的块: {len(bad)}',bad[:6],flush=True); fail|=bool(bad)
if __name__=="__main__": sys.exit(int(fail))
