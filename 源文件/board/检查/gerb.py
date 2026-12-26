"""独立的 Gerber/钻孔解析：把给工厂的文件还原成每层铜皮（毫米），不依赖软件自己的数据"""
import re,math,sys,os,zipfile
from shapely.geometry import Polygon,Point,LineString,box
from shapely import affinity,make_valid
from shapely.ops import unary_union
def arcpts(a,b,c,ccw,step=6):
    r=math.dist(a,c); t0=math.atan2(a[1]-c[1],a[0]-c[0]); t1=math.atan2(b[1]-c[1],b[0]-c[0])
    if ccw and t1<=t0+1e-9: t1+=2*math.pi
    if not ccw and t1>=t0-1e-9: t1-=2*math.pi
    n=max(2,int(abs(math.degrees(t1-t0))/step)+1); return [(c[0]+r*math.cos(t0+(t1-t0)*i/n),c[1]+r*math.sin(t0+(t1-t0)*i/n)) for i in range(1,n)]+[b]
def macro(body,args):
    g=None
    for p in body.split('*'):
        p=p.strip()
        if not p or p[0]=='0': continue
        v=[eval(re.sub(r'\$(\d+)',lambda m:repr(args[int(m.group(1))-1]),t).replace('x','*').replace('X','*'),{'__builtins__':{}}) for t in p.split(',')]; k=int(v[0])
        if k==1: q=affinity.rotate(Point(v[3],v[4]).buffer(v[2]/2,quad_segs=12),v[5] if len(v)>5 else 0,origin=(0,0)); e=v[1]
        elif k==20: q=LineString([(v[3],v[4]),(v[5],v[6])]).buffer(v[2]/2,cap_style=2); q=affinity.rotate(q,v[7],origin=(0,0)); e=v[1]
        elif k==21: q=affinity.translate(box(-v[2]/2,-v[3]/2,v[2]/2,v[3]/2),v[4],v[5]); q=affinity.rotate(q,v[6],origin=(0,0)); e=v[1]
        elif k==4: n=int(v[2]); q=Polygon([(v[3+2*i],v[4+2*i]) for i in range(n+1)]).buffer(0); q=affinity.rotate(q,v[5+2*n],origin=(0,0)); e=v[1]
        else: raise ValueError('宏图元 %s'%k)
        g=q if g is None else (g.union(q) if e else g.difference(q))
    return g
