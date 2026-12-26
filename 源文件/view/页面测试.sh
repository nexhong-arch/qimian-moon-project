#!/bin/zsh
# 用 Chrome 把展示页（和旁边的分电板页）的每个按钮、每个模块、每根线、每种故障都点一遍。约 1 分钟。用法：./页面测试.sh <页面.html>
# 要有 node、playwright（PW=playwright 的 index.mjs 路径，不填就用这台机器上现成的）和 Chrome。
f=${1:-${0:a:h}/../结果/掬月-整机仿真.html}; f=${f:a}; cd "${0:a:h}" || exit 1
[ -f "$f" ] || { echo "★没找到页面：$f"; exit 1 }
L=$(mktemp -d); P=(A B C1 C2 C3 D); pids=(); for p in $P; do node verify.mjs "$f" $p r5.json > $L/$p.txt 2>&1 & pids+=($!); done
bad=0; for i in {1..$#P}; do wait $pids[$i] || bad=1; cat $L/$P[$i].txt; done
q="${f:h}/分电板/分电板-下单和焊接.html"; [ -f "$q" ] && { node board_test.mjs "$q" > $L/fdb.txt 2>&1 || bad=1; grep "✗\|★\|通过" $L/fdb.txt }
[ $bad = 0 ] && echo "页面测试全部通过" || { echo "★有没通过的"; exit 1 }
