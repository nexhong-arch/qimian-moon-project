"""把“四块拼一张”的下单文件拆成四份，每块板单独下单：打板文件 zip、元件清单、贴片坐标各一份。
图形逐条取自已经查过的拼板文件，不重画；去掉边框、邮票孔和定位孔，外形换成每块板自己的。
坐标不挪动，所以同一块板的打板文件和贴片坐标用的是同一个原点。
四块都不带工艺边（2026-12-31 定的）。
主板走标准型贴片，嘉立创要有工艺边才收。要自己带边：下面 RAIL 写 {'main':'1-主板'}，再跑一遍就出带边的（设计/rail.py 画，整张 73×86）；写 {'main':'1-主板-带工艺边'} 就两份都有。进线板同理，键是 'inlet'。
用法：python -B 分开打板.py <主板文件夹> <输出文件夹>      要有 shapely、openpyxl
改了板子以后：先重新导出拼板的三个文件、跑完 查打板文件.py，再跑这个和 查分开的.py"""
import os,re,sys,csv,math,zipfile,shutil
from pathlib import Path
H=Path(__file__).resolve().parent; D=H/'设计'; sys.path[:0]=[str(D),str(D/'lib')]
import gerb, panel as PN, rail as RL
from shapely.geometry import Point,LineString,Polygon
from shapely.prepared import prep
from shapely import make_valid
NAME={'main':'1-主板','inlet':'2-进线板','moon':'3-月亮板','front':'4-前插口板'}
RAIL={}                                                                            # 要带工艺边的板 → 放哪个文件夹；跟 NAME 一样就是顶掉不带边的
LAYER=['Gerber_TopLayer.GTL','Gerber_InnerLayer1.G1','Gerber_InnerLayer2.G2','Gerber_BottomLayer.GBL','Gerber_TopSolderMaskLayer.GTS','Gerber_BottomSolderMaskLayer.GBS','Gerber_TopSilkscreenLayer.GTO','Gerber_BottomSilkscreenLayer.GBO','Gerber_TopPasteMaskLayer.GTP']
DRILL=['Drill_PTH_Through.DRL','Drill_PTH_Through_Via.DRL','Drill_NPTH_Through.DRL']
IN={b:prep(g) for b,g in PN.BO.items()}
def owner(g,what):
    o=[b for b in IN if IN[b].intersects(g)]
    if len(o)>1: raise SystemExit(f'★一个图形跨了两块板：{what} {o} {g.bounds}')
    return o[0] if o else None
OP=re.compile(r'(?:G0?([123]))?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0?([123])')
class Out:
    def __init__(s): s.L=[]; s.ap=s.pos=None; s.pol='D'; s.used=set()
    def state(s,ap,pol):
        if pol!=s.pol: s.L.append(f'%LP{pol}*%'); s.pol=pol
        if ap is not None and ap!=s.ap: s.L.append(f'G54D{ap}*'); s.ap=ap; s.used.add(ap)
