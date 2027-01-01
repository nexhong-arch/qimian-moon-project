"""看布线结果：BD=板子 python seer.py [x0,y0,x1,y1] [比例] → z_L1.png z_L4.png（或 z.png 拼图）"""
import sys,json
from copper import *
from finish import final
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from view import geom_patch,COL
def pic(fn,L,win=None,sc=14,names=True):
    tr,vi,f_=final(); cu,base=emulate(tr,vi); x0,y0,x1,y1=win or [a+b for a,b in zip(BASE.bounds,(-.5,-.5,.5,.5))]; f,ax=plt.subplots(figsize=((x1-x0)*sc/100,(y1-y0)*sc/100),dpi=100); ax.set_position([0,0,1,1]); allt=plt.get_cmap('tab20').colors; sig=sorted({s[0] for s in f_['seg']}); C_={n:allt[i%20] for i,n in enumerate(sig)}
    for q in geom_patch(BOARD,fc='#0f1d33',ec='#6f8fbf',lw=1): ax.add_patch(q)
    for n,g in sorted(cu[L].items(),key=lambda t:t[0]!=GNDNET):
        for q in geom_patch(g,fc='#2b394e' if n==GNDNET else COL.get(n,'#4a5a70'),ec='none',alpha=.6): ax.add_patch(q)
    for p in PARTS:
        if L==1:
            for n,net,g,q in p.pads():
                for z in geom_patch(g,fc='#ffffff30',ec='#ffffffaa',lw=.4): ax.add_patch(z)
                c=g.centroid
                if names and x0<c.x<x1 and y0<c.y<y1 and sc>=24: ax.text(c.x,c.y,(net or '-'),fontsize=5,color='#fff',ha='center',va='center')
        else:
            for z in geom_patch(p.body(),fc='none',ec='#ffffff30',lw=.4): ax.add_patch(z)
        if x0<p.x<x1 and y0<p.y<y1: ax.text(p.x,p.y,p.ref,fontsize=6.5,color='#ffd84a',ha='center',va='center')
    big={}
    for k,n,l,a,b,w in f_['seg']:
        if l!=L: continue
        ax.plot([a[0],b[0]],[a[1],b[1]],color=C_[k] if k[0]!='地' else '#8fa3bd',lw=w*sc*.72,solid_capstyle='round')
        d=math.dist(a,b)
        if k[0]!='地' and d>big.get(k,(0,))[0] and x0<(a[0]+b[0])/2<x1 and y0<(a[1]+b[1])/2<y1: big[k]=(d,(a[0]+b[0])/2,(a[1]+b[1])/2)
    if names:
        for k,(d,x,y) in big.items(): ax.text(x,y,k,fontsize=6,color='#fff',ha='center',va='center')
    for v in vi: ax.add_patch(plt.Circle((v[1],v[2]),(v[3] if len(v)>3 else .6)/2,fc='#ff5566' if v[0]!=GNDNET else '#8fa3bd',ec='#000',lw=.3)); ax.add_patch(plt.Circle((v[1],v[2]),.15,fc='#000'))
    ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.set_aspect('equal'); ax.axis('off'); f.savefig(fn,facecolor='#0a1220'); plt.close(f)
if __name__=='__main__':
    win=[float(q) for q in sys.argv[1].split(',')] if len(sys.argv)>1 and sys.argv[1]!='-' else None; sc=float(sys.argv[2]) if len(sys.argv)>2 else 14
    from PIL import Image
    for L in(1,4): pic(f'{BD}/z{L}.png',L,win,sc)
    a=[Image.open(f'{BD}/z{L}.png') for L in(1,4)]; c=Image.new('RGB',(sum(i.width for i in a),a[0].height)); x=0
    for i in a: c.paste(i,(x,0)); x+=i.width
    c.save(f'{BD}/z.png'); print(c.size)
