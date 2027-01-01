"""导出老格式 .epro：epro.py <工程.eprj3> <存成.epro> <临时文件夹>
软件（4.1.140）导出 .epro 时把铺铜间距固定写成 10 mil，不看工程里设的 7.874（0.2 mm）。
不改的话，导回来查错会多出一千多条；要是再重新铺铜，铜皮会少一圈。这里改回来，再导回软件查一遍。"""
import subprocess,json,sys,os,base64,zipfile,shutil,io,time
H=os.path.dirname(os.path.abspath(__file__))
def lc(sec,*a): return subprocess.run([H+'/lc',str(sec),*a],capture_output=True,text=True,cwd=W)
def opn(p):
    for i in range(3):                                         # 软件第一次启动慢，会超时，等一等再开
        r=lc(75,'open','--path',p)
        try: s=json.loads(r.stdout)['value']['sessionId']
        except Exception: time.sleep(5); continue
        assert run(s,do='ready').get('ok'),'工程没载完'; time.sleep(2); return s
    raise SystemExit('打不开工程：'+r.stdout[:400]+r.stderr[:400])
def run(sid,**a):
    f=W+'/_epro_run.js'; open(f,'w',encoding='utf8').write('const __ARGS='+json.dumps(a,ensure_ascii=False)+';\n'+open(H+'/epro_body.js',encoding='utf8').read())
    r=lc(110,'invoke','--session',sid,'--timeout','105000','--code-file',f); os.remove(f)
    try: d=json.loads(r.stdout)
    except Exception: raise SystemExit('没有回应：'+r.stdout[:400]+r.stderr[:400])
    if not d.get('ok') or d['value']['bad']: raise SystemExit('出错：'+json.dumps(d,ensure_ascii=False)[:900])
    return d['value']
def gap(src):
    """工程里“铺铜到走线/焊盘/过孔”的间距"""
    d=os.path.dirname(src)+'/pcb'; v=set(); doc=None
    for f in os.listdir(d):
        for l in open(d+'/'+f,encoding='utf8'):
            if l.startswith('{"type":"DOCHEAD"'): doc=json.loads(l.split('||')[1].rstrip().rstrip('|'))['docType']      # 封装里也带着一份默认规则，不能算
            if doc=='PCB' and l.startswith('{"type":"RULE"') and 'SAFE' in l.split('||')[0]:
                q=json.loads(l.split('||')[1].rstrip().rstrip('|')); 
                if q['ruleState']=='DEFAULT': c=q['ruleContext']['safeSpacing'][0]['content'][7]; v|={c[0],c[1],c[2],c[5],c[7]}
    assert len(v)==1,v; return v.pop()
def fix(data,g):
    a=zipfile.ZipFile(io.BytesIO(data)); o=io.BytesIO(); n=0
    with zipfile.ZipFile(o,'w',zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d=a.read(i)
            if i.filename.endswith('.epcb'):
                L=d.decode('utf8').split('\n')
                for k,l in enumerate(L):
                    if l.startswith('["RULE","7"'): assert json.loads(l)[4][:2]==['mm',10],l; L[k]=l.replace('["mm",10,',f'["mm",{g},',1); n+=1
                d='\n'.join(L).encode('utf8')
            z=zipfile.ZipInfo(i.filename,i.date_time); z.compress_type=zipfile.ZIP_STORED if i.filename.endswith('/') else zipfile.ZIP_DEFLATED; z.external_attr=i.external_attr; b.writestr(z,d)
    assert n==1,n; return o.getvalue()
def pins(net):
    return {(c['props'].get('Designator'),str(p['number'])):p.get('net') or None for c in json.loads(net)['components'].values() for p in c['pinInfoMap'].values()}
if __name__=='__main__':
    src,dst,W=[os.path.abspath(p) for p in sys.argv[1:4]]; os.makedirs(W,exist_ok=True); back=W+'/epro导回'; assert not os.path.exists(back),'先清掉 '+back; os.makedirs(back)
    try:
        s=opn(src); g=gap(src); d=fix(base64.b64decode(run(s,do='export')['file']),g); open(dst,'wb').write(d); print('导出',dst,len(d),'字节；铺铜间距改成',g,'mil')
        A=run(s,do='check'); run(s,do='import',b64=base64.b64encode(d).decode(),dir=back); q=[os.path.join(r,f) for r,_,fs in os.walk(back) for f in fs if f.endswith('.eprj3')]; assert len(q)==1,q
        B=run(opn(q[0]),do='check'); a,b=pins(A['net']),pins(B['net'])
        for k,v in(('原',A),('导回',B)): open(f'{W}/{k}-gerber.zip','wb').write(base64.b64decode(v['gerber'])); print(k,'原理图查错',len(v['sch']),'板子查错',sum(len(y['list']) for x in v['pcb'] for y in x['list']),'引脚',len(pins(v['net'])))
        bad=[k for k in set(a)|set(b) if a.get(k)!=b.get(k)]; print('引脚接的网络不同',len(bad),bad[:5]); print('两份 Gerber 在',W,'要细比就用 epro_gerber.py')
        assert not bad and not A['pcb'] and not B['pcb'] and not B['sch'],'有对不上的'; print('通过')
    finally: lc(20,'stop')