def layer(txt,name):
    """一层 Gerber → {板: 文本}。每一笔看落在哪块板上，原样抄过去"""
    i=txt.index('G75*'); head,body=txt[:i],txt[i+4:]; assert '%FSLAX45Y45*%' in head and '%MOMM*%' in head; sc=1e-5
    O={b:Out() for b in NAME}; ap=None; pol='D'; x=y=0; mode='1'; reg=None; cur=[]; rings=[]; drop=0
    P=lambda a,b:(a*sc,b*sc)
    for t in re.findall(r'%[^%]*%|[^*%]+\*',body.replace('\r','').replace('\n','')):
        if t[0]=='%':
            if t in('%LPD*%','%LPC*%'): pol=t[3]; continue
            raise SystemExit(f'★{name} 不认识：{t[:60]}')
        t=t[:-1].strip()
        if not t or t.startswith('G04') or t in('M02','M00','G90','G71','G75'): continue
        if t=='G36': reg=[]; rings=[]; cur=[]; continue
        if t=='G37':
            if cur: rings.append(cur)
            g=None
            for r in rings:
                if len(r)<3: continue
                q=Polygon(r); q=q if q.is_valid else make_valid(q); g=q if g is None else g.symmetric_difference(q)
            b=owner(g,name) if g is not None else None
            if b: O[b].state(None,pol); O[b].L+=['G36*',*reg,'G37*']; O[b].pos=None
            else: drop+=1
            reg=None; continue
        m=re.fullmatch(r'(?:G54)?D(\d+)',t)
        if m and int(m[1])>=10: ap=int(m[1]); continue
        if re.fullmatch(r'G0?[123]',t): mode=t[-1]; continue
        m=OP.fullmatch(t)
        if not m: raise SystemExit(f'★{name} 不认识：{t}')
        if m[1]: mode=m[1]
        nx=int(m[2]) if m[2] else x; ny=int(m[3]) if m[3] else y; op=m[6]
        if op=='2':
            if reg is not None:
                if cur: rings.append(cur)
                cur=[P(nx,ny)]; reg.append(f'G01X{nx}Y{ny}D02*')
        elif op=='1':
            c=(x+int(m[4] or 0),y+int(m[5] or 0)); pts=[P(nx,ny)] if mode=='1' else gerb.arcpts(P(x,y),P(nx,ny),P(*c),mode=='3'); cmd=f'G0{mode}X{nx}Y{ny}'+(f'I{m[4] or 0}J{m[5] or 0}' if mode!='1' else '')+'D01*'
            if reg is not None: cur+=pts; reg.append(cmd)
            else:
                g=LineString([P(x,y),*pts]) if (nx,ny)!=(x,y) or len(pts)>1 else Point(P(x,y)); b=owner(g,name)
                if b:
                    o=O[b]; o.state(ap,pol)
                    if o.pos!=(x,y): o.L.append(f'G01X{x}Y{y}D02*')
                    o.L.append(cmd); o.pos=(nx,ny)
                else: drop+=1
        else:
            b=owner(Point(P(nx,ny)),name)
            if b: O[b].state(ap,pol); O[b].L.append(f'G01X{nx}Y{ny}D03*'); O[b].pos=None
            else: drop+=1
        x,y=nx,ny
    ad=dict(re.findall(r'(?m)^%ADD(\d+)([^%]*)%$',head)); mac=dict(re.findall(r'%AM(\w+)\*(.*?)%',head,re.S)); note=[l for l in head.split('\n') if l.startswith(('G04 Layer:','G04 EasyEDA'))]; R={}
    for b,o in O.items():
        use=sorted(o.used); ms=[k for k in mac if any(re.match(re.escape(k)+r'[,*]',ad[str(u)]) for u in use)]
        R[b]='\n'.join([*note,f'G04 {NAME[b]}: split from the verified 4-in-1 panel, coordinates unchanged*','G04 Dimensions in millimeters*','%FSLAX45Y45*%','%MOMM*%',*(f'%AM{k}*{mac[k].strip()}%' for k in ms),*(f'%ADD{u}{ad[str(u)]}%' for u in use),'G75*',*o.L,*(['%LPD*%'] if o.pol=='C' else []),'M02*',''])
    return R,drop
def outline(b):
    p=[(round(x*1e5),round(y*1e5)) for x,y in PN.BO[b].exterior.coords]; p=[q for i,q in enumerate(p) if i==0 or q!=p[i-1]]; assert p[0]==p[-1] and not PN.BO[b].interiors
    return '\n'.join(['G04 Layer: BoardOutlineLayer*',f'G04 {NAME[b]}: board outline*','G04 Dimensions in millimeters*','%FSLAX45Y45*%','%MOMM*%','%ADD10C,0.254*%','G75*','G54D10*',f'G01X{p[0][0]}Y{p[0][1]}D02*',*(f'G01X{x}Y{y}D01*' for x,y in p[1:]),'M02*',''])
def drill(txt,name):
    i=txt.index('\n%'); head=txt[:i]; T=dict(re.findall(r'(?m)^T(\d+)C([\d.]+)',head)); K={b:{} for b in NAME}; cur=None; drop=[]
    for l in txt[i+2:].split('\n'):
        l=l.strip()
        if not l or l in('G05','G90','M30','M95') or l[0]==';': continue
        m=re.fullmatch(r'T(\d+)',l)
        if m: cur=m[1]; continue
        m=re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?',l)
        if not m: raise SystemExit(f'★{name} 不认识：{l}')
        a=(float(m[1]),float(m[2])); g=Point(a) if not m[3] else LineString([a,(float(m[3]),float(m[4]))])
        if 'NPTH' in name and any(math.dist(a,q)<.05 for q in PN.BITE): drop.append(a); continue
        b=owner(g,name)
        if b: K[b].setdefault(cur,[]).append(l)
        else: drop.append(a)
    note=[l for l in head.split('\n') if l.startswith((';TYPE',';Layer',';EasyEDA'))]; R={}
    for b,k in K.items():
        if not k: R[b]=None; continue
        ts=sorted(k); R[b]='\n'.join([*note,'M48','METRIC,LZ,0000.00000',*(x for i,t in enumerate(ts,1) for x in(f';Hole size {i} = {float(T[t]):.5f} METRIC',f'T{i:02d}C{float(T[t]):.5f}')),'%','G05','G90',*(x for i,t in enumerate(ts,1) for x in(f'T{i:02d}',*k[t])),'M30',''])
    return R,drop
