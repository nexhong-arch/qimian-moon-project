"""渲染用的附加网格：单层透光面、中框光边、屏幕贴片"""
import numpy as np, trimesh, math, json
import moon_cad as M
from pathlib import Path
def moon_profile(R,T,n,m=200,off=0.0):
    t=np.linspace(-np.pi/2,np.pi/2,m); r=(R-off)*np.cos(t)**(2/n); z=np.sign(np.sin(t))*(T/2-off)*np.abs(np.sin(t))**(2/n); r[0]=r[-1]=0
    return np.c_[r,z]
def surf_moon(R,T,n,side,cut=0.0,seg=300,m=140):
    """open surface (single skin) of one side, for thin translucent shading"""
    p=moon_profile(R,T,n,m=2*m); p=p[p[:,1]>=cut-1e-9] if side>0 else p[p[:,1]<=-cut+1e-9]
    a=np.linspace(0,2*np.pi,seg,endpoint=False); V=np.array([[r*np.cos(b),-z,r*np.sin(b)] for r,z in p for b in a]); F=[]
    k=len(p)
    for i in range(k-1):
        for j in range(seg):
            j2=(j+1)%seg; F+= [[i*seg+j,i*seg+j2,(i+1)*seg+j2],[i*seg+j,(i+1)*seg+j2,(i+1)*seg+j]]
    return trimesh.Trimesh(V,F,process=True)
O=Path('vis'); O.mkdir(exist_ok=True); P=M.P
T=trimesh.transformations.rotation_matrix(math.radians(P['tilt']),[1,0,0]); T[2,3]=P['zc']
def put(m,n,z=M.Z_EDGE): m.apply_transform(T); trimesh.intersections.slice_mesh_plane(m,[0,0,1],[0,0,z]).export(O/f'{n}.ply')
put(surf_moon(P['R'],P['T'],P['n'],+1,cut=1.25,seg=420,m=200),'lit_skin')
a=np.linspace(0,2*np.pi,420,endpoint=False); V=[];F=[]
for y in(-1.17,-0.03):
    for q in a: V.append([(P['R']+0.012)*np.cos(q),y,(P['R']+0.012)*np.sin(q)])
n=len(a)
for j in range(n): k=(j+1)%n; F+=[[j,k,n+k],[j,n+k,n+j]]
put(trimesh.Trimesh(V,F,process=False),'rim_glow',M.Z_EDGE)
V=[];F=[];i=0
for zr in M.LED_ROWS:
    w=min(50.0,math.sqrt(55.5**2-(abs(zr)+4.75)**2)); xs=np.arange(-w+5,w-4,16.6); xs=xs-xs.mean()
    for x in xs:
        V+=[[x+dx,-3.45,zr+dz] for dx,dz in((-1.4,-1.7),(1.4,-1.7),(1.4,1.7),(-1.4,1.7))]; F+=[[4*i,4*i+1,4*i+2],[4*i,4*i+2,4*i+3]]; i+=1
m=trimesh.Trimesh(V,F,process=False); m.apply_transform(T); m.export(O/'led.ply'); print('灯珠数',i)
# 屏幕贴片：沿碗外壁，带 UV，存成 json 给 Blender
w,h=25.4,8.4; zs=np.linspace(P['oled_z']-h/2,P['oled_z']+h/2,12); xs=np.linspace(-w/2,w/2,40); vs=[];uv=[];fs=[]
for z in zs:
    r=float(M.bowl_r(z))+0.03
    for x in xs: vs.append([x,-math.sqrt(r*r-x*x),z]); uv.append([(x+w/2)/w,(z-zs[0])/h])
m0=len(xs)
for r in range(len(zs)-1):
    for c in range(m0-1): fs.append([r*m0+c,r*m0+c+1,(r+1)*m0+c+1,(r+1)*m0+c])
json.dump(dict(v=np.round(np.array(vs),4).tolist(),uv=np.round(np.array(uv),5).tolist(),f=fs),open(O/'oled.json','w'))