def parse(txt):
    """→ (铜皮并集, 焊盘闪点表, 线段表)"""
    M={}; AP={}; fm=re.search(r'%FSLAX(\d)(\d)Y',txt); dec=int(fm.group(2)); assert '%MOMM' in txt; sc=10.0**-dec
    for n,b in re.findall(r'%AM(\w+)\*(.*?)%',txt,re.S): M[n]=b.replace('\n','')
    for d,t,a in re.findall(r'%ADD(\d+)([A-Za-z_]\w*),?([^*]*)\*%',txt):
        v=[float(x) for x in a.split('X')] if a else []
        if t=='C': g=Point(0,0).buffer(v[0]/2,quad_segs=16)
        elif t=='R': g=box(-v[0]/2,-v[1]/2,v[0]/2,v[1]/2)
        elif t=='O': w,h=v[0],v[1]; m=min(w,h); l=max(w,h)-m; g=LineString([(-l/2,0),(l/2,0)] if w>=h else [(0,-l/2),(0,l/2)]).buffer(m/2,quad_segs=12)
        else: g=macro(M[t],v)
        AP[int(d)]=(g,t,v)
    out=[]; dark=True; x=y=0.0; ap=None; reg=False; cont=[]; cur=[]; mode=1; flash=[]; segs=[]
    def emit(g):
        if out and out[-1][0]==dark: out[-1][1].append(g)
        else: out.append((dark,[g]))
    def close():
        nonlocal cur
        if len(cur)>=4: q=Polygon(cur); cont.append(q if q.is_valid else make_valid(q))
        cur=[]
    for t in re.findall(r'%[^%]*%|[^*%]+\*',re.sub(r'\n','',txt)):
        if t[0]=='%':
            if t.startswith('%LP'): dark=t[3]=='D'
            elif t[1:3] in('SR','LM','LR','LS','AB') and t not in('%LMN*%','%LR0*%','%LR0.0*%','%LS1*%','%LS1.0*%'): raise ValueError(t)
            continue
        t=t[:-1]
        if t.startswith('G04') or t in('M02','M00','G75','G74','G90','G71'): continue
        if t=='G36': reg=True; cont=[]; cur=[]; continue
        if t=='G37':
            close(); g=None
            for q in cont: g=q if g is None else g.symmetric_difference(q)                # 同一区域里的内圈＝挖空
            if g is not None: emit(g)
            reg=False; continue
        m=re.fullmatch(r'(?:G54)?D(\d+)',t)
        if m and int(m.group(1))>=10: ap=int(m.group(1)); continue
        m=re.fullmatch(r'(?:G0?([123]))?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(?:D0?([123]))?',t)
        if not m: raise ValueError('不认识：'+t)
        if m.group(1): mode=int(m.group(1))
        nx=int(m.group(2))*sc if m.group(2) else x; ny=int(m.group(3))*sc if m.group(3) else y; op=m.group(6)
        if op is None: x,y=nx,ny; continue
        if op=='2':
            if reg: close(); cur=[(nx,ny)]
        elif op=='1':
            pts=[(nx,ny)] if mode==1 else arcpts((x,y),(nx,ny),(x+int(m.group(4) or 0)*sc,y+int(m.group(5) or 0)*sc),mode==3)
            if reg:
                if not cur: cur=[(x,y)]
                cur+=pts
            else:
                w=AP[ap][2][0]; path=[(x,y)]+pts; ln=LineString(path) if math.dist(path[0],path[-1])>1e-9 or len(path)>2 else Point(path[0]); emit(ln.buffer(w/2,quad_segs=6)); segs.append((path,w))
        else: emit(affinity.translate(AP[ap][0],nx,ny)); flash.append((nx,ny,AP[ap][1],AP[ap][2]))
        x,y=nx,ny
    g=None
    for d,q in out:
        u=unary_union(q); g=(u if d else Polygon()) if g is None else (g.union(u) if d else g.difference(u))
    return g,flash,segs
def drill(txt):
    T={}; cur=None; o=[]
    for l in txt.split('\n'):
        l=l.strip(); m=re.fullmatch(r'T(\d+)C([\d.]+)',l)
        if m: T[m.group(1)]=float(m.group(2)); continue
        m=re.fullmatch(r'T(\d+)',l)
        if m: cur=m.group(1); continue
        m=re.match(r'X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?$',l)
        if m: o.append((float(m.group(1)),float(m.group(2)),T[cur]) if not m.group(3) else (float(m.group(1)),float(m.group(2)),T[cur],float(m.group(3)),float(m.group(4))))
    return o
def unzip(src,dst):
    os.makedirs(dst,exist_ok=True); z=zipfile.ZipFile(src)
    for i in z.infolist():
        n=os.path.basename(i.filename)
        if n: open(os.path.join(dst,n),'wb').write(z.read(i))
CU={1:'Gerber_TopLayer.GTL',2:'Gerber_InnerLayer1.G1',3:'Gerber_InnerLayer2.G2',4:'Gerber_BottomLayer.GBL'}
def load(d):
    r={L:parse(open(f'{d}/{f}').read()) for L,f in CU.items()}; dr={k:drill(open(f'{d}/{f}').read()) if os.path.exists(f'{d}/{f}') else [] for k,f in dict(pth='Drill_PTH_Through.DRL',via='Drill_PTH_Through_Via.DRL',npth='Drill_NPTH_Through.DRL').items()}; return r,dr
