"""样机焊接页 + 接线表 + 模块清单。用法 proto_page.py <输出文件夹> [三维页的链接]。数据全部来自 proto.py / proto_check.json / proto_text.py"""
import csv, json, math, sys, collections, html
from pathlib import Path
import proto as PR, proto_draw as DR, proto_text as TX, proto_esp as PE
from proto import W, FUSE, PADS
OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True); LINK3D=sys.argv[2] if len(sys.argv)>2 else '样机走线-三维.html'
CK=json.load(open('out/proto_check.json')); CUT={int(k):v for k,v in CK['cut'].items()}; E=html.escape; NAME,pin=DR.NAME,DR.pin
CN={v:k for k,v in dict(红='#d7263d',黑='#1b1b1f',橙='#ff7a1a',黄='#ffd400',绿='#17b35a',蓝='#2b8cff',紫='#9b5de5',白='#f2f2f2',青='#19d3e6',粉='#ff5fa2',棕='#8a5a33',黄绿='#b7e34b').items()}
SK={PR.S1:'s1',PR.S2:'s2',PR.S3:'s3',PR.S4:'s4',PR.S5:'s5'}
amp=lambda x: '信号' if x<.005 else (f'{x:.2f}'.rstrip('0').rstrip('.') if x>=.01 else '0.01')
def end(e): k,n=e.split('.',1); return (NAME[k],n+' 孔' if k=='strip' else pin(e))
short=[w for w in W if w['note']=='板上短接']; real=[w for w in W if w not in short]; strip=[w for w in W if 'strip.' in w['a']+w['b'] and w in real]
assert len(real)==len(CUT)==62 and len(strip)==19, (len(real),len(CUT),len(strip))
hole_of=lambda w: next(e[6:] for e in(w['a'],w['b']) if e.startswith('strip.')); far=lambda w: next(e for e in(w['a'],w['b']) if not e.startswith('strip.'))
# ------------------------------------------------------------------ 表格文件
def save(n,head,rows):
    with open(OUT/n,'w',newline='',encoding='utf-8-sig') as f: c=csv.writer(f); c.writerow(head); c.writerows(rows)
    print(n,len(rows),'行')
STEPN={s['k']:s['t'] for s in TX.STEPS}
rows=[]
for w in W:
    (a,an),(b,bn)=end(w['a']),end(w['b']); s=w in short
    rows.append([w['id'],w['step'][2:],a,an,b,bn,w['sig'],'—' if s else CN[w['col']],'—' if s else w['awg'],'' if s else CUT[w['id']],amp(w['i']),amp(w['pk']),w['note'],'月亮里' if w['id']>PR.NB else '底座里'])
for k,v in FUSE.items(): rows.append([k,'焊保险','洞洞板',v['a']+' 孔','洞洞板',v['b']+' 孔',v['name']+'，去'+v['to'],'—','—','','','',v['buy'],'底座里'])
for a,b,n in PR.JUMP: rows.append(['短线','3 月亮和灯'[2:],NAME['fpcb'],pin(a),NAME['fpcb'],pin(b),n+'连起来','—','24',15,'','','裸线或剪下来的电阻脚都行','底座里'])
for i,(n,s,i0,pk) in enumerate(PR.WO.FFC): rows.append([f'排{i+1}','月亮和灯',NAME['fpcb'],f'{i+1} 号孔',NAME['fpcm'],f'{6-i} 号孔（以量出来的为准）',s,'—','1.0 间距',350,amp(i0),amp(pk),'6 芯是同一根扁线' if i==0 else '','底座到月亮'])
save('样机接线表.csv',['编号','哪一步','从','从·焊点','到','到·焊点','信号','颜色','线号 AWG','剪多长 mm','平时电流 A','最大电流 A','备注','在哪'],rows)
tot=collections.Counter(); num=collections.Counter()
for w in real: k=(w['awg'],CN[w['col']]); tot[k]+=CUT[w['id']]; num[k]+=1
stock=[(g,c,num[(g,c)],math.ceil(L*1.15/100)*100) for (g,c),L in sorted(tot.items())]
M=[]
for grp,L in (('已有',TX.HAVE),('第一批买：先在桌上跑起来',TX.BUY1),('第二批买：充电口',TX.BUY2)):
    for n,sp,q,do,chk,_,find in L: M.append([grp,n,sp,q,do,chk,find])
