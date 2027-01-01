"""铜皮：每层的大块铜（各板的 cu.py 手工定形状）。模拟嘉立创 EDA 的铺铜：优先级高的先占，其余让开。"""
from bd import *
CLR=.2; EDGE=.3; VIA=(.3,.6)
POURS=[]                                                                          # (层, 网络, 多边形, 优先级 小的先)
VIAS=[]                                                                           # (网络, x, y[, 外径])
def P(L,net,poly,pr=1): POURS.append((L,net,(poly if hasattr(poly,'geom_type') else Polygon(poly)).buffer(0),pr))
def bx(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def gr(xs,ys): return [(x,y) for x in xs for y in ys]
def V(net,*q,d=None): VIAS.extend((net,x,y) if d is None else (net,x,y,d) for x,y in q)
def seg(L,net,pts,w,pr=1): P(L,net,LineString(pts).buffer(w/2,cap_style=1,join_style=1,quad_segs=6),pr)                                                      # 粗线也当铜皮画
# 封装自带的散热孔
FPVIA=[]
_R=json.load(open(ROOT+'/board/fpsrc.json'))
for p in PARTS:
    for ln in _R.get(p.key,'').split('\n'):
        if '||' in ln and '"type":"VIA"' in ln.split('||')[0]:
            b=json.loads(ln.split('||',1)[1].rstrip().rstrip('|')); q=p.tf(Point(b['centerX']*K,b['centerY']*K)); g=[n for n,net,g,_ in p.pads() if g.contains(q)]; FPVIA.append((p.nets[g[0]],round(q.x,4),round(q.y,4),round(b['viaDiameter']*K,3)))
_s=importlib.util.spec_from_file_location('cu',BD+'/cu.py'); CU=importlib.util.module_from_spec(_s)
CU.__dict__.update({k:v for k,v in globals().items() if k[0]!='_' and k not in('CU',)}); _s.loader.exec_module(CU)
for L in(1,2,3,4): P(L,GNDNET,list(BASE.buffer(.5).exterior.coords),9)            # 每层剩下的地方都铺地；第二层整片地
VIAS+=FPVIA
SOFT=set(getattr(CU,'SOFT',()))|{(L,GNDNET) for L in(1,3,4)}                      # 信号线可以切开的大铜皮
# ================================================ 模拟铺铜
def emulate(tracks=(),vias=None,clr=CLR,layers=(1,2,3,4)):
    """返回 {层: {网络: 铜(含焊盘/线/孔)}}。tracks: (层,网络,线串,宽)；vias: (网络,x,y[,外径])"""
    vias=VIAS if vias is None else vias; base={L:{} for L in layers}
    def add(L,n,g):
        if L in base: base[L].setdefault(n,[]).append(g)
    for p in PARTS:
        for n,net,g,q in p.pads():
            net=net or f'~{p.ref}.{n}'
            for L in((1,2,3,4) if q['hole'] else (1,)): add(L,net,g)
    for L,n,ln,w in tracks: add(L,n,ln.buffer(w/2,quad_segs=4))
    for v in vias:
        for L in layers: add(L,v[0],Point(v[1],v[2]).buffer((v[3] if len(v)>3 else VIA[1])/2,quad_segs=6))
    base={L:{n:unary_union(g) for n,g in d.items()} for L,d in base.items()}; inner=BOARD.buffer(-EDGE).difference(unary_union(NOCU)) if NOCU else BOARD.buffer(-EDGE); out={}
    for L in layers:
        done={}
        for _,net,poly,pr in sorted((x for x in POURS if x[0]==L),key=lambda x:x[3]):
            keep=[g.buffer(clr,quad_segs=4) for n,g in base[L].items() if n!=net]+[g.buffer(clr,quad_segs=4) for n,g in done.items() if n!=net]
            a=poly.intersection(inner).difference(unary_union(keep)); a=a.buffer(-.1,quad_segs=4).buffer(.1,quad_segs=4)
            done[net]=unary_union([done[net],a]) if net in done else a
        res={}
        for n in set(done)|set(base[L]):
            g=unary_union([x for x in(done.get(n),base[L].get(n)) if x is not None])
            if n in base[L]:                                                      # 去掉孤岛：没碰到自己焊盘/孔/线的铜
                gs=g.geoms if hasattr(g,'geoms') else [g]; g=unary_union([q for q in gs if q.intersects(base[L][n])])
            elif n in done: g=Polygon()
            res[n]=g
        out[L]=res
    return out,base
def show(fn,L,cu,win=None,scale=14,parts=True,lines=()):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from view import geom_patch,COL
    x0,y0,x1,y1=win or [a+b for a,b in zip(BASE.bounds,(-.5,-.5,.5,.5))]; f,ax=plt.subplots(figsize=((x1-x0)*scale/100,(y1-y0)*scale/100),dpi=100); ax.set_position([0,0,1,1])
    for q in geom_patch(BOARD,fc='#0f1d33',ec='#6f8fbf',lw=1): ax.add_patch(q)
    for n,g in sorted(cu[L].items(),key=lambda t:t[0]!=GNDNET):
        for q in geom_patch(g,fc='#34445c' if n==GNDNET else COL.get(n,'#38c793' if n[0]!='~' else '#55606f'),ec='none',alpha=.9): ax.add_patch(q)
    if parts:
        for p in PARTS:
            for q in geom_patch(p.body(),fc='none',ec='#ffffff55',lw=.5): ax.add_patch(q)
            if L==1: ax.text(p.x,p.y,p.ref,fontsize=6*max(1,scale/24),color='#fff',ha='center',va='center',clip_on=True)
    for v in VIAS: ax.add_patch(plt.Circle((v[1],v[2]),.15,fc='#000'))
    for t in range(int(x0)//10*10,int(x1)+1,10): ax.text(t,y0+.2,str(t),color='#9ab',fontsize=7)
    for t in range(int(y0)//10*10,int(y1)+1,10): ax.text(x0+.1,t,str(t),color='#9ab',fontsize=7)
    ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.set_aspect('equal'); ax.axis('off'); f.savefig(fn,facecolor='#0a1220'); plt.close(f)
if __name__=='__main__':
    import time; t=time.time(); cu,_=emulate(); print('模拟用时',round(time.time()-t,1)); sc=float(os.environ.get('SC','12'))
    for L in(1,3,4): show(f'{BD}/c{L}.png',L,cu,scale=sc)
