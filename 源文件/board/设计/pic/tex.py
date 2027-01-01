"""把打板文件画成贴图：正面、背面（透明底）。tex.py <gerber目录> <输出文件夹> [每毫米像素]"""
import sys,os; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[H,H+'/lib',H+'/lib']
import gerb, panel as PNL
from shapely.geometry import Point
from shapely.ops import unary_union
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.path import Path; from matplotlib.patches import PathPatch
from concurrent.futures import ProcessPoolExecutor
def pp(ax,g,**k):
    v=[];c=[]
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon': continue
        for r in [q.exterior,*q.interiors]: z=list(r.coords); v+=z; c+=[Path.MOVETO]+[Path.LINETO]*(len(z)-2)+[Path.CLOSEPOLY]
    if v: ax.add_patch(PathPatch(Path(v,c),lw=0,**k))
def run(a):
    d,out,back,sc=a; f=lambda n: gerb.parse(open(f'{d}/{n}').read())[0]; s='Bottom' if back else 'Top'; e='B' if back else 'T'
    cu=f(gerb.CU[4 if back else 1]); mk=f(f'Gerber_{s}SolderMaskLayer.G{e}S'); sk=f(f'Gerber_{s}SilkscreenLayer.G{e}O')
    ho=unary_union([Point(h[0],h[1]).buffer(h[2]/2) for n in('Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL') for h in gerb.drill(open(f'{d}/{n}').read()) if h[2]>.35]); B=PNL.PANEL.difference(ho)
    fg,ax=plt.subplots(figsize=(PNL.W*sc/100,PNL.HH*sc/100),dpi=100); fg.patch.set_alpha(0); ax.set_position([0,0,1,1]); ax.axis('off')
    pp(ax,B,fc='#0b4a31'); pp(ax,cu.intersection(B),fc='#12633f'); pp(ax,mk.intersection(B),fc='#b9ab7c' if 0 else '#0b4a31'); pp(ax,mk.intersection(cu).intersection(B),fc='#dcb867'); pp(ax,sk.intersection(B),fc='#f7f8f6')
    ax.set_xlim(*((PNL.W,0) if back else (0,PNL.W))); ax.set_ylim(0,PNL.HH); fg.savefig(out,dpi=100,transparent=True); plt.close(fg); return out
if __name__=='__main__':
    d,o=sys.argv[1:3]; sc=float(sys.argv[3]) if len(sys.argv)>3 else 24
    with ProcessPoolExecutor(2) as ex: print(list(ex.map(run,[(d,o+'/front.png',0,sc),(d,o+'/back.png',1,sc)])))
