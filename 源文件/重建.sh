#!/bin/zsh
# 改完尺寸或接线后跑这个：零件 → 检查 → 走线 → 发热和五轮仿真 → 打印文件 → 装配模型 → 展示页 → 接线表。约 4 分钟（10 核的 Mac）。
#   尺寸：build/moon_cad.py 开头的 P      模块外形：sim/modules.py      模块摆哪：sim/layout.py      每根线接哪：sim/wires.py
#   四块板：电路和板子在嘉立创EDA 专业版里改，底稿是四块拼一张的 board/设计/拼板工程；给人用的是拆开的“栖眠掬月-四块板”，用 board/设计/four_all.sh 从底稿重出。整机模型用的外形、元件和插座位置在 sim/boards.json，由 board/设计/to_model.py 从画板数据导出；
#   改完板子要重新导出打板文件，再用 board/分开打板.py 拆成四份、board/中文元件清单.py 重出中文清单；这里会跑 board/查打板文件.py 和 board/查分开的.py 再查一遍
#   板子的铜皮、焊盘、印字直接从“主板/分开打板”里那四个打板 zip 读：sim/copper.py 量铜皮（供电压降和散热用），board/板面贴图.py 画正反面（展示页用）；元件的样子在 sim/boards.py，board/查三维元件.py 拿真焊盘对一遍方向和大小
# Python 环境（这台 Mac 的 uv 缓存里都有，可以离线装；别的电脑去掉 --offline）：
#   uv venv --offline --python 3.12 ~/moon-env
#   uv pip install --offline --python ~/moon-env/bin/python cadquery==2.8.0 cadquery-ocp==7.9.3.1.1 trimesh==5.2.1 manifold3d==3.5.5 shapely==2.2.0 scipy==1.18.1 rtree==1.4.1 networkx==3.7 numpy==2.5.5 pillow==13.0.0 matplotlib==3.11.2 openpyxl==3.1.5
# 用法：PY=~/moon-env/bin/python ./重建.sh        还要用到 cc（Xcode 命令行工具）和 node
# 打印参数沿用 BASE3MF 那份在 Bambu Studio 里验证过的 P2S 工程（只读，不会改它）。
# 注意：展示页里“对抗记录”和“带我看一遍”的数字是写死在 view/page/content.js 里的，改了设计要对照 log/ 里的新结果手工改。
[[ $PY == */* ]] && PY=${PY:a}; PY=${PY:-python3}
cd "$(dirname "$0")" || exit 1
ROOT=$PWD; LOG=$ROOT/log; OUT=$ROOT/结果; NODE=${NODE:-node}
BASE3MF=${BASE3MF:?先设好 BASE3MF：一份在 Bambu Studio 里存过的 P2S 工程 3mf}
zmodload zsh/parameter
mkdir -p $LOG $OUT build/parts build/hw sim/out print/stl; pids=(); names=(); MAX=5
F=; for d in ../主板 $OUT/主板; do [ -f "$d/主板-打板文件.zip" ] && { F=${d:a}; break }; done; D4=; [ -n "$F" ] && [ -f "$F/分开打板/1-主板/1-主板-打板文件.zip" ] && D4=$F/分开打板
go(){ local d=$1 n=$2; shift 2; while (( ${#jobstates[(R)running*]} >= MAX )); do sleep 0.2; done; ( cd $ROOT/$d && exec nice -n 10 "$@" ) > $LOG/$n.log 2>&1 & pids+=($!); names+=($n) }   # 最多同时 MAX 个，低优先级
fin(){ local bad=0 i; for i in {1..$#pids}; do if wait $pids[$i]; then echo "  ✓ $names[$i]"; else echo "  ✗ $names[$i]"; tail -6 "$LOG/$names[$i].log"; bad=1; fi; done; pids=(); names=(); [ $bad = 0 ] || { echo "停在这一步，完整记录在 log/"; exit 1 } }
echo "1/5 建零件"
go build 零件1 $PY build.py bowl clamp_ring retainer bracket enc_tray
go build 零件2 $PY build.py ring deck lit insert_front insert_rear charger_tray
go build 零件3 $PY build.py dark partition midplate hub spacer_main spacer_front spacer_inlet
go build 零件4 $PY build.py cover cradle bush_in bush_out radar_pads hw
go sim 编译 zsh -c 'cc -O3 -march=native -shared -fPIC -o librt.so route.c -lm && cc -O3 -march=native -ffast-math -shared -fPIC -o libfdtd.so fdtd.c'
fin
echo "2/5 走线、板子铜皮、检查零件、出打印文件"
if [ -n "$D4" ]; then go sim 铜皮 $PY copper.py $D4; go board 板面图 $PY 板面贴图.py $D4 ../view/board_tex.json; else echo "  （没找到“主板/分开打板”里的打板文件，铜皮和板面沿用上次的 sim/copper.json、view/board_tex.json）"; fi
go sim 走线 $PY route.py
go build 悬空-碗 $PY islands.py bowl
go build 悬空-其它 $PY islands.py insert_front insert_rear charger_tray spacer_main spacer_front spacer_inlet ring deck midplate hub retainer clamp_ring bracket enc_tray bush_in bush_out radar_pads cover lit partition cradle dark
go build 打印件 zsh -c "$PY:q export_print.py && cd ../print && $PY:q make3mf.py ${BASE3MF:q} PETG 1-碗和内部件-PETG.3mf && $PY:q make3mf.py ${BASE3MF:q} PLA 2-月亮-PLA.3mf"
go board 三维元件 $PY 查三维元件.py
go sim 干涉 $PY check2.py static
go sim 装配路径 $PY check2.py path
go sim 外形比对 $PY check2.py outer
go build 壁厚 $PY check_wall.py
go build 悬空-搭桥 $PY hang.py insert_front insert_rear charger_tray spacer_main spacer_front spacer_inlet midplate retainer bracket enc_tray cover
go build 灯边和屏幕 $PY vis_mesh.py
fin
echo "3/5 发热场（四种情况），同时查电线和转动"
go sim 发热-铜箔和没铜箔 zsh -c "$PY:q heat.py 9 n_foil && $PY:q heat.py 9 n_plain"
go sim 发热-盖被子和没散热片 zsh -c "$PY:q heat.py 1.8 b_foil && $PY:q heat.py 9 n_foil_nohs"
go sim 电线穿模 $PY wirecheck.py
go sim 软排线 $PY ffc.py
go sim 转动扫掠 $PY check2.py sweep
fin
echo "4/5 五轮仿真"
go sim 第1轮-结构 $PY r1.py
go sim 第2轮-供电 $PY r2.py
go sim 第3轮-发热 $PY r3.py
go sim 第3轮-保护温度 $PY r3b.py
go sim 第4轮-喇叭麦克风 $PY r4_audio.py
go sim 第4轮-电机磁铁 $PY r4_motor.py
go sim 第4轮-雷达穿壳 $PY r4_rf.py
go sim 第4轮-WiFi $PY r4_wifi.py plain foil bad
go sim 第5轮-整夜 zsh -c "$PY:q export_engine.py && $PY:q x_ref.py && cd ../view && $NODE:q x_check.cjs && $NODE:q r5.cjs"
go sim 三维数据 $PY export_geo.py
go sim 发热模型核对-平常 $PY heat_check.py n
go sim 发热模型核对-盖被子 $PY heat_check.py b
fin
echo "5/5 展示页、装配模型、接线表"
go view 展示页 $PY build.py index.html $OUT/掬月-整机仿真.html
go sim 装配模型 zsh -c "$PY:q export_step.py ${OUT:q}/栖眠-掬月-装配.step && $PY:q check_step.py ${OUT:q}/栖眠-掬月-装配.step"
go sim 表格 $PY tables.py $OUT
go sim 主板页 $PY board_page.py $OUT/主板
go sim 主板页-分开打板 $PY board_page.py $OUT/主板/分开打板 分开
[ -n "$F" ] && go board 打板文件 $PY 查打板文件.py $F || echo "  （没找到“主板-打板文件.zip”，打板文件这次没查）"
[ -n "$D4" ] && go board 打板文件-分开的 $PY 查分开的.py $F $D4
fin
$PY board/要买的清单.py $OUT/物料清单.csv $OUT/还要买的东西.xlsx || exit 1
cp print/1-碗和内部件-PETG.3mf print/2-月亮-PLA.3mf $OUT/
echo "好了，都在“结果”文件夹里。切片再查一遍：print/切片检查.sh；页面再测一遍：view/页面测试.sh"
