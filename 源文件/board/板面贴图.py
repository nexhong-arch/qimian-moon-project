"""把下单用的打板文件画成四块板的正反面贴图，给展示页用：铜皮、焊盘、过孔、印字都是打板文件里的原样，不是示意。
每块板一张大图：左边正面、右边背面（背面按“从正面透过去看”的方向画，贴到三维板子背面正好是对的）、最右一条是板边的颜色。
用法：python -B 板面贴图.py <分开打板文件夹> <输出.json> [另存图片的文件夹]"""
import base64,io,json,os,sys,time,zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path as FP
H=FP(__file__).resolve().parent; D=H/'设计'; sys.path[:0]=[str(D),str(D/'lib')]
import gerb, panel as PN
from shapely import affinity
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.path import Path; from matplotlib.patches import PathPatch; from PIL import Image
NAME={'main':'1-主板','inlet':'2-进线板','moonb':'3-月亮板','front':'4-前插口板'}; PXMM={'main':22,'inlet':30,'moonb':30,'front':30}; PAD=24; EDGE=16
C=dict(mask='#14573a',cu='#1f7a4c',dim='#124c33',fr4='#9a8f5a',osp='#cb8a5c',tin='#c9ced3',silk='#f1f3ee',hole='#161a17',edge='#b3a56c')           # 阻焊压在板材上、压在铜上、过孔的小坑、露出的板材、没上锡的铜（OSP）、上了锡的焊盘、印字、孔、板边
def draw(ax,g,fc,z):
    v=[];c=[]
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon' or q.is_empty: continue
        for r in [q.exterior,*q.interiors]: p=list(r.coords); v+=p; c+=[Path.MOVETO]+[Path.LINETO]*(len(p)-2)+[Path.CLOSEPOLY]
    if v: ax.add_patch(PathPatch(Path(v,c),lw=0,fc=fc,zorder=z))
def side(a):
    root,k,back=a; b='moon' if k=='moonb' else k; n=NAME[k]; z=zipfile.ZipFile(FP(root)/n/f'{n}-打板文件.zip'); rd=lambda f: z.read(f).decode('utf-8'); A,tx,ty=PN.PL[b]
    T=lambda g: (lambda q: q if A==0 else affinity.rotate(q,180,origin=(0,0)))(affinity.translate(g,-tx,-ty)); f=lambda q: (lambda g: Polygon() if g is None else T(g))(gerb.parse(rd(q))[0] if q in z.namelist() else None); e,s=('B','Bottom') if back else ('T','Top')
    B=T(PN.BO[b]); cu=f(gerb.CU[4 if back else 1]).intersection(B); mk=f(f'Gerber_{s}SolderMaskLayer.G{e}S').intersection(B); sk=f(f'Gerber_{s}SilkscreenLayer.G{e}O').intersection(B); pa=f(f'Gerber_{s}PasteMaskLayer.G{e}P').intersection(B)
    dr=lambda q: [T((LineString([h[:2],h[3:5]]) if len(h)>3 else Point(h[0],h[1])).buffer(h[2]/2)) for h in gerb.drill(rd(q))] if q in z.namelist() else []
    via=unary_union(dr('Drill_PTH_Through_Via.DRL')); pth=[g for g in dr('Drill_PTH_Through.DRL') if g.area>.15]; big=unary_union(pth+[g for g in dr('Drill_NPTH_Through.DRL') if B.contains(g)]); px=PXMM[k]; x0,y0,x1,y1=B.bounds; w,h=round((x1-x0)*px),round((y1-y0)*px); pads=mk.intersection(cu)
    fg,ax=plt.subplots(figsize=(w/100,h/100),dpi=100); fg.patch.set_facecolor(C['mask']); ax.set_position([0,0,1,1]); ax.axis('off')
    for i,(g,c) in enumerate(((B,C['mask']),(cu,C['cu']),(via,C['dim']),(mk,C['fr4']),(pads,C['osp']),(pads.intersection(pa.buffer(.12)),C['tin']),(sk.difference(mk),C['silk']),(big,C['hole']))): draw(ax,g,c,i+1)
    ax.set_xlim(x0,x0+w/px); ax.set_ylim(y1-h/px,y1); t=io.BytesIO(); fg.savefig(t,dpi=100,format='png'); plt.close(fg); st=dict(板=round(B.area),铜=round(cu.area),露铜=round(pads.area,1),上锡=round(pads.intersection(pa.buffer(.12)).area,1),印字=round(sk.area,1)); return k,back,t.getvalue(),(x0,y1,px,w,h),st
def main(root,out,save=None):
    t0=time.time(); jobs=[(root,k,s) for k in NAME for s in(0,1)]; im={}; meta={}; J={}
    with ProcessPoolExecutor(5) as ex:
        for k,s,png,m,st in ex.map(side,jobs): im[k,s]=Image.open(io.BytesIO(png)).convert('RGB'); meta[k]=m; print(NAME[k],'背面' if s else '正面',im[k,s].size,st)
    for k,(x0,y1,px,w,h) in meta.items():
        a=Image.new('RGB',(2*w+2*PAD+EDGE,h),C['mask']); a.paste(im[k,0],(0,0)); a.paste(im[k,1],(w+PAD,0)); a.paste(Image.new('RGB',(EDGE,h),C['edge']),(2*w+2*PAD,0)); t=io.BytesIO(); a.save(t,'WEBP',quality=88,method=6); J[k]=dict(src='data:image/webp;base64,'+base64.b64encode(t.getvalue()).decode(),W=a.width,H=h,px=px,x0=x0,y1=y1,w=round(w/px,1),h=round(h/px,1),bx=w+PAD,ex=2*w+2*PAD+EDGE/2); print(NAME[k],a.size,round(len(t.getvalue())/1024),'KB')
        if save: os.makedirs(save,exist_ok=True); im[k,0].save(f'{save}/{NAME[k]}-正面.png'); im[k,1].transpose(Image.FLIP_LEFT_RIGHT).save(f'{save}/{NAME[k]}-背面.png')
    FP(out).write_text(json.dumps(J,separators=(',',':'))); print(round(time.time()-t0,1),'秒，共',round(os.path.getsize(out)/1024),'KB')
if __name__=='__main__': main(*sys.argv[1:4])