for g,c,n,L in stock: M.append(['导线',f'AWG{g} {c}',f'{n} 根',f'{L} mm','每根剪多长见接线表','已多算一成半',''])
M.append(['装外壳时再买',TX.LATER,'','','','','']); M+= [['这次不用买',x,'','','','',''] for x in TX.SKIP]
save('样机模块清单.csv',['分类','名称','认准什么','数量','干什么用','到手先看','搜什么'],M)
# ------------------------------------------------------------------ 网页
sw=lambda w: f'<i class="sw" style="background:{w["col"]}"></i>{CN[w["col"]]} {w["awg"]}'
badge=lambda w: f'<b class="no" style="background:{w["col"]};color:{DR.ink(w["col"])}">{w["id"]}</b>'
def tr(w,first='ab'):
    a,b=(w['a'],w['b']) if not w['b'].startswith('strip.') else (w['b'],w['a']); (an,ap),(bn,bp)=end(a),end(b); t=E(w['note']) if w['note'] and w not in short else ''
    return f'<tr data-w="{w["id"]}"><td>{badge(w)}</td><td>{E(an)} <strong>{E(ap)}</strong></td><td>{E(bn)} <strong>{E(bp)}</strong></td><td class="c">{sw(w) if w in real else "短线"}</td><td class="n">{CUT.get(w["id"],"—")}</td></tr>'+(f'<tr class="nt2" data-w="{w["id"]}"><td></td><td colspan="4">{t}</td></tr>' if t else '')
HEAD='<thead><tr><th>号</th><th>从</th><th>到</th><th>线</th><th class="n">剪多长<small>毫米</small></th></tr></thead>'
def table(ws): return f'<div class="tw"><table>{HEAD}<tbody>{"".join(tr(w) for w in ws)}</tbody></table></div>'
RO='CABDE'; order=sorted(strip,key=lambda w:(RO.index(hole_of(w)[0]),int(hole_of(w)[1:])))
def btr(w): h=hole_of(w); n,p=end(far(w)); return f'<tr data-w="{w["id"]}"><td class="h">{h}</td><td>{badge(w)}</td><td>{E(n)} <strong>{E(p)}</strong></td><td class="c">{sw(w)}</td><td class="n">{CUT[w["id"]]}</td></tr>'
half=(len(order)+1)//2; BH='<thead><tr><th>孔</th><th>号</th><th>另一头接到</th><th>线</th><th class="n">剪多长</th></tr></thead>'
btab='<div class="two">'+''.join(f'<div class="tw"><table class="bt">{BH}<tbody>{"".join(btr(w) for w in part)}</tbody></table></div>' for part in(order[:half],order[half:]))+'</div>'
ftab='<div class="fu">'+''.join(f'<div><b class="fz">{k}</b><span><strong>{v["a"]} 和 {v["b"]}</strong>，护 {E(v["to"])}<br>{E(v["buy"])}</span></div>' for k,v in FUSE.items())+'</div>'
dia=collections.defaultdict(list); [dia[k].append(d) for k,d in DR.dias()]
def step(i,s):
    k=s['k']; ws=[w for w in W if SK[w['step']]==k and w not in short]; base=[w for w in ws if w['id']<=PR.NB]; moon=[w for w in ws if w['id']>PR.NB]
    figs=''.join(f'<figure>{d.svg()}<figcaption>{E(d.title)}</figcaption></figure>' for d in dia.get(k,[]))
    if k=='fit': figs=f'<div class="two"><figure>{DR.plan(1)}<figcaption>中层板上面</figcaption></figure><figure>{DR.plan(0)}<figcaption>中层板下面，从上往下看</figcaption></figure></div>'
    ck=''.join(f'<li><span>{E(a)}</span><b>{E(b)}</b></li>' for a,b in s['ck']); wt=(f'<details open><summary>这一步的 {len(ws)} 根线</summary>{table(base)}'+(f'<h4>月亮里的 {len(moon)} 根</h4>{table(moon)}' if moon else '')+'</details>') if ws else ''
    return f'<article class="st" id="{k}"><label class="hd2"><input type="checkbox" data-s="{k}"><span class="sn">{i}</span><h3>{E(s["t"])}</h3></label><div class="g2{"" if figs else " one"}"><div class="ga"><ol>{"".join(f"<li>{d}</li>" for d in s["do"])}</ol>{f"""<p class="warn">{E(s["warn"])}</p>""" if s.get("warn") else ""}<div class="ck"><h4>量一量</h4><ul>{ck}</ul></div></div>{f"""<div class="gf">{figs}</div>""" if figs else ""}{f"""<div class="gt">{wt}</div>""" if wt else ""}</div></article>'
