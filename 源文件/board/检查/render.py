"""从 Gerber 渲染：render(d, 图名, 窗口(mm), 每毫米像素, 看哪面, 铜层透不透)。
首页图：python render.py <解开的打板文件夹> 首页 <存成.jpg>，1200×800，放到 view/首页图/board.jpg"""
import sys,os; import gerb; sys.path.insert(0,'board')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.path import Path; from matplotlib.patches import PathPatch
import numpy as np
from shapely.geometry import Point,LineString
from shapely.ops import unary_union
from bd import BOARD,BASE
def patch(g,**k):
    o=[]
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon' or q.is_empty: continue
        v=[];c=[]
        for r in [q.exterior,*q.interiors]: p=np.asarray(r.coords); v.append(p); c+= [Path.MOVETO]+[Path.LINETO]*(len(p)-2)+[Path.CLOSEPOLY]
        o.append(PathPatch(Path(np.vstack(v),c),**k))
    return o
_C={}
def lay(d,f):
    k=(d,f)
    if k not in _C: p=f'{d}/{f}'; _C[k]=gerb.parse(open(p).read())[0] if os.path.exists(p) else None
    return _C[k]
SIDE={'top':('Gerber_TopLayer.GTL','Gerber_TopSolderMaskLayer.GTS','Gerber_TopSilkscreenLayer.GTO'),'bot':('Gerber_BottomLayer.GBL','Gerber_BottomSolderMaskLayer.GBS','Gerber_BottomSilkscreenLayer.GBO')}
def render(d,fn,win=None,ppm=12,side='top',real=True,extra=None,bg='#e9edf2'):
    cu,ms,sk=[lay(d,f) for f in SIDE[side]]; dr=gerb.load(d)[1]; x0,y0,x1,y1=win or (BASE.bounds[0]-1,BASE.bounds[1]-1,BASE.bounds[2]+1,BASE.bounds[3]+1)
    f,ax=plt.subplots(figsize=((x1-x0)*ppm/100,(y1-y0)*ppm/100),dpi=100); ax.set_position([0,0,1,1])
    hol=unary_union([Point(h[0],h[1]).buffer(h[2]/2) for k in('pth','npth') for h in dr[k]])
    for q in patch(BOARD,fc='#0e2f55',ec='none'): ax.add_patch(q)
    if cu is not None:
        for q in patch(cu.intersection(BOARD),fc='#17477d',ec='none'): ax.add_patch(q)
        if ms is not None:
            for q in patch(ms.intersection(BOARD),fc='#c9b27a',ec='none'): ax.add_patch(q)
            for q in patch(cu.intersection(ms).intersection(BOARD),fc='#e7c65a',ec='none'): ax.add_patch(q)
    if sk is not None:
        g=sk.intersection(BOARD); g=g.difference(ms) if ms is not None and real else g
        for q in patch(g,fc='#ffffff',ec='none'): ax.add_patch(q)
    for q in patch(hol.intersection(BASE),fc=bg,ec='none'): ax.add_patch(q)
    if extra: extra(ax)
    ax.set_xlim((x0,x1) if side=='top' else (x1,x0)); ax.set_ylim(y0,y1); ax.set_aspect('equal'); ax.axis('off'); f.savefig(fn,facecolor=bg); plt.close(f)
if __name__=='__main__':
    d=sys.argv[1]
    if sys.argv[2]=='首页':
        from PIL import Image; a,b,c,e=BASE.bounds; w=(c-a)*1.12; h=w/1.5; x,y=(a+c)/2,(b+e)/2; render(d,sys.argv[3]+'.png',(x-w/2,y-h/2,x+w/2,y+h/2),2400/w,bg='#f3eee8'); Image.open(sys.argv[3]+'.png').convert('RGB').resize((1200,800),Image.LANCZOS).save(sys.argv[3],quality=88); os.remove(sys.argv[3]+'.png'); sys.exit()
    for a in sys.argv[2:]:
        n,w=a.split('='); s='bot' if n.startswith('b') else 'top'; w=w.split(','); render(d,f'r_{n}.png',None if w[0]=='all' else [float(v) for v in w[:4]],float(w[-1]) if len(w)!=1 else 12,s)
