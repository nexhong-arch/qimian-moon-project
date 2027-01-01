import jsx,json,base64,sys,os
def go(what,arg=None,dst='exp',ms=60000,sec=150):
    os.makedirs(dst,exist_ok=True); r=jsx.run('pcb_x_body.js',{'what':what,'arg':arg or {},'ms':ms},sec); o={}
    for k in what:
        f=r.get(k)
        if f: p=f'{dst}/{k}_{f["name"]}'; open(p,'wb').write(base64.b64decode(f['b64'])); o[k]=(p,f['size'],f['type'])
        else: o[k]=None
    print(json.dumps(o,ensure_ascii=False),r['bad'][:3]); return o
if __name__=='__main__': go(sys.argv[2:],dst=sys.argv[1])
