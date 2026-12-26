"""三维数据 -> 展示页：外壳网格、螺钉、25 个模块（小方块清单）、68 根线、软排线、发热场。全部放在“装好、月亮转到 0°”的整机坐标里，单位 mm"""
import json, base64, math, re, sys, time, numpy as np, trimesh, manifold3d as m3
from pathlib import Path
from multiprocessing import get_context
from layout import *; import wires, ffc
from voxel import load
BD='../build'; t0=time.time()
def corner_normals(m,crease=38):
    fn=m.face_normals; fa=m.face_angles; F=m.faces; order=np.argsort(F.ravel(),kind='stable'); vs=F.ravel()[order]; cut=np.flatnonzero(np.diff(vs))+1; c=math.cos(math.radians(crease)); out=np.zeros((len(F)*3,3))
    for g in np.split(order,cut):
        fi=g//3; n=fn[fi]
        if len(g)<=64: w=fa.ravel()[g]; A=(n@n.T)>=c; out[g]=(A*w)@n
        else: q,inv=np.unique(np.round(n,2),axis=0,return_inverse=True); w=np.bincount(inv.ravel(),fa.ravel()[g]); q=q/np.linalg.norm(q,axis=1)[:,None]; A=(q@q.T)>=c; out[g]=((A*w)@q)[inv.ravel()]
    return out/np.maximum(np.linalg.norm(out,axis=1),1e-9)[:,None]
b64=lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def pack(m,flat=False):
    n=corner_normals(m) if not flat else np.repeat(m.face_normals,3,0); p=np.round(m.vertices[m.faces.ravel()]*100).astype(np.int16); q=np.round(n*127).astype(np.int8)
    k=np.concatenate([p,q.astype(np.int16)],1); u,inv=np.unique(k,axis=0,return_inverse=True); inv=inv.ravel(); f=inv.reshape(-1,3); f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    nn=np.zeros((len(u),4),np.int8); nn[:,:3]=u[:,3:]; pp=np.zeros((len(u),4),np.int16); pp[:,:3]=u[:,:3]
    return dict(v=b64(pp),n=b64(nn),i=b64(f.astype(np.uint16 if len(u)<65536 else np.uint32)),w=2 if len(u)<65536 else 4,c=len(u),t=len(f))
TOL=dict(bowl=(0.08,0.22),dark=(0.05,0.13),lit=(0.05,0.13),ring=(0.05,0.14))
def shell(n):
    import cadquery as cq; from tess import mesh_of
    m=mesh_of(cq.Shape.importBrep(f'{BD}/parts/{n}.brep'),*TOL.get(n,(0.08,0.30))); return n,pack(m),bool(m.is_watertight)
man2tm=lambda s: (lambda g: trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False))(s.to_mesh())
PIN={**{f'psb.{k}':v for k,v in dict(VIN='15V IN（圆）',VIG='15V IN 旁的 GND（方）',VM='VM（圆）',VMG='VM 旁的 GND（方）',C1P='C1（圆）',C1G='C1（方）',C3O='C3（圆）',C3OG='C3（方）',C2O='C2（圆）',C2OG='C2（方）',E5='ESP（圆）',EG='ESP（方）',A5='AMP（圆）',AG='AMP（方）',RTX='内排 RTX',LPWM='内排 LPWM',EN2='内排 EN2',EN3='内排 EN3',EN1='中排 EN1',SDA='中排 SDA',SCL='中排 SCL',TH1='中排 TH1',TH2='中排 TH2',O3='外排 3V3',OG='外排 GND（3V3 旁）',OSCL='外排 SCL',OSDA='外排 SDA',NT1='外排 NTC',NT1G='外排 GND（NTC 旁）',HSCL='窗口旁 SCL',HSDA='窗口旁 SDA',H3='窗口旁 3V3',**{'3V3':'内排 3V3'}).items()},
 **{f'esp.{k}':v for k,v in {'3V3':'3V3（左上第 1 个）','3V3b':'3V3（左上第 2 个）','GND':'GND（左下角）','GNDr':'GND（右上角）','GNDr2':'GND（右边倒数第 2 个）','GNDr3':'GND（右下角）','5Vin':'5Vin'}.items()},**{f'esp.{i}':f'{i} 号脚' for i in range(49)},
 'rbase.J17_5V':'J17 的 5V','rbase.J17_GND':'J17 的 GND','rbase.J16_TX0':'J16 的 TX0','rbase.J16_GND':'J16 的 GND','rbase.J16_3V3':'J16 的 3V3','rbase.J16_RX0':'J16 的 RX0','fpcm.V1':'5V（左）','fpcm.V2':'5V（右）','fpcm.G1':'GND（左）','fpcm.G2':'GND（右）','fpcm.TX':'TX0','fpcm.LED':'LED-','foc.nFT':'nFT','foc.GND2':'GND（上排）','foc.VM':'V+','foc.GNDP':'V+ 旁边的 G','ntc.a':'一脚','ntc.b':'另一脚','spk.+':'+','spk.-':'-','mots.U':'U 线','mots.V':'V 线','mots.W':'W 线','amp.OUT+':'喇叭 +','amp.OUT-':'喇叭 -'}
