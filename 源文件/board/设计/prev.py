"""拼板预览：直接画 Gerber。prev.py <gerber目录> <输出png> [x0 y0 x1 y1] [b=背面]"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/lib',H+'/lib']
import gerb, panel as PNL
from shapely.geometry import box,Point
from shapely.ops import unary_union
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.path import Path; from matplotlib.patches import PathPatch
def pp(ax,g,**k):
    v=[];c=[]
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon': continue
        for r in [q.exterior,*q.interiors]: z=list(r.coords); v+=z; c+=[Path.MOVETO]+[Path.LINETO]*(len(z)-2)+[Path.CLOSEPOLY]
    if v: ax.add_patch(PathPatch(Path(v,c),**k))
def run(d,out,win=None,back=False,scale=10):
    f=lambda n: gerb.parse(open(f'{d}/{n}').read())[0]
    s='Bottom' if back else 'Top'; e='B' if back else 'T'; cu=f(gerb.CU[4 if back else 1]); mk=f(f'Gerber_{s}SolderMaskLayer.G{e}S'); sk=f(f'Gerber_{s}SilkscreenLayer.G{e}O') if os.path.exists(f'{d}/Gerber_{s}SilkscreenLayer.G{e}O') else None
    dr={k:gerb.drill(open(f'{d}/{n}').read()) for k,n in dict(pth='Drill_PTH_Through.DRL',npth='Drill_NPTH_Through.DRL').items()}; ho=unary_union([Point(h[0],h[1]).buffer(h[2]/2) for v in dr.values() for h in v])
    x0,y0,x1,y1=win or (-1,-1,PNL.W+1,PNL.HH+1); w=box(x0,y0,x1,y1); B=PNL.PANEL.difference(ho); C=lambda g:g.intersection(w)
    fg,ax=plt.subplots(figsize=((x1-x0)*scale/100,(y1-y0)*scale/100),dpi=100); ax.set_position([0,0,1,1]); ax.set_facecolor('#e9e9ec')
    pp(ax,C(B),fc='#0d4a33',ec='none'); pp(ax,C(cu.intersection(B)),fc='#17664a',ec='none'); pp(ax,C(mk.intersection(B)),fc='#0d4a33',ec='none'); pp(ax,C(mk.intersection(cu).intersection(B)),fc='#d9b45a',ec='none'); sk is not None and pp(ax,C(sk),fc='#fff',ec='none')
    ax.set_xlim(*((x1,x0) if back else (x0,x1))); ax.set_ylim(y0,y1); ax.set_aspect('equal'); ax.axis('off'); fg.savefig(out,dpi=100); plt.close(fg)
if __name__=='__main__':
    a=[x for x in sys.argv[3:] if x!='b']; run(sys.argv[1],sys.argv[2],tuple(map(float,a[:4])) if len(a)>=4 else None,'b' in sys.argv,float(a[4]) if len(a)>4 else 10)
