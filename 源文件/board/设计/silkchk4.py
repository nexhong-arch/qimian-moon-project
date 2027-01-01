"""丝印核对：印字压没压开窗（会印不上）、有没有伸出板子。元件自己的外框线单独算：库里的封装就那样画，工厂会自动削掉压在焊盘上的部分"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/lib']; os.environ['BD']=H+'/main'; import gerb,bd,panel as PNL
from shapely.ops import unary_union
from shapely.geometry import Point
d=sys.argv[1]; dr=gerb.load(d)[1]; ho=unary_union([Point(h[0],h[1]).buffer(h[2]/2) for k in('pth','npth') for h in dr[k] if h[2]>.5])
own=unary_union([PNL.TG(b,bd.Part(q['ref'],q['key'],q['nets'],q['x'],q['y'],q['rot']).body()).buffer(.8) for b in PNL.PL for q in PNL.O[b]['parts'] if q['key']!=bd.TP])
at=lambda g,m: [(round(z.centroid.x,1),round(z.centroid.y,1),round(z.area,3)) for z in (g.geoms if hasattr(g,'geoms') else [g]) if z.area>m][:8]
for n,s,m in (('正面','Gerber_TopSilkscreenLayer.GTO','Gerber_TopSolderMaskLayer.GTS'),('背面','Gerber_BottomSilkscreenLayer.GBO','Gerber_BottomSolderMaskLayer.GBS')):
    g=gerb.parse(open(f'{d}/{s}').read())[0]; k=gerb.parse(open(f'{d}/{m}').read())[0]; o=g.intersection(k); u=g.difference(PNL.PANEL); a,b=o.difference(own),u.difference(own)
    print(n,'印字压到开窗',round(a.area,3),at(a,.001),'印字压到大孔',round(g.intersection(ho).difference(own).area,3),'印字出板',round(b.area,2),at(b,.02),f'（元件外框线：压到开窗 {o.area-a.area:.2f}、伸出板 {u.area-b.area:.1f}，不影响）')
