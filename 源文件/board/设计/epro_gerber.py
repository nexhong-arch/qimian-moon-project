"""两份 Gerber 逐层还原成图形，比面积差和最大偏差（毫米）；钻孔逐个比。epro_gerber.py <一.zip> <二.zip>（要用带 shapely 的 Python）"""
import zipfile,sys,os,concurrent.futures as cf,time; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib')); import gerb
a,b=sys.argv[1:3]
def one(n):
    t=time.time(); A=gerb.parse(zipfile.ZipFile(a).read(n).decode('utf8','replace')); B=gerb.parse(zipfile.ZipFile(b).read(n).decode('utf8','replace'))
    d=A[0].symmetric_difference(B[0]); g=[p for p in (d.geoms if hasattr(d,'geoms') else [d]) if not p.is_empty]
    w=0.0                                         # 差异条的最大宽度：能塞进去的圆
    for lim in (.0005,.001,.002,.005,.01,.02,.05,.1,.2):
        if d.buffer(-lim/2).is_empty: break
        w=lim
    big=sorted(g,key=lambda p:-p.area)[:3]
    return n,round(A[0].area,3),round(B[0].area,3),round(d.area,4),w,len(A[1]),len(B[1]),len(A[2]),len(B[2]),[(round(p.area,4),[round(v,2) for v in p.bounds]) for p in big],round(time.time()-t,1)
if __name__=='__main__':
    L=sorted(n for n in zipfile.ZipFile(a).namelist() if n.endswith(('.GTL','.GBL','.G1','.G2','.GTS','.GBS','.GTP','.GTO','.GBO','.GKO')))
    with cf.ProcessPoolExecutor(5) as x:
        for r in x.map(one,L): print(r[0],'面积',r[1],r[2],'差',r[3],'mm²；差异条宽度大于',r[4],'mm；闪点',r[5],r[6],'线段',r[7],r[8],'最大几处',r[9],r[10],'秒',flush=True)
    for n in ('Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL','Drill_PTH_Through_Via.DRL'): q=[[l for l in zipfile.ZipFile(f).read(n).decode().replace('\r','').split('\n') if not l.startswith(';')] for f in (a,b)]; print(n,'孔一样' if q[0]==q[1] else '不同',len(q[0]),'行')
