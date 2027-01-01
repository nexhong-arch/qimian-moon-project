"""软件查错 + 导出的网络表 ↔ 四块板逐脚对比"""
import run_js as J,json,collections,sys
import sch
M=json.load(open('made.json'))
def main():
    v=J.run('drc.js',{'doc':M['pg']['1 供电']},110); json.dump(v,open('sch_drc.json','w'),ensure_ascii=False)
    n=json.loads(v['net']); got={}; fp={}
    for c in n['components'].values():
        r=c['props'].get('Designator'); fp[r]=(c['props'].get('FootprintName'),c['props'].get('Supplier Part'))
        for k,p in c['pinInfoMap'].items(): got[(r,str(p['number']))]=p.get('net') or None
    bad=[]
    for r,p in sch.BRD.items():
        if r not in fp: bad.append((r,'网络表里没有')); continue
        for k in sch.PINS[p['key']]:
            w=p['nets'].get(k); g=got.get((r,k),'没有这个脚')
            if g!=w and not(w is None and (g is None or str(g).startswith('$'))): bad.append((r,k,'应为',w,'实际',g))
        L=sch.PK[p['key']]['lcsc'] if p['key'] in sch.PK and 'lcsc' in sch.PK[p['key']] else None
        if L and fp[r][1]!=L: bad.append((r,'料号',fp[r][1],'应为',L))
    print('网络表元件',len(fp),'/',len(sch.BRD),'脚',len(got),'对不上',len(bad),bad[:20]); print('多出来',[r for r in fp if r not in sch.BRD])
    print('软件查错：',collections.Counter((d.get('type'),d.get('rule')) for d in v['drc']) if isinstance(v['drc'],list) else v['drc'])
    for d in (v['drc'] if isinstance(v['drc'],list) else [])[:12]: print('  ',json.dumps(d,ensure_ascii=False)[:300])
main()
