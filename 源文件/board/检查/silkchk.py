"""丝印核对：离开窗多远、有没有出板边、文字条数"""
import sys,gerb
sys.path.insert(0,'board'); from bd import BOARD
from shapely.ops import unary_union
from shapely.geometry import Point
d=sys.argv[1]; dr=gerb.load(d)[1]; ho=unary_union([Point(h[0],h[1]).buffer(h[2]/2) for k in('pth','npth') for h in dr[k] if h[2]>.5])
for n,s,m in (('正面','Gerber_TopSilkscreenLayer.GTO','Gerber_TopSolderMaskLayer.GTS'),('背面','Gerber_BottomSilkscreenLayer.GBO','Gerber_BottomSolderMaskLayer.GBS')):
    g=gerb.parse(open(f'{d}/{s}').read())[0]; k=gerb.parse(open(f'{d}/{m}').read())[0]; q=[x for x in (g.geoms if hasattr(g,'geoms') else [g])]
    o=g.intersection(k); print(n,'块数',len(q),'压到开窗',round(o.area,3),[(round(z.representative_point().x,1),round(z.representative_point().y,1),round(z.area,3)) for z in (o.geoms if hasattr(o,'geoms') else [o]) if z.area>.001][:8],'离孔最近',round(g.distance(ho),2),'出板边',round(g.difference(BOARD).area,3),'离板边',round(g.intersection(BOARD).distance(BOARD.exterior),2))
