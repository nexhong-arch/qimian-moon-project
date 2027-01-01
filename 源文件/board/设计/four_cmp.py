"""四块板的工程自己出的文件，跟“分开打板”文件夹里要上传的文件逐块、逐层比。
four_cmp.py <four.py 的临时文件夹/原 或 导回> <分开打板文件夹>（要用带 shapely、openpyxl 的 Python，约二十秒）
图形：每层还原成图形再相减，看差多少平方毫米、最宽的差异条有多宽；字那两层只比板子以内的，板子外面的（元件伸出板边那一段的外框线，工厂不印）单独报个数；钻孔：位置和直径逐个比；清单：位号对立创编号；坐标：位号对位置、角度、哪一面。
坐标允许差的只有斜着放的 J1：软件自己算的贴片坐标把它的中心放偏了 1.1 毫米，上传的那份已经改正（见 pos 的说明）。"""
import sys,os,csv,math,zipfile,re
from concurrent.futures import ProcessPoolExecutor
sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),d) for d in('lib','.')]
import gerb, panel as PN
from openpyxl import load_workbook
BO={'1-主板':'main','2-进线板':'inlet','3-月亮板':'moon','4-前插口板':'front'}; OK_POS={'J1'}
LAY={'Gerber_TopLayer.GTL':'顶层铜','Gerber_InnerLayer1.G1':'内层1','Gerber_InnerLayer2.G2':'内层2','Gerber_BottomLayer.GBL':'底层铜','Gerber_TopSolderMaskLayer.GTS':'顶层开窗','Gerber_BottomSolderMaskLayer.GBS':'底层开窗','Gerber_TopPasteMaskLayer.GTP':'钢网','Gerber_TopSilkscreenLayer.GTO':'正面字','Gerber_BottomSilkscreenLayer.GBO':'背面字','Gerber_BoardOutlineLayer.GKO':'外形'}
def rd(p,n): z=zipfile.ZipFile(p); return z.read(n).decode('utf8','replace') if n in z.namelist() else None
def one(a):
    p,q,n,b=a; from shapely.geometry import Polygon
    A,B=[(gerb.parse(t)[0] or Polygon()) if t else Polygon() for t in(rd(p,n),rd(q,n))]; d=A.symmetric_difference(B); w=out=0.0
    if '字' in LAY[n]: z=PN.BO[BO[b]].buffer(.001); out=d.difference(z).area; d=d.intersection(z)
    for lim in(.001,.002,.005,.01,.02,.05,.1,.2,.5):
        if d.buffer(-lim/2).is_empty: break
        w=lim
    big=sorted((g for g in getattr(d,'geoms',[d]) if not g.is_empty),key=lambda g:-g.area)[:2]
    return A.area,B.area,d.area,w,[(round(g.area,4),[round(v,2) for v in g.bounds]) for g in big],out
def holes(p): return {k:sorted((*[round(v,3) for v in h],) for h in gerb.drill(t)) if (t:=rd(p,f'Drill_{k}.DRL')) else [] for k in('PTH_Through','PTH_Through_Via','NPTH_Through')}
def near(a,b): return len(a)==len(b) and all(len(x)==len(y) and all(abs(u-v)<.002 for u,v in zip(x,y)) for x,y in zip(a,b))
def rows(p): R=[['' if c is None else str(c).strip() for c in r] for r in load_workbook(p).active.iter_rows(values_only=True)]; return [dict(zip(R[0],r)) for r in R[1:]]
def bom(p): return {d:(r['Supplier Part'],r['Manufacturer Part'],r['Footprint']) for r in rows(p) for d in r['Designator'].split(',') if d}
def main(src,dst):
    J=[(f'{src}/{b}-gerber.zip',f'{dst}/{b}/{b}-打板文件.zip',n,b) for b in BO for n in LAY]; bad=[]
    with ProcessPoolExecutor(6) as ex: R=dict(zip(((b,n) for b in BO for n in LAY),ex.map(one,J)))
    for b in BO:
        e=[]; d=[(LAY[n],round(R[b,n][2],3),R[b,n][3],R[b,n][4]) for n in LAY if R[b,n][3]>=.01]; tot=sum(R[b,n][2] for n in LAY); out=sum(R[b,n][4+1] for n in LAY); w=max(R[b,n][3] for n in LAY)
        if d: e.append(f'图形不一样 {d}')
        g=[holes(f'{src}/{b}-gerber.zip'),holes(f'{dst}/{b}/{b}-打板文件.zip')]; [e.append(f'{k} 孔不一样 {len(g[0][k])} {len(g[1][k])} {sorted(set(g[0][k])^set(g[1][k]))[:4]}') for k in g[0] if not near(g[0][k],g[1][k])]
        x,y=bom(f'{src}/{b}-bom.xlsx'),bom(f'{dst}/{b}/{b}-元件清单.xlsx'); more=sorted(set(x)-set(y)); [e.append(f'清单 {k} 不一样 {x.get(k)} {y[k]}') for k in y if x.get(k)!=y[k]]
        num=lambda v:float(re.sub(r'[a-z ]','',v)); s={r['Designator']:(num(r['Mid X']),num(r['Mid Y']),r['Layer'][0],float(r['Rotation'])%360) for r in rows(f'{src}/{b}-pos.xlsx')}; u={r['Designator']:(num(r['Mid X']),num(r['Mid Y']),r['Layer'][0],float(r['Rotation'])%360) for r in csv.DictReader(open(f'{dst}/{b}/{b}-贴片坐标.csv',encoding='utf-8-sig',newline=''))}; off=[]
        for k,v in u.items():
            if k not in s: e.append(f'坐标里没有 {k}'); continue
            m=math.dist(v[:2],s[k][:2]); r=abs((v[3]-s[k][3]+180)%360-180)
            if m>.002 or r>.01 or v[2]!=s[k][2]: off.append((k,round(m,3),round(r,2))); k in OK_POS or e.append(f'坐标 {k} 差 {m:.3f} 毫米、{r:.2f} 度')
        print(f'{b}：10 层图形差 {tot:.3f} 平方毫米，最宽的差异条 {w} 毫米'+(f'（板子外面的字框另差 {out:.1f}）' if out>.01 else '')+f'；孔 {sum(map(len,g[0].values()))} 个{"一样" if all(near(g[0][k],g[1][k]) for k in g[0]) else "★不一样"}；清单 {len(y)} 个元件一样'+(f'，工程清单里多出不用贴的 {more}' if more else '')+f'；坐标 {len(u)} 个'+(f'，差的 {off}' if off else '全一样')+' → '+('★'+'；'.join(map(str,e)) if e else '通过')); bad+=[b+' '+str(v) for v in e]
    print('★有问题' if bad else '全部通过'); return 1 if bad else 0
if __name__=='__main__': sys.exit(main(*sys.argv[1:3]))
