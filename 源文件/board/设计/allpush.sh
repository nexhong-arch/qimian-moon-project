#!/bin/zsh
# 线、孔、铺铜 → 重开 → 查错 → 读回核对 → 导出 Gerber → 独立核对
cd $(dirname $0); P=../cad/bin/python; export LC_ALL=zh_CN.UTF-8
$P -B push_e.py 2>&1 | grep -v 好 | cut -c1-200; $P -B push_f.py 2>&1 | cut -c1-200
$P -B -c "
import jsx,json; print(jsx.run('reopen_body.js',{},60)); v=jsx.run('pcb_drc_body.js',{'ms':90000},115); json.dump(v,open('pcb_drc.json','w'),ensure_ascii=False); r=v['r']; print('DRC',[(g.get('name') or g.get('title'),[(x.get('name') or x.get('title'),len(x['list'])) for x in g['list']]) for g in r])" | cut -c1-900
$P -B rb.py; for b in main front inlet moon; do $P -B edachk.py $b > $b/eda.txt 2>&1 & done
( rm -rf exp/g; rm -f exp/getGerberFile_*; $P -B export.py exp getGerberFile | cut -c1-160; $P -B -c "
import sys,glob; sys.path.insert(0,'../eda'); import gerb; gerb.unzip(glob.glob('exp/getGerberFile_*')[0],'exp/g')"; $P -B gchk4.py exp/g 2>&1 | tail -16 | cut -c1-400 ) & wait
for b in main front inlet moon; do head -6 $b/eda.txt | cut -c1-200; done
