"""把这个文件夹整理成两份能上传的：preview（公开网页，qimian-moon-preview）和 project（私有设计文件，qimian-moon-project）。
用法 python 发布.py <输出文件夹>。输出文件夹里已经有的 .git 会留着，跑完进去 git add -A、commit、push 就行。
只整理床头机这一部分；手机 App、单片机程序、录音、密钥、联网信息都不在这个文件夹里，也不会被带上。
注意：这台 Mac 的 git 会把 github.com 转到镜像站，推送时加 GIT_CONFIG_GLOBAL=/dev/null 直接连 GitHub。"""
import re, shutil, sys
from pathlib import Path
R=Path(__file__).resolve().parent; D=R.parent; OUT=Path(sys.argv[1]); PV,PJ=OUT/'preview',OUT/'project'; URL='https://nexhong-arch.github.io/qimian-moon-preview/'
for p in(PV,PJ): p.mkdir(parents=True,exist_ok=True); [shutil.rmtree(q) if q.is_dir() else q.unlink() for q in p.iterdir() if q.name!='.git']
def rep(s,a,b,n=None): assert (s.count(a)>=1 if n is None else s.count(a)==n),(s.count(a),a[:60]); return s.replace(a,b)
# ---------------------------------------------------------------- 公开网页
(PV/'img').mkdir(); (PV/'files').mkdir(); (PV/'.nojekyll').write_text('')
[shutil.copy(q,PV/'img') for q in sorted((R/'view/首页图').glob('*.jpg'))]
pages=len(re.findall(rb'/Type\s*/Page[^s]',(D/'样机/样机焊接图-打印版.pdf').read_bytes()))
h=(R/'view/page/home.html').read_text(encoding='utf-8').replace('{{URL}}',URL).replace('{{PAGES}}',str(pages)); (PV/'index.html').write_text(h,encoding='utf-8')
shutil.copy(D/'掬月-整机仿真.html',PV/'moon.html')
s=(D/'样机/样机焊接图.html').read_text(encoding='utf-8'); s=rep(s,'样机走线-三维.html','wiring.html'); s=rep(s,'<nav class="nav"><div>','<nav class="nav"><div><a href="./">首页</a>',1)
s=rep(s,'其余照“说明-先看.txt”第六节装。','其余照<a href="files/assembly.txt">装配顺序</a>来。',1); s=rep(s,'见“物料清单.csv”','见<a href="files/parts.csv">正式版物料清单</a>',1); (PV/'solder.html').write_text(s,encoding='utf-8')
w=(D/'样机/样机走线-三维.html').read_text(encoding='utf-8'); w=rep(w,'href="样机焊接图.html"','href="solder.html"',1); (PV/'wiring.html').write_text(w,encoding='utf-8')
b=(D/'分电板/分电板-下单和焊接.html').read_text(encoding='utf-8'); b=rep(b,'<nav class="nav"><div>','<nav class="nav"><div><a href="./">首页</a>',1); b=rep(b,'<h3>怎么传文件</h3>','<h3>怎么传文件</h3><p>要传的三个文件在设计文件夹的“分电板”里，这个网页上没放。</p>',1)      # 打板文件、原理图、工程只放私有仓库
b=re.sub(r'<footer>.*?</footer>','<footer>原理图和嘉立创EDA 工程在设计文件夹的“分电板”里，这个网页上没放。</footer>',b,count=1); (PV/'board.html').write_text(b,encoding='utf-8')
for a,b in(('样机/样机焊接图-打印版.pdf','solder.pdf'),('样机/样机接线表.csv','wires.csv'),('样机/样机模块清单.csv','modules.csv'),('物料清单.csv','parts.csv')): shutil.copy(D/a,PV/'files'/b)
t=(D/'说明-先看.txt').read_text(encoding='utf-8'); i,j=t.index('六、装的顺序'),t.index('七、程序里要加的保护'); a=t[i:j].strip().replace('六、装的顺序','掬月装配顺序（正式版写法；做样机时，分电板换成洞洞板，见焊接图第 9 步）')
(PV/'files/assembly.txt').write_text('\ufeff'+a+'\n',encoding='utf-8'); shutil.copy(R/'view/THREE-LICENSE.txt',PV/'files/three-js-license.txt')      # 别放根目录，GitHub 会当成整个仓库的许可
sys.path.insert(0,str(R/'sim')); import proto_text as TX
row=lambda L: '\n'.join('| '+' | '.join(str(x).replace('|','／') for x in(n,sp,q or '',do or chk or '')) +' |' for n,sp,q,do,chk,_,f in L); T='| 模块 | 认准什么 | 数量 | 干什么用 |\n|---|---|---|---|\n'
README=f"""# 掬月 · 栖眠床头机

一只浅碗，捧着一颗会转的月亮。亮面朝你是夜灯；暗面朝你时，里面的雷达留意呼吸和动静。

**[打开预览]({URL})**

![掬月]({'img/hero.jpg'})

- [整机仿真]({URL}moon.html)：剖开、拆开、看电怎么走，也能拔电源、盖被子试一试
- [样机焊接图]({URL}solder.html)：洞洞板正反面、主控 26 根线怎么焊、九步焊接、每步量什么
- [样机三维走线]({URL}wiring.html)：点一根线，看两头焊哪、剪多长
- [正式分电板]({URL}board.html)：板子正反面、怎么下单、第一次怎么通电、33 根线焊哪。画好了，还没打样
- [焊接图打印版 PDF](files/solder.pdf) · [样机接线表](files/wires.csv) · [样机模块清单](files/modules.csv) · [正式版物料清单](files/parts.csv)

> 现在全是电脑模拟，还没有打印、焊接和实测。页面里的人和睡眠数据是编的样例，不是真人记录。

## 样机的模块

手上已有

{T}{row(TX.HAVE)}

第一批买：先在桌上跑起来

{T}{row(TX.BUY1)}

第二批买：充电口

{T}{row(TX.BUY2)}

## 部署

由 GitHub Pages 从 `main` 分支根目录部署，都是离线能打开的单个网页。三维库用的是 three.js（许可见 files/three-js-license.txt）。
"""
(PV/'README.md').write_text(README,encoding='utf-8')
ICON='<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Ccircle cx=%2716%27 cy=%2712%27 r=%2710%27 fill=%27%23f7e3b8%27/%3E%3Cpath d=%27M2 18h28c0 7-6 12-14 12S2 25 2 18z%27 fill=%27%23a87f58%27/%3E%3C/svg%3E">'
for f in('index.html','moon.html','solder.html','wiring.html','board.html'): q=PV/f; q.write_text(rep(q.read_text(encoding='utf-8'),'<meta charset="utf-8">','<meta charset="utf-8">'+ICON,1),encoding='utf-8')
# ---------------------------------------------------------------- 私有：整套设计文件，去掉这台电脑的路径
for q in D.iterdir():
    if q.name in('.DS_Store',): continue
    (shutil.copytree(q,PJ/q.name,ignore=shutil.ignore_patterns('.DS_Store','__pycache__','log','结果')) if q.is_dir() else shutil.copy(q,PJ/q.name))
