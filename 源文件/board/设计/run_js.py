"""跑一段接口脚本，参数走文件（太长的参数分批）"""
import subprocess,json,os
H=os.path.dirname(os.path.abspath(__file__))
def run(js,args,sec=120):
    r=subprocess.run([H+'/lc',str(sec),'invoke','--session',open(H+'/sid').read().strip(),'--timeout',str(sec*1000-3000),'--code-file',H+'/'+js,'--args',json.dumps(args,ensure_ascii=False)],capture_output=True,text=True,cwd=H)
    try: d=json.loads(r.stdout)
    except Exception: raise SystemExit('没有回应：'+r.stdout[:600]+r.stderr[:600])
    if not d.get('ok'): raise SystemExit(json.dumps(d,ensure_ascii=False)[:1500])
    return d['value']
PID=open(H+'/pid').read().strip()
