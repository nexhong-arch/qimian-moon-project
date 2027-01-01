"""沿板边每 1 mm 看一眼：邮票孔要占的 0.65 mm 深、4.6 mm 宽一条里有没有焊盘/线/孔，最近的零件多远"""
from chk import *; from finish import final
tr,vi,_=final(); IT=[(f'{p.ref}.{n}',g) for p in PARTS for n,m,g,q in p.pads()]+[('线'+n,l.buffer(w/2)) for L,n,l,w in tr]+[('孔'+v[0],Point(v[1],v[2]).buffer((v[3] if len(v)>3 else .6)/2)) for v in vi]; T=STRtree([g for _,g in IT]); BD_=[(p.ref,p.body()) for p in PARTS if p.key!=TP]
def edge(a,b,W=4.6,step=1.0):
    d=math.dist(a,b); u=((b[0]-a[0])/d,(b[1]-a[1])/d); out=[]
    for k in np.arange(W/2,d-W/2+1e-6,step):
        c=(a[0]+u[0]*k,a[1]+u[1]*k); z=LineString([(c[0]-u[0]*W/2,c[1]-u[1]*W/2),(c[0]+u[0]*W/2,c[1]+u[1]*W/2)]).buffer(.65,cap_style=2); hit=sorted({IT[i][0] for i in T.query(z,predicate='intersects')}); near=sorted((round(g.distance(z),1),r) for r,g in BD_)[:3]; out.append((round(c[0],1),round(c[1],1),hit[:4],near))
    return out
if __name__=='__main__':
    import ast
    for a in sys.argv[1:]:
        x=ast.literal_eval(a); print('边',x)
        for r in edge(*x): print('  ',r)
