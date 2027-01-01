export LC_ALL=zh_CN.UTF-8
P=$(dirname $0)/../cad/bin/python; cd $(dirname $0)
BD=main $P -B lib/view.py 2>/dev/null; BD=main $P -B lib/go.py 2>&1 | grep -v '^$\|到时间' ; BD=main $P -B lib/finish.py 2>&1 | grep -v '^$'
