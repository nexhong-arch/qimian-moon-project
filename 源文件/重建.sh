#!/bin/zsh
# 改完尺寸或接线后跑这个：零件 → 检查 → 走线 → 发热和五轮仿真 → 打印文件 → 装配模型 → 展示页 → 接线表。约 4 分钟（10 核的 Mac）。
#   尺寸：build/moon_cad.py 开头的 P      模块外形：sim/modules.py      模块摆哪：sim/layout.py      每根线接哪：sim/wires.py
#   主控针脚上的热缩管、往哪边出线（正式版和样机共用）：sim/modules.py 的 esp_joints
#   分电板：电路和板子在嘉立创EDA 专业版的工程里改（“分电板”文件夹有备份），这里的 sim/board.json 是它的外形、元件块和焊盘位置；改完板子要重新导出打板文件，再跑 board/检查/查打板文件.py
#   样机（洞洞板版）的孔位、保险、线和小板位置：sim/proto.py，主控针脚图：sim/proto_esp.py，文字：sim/proto_text.py
# Python 环境（这台 Mac 的 uv 缓存里都有，可以离线装；别的电脑去掉 --offline）：
#   uv venv --offline --python 3.12 ~/moon-env
#   uv pip install --offline --python ~/moon-env/bin/python cadquery==2.8.0 cadquery-ocp==7.9.3.1.1 trimesh==5.2.1 manifold3d==3.5.5 shapely==2.2.0 scipy==1.18.1 rtree==1.4.1 networkx==3.7 numpy==2.5.5 pillow==13.0.0 matplotlib==3.11.2
# 用法：PY=~/moon-env/bin/python ./重建.sh        还要用到 cc（Xcode 命令行工具）和 node
# 打印参数沿用 BASE3MF 那份在 Bambu Studio 里验证过的 P2S 工程（只读，不会改它）。
# 注意：展示页里“对抗记录”和“带我看一遍”的数字是写死在 view/page/content.js 里的，改了设计要对照 log/ 里的新结果手工改。
[[ $PY == */* ]] && PY=${PY:a}; PY=${PY:-python3}
cd "$(dirname "$0")" || exit 1
ROOT=$PWD; LOG=$ROOT/log; OUT=$ROOT/结果; NODE=${NODE:-node}
BASE3MF=${BASE3MF:?先设好 BASE3MF：一份在 Bambu Studio 里存过的 P2S 工程 3mf}
zmodload zsh/parameter
mkdir -p $LOG $OUT build/parts build/hw sim/out print/stl; pids=(); names=(); MAX=5
go(){ local d=$1 n=$2; shift 2; while (( ${#jobstates[(R)running*]} >= MAX )); do sleep 0.2; done; ( cd $ROOT/$d && exec nice -n 10 "$@" ) > $LOG/$n.log 2>&1 & pids+=($!); names+=($n) }   # 最多同时 MAX 个，低优先级
fin(){ local bad=0 i; for i in {1..$#pids}; do if wait $pids[$i]; then echo "  ✓ $names[$i]"; else echo "  ✗ $names[$i]"; tail -6 "$LOG/$names[$i].log"; bad=1; fi; done; pids=(); names=(); [ $bad = 0 ] || { echo "停在这一步，完整记录在 log/"; exit 1 } }
echo "1/5 建零件"
go build 零件1 $PY build.py bowl clamp_ring retainer bracket enc_tray
go build 零件2 $PY build.py ring deck lit insert_front insert_rear charger_tray
go build 零件3 $PY build.py dark partition midplate hub inlet_tray
go build 零件4 $PY build.py cover cradle bush_in bush_out radar_pads hw
go sim 编译 zsh -c 'cc -O3 -march=native -shared -fPIC -o librt.so route.c -lm && cc -O3 -march=native -ffast-math -shared -fPIC -o libfdtd.so fdtd.c'
fin
echo "2/5 走线、检查零件、出打印文件"
go sim 走线 $PY route.py
go build 悬空-碗 $PY islands.py bowl
go build 悬空-其它 $PY islands.py insert_front insert_rear charger_tray inlet_tray ring deck midplate hub retainer clamp_ring bracket enc_tray bush_in bush_out radar_pads cover lit partition cradle dark
go build 打印件 zsh -c "$PY:q export_print.py && cd ../print && $PY:q make3mf.py ${BASE3MF:q} PETG 1-碗和内部件-PETG.3mf && $PY:q make3mf.py ${BASE3MF:q} PLA 2-月亮-PLA.3mf"
go sim 干涉 $PY check2.py static
go sim 装配路径 $PY check2.py path
go sim 外形比对 $PY check2.py outer
go build 壁厚 $PY check_wall.py
go build 悬空-搭桥 $PY hang.py insert_front insert_rear charger_tray inlet_tray midplate retainer bracket enc_tray cover
go build 灯边和屏幕 $PY vis_mesh.py
fin
echo "3/5 发热场（四种情况），同时查电线和转动"
go sim 发热-铜箔和没铜箔 zsh -c "$PY:q heat.py 9 n_foil_rfoil && $PY:q heat.py 9 n_plain"
go sim 发热-盖被子和没散热片 zsh -c "$PY:q heat.py 1.8 b_foil_rfoil && $PY:q heat.py 9 n_foil_rfoil_nohs"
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
go sim 分电板页 $PY board_page.py $OUT/分电板
go sim 样机 zsh -c "$PY:q proto.py && $PY:q proto_route.py && $PY:q proto_check.py && $PY:q proto_esp.py && $PY:q proto_geo.py && $PY:q proto_page.py ${OUT:q}/样机 && cd ../view && $PY:q build.py proto3d.html ${OUT:q}/样机/样机走线-三维.html"
fin
cp print/1-碗和内部件-PETG.3mf print/2-月亮-PLA.3mf $OUT/
echo "好了，都在“结果”文件夹里。切片再查一遍：print/切片检查.sh；页面再测一遍：view/页面测试.sh；打板文件再查一遍：board/检查/查打板文件.py"
