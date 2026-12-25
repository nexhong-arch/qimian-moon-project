import sys; sys.path.insert(0,'../build')
import re,json,math,numpy as np, trimesh, moon_cad as M
L=json.load(open('layout-PLA.json')); P=M.P
def pts(p):
    z=x=y=0.0;f='';o=[]
    for l in open(f'check-PLA/plate_{p}.gcode',errors='ignore'):
        if l.startswith('; FEATURE:'): f=l[11:].strip()
        elif l.startswith('; Z_HEIGHT:'): z=float(l[12:])
        elif l[:3] in('G1 ','G2 ','G3 '):
            mx=re.search(r'X(-?[\d.]+)',l); my=re.search(r'Y(-?[\d.]+)',l); me=re.search(r'E(-?[\d.]+)',l); nx=float(mx[1]) if mx else x; ny=float(my[1]) if my else y
            if f.startswith('Support') and me and float(me[1])>0 and (mx or my): o.append((nx,ny,z,1 if 'interface' in f else 0))
            x,y=nx,ny
    return np.array(o)
for p,part in((2,'lit'),(3,'dark')):
    a=[q for q in L['objects'] if q['plate']==p and M.NAMES[part] in q['name']][0]; m=trimesh.load_mesh(f'../build/parts/{part}.ply'); b=m.bounds; q=pts(p); w=q[:,:3]-[a['x'],a['y'],0]+[b[:,0].mean(),b[:,1].mean(),b[0,2]]
    k=(np.abs(w[:,0]-b[:,0].mean())<(b[1,0]-b[0,0])/2+10)&(np.abs(w[:,1]-b[:,1].mean())<(b[1,1]-b[0,1])/2+30); w=w[k]; t=math.radians(P['tilt']); d=w-[0,0,P['zc']]; y=d[:,1]*math.cos(t)+d[:,2]*math.sin(t); z=-d[:,1]*math.sin(t)+d[:,2]*math.cos(t); h=np.hypot(d[:,0],z)
    lev=(h/P['R'])**P['n']+(np.abs(y)/(P['T']/2))**P['n']; out=lev>1.0; side=(y>0) if part=='dark' else (y<-1.2)
    print(M.NAMES[part],'支撑点',len(w),' 落在整颗月亮外面',int(out.sum()),' 其中在本件外表面一侧',int((out&side).sum()), '' if not (out&side).any() else f'高度 {w[out&side][:,2].min()-b[0,2]:.1f}~{w[out&side][:,2].max()-b[0,2]:.1f}', ' 在分缝另一侧(敞口侧)',int((~side).sum()))