def etr(n,i): w=W[i-1]; e=PE.far(i); k,p=end(e); s=DR.pin('esp.'+n).split(' ',1); return f'<tr data-w="{i}"><td class="h">{E(s[0]) if n[0] in "G35" and not n.isdigit() else n}{f" <small>{E(s[1])}</small>" if len(s)>1 and not n.isdigit() else ""}</td><td>{badge(w)}</td><td>{E(k)} <strong>{E(p)}</strong></td><td class="c">{sw(w)}</td><td class="n">{CUT[i]}</td></tr>'
def esp():
    X=TX.ESP; R=PE.rows(); h=(len(R)+1)//2; H='<thead><tr><th>脚</th><th>号</th><th>另一头接到</th><th>线</th><th class="n">剪多长</th></tr></thead>'
    ck=''.join(f'<li><span>{E(a)}</span><b>{E(b)}</b></li>' for a,b in X['ck']); tab='<div class="two">'+''.join(f'<div class="tw"><table class="et">{H}<tbody>{"".join(etr(*r) for r in q)}</tbody></table></div>' for q in(R[:h],R[h:]))+'</div>'
    return f'<h2>主控 ESP32 怎么接</h2>'+''.join(f'<p>{x}</p>' for x in X['lead'])+f'<div class="g2 eg"><div class="ga"><ol>{"".join(f"<li>{x}</li>" for x in X["do"])}</ol><p class="warn">{X["warn"]}</p><p class="nt">{X["note"]}</p></div><div class="gf"><figure>{PE.back()}<figcaption>针脚图：板子翻过来，针脚朝上</figcaption></figure><div class="inf np" aria-live="polite">{TIP0}</div></div><div class="gt"><div class="ck"><h4>没通电时量一量</h4><ul>{ck}</ul></div></div></div><div class="two sv"><figure>{PE.side_solder()}<figcaption>焊的时候，从侧面看</figcaption></figure><figure>{PE.side_fit()}<figcaption>装进碗里以后，从侧面看</figcaption></figure></div><h4>按脚排的 26 根线</h4><p class="np">从上往下数，左边一排先列完，再到右边一排，都按元件面朝自己说。<a href="{LINK3D}#m=esp">在三维图里看主控</a></p>{tab}'
TIP0='点一个编号，看这根线从哪到哪、剪多长。'
def icon(k):
    if k in FUSE: v=FUSE[k]; d=v['dia']; return f'<svg viewBox="-8 -8 16 22"><path d="M-2.5 {d/2-1}V13M2.5 {d/2-1}V13" stroke="#aab2bb" stroke-width=".8"/><circle r="{d/2}" fill="#e8b13a" stroke="#8f6a14" stroke-width=".4"/><text y=".4" font-size="3.4" font-weight="700" text-anchor="middle" dominant-baseline="central" fill="#3b2a00">{k}</text></svg>'
    if k=='strip': return DR.board().replace('class="bd front"','class="mini"')
    return DR.thumb(k) if k else ''
def mod(L,buy): return '<div class="ml">'+''.join(f'<div class="mi"><div class="pic">{icon(k)}</div><div><h4>{E(n)}{f"<em>×{q}</em>" if q and str(q)!="1" else ""}</h4><p>{E(sp)}</p>{f"<p class=do>{E(do)}</p>" if do else ""}{f"<p class=ch>{E(chk)}</p>" if chk else ""}{f"<p class=se>搜：{E(find)}</p>" if find else ""}</div></div>' for n,sp,q,do,chk,k,find in L)+'</div>'
rail=''.join(f'<li><b style="--c:{c}">{r}</b>{t}</li>' for r,c,t in (('A',DR.RC['A'],'15V'),('B',DR.RC['B'],'电机 15V'),('C',DR.RC['C'],'地'),('D',DR.RC['D1'],'左 C2 口 5V，右 月亮 5V'),('E',DR.RC['E'],'5V')))
info={w['id']:f'{w["id"]} 号线：{" ".join(end(w["a"]))} → {" ".join(end(w["b"]))}，{CN[w["col"]]}色 {w["awg"]} 号，剪 {CUT[w["id"]]} 毫米，平时 {amp(w["i"])}{" A" if w["i"]>=.005 else ""}' for w in real}
typ,mx=CK['rep']['平时'],CK['rep']['最大（全都同时到头）']
T=Path('../view/page/proto.html').read_text(encoding='utf-8')
for k,v in dict(CSSD=DR.CSS+PE.CSS,ESP=esp(),TIP0=TIP0,FRONT=DR.board(),OVER=DR.overview(),BACK=DR.board(True),RAIL=rail,BTAB=btab,FTAB=ftab,TPLF=DR.template(),TPLB=DR.template(True),STEPS=''.join(step(i+1,s) for i,s in enumerate(TX.STEPS)),NSTEP=str(len(TX.STEPS)),HAVE=mod(TX.HAVE,0),BUY1=mod(TX.BUY1,1),BUY2=mod(TX.BUY2,1),NH=str(len(TX.HAVE)),LATER=E(TX.LATER),SKIP=''.join(f'<li>{E(x)}</li>' for x in TX.SKIP),DIFF=''.join(f'<li>{E(x)}</li>' for x in TX.DIFF),STOCK=''.join(f'<li><i class="sw" style="background:{next(w["col"] for w in real if CN[w["col"]]==c)}"></i>{c} {g} 号<b>{L/1000:.1f} 米</b></li>' for g,c,n,L in stock),INFO=json.dumps(info,ensure_ascii=False),L3D=LINK3D,PINS=str(CK['pins']),NETS=str(CK['nets']),ITYP=f"{typ['Iin']:.1f}",WTYP=f"{typ['Iin']*15:.0f}",WMAX=f"{mx['Iin']*15:.0f}",NW=str(len(real))).items(): assert f'{{{{{k}}}}}' in T,k; T=T.replace(f'{{{{{k}}}}}',v)
import re; left=re.findall(r'\{\{\w+\}\}',T); assert not left,left
(OUT/'样机焊接图.html').write_text(T,encoding='utf-8'); print('样机焊接图.html',round(len(T.encode())/1024),'KB')
