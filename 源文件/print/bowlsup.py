"""碗和水面外圈的支撑在哪、顶在哪个面上"""
import sys; sys.path.insert(0,'../build')
import re,json,numpy as np,trimesh,moon_cad as M
L=json.load(open('layout-PETG.json'))
def pts(p):
    z=x=y=0.0;f='';o=[]
    for l in open(f'check-PETG/plate_{p}.gcode',errors='ignore'):
        if l.startswith('; FEATURE:'): f=l[11:].strip()
        elif l.startswith('; Z_HEIGHT:'): z=float(l[12:])
        elif l[:3] in('G1 ','G2 ','G3 '):
            mx=re.search(r'X(-?[\d.]+)',l); my=re.search(r'Y(-?[\d.]+)',l); me=re.search(r'E(-?[\d.]+)',l); nx=float(mx[1]) if mx else x; ny=float(my[1]) if my else y
            if f.startswith('Support') and me and float(me[1])>0 and (mx or my):
                n=max(1,int(np.hypot(nx-x,ny-y)/0.5)); o+=[(x+(nx-x)*k/n,y+(ny-y)*k/n,z,1 if 'interface' in f else 0) for k in range(1,n+1)]
            x,y=nx,ny
    return np.array(o)
def groups(q,d=2.5):                                                    # 平面上按格子连通分堆
    g=np.floor(q[:,:2]/d).astype(int); cells={tuple(c) for c in g}; lab={}; n=0
    for c in cells:
        if c in lab: continue
        st=[c]; lab[c]=n
        while st:
            a=st.pop()
            for dx in(-1,0,1):
                for dy in(-1,0,1):
                    b=(a[0]+dx,a[1]+dy)
                    if b in cells and b not in lab: lab[b]=n; st.append(b)
        n+=1
    return np.array([lab[tuple(c)] for c in g]),n
for p,part in((2,'bowl'),(3,'ring')):
    a=[q for q in L['objects'] if q['plate']==p and q['file'][3:-4]==M.NAMES[part].replace(' ','').replace('（外壳）','')][0]; q=pts(p); m=trimesh.load_mesh(f'../build/parts/{part}.ply'); b=m.bounds; w=q.copy(); w[:,0]+=b[:,0].mean()-a['x']; w[:,1]+=b[:,1].mean()-a['y']; w[:,2]+=b[0,2]
    lab,n=groups(w); print(M.NAMES[part],'支撑堆数',n)
    for i in range(n):
        k=w[lab==i]; r=np.hypot(k[:,0],k[:,1]); ang=np.degrees(np.arctan2(k[:,1].mean(),k[:,0].mean())); out=r>(M.bowl_r(np.clip(k[:,2],5,42)) if part=='bowl' else 1e9)
        print(f'   方位 {ang:6.1f}°  x {k[:,0].min():.1f}~{k[:,0].max():.1f}  y {k[:,1].min():.1f}~{k[:,1].max():.1f}  z {k[:,2].min():.1f}~{k[:,2].max():.1f}  半径 {r.min():.1f}~{r.max():.1f}  在碗外面 {out.mean():.2f}  接触层 {int((k[:,3]==1).sum())} 点 z {k[k[:,3]==1][:,2].min() if (k[:,3]==1).any() else 0:.1f}~{k[k[:,3]==1][:,2].max() if (k[:,3]==1).any() else 0:.1f}')
