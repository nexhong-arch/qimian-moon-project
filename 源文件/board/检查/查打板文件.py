"""把要拿去打板的文件重新查一遍，不联网，几秒钟：铜皮连没连对、短没短、板子多大、印字、元件清单、坐标、钢网。
对照的设计在 board/place.py（每个元件的位置和网络）。用法 查打板文件.py [放文件的文件夹]，不填就找旁边的“分电板”文件夹。
在嘉立创EDA 里改过板子以后：重新导出三个文件，place.py 也要跟着改，再跑这个。"""
import os, re, sys, subprocess, tempfile
from pathlib import Path
H=Path(__file__).resolve().parent; A=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else next((p for p in (H/'../../../分电板',H/'../../结果/分电板') if (p/'分电板-打板文件.zip').exists()),None)
if not A: sys.exit('★没找到“分电板-打板文件.zip”，把它所在的文件夹写在后面')
os.chdir(H); sys.path[:0]=[str(H),str(H/'board')]; import gerb, gchk
d=tempfile.mkdtemp(); gerb.unzip(A/'分电板-打板文件.zip',d); bad=[]
print('== 铜皮和孔'); r=gchk.main(d); bad+=[f'{k}：{r[k]}' for k in('断','短','缺') if r[k]]
if r['间距']<.12: bad.append(f'不同的线太近 {r["间距"]}')
print('== 板子大小'); o=gerb.parse(open(d+'/Gerber_BoardOutlineLayer.GKO').read())[0].bounds; w,h=o[2]-o[0],o[3]-o[1]; print(f'连线宽一起量 {w:.2f}×{h:.2f}，实际 {w-.254:.2f}×{h-.254:.2f} 毫米'); (w>100 or h>100) and bad.append('超过 100 毫米，进不了嘉立创 10 厘米那一档')
print('== 印字',flush=True); subprocess.run([sys.executable,'silkchk.py',d],check=True)
print('== 元件清单、坐标、钢网',flush=True); q=subprocess.run([sys.executable,'asm_chk.py',str(A/'分电板-元件清单.xlsx'),str(H.parent/'坐标-原始导出.xlsx'),d,d+'/p.csv'],capture_output=True,text=True); print(q.stdout+q.stderr); '结论 通过' in q.stdout or bad.append('元件清单或坐标不对')
if '结论 通过' in q.stdout and open(d+'/p.csv',encoding='utf-8-sig').read()!=open(A/'分电板-贴片坐标.csv',encoding='utf-8-sig').read(): bad.append('分电板-贴片坐标.csv 和原始导出不一样')
print('★有问题：'+'；'.join(bad) if bad else '打板文件全部通过'); sys.exit(1 if bad else 0)
