"""把公共头和正文拼起来跑"""
import run_js as J,os
def run(body,args,sec=120):
    p=J.H+'/_tmp.js'; open(p,'w').write(open(J.H+'/pcb_common.js').read()+open(J.H+'/'+body).read()); return J.run('_tmp.js',args,sec)
