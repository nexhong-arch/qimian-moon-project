#!/bin/zsh
# 用 Bambu Studio 命令行把两个打印文件都切一遍，再读 G-code 核对时间、用料和支撑位置。约 1 分钟。
# 先跑过 ../重建.sh 再用。不会打开软件窗口，也不会给打印机发任务。用法：PY=~/moon-env/bin/python ./切片检查.sh
[[ $PY == */* ]] && PY=${PY:a}; PY=${PY:-python3}
cd "$(dirname "$0")" || exit 1
B=/Applications/BambuStudio.app/Contents/MacOS/BambuStudio
cut1(){ rm -rf "check-$1"; mkdir "check-$1"; $B --debug 2 --arrange 0 --orient 0 --slice 0 --export-3mf sliced.3mf --outputdir "$PWD/check-$1" "$PWD/$2" > "check-$1/slice.log" 2>&1 || { echo "$2 切片失败"; tail -5 "check-$1/slice.log"; return 1 } }
cut1 PETG 1-碗和内部件-PETG.3mf & a=$!; cut1 PLA 2-月亮-PLA.3mf & b=$!
wait $a; ra=$?; wait $b; rb=$?; [ $ra = 0 ] && [ $rb = 0 ] || exit 1
echo "两个文件都切片成功"; for j in PETG PLA; do echo "== $j"; $PY gcheck.py $j || exit 1; done; echo "== 月亮的支撑落在哪"; $PY capsup.py; echo "== 碗和水面的支撑落在哪"; $PY bowlsup.py
