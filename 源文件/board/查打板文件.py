"""把要拿去打板的文件重新查一遍，不联网，约半分钟：铜皮连没连对、短没短、镂空的缝、印字、元件清单、坐标、钢网。
对照的是画板时的设计数据（“设计”文件夹：四块板各自的 out.json，拼板在 panel.py）。用法 查打板文件.py [放文件的文件夹]，不填就找旁边的“主板”文件夹。
在嘉立创EDA 里手工改过板子以后：重新导出三个文件，“设计”里的数据也要跟着改，再跑这个，不然对不上。"""
import os, sys, subprocess, tempfile, csv
from pathlib import Path
def main():
    H=Path(__file__).resolve().parent; A=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else next((p for p in (H/'../../主板',H/'../结果/主板') if (p/'主板-打板文件.zip').exists()),None)
    if not A: sys.exit('★没找到“主板-打板文件.zip”，把它所在的文件夹写在后面')
    D=H/'设计'; sys.path[:0]=[str(D),str(D/'lib')]; import gerb, gchk4, panel as PN; from shapely.geometry import Polygon
    from concurrent.futures import ThreadPoolExecutor
    d=tempfile.mkdtemp(); gerb.unzip(str(A/'主板-打板文件.zip'),d); bad=[]; run=lambda *a: subprocess.run([sys.executable,'-B',*map(str,a)],capture_output=True,text=True)
    with ThreadPoolExecutor(2) as ex:
        s=ex.submit(run,D/'silkchk4.py',d); q=ex.submit(run,D/'asm4.py',A/'主板-元件清单.xlsx',H/'坐标-原始导出.xlsx',d,d+'/p.csv')
        print('== 铜皮和孔'); r=gchk4.main(d); bad+=[f'{k}：{r[k][:6]}' for k in('断','短','缺') if r[k]]; r['间距']<.12 and bad.append(f'不同的线太近 {r["间距"]}'); r['离边']<.2 and bad.append(f'铜皮离板边太近 {r["离边"]}')
        print('== 外形和镂空的缝'); o=gerb.parse(open(d+'/Gerber_BoardOutlineLayer.GKO').read())[0]; L=sorted(o.geoms if hasattr(o,'geoms') else [o],key=lambda g:-Polygon(g.exterior).area); w=(L[0].bounds[2]-L[0].bounds[0]-PN.W)/2
        ok=all(len(g.interiors)==1 for g in L); B=Polygon(L[0].interiors[0]).buffer(w); [B:=B.difference(Polygon(g.interiors[0]).buffer(w)) for g in L[1:]]; x=B.symmetric_difference(PN.PANEL).area
        print(f'外圈 1 个、镂空 {len(L)-1} 个，{"都闭合" if ok else "★有没闭合的"}；大小 {B.bounds[2]-B.bounds[0]:.2f}×{B.bounds[3]-B.bounds[1]:.2f} 毫米；跟设计差 {x:.2f} 平方毫米（设计 {PN.PANEL.area:.0f}）'); (not ok or len(L)-1!=len(PN.PANEL.interiors) or x>6 or B.bounds[2]-B.bounds[0]>100) and bad.append('外形或镂空跟设计不一样')
        s=s.result(); print('== 印字\n'+s.stdout+s.stderr[-600:],end=''); [bad.append('印字：'+l.strip()) for l in s.stdout.splitlines() if any(float(l.split('印字'+k)[1].split()[0])>m for k,m in(('压到开窗',.05),('压到大孔',.05),('出板',.05)))]; s.returncode and bad.append('印字没查成')
        q=q.result(); print('== 元件清单、坐标、钢网\n'+q.stdout+q.stderr[-600:],end=''); '结论 通过' in q.stdout or bad.append('元件清单或坐标不对')
    rd=lambda f: {x[0]:(x[1],x[2],x[3],float(x[4])%360) for x in list(csv.reader(open(f,encoding='utf-8-sig')))[1:] if x}
    if '结论 通过' in q.stdout and rd(d+'/p.csv')!=rd(A/'主板-贴片坐标.csv'): bad.append('主板-贴片坐标.csv 和原始导出不一样')
    print('★有问题：'+'；'.join(bad) if bad else '打板文件全部通过'); sys.exit(1 if bad else 0)
if __name__=='__main__': main()
