#!/bin/zsh
# 用 Chrome 把展示页（和旁边的主板页）的每个按钮、每个模块、每块板、每根线、每种故障都点一遍。不到 1 分钟。用法：./页面测试.sh <页面.html>
# 要有 node、playwright（PW=playwright 的 index.mjs 路径，不填就用这台机器上现成的）和 Chrome。
f=${1:-${0:a:h}/../结果/掬月-整机仿真.html}; f=${f:a}; cd "${0:a:h}" || exit 1
[ -f "$f" ] || { echo "★没找到页面：$f"; exit 1 }
L=$(mktemp -d); P=(A B C1 C2 C3 C4 D E P1 P2 P3 P4 P5); skip=; [ -f r5.json ] || { P=(${P:#B}); skip="（B 组没测：缺 r5.json，先跑一遍 重建.sh 就有了）"; echo $skip }; bad=0
run(){ local pids=() p i; for p in $@; do node verify.mjs "$f" $p r5.json > $L/$p.txt 2>&1 & pids+=($!); done; for i in {1..$#}; do wait $pids[$i] || bad=1; cat $L/${@[$i]}.txt; done }
run ${P:#P*}; run ${(M)P:#P*}      # 分两批，别一次开太多浏览器
for q in "${f:h}/主板/主板-下单和装机.html" "${f:h}/主板/分开打板/下单和装机-分开打板.html"; do [ -f "$q" ] && { echo "${q:t}"; node board_test.mjs "$q" > $L/zb.txt 2>&1 || bad=1; grep "✗\|★\|通过" $L/zb.txt }; done
[ $bad = 0 ] && echo "页面测试全部通过$skip" || { echo "★有没通过的"; exit 1 }
