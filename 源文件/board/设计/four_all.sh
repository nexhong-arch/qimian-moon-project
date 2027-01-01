#!/bin/zsh
# 从拼板工程整套重出“四块独立的板”：拆 → 对号 → 逐块查错、导出 .epro、导回再查 → 两份都跟“分开打板”的文件逐层比 → 原理图 PDF
# 约一分半。嘉立创EDA 要先关着；底稿（拼板工程/四合一底稿）只读，不会改它，也不在软件里打开
# 用法：PY=带 shapely 和 openpyxl 的 python ./four_all.sh <放结果的新文件夹> <分开打板文件夹>
# 出来三样：栖眠掬月-四块板/（放进 文稿/LCEDA-Pro/projects，软件里直接能开）、四块板-嘉立创工程.epro、四块板-原理图.pdf。“临时”文件夹看完就删，不然软件的工程列表里会多出几个同名的
B=${0:A:h}; OUT=${1:a}; SET=${2:a}; [[ $PY == */* ]] && PY=${PY:a}; PY=${PY:-python3}; T=$OUT/临时; Q=栖眠掬月-四块板; SRC=$B/拼板工程/四合一底稿/栖眠掬月-主板.eprj3
[ -n "$2" ] && [ ! -e "$OUT" ] || { echo "用法：PY=… $0 <放结果的新文件夹> <分开打板文件夹>（结果文件夹不能已经有）"; exit 1 }
mkdir -p $T/试 && cd $T || exit 1
$PY -B $B/split4.py $SRC $OUT || exit 1
$PY -B $B/four.py 对号 $OUT/$Q/$Q.eprj3 $T || exit 1
cp -R $OUT/$Q $T/试/                                                                # 软件打开会动工程文件，查的是这份拷贝
$PY -B $B/four.py $T/试/$Q/$Q.eprj3 $OUT/四块板-嘉立创工程.epro $T $SRC | tee $T/查错.txt; grep -q '^全部通过' $T/查错.txt || exit 1
for i in 原 导回; do $PY -B $B/four_cmp.py $T/$i $SET | tee $T/比-$i.txt; grep -q '^全部通过' $T/比-$i.txt || exit 1; done
$PY -B $B/four.py 图 $T/试/$Q/$Q.eprj3 $OUT/四块板-原理图.pdf $T || exit 1
echo "整套出好了：$OUT"
