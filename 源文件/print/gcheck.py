"""读 G-code：每盘时间/重量，支撑在哪、碰没碰到外表面"""
import re,json,zipfile,sys,numpy as np,xml.etree.ElementTree as E, trimesh, math
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
JOB=sys.argv[1]; L=json.load(open(f'layout-{JOB}.json')); CK=f'check-{JOB}'; RHO=1.27 if JOB=='PETG' else 1.24
def run(p):
    z=0.0;x=y=0.0;f='';obj='';S={};B={};rel=True
    for l in open(f'{CK}/plate_{p}.gcode',errors='ignore'):
        if l.startswith('; FEATURE:'): f=l[11:].strip()
        elif l.startswith('; Z_HEIGHT:'): z=float(l[12:])
        elif l.startswith('G1 ') or l.startswith('G2 ') or l.startswith('G3 '):
            mx=re.search(r'X(-?[\d.]+)',l); my=re.search(r'Y(-?[\d.]+)',l); me=re.search(r'E(-?[\d.]+)',l); nx=float(mx[1]) if mx else x; ny=float(my[1]) if my else y
            if me and float(me[1])>0 and (mx or my): e=float(me[1]); B.setdefault(f,[0,0,0]); B[f][0]+=e; B[f][2]=max(B[f][2],z); 
            if me and float(me[1])>0 and f.startswith('Support') and (mx or my): S.setdefault(f,[]).append((nx,ny,z,float(me[1])))
            x,y=nx,ny
    out={'plate':p,'grams':{k:round(v[0]*2.405*RHO/1000,2) for k,v in B.items()},'top':{k:round(v[2],1) for k,v in B.items()}}
    pts=np.array([q[:3] for v in S.values() for q in v]) if S else np.zeros((0,3)); r=[]
    for a in L['objects']:
        if a['plate']!=p or a['o'].get('enable_support')!='1': continue
        m=trimesh.load_mesh('stl/'+a['file']); 
        if a['rot']: m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(a['rot']),[0,0,1]))
        m.apply_translation([a['x']-m.bounds[:,0].mean(),a['y']-m.bounds[:,1].mean(),0]); lo,hi=m.bounds; k=np.all((pts[:,:2]>lo[:2]-8)&(pts[:,:2]<hi[:2]+8),axis=1); q=pts[k]
        if len(q)==0: r.append((a['name'],'没有生成支撑')); continue
        s=q[np.random.default_rng(0).choice(len(q),min(4000,len(q)),replace=False)]; hull=m.convex_hull; ins=hull.contains(s)
        r.append((a['name'],f'支撑点 {len(q)} 高度 {q[:,2].min():.1f}~{q[:,2].max():.1f}/{hi[2]:.1f}',f'在零件外轮廓之外的比例 {1-ins.mean():.3f}'))
    out['support']=r; return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(run,range(1,len(L['plates'])+1)))
    r=E.fromstring(zipfile.ZipFile(f'{CK}/sliced.3mf').read('Metadata/slice_info.config')); T=W=0; J=[]
    for p,q in zip(r.findall('plate'),R):
        m={x.get('key'):x.get('value') for x in p.findall('metadata')}; t=int(m['prediction']); w=float(m['weight']); T+=t; W+=w; sg=sum(v for k,v in q['grams'].items() if k.startswith('Support')); J.append(dict(plate=int(m['index']),name=L['plates'][int(m['index'])-1],minutes=round(t/60),grams=w,support_g=round(sg,1)))
        print(L['plates'][int(m['index'])-1],f'{t//3600}h{t%3600//60:02d}m {w}g 其中支撑约 {sg:.1f}g'); [print('    ',*x) for x in q['support']]
    print('合计',f'{T//3600}h{T%3600//60:02d}m {W:.0f}g'); json.dump(dict(plates=J,total_minutes=round(T/60),total_g=round(W,1)),open(f'slice-summary-{JOB}.json','w'),ensure_ascii=False,indent=1)
