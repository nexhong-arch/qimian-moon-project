"""整板网格 → 渲染用的小数据。板身换成按打板外形画的（软件导出的三维不画四块板之间的缝），补上没有三维模型的排线座。pack3d.py <入.npz> <gerber目录> <出.js>"""
import sys,os,base64,json,math,numpy as np; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[H,H+'/lib',H+'/lib']; os.environ['BD']=H+'/main'
import gerb, panel as PNL, trimesh, bd
from shapely.geometry import Point
from shapely.ops import unary_union
d=np.load(sys.argv[1]); p=d['p'].astype(float);c=(d['c']*255).round().astype(int); g=sys.argv[2]
k=(c[::3]==178).all(1)&(p[:,2].reshape(-1,3).max(1)<1.75); keep=np.repeat(~k,3); p,c=p[keep],c[keep]; print('去掉原来的板身三角形',int(k.sum())); P=[p];C=[c]
def add(m,col): t=m.triangles.reshape(-1,3); P.append(t); C.append(np.tile([int(col[i:i+2],16) for i in(1,3,5)],(len(t),1)))
ho=unary_union([Point(h[0],h[1]).buffer(h[2]/2,quad_segs=16) for n in('Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL') for h in gerb.drill(open(f'{g}/{n}').read()) if h[2]>.35])
body=PNL.PANEL.difference(ho).simplify(.005); add(trimesh.creation.extrude_polygon(body,1.69),'#b2b2b2'); print('板身',round(body.area),'mm²，内缝和孔',len(body.interiors))
for b in PNL.PL:
    for q in PNL.O[b]['parts']:
        if q['key']!='J_FFC': continue
        X,Y=PNL.T(b,q['x'],q['y']); r=math.radians(PNL.rot(b,q['rot']))
        for (x0,y0,x1,y1,z0,z1),col in(((-5.45,-2.0,5.45,2.3,0,2.0),'#fffffe'),((-5.2,-3.45,5.2,-2.0,.5,1.9),'#121212'),((-3,1.7,3,2.7,0,.35),'#b1b1b1')):
            m=trimesh.creation.box((x1-x0,y1-y0,z1-z0)); m.apply_translation(((x0+x1)/2,(y0+y1)/2,1.69+(z0+z1)/2)); m.apply_transform(trimesh.transformations.rotation_matrix(r,[0,0,1])); m.apply_translation((X,Y,0)); add(m,col)
p=np.concatenate(P);c=np.concatenate(C); U,ix=np.unique(c,axis=0,return_inverse=True); ix=ix.reshape(-1)[::3]; b=lambda a: base64.b64encode(a.tobytes()).decode()
open(sys.argv[3],'w').write('const MESH='+json.dumps(dict(p=b(np.round(p*100).astype('<i2')),c=b(ix.astype('u1')),pal=['#%02x%02x%02x'%tuple(u) for u in U]))+';'); print('三角形',len(ix))