def railed(F,b):
    """不带边的一套 → 带工艺边的一套：四层铜、顶层开窗、外形、不镀铜孔变了，别的原样"""
    f=RL.frame(b); G=dict(F); cu=[n for n in LAYER if re.search(r'\.(GTL|G1|G2|GBL)$',n)]
    for n in cu: G[n]=RL.copper(F[n],f,n.endswith('.GTL'))
    G['Gerber_TopSolderMaskLayer.GTS']=RL.opening(F['Gerber_TopSolderMaskLayer.GTS'],f); G['Gerber_BoardOutlineLayer.GKO']=RL.outline(f,NAME[b]); G['Drill_NPTH_Through.DRL']=RL.npth(F['Drill_NPTH_Through.DRL'],f); return G,f
def main(src,dst):
    from openpyxl import load_workbook,Workbook
    from openpyxl.styles import Font,Alignment
    src,dst=Path(src),Path(dst); z=zipfile.ZipFile(src/'主板-打板文件.zip'); F={b:{} for b in NAME}
    for n in LAYER:
        r,k=layer(z.read(n).decode('utf-8'),n); print(f'{n:36s} 边框上的 {k} 笔不要；',{NAME[b]:len(t.splitlines()) for b,t in r.items()}); [F[b].__setitem__(n,t) for b,t in r.items()]
    for n in DRILL:
        r,k=drill(z.read(n).decode('utf-8'),n); print(f'{n:36s} 去掉 {len(k)} 个（邮票孔、定位孔）'); [F[b].__setitem__(n,t) for b,t in r.items() if t]
    ws=load_workbook(src/'主板-元件清单.xlsx').active; R=[['' if c is None else c for c in r] for r in ws.iter_rows(values_only=True)]; h=R[0]; i=h.index('Designator'); q=h.index('Quantity'); no=h.index('No.')
    C=list(csv.reader(open(src/'主板-贴片坐标.csv',encoding='utf-8-sig',newline=''))); bd={p['ref']:b for b in PN.PL for p in PN.O[b]['parts']}; seen=0
    for b,n in NAME.items():
        F[b]['Gerber_BoardOutlineLayer.GKO']=outline(b); sets=[(n,F[b])]
        if b in RAIL: G,fr=railed(F[b],b); sets=[(RAIL[b],G)] if RAIL[b]==n else [(n,F[b]),(RAIL[b],G)]
        for m,q_ in sets:
            (dst/m).mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(dst/m/f'{m}-打板文件.zip','w',zipfile.ZIP_DEFLATED) as o: [o.writestr(k,q_[k]) for k in sorted(q_)]
        wb=Workbook(); s=wb.active; s.title='BOM'; s.append(h); k=0; tot=0
        for r in R[1:]:
            L=[x.strip() for x in str(r[i]).split(',') if x.strip() and bd[x.strip()]==b]
            if not L: continue
            k+=1; tot+=len(L); r=list(r); r[i]=','.join(L); r[q]=len(L); r[no]=k; s.append(r)
        for c in s[1]: c.font=Font(name='Arial',bold=True)
        for row in s.iter_rows(min_row=2):
            for c in row: c.font=Font(name='Arial'); c.alignment=Alignment(vertical='top')
        for c,w in zip('ABCDEFGHIJ',(6,10,26,44,42,12,26,24,16,12)): s.column_dimensions[c].width=w
        s.freeze_panes='A2'; wb.properties.creator='掬月'; [wb.save(dst/m/f'{m}-元件清单.xlsx') for m,_ in sets]
        P=[r for r in C[1:] if r and bd[r[0]]==b]; assert len(P)==tot,(b,len(P),tot); seen+=tot
        for m,_ in sets:
            with open(dst/m/f'{m}-贴片坐标.csv','w',encoding='utf-8-sig',newline='') as o: csv.writer(o).writerows([C[0],*P])
        g=PN.BO[b].bounds; print(f'{n}：{g[2]-g[0]:.1f}×{g[3]-g[1]:.1f} 毫米，{k} 种 {tot} 个元件'+(f'；带工艺边 {fr.size[0]:g}×{fr.size[1]:g}，在“{RAIL[b]}”里' if b in RAIL else ''))
    assert seen==len(C)-1; print('四份一共',seen,'个元件')
if __name__=='__main__': main(*sys.argv[1:3])