for i in range(1,5): PIN.update({f'led{i}.+R':'右端 +',f'led{i}.-R':'右端 -',f'led{i}.+L':'左端 +',f'led{i}.-L':'左端 -'})
def main():
    W=place(2); D=dict(zc=MC.P['zc'],tilt=MC.P['tilt'],stop=MC.P['stop_deg'])
    names=list(MC.FIXED)+list(MC.ROTATE)
    with get_context('fork').Pool(4) as p: r=p.map(shell,sorted(names,key=lambda n:-Path(f'{BD}/parts/{n}.brep').stat().st_size),chunksize=1)
    D['shell']={n:g for n,g,_ in r}; D['rot']=list(MC.ROTATE); D['names']={n:MC.NAMES[n] for n in names}; print('外壳',sum(g['t'] for g in D['shell'].values()),'面  不水密:',[n for n,_,w in r if not w],round(time.time()-t0,1),'s')
    G={}
    for p in sorted(Path(BD+'/hw').glob('*.ply')):
        g,k=p.stem.split('__')
        if g=='hw': continue
        q=re.sub(r'[- ]?\d*$','',k) if g!='sr' or '限位' not in k else '限位销 M3x8'; q=re.sub(r'(x\d+)-\d+$',r'\1',k) if g!='ft' else '脚垫'; q='限位销 M3x8' if '限位' in k else q; q=re.sub(r'-\d+$','',q); G.setdefault((g,q),[]).append(trimesh.load_mesh(p))
    D['screws']={}
    for (g,q),L in G.items(): m=trimesh.util.concatenate(L); m.merge_vertices(digits_vertex=4); D['screws'][q]=dict(pack(m),rot=int(g=='sr'),num=len(L))
    print('螺钉等',len(D['screws']),'组',sum(v['t'] for v in D['screws'].values()),'面'); mods={}
    for k in W:
        m=M[k]; A=W[k]; pr=[]
        for q in m.p:
            q=list(q)
            if q[1] in('gold2',): continue
            if q[0]=='a':                                                          # 弧形板带开孔：直接给网格
                s=[x for x in m.p]; m.p=[tuple(q)]; t=man2tm(solid(m)); m.p=s; pr.append(['m',q[1],pack(t,flat=True)]); continue
            pr.append([x for x in q if x is not None or True])
        if k=='bk5': a=math.radians(161); pr.append(['q','silpad',round(68.6*math.cos(a),3),round(68.6*math.sin(a),3),5.8,14,161,1.7,5.6,None])                   # 电感和碗壁之间塞的导热垫，只给页面看
        mods[k]=dict(title=m.title,status=m.status,src=m.src,mass=m.mass,A=np.round(A[:3,:4],5).tolist(),rot=int(k in ROT),p=pr,txt=[list(t) for t in m.txt],pins={n:[*p,*d] for n,(p,d) in m.pins.items()},**({'ref':m.k['ref']} if 'ref' in m.k else {}))
    D['mods']=mods; print('模块',len(mods),'个，小块',sum(len(v['p']) for v in mods.values()),'字',sum(len(v['txt']) for v in mods.values()))
    RT=json.load(open('out/routes.json')); mf=MF(); WW=[]
    for w in wires.W:
        o=dict(id=w['id'],a=w['a'],b=w['b'],an=PIN.get(w['a'],w['a'].split('.',1)[1]),bn=PIN.get(w['b'],w['b'].split('.',1)[1]),g=w['g'],awg=w['awg'],col=w['col'],sig=w['sig'],note=w['note'],i=w['i'],pk=w['pk'],od=wires.AWG[w['awg']][1],rot=int(w['id']>wires.NB))
        if str(w['id']) in RT:
            P=np.array(RT[str(w['id'])]['pts']); P=(np.c_[P,np.ones(len(P))]@mf.T)[:,:3] if o['rot'] else P; o['p']=np.round(P*100).astype(int).ravel().tolist(); o['L']=RT[str(w['id'])]['L']; o['clear']=RT[str(w['id'])]['clear']
        WW.append(o)
    D['wires']=WW
    o,wo=ffc.outer(); i,wi=ffc.inner(); D['ffc']=dict(outer=[np.round(o,3).tolist(),np.round(wo,4).tolist()],inner=[np.round(i,3).tolist(),np.round(wi,4).tolist()],ri=35.2,ro=44.4,LEN=MC.FFC_LEN,IN=MC.FFC_IN,OUT=MC.FFC_OUT,z=ffc.ZS,w=7.0,cores=wires.FFC,length=ffc.length())
    V='../build/vis/'; r=trimesh.load_mesh(V+'rim_glow.ply'); R=np.eye(4); R[:3,:4]=mf[:3,:4]; q=r.copy(); q.apply_transform(np.linalg.inv(R)); s=(MC.P['R']+.09)/np.linalg.norm(q.vertices[:,[0,2]],axis=1); q.vertices[:,0]*=s; q.vertices[:,2]*=s; q.apply_transform(R); D['rim']=pack(q); D['oled']=json.load(open(V+'oled.json'))
    # 发热场：2 mm 格子 -> 4 mm，外面的格子用最近的里面格子填，开平方存 8 位
    from scipy.ndimage import distance_transform_edt
    def field(tag):
        z=np.load(f'out/heat_{tag}.npz',allow_pickle=True); ins=z['ins']; ix=distance_transform_edt(~ins,return_distances=False,return_indices=True); S_=list(z['S']); out=[]; mx=[]; hot=np.pad(z['S_bk5']&ins,((0,1),(0,0),(0,0))).reshape(39,2,38,2,38,2)      # 降压芯片只有 3 mm 见方：那一片取最热的格子，不取平均，免得颜色偏凉
        for s in S_:
            f=np.zeros(ins.shape,np.float32); f[ins]=z['F_'+s]; f=f[tuple(ix)]; f=np.pad(f,((0,1),(0,0),(0,0)),mode='edge').reshape(39,2,38,2,38,2); q=np.where(hot,f,-1).max((1,3,5)); f=np.where(q>=0,q,f.mean((1,3,5))); m=float(f.max()); mx.append(round(m,4)); out.append(np.round(np.sqrt(np.clip(f/m,0,1))*255).astype(np.uint8))
        out+= [np.zeros_like(out[0])]*(12-len(out)); A=np.stack(out,-1); return dict(max=mx,t=[b64(A[...,4*i:4*i+4]) for i in range(3)]),S_
    n,S_=field('n_foil_rfoil'); b,_=field('b_foil_rfoil'); D['heat3']=dict(S=S_,n=n,b=b,lo=[-76,-76,2],size=[152,152,156],dim=[38,38,39])
    json.dump(D,open('../view/geo.json','w'),ensure_ascii=False,separators=(',',':'),default=lambda o:o.item() if hasattr(o,'item') else str(o)); sz={k:round(len(json.dumps(v,ensure_ascii=False,default=str))/1024) for k,v in D.items()}; print('大小 KB',sz,'共',sum(sz.values()),round(time.time()-t0,1),'s')
if __name__=='__main__': main()