for f in [q for e in('*.mjs','*.py','*.sh') for q in PJ.rglob(e) if q.name!='发布.py']:                                                 # 去掉这台电脑的路径
    x=f.read_text(encoding='utf-8'); y=re.sub(r"'/Users/[^']*?/playwright/index\.mjs'","'playwright'",x); y=re.sub(r'\$\{BASE3MF:-/Users/[^}]*\}','${BASE3MF:?先设好 BASE3MF：一份在 Bambu Studio 里存过的 P2S 工程 3mf}',y); y=re.sub(r"B = '/Users/[^']*'","import os; B = os.environ['BASE3MF']",y)
    if y!=x: f.write_text(y,encoding='utf-8'); print('换掉本机路径',f.relative_to(PJ))
bad=[str(q) for p in(PV,PJ) for q in p.rglob('*') if q.is_file() and '.git/' not in str(q) and q.name!='发布.py' and re.search(rb'/Users/[A-Za-z]|@gmail|@qq\.com',q.read_bytes())]; assert not bad,('还有本机路径或邮箱',bad)
(PJ/'README.md').write_text(f"""# 掬月 · 栖眠床头机（设计文件）

公开预览：{URL}

先看 `说明-先看.txt`。

| 在哪 | 是什么 |
|---|---|
| `样机/` | 洞洞板焊接图（网页和 PDF）、三维走线、接线表、模块清单 |
| `分电板/` | 正式版的分电板（5V 降压在板上）：下单和焊接说明、打板文件、元件清单、贴片坐标、原理图、嘉立创工程。还没下单，没通过电 |
| `掬月-整机仿真.html` | 正式版整机仿真，下载后用浏览器打开 |
| `接线表.csv` `物料清单.csv` | 正式版的 68 根线和全部物料 |
| `打印/` | 两个 P2S 工程文件和单个 STL |
| `模型/` | 整机 STEP |
| `图片/` `检查记录/` | 截图；干涉、走线、仿真、样机核对的原始输出 |
| `源文件/` | 参数模型、仿真、页面代码；改完跑 `重建.sh`，要重新上传跑 `发布.py` |

全是电脑里算和画的，还没有打印、焊接和实测。

这里只有床头机这一部分。手机 App、单片机程序、录音、密钥和设备联网信息都没有放进来。
""",encoding='utf-8'); (PJ/'.gitignore').write_text('.DS_Store\n__pycache__/\n源文件/log/\n源文件/结果/\n源文件/build/parts/\n源文件/build/hw/\n源文件/sim/out/\n*.so\n',encoding='utf-8')
for p in(PV,PJ): f=[q for q in p.rglob('*') if q.is_file() and '.git/' not in str(q)]; print(p.name,len(f),'个文件',round(sum(q.stat().st_size for q in f)/1e6,1),'MB，最大',max((q.stat().st_size,q.name) for q in f))
