"""出图 + 查摆放：出板、重叠、螺钉头、限高区"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from bd import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.path import Path; from matplotlib.patches import PathPatch
matplotlib.rcParams['font.sans-serif']=['PingFang SC','Heiti SC','Arial Unicode MS']
COL={'GND':'#8a8f98','GND_F':'#8a8f98','GND_I':'#8a8f98','GND_M':'#8a8f98','15V':'#e5484d','15V_IN':'#ff9aa0','VBUS':'#ff9aa0','15V_I':'#e5484d','5V':'#f5a524','C1P':'#c22a6b','C2P':'#8e4ec6','C3P':'#5b5bd6','C1_S':'#f39cc0','C2_S':'#cfa6ea','C3_S':'#a8a8f0','5V_MOON':'#e8b400','SW':'#00a3a3','3V3':'#e34fa0','VM':'#ff6d2d','OUT1':'#00b8d9','OUT2':'#36c5f0','OUT3':'#7bdff2','SPK+':'#7bb32e','SPK-':'#a4d65e'}
def geom_patch(g,**k):
    if g.is_empty: return []
    gs=g.geoms if hasattr(g,'geoms') else [g]; out=[]
    for q in gs:
        if q.geom_type!='Polygon': continue
        vs=[];cs=[]
        for r in [q.exterior,*q.interiors]:
            c=np.array(r.coords)[:,:2]; vs+=list(c); cs+=[Path.MOVETO]+[Path.LINETO]*(len(c)-2)+[Path.CLOSEPOLY]
        out.append(PathPatch(Path(vs,cs),**k))
    return out
OVER={'U_ESP','J_USBC'}                                                          # 允许伸出板边的零件
def check(gap=.2):
    bad=[]; safe=BOARD.buffer(-.29); heads=[Point(s).buffer(HEAD) for s in SCREW]; env=[p.env() for p in PARTS]
    for p,e in zip(PARTS,env):
        for n,net,g,q in p.pads():
            if not safe.contains(g): bad.append(f'{p.ref}.{n} 离边不够 {g.distance(BOARD.boundary):.2f}')
        b=p.body()
        if p.key not in OVER and not BOARD.buffer(.02).contains(b): bad.append(f'{p.ref} 本体出板 {b.difference(BOARD).area:.2f}mm²')
        for h in heads:
            if e.intersects(h): bad.append(f'{p.ref} 压到螺钉头 {e.intersection(h).area:.2f}')
        if p.key[:2]=='J_' and p.key not in('J_FFC','J_USBC'):
            for z in LOW:
                if e.intersects(z): bad.append(f'{p.ref} 插座在限高区 {e.intersection(z).area:.1f}')
    for i in range(len(PARTS)):
        for j in range(i):
            a,b=env[i],env[j]; d=a.distance(b)
            if d<gap: bad.append(f'{PARTS[i].ref}-{PARTS[j].ref} 间距 {d:.2f}'+(f' 重叠 {a.intersection(b).area:.2f}' if d==0 else ''))
    return bad
def draw(fn,win=None,scale=14,labels=True,extra=None,nets=False):
    x0,y0,x1,y1=win or [a+b for a,b in zip(BASE.bounds,(-1,-1,1,1))]; f,ax=plt.subplots(figsize=((x1-x0)*scale/100,(y1-y0)*scale/100),dpi=100); ax.set_position([0,0,1,1])
    for q in geom_patch(BOARD,fc='#10233f',ec='#5b7fb0',lw=1): ax.add_patch(q)
    for z in LOW:
        for q in geom_patch(z.intersection(BASE),fc='none',ec='#ffcc0066',lw=1,ls=':'): ax.add_patch(q)
    for s in SCREW: ax.add_patch(plt.Circle(s,HEAD,fc='none',ec='#ffffff55',ls='--',lw=.8))
    if extra: extra(ax)
    for p in PARTS:
        for q in geom_patch(p.body(),fc='#ffffff12',ec='#ffffffaa',lw=.7): ax.add_patch(q)
        for n,net,g,q in p.pads():
            for z in geom_patch(g,fc=COL.get(net,'#38c793' if net else '#30435f'),ec='none',alpha=.95): ax.add_patch(z)
            if q['hole']: ax.add_patch(plt.Circle((g.centroid.x,g.centroid.y),q['hole']/2,fc='#0b1626',ec='none'))
            if nets: ax.text(g.centroid.x,g.centroid.y,f'{n}\n{net or "-"}',fontsize=4.2*scale/30,ha='center',va='center',color='#fff' if net and COL.get(net,'')[:2] in('#8','#5','#c') else '#111',clip_on=True)
        if labels: ax.text(p.x,p.y,p.ref,fontsize=6.2*max(1,scale/20),color='#fff',ha='center',va='center',weight='bold',clip_on=True)
    for t in range(int(x0)//10*10,int(x1)+1,10): ax.plot([t,t],[y0,y1],color='#ffffff18',lw=.5); ax.text(t,y0+.2,str(t),color='#89a',fontsize=7)
    for t in range(int(y0)//10*10,int(y1)+1,10): ax.plot([x0,x1],[t,t],color='#ffffff18',lw=.5); ax.text(x0+.1,t,str(t),color='#89a',fontsize=7)
    ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.set_aspect('equal'); ax.axis('off'); f.savefig(fn,facecolor='#0a1220'); plt.close(f)
if __name__=='__main__':
    b=check(); a=sum(p.env().intersection(BASE).area for p in PARTS); print(len(PARTS),'个元件；板子',round(BOARD.area),'mm²；零件占',round(a),f'mm²（{a/BOARD.area*100:.0f}%）；问题',len(b)); print('\n'.join(b[:60]))
    sc=float(os.environ.get('SC','14')); w=os.environ.get('WIN'); draw(BD+'/v_all.png',win=[float(q) for q in w.split(',')] if w else None,scale=sc,nets='NETS' in os.environ)
