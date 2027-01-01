"""四块板的工程：在软件里逐块查错、对网络，导出老格式 .epro 再导回来查一遍。
four.py 对号 <四块板工程.eprj3> <临时文件夹>            刚拆完先跑这个（会改工程文件）
four.py <四块板工程.eprj3> <存成.epro> <临时文件夹> [拼板工程.eprj3]
four.py 图 <四块板工程.eprj3> <存成.pdf> <临时文件夹>   原理图导成一个 PDF，要有 pdfunite
整套一起跑用 four_all.sh。
“对号”：软件按图页和顺序给元件编内部编号（Channel ID，像 $3I208），图拆开以后编号变了，PCB 里存的还是旧的，查错会报“网表不一致”。这里从软件读出新编号，写回 PCB。
软件导出 .epro 时会把铺铜间距固定写成 10 mil，这里改回工程里的数（原因见 epro.py）。
每块板的 Gerber、清单、坐标存在 <临时文件夹>/<原|导回>/，拿去跟“分开打板”的文件逐层比（four_cmp.py）。"""
import subprocess,json,sys,os,base64,zipfile,io,time,re,shutil
H=os.path.dirname(os.path.abspath(__file__)); BO=['1-主板','2-进线板','3-月亮板','4-前插口板']
def lc(sec,*a): return subprocess.run([H+'/lc',str(sec),*a],capture_output=True,text=True,cwd=W)
def run(sid,**a):
    f=f'{W}/_run_{time.time_ns()}.js'; open(f,'w',encoding='utf8').write('const __ARGS='+json.dumps(a,ensure_ascii=False)+';\n'+open(H+'/four_body.js',encoding='utf8').read())
    r=lc(150,'invoke','--session',sid,'--timeout','145000','--code-file',f); os.remove(f)
    try: d=json.loads(r.stdout)
    except Exception: raise SystemExit('没有回应：'+r.stdout[:400]+r.stderr[:400])
    if not d.get('ok') or d['value']['bad']: raise SystemExit('出错：'+json.dumps(d,ensure_ascii=False)[:1500])
    return d['value']
def opn(p):
    for i in range(3):                                                              # 软件第一次启动慢，会超时，等一等再开
        r=lc(75,'open','--path',p)
        try: s=json.loads(r.stdout)['value']['sessionId']
        except Exception: time.sleep(5); continue
        v=run(s,do='ready'); assert v.get('ok'),'工程没载完'; time.sleep(2); return s,v
    raise SystemExit('打不开工程：'+r.stdout[:400]+r.stderr[:400])
def gap(src):
    """工程里“铺铜到走线、焊盘、过孔”的间距，四张 PCB 应该一样"""
    d=os.path.dirname(src)+'/pcb'; v=set(); n=0
    for f in os.listdir(d):
        doc=None
        for l in open(d+'/'+f,encoding='utf8'):
            if l.startswith('{"type":"DOCHEAD"'): doc=json.loads(l.split('||')[1].rstrip().rstrip('|'))['docType']; n+=doc=='PCB'
            if doc=='PCB' and l.startswith('{"type":"RULE"') and 'SAFE' in l.split('||')[0]:
                q=json.loads(l.split('||')[1].rstrip().rstrip('|'))
                if q['ruleState']=='DEFAULT': c=q['ruleContext']['safeSpacing'][0]['content'][7]; v|={c[0],c[1],c[2],c[5],c[7]}
    assert len(v)==1,v; return v.pop(),n
def fix(data,g,want):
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
    assert n==want,(n,want); return o.getvalue()
def pins(net): return {(c['props'].get('Designator'),str(p['number'])):p.get('net') or None for c in json.loads(net)['components'].values() for p in c['pinInfoMap'].values()}
def pcbpins(src,n):
    """PCB 里每个焊盘接的网络，直接读工程文件"""
    ref={}; o={}; doc=None
    for l in open(f'{os.path.dirname(src)}/pcb/{n}PCB.epcb2',encoding='utf8'):
        h,_,b=l.rstrip().partition('||'); t=json.loads(h) if h else {}
        if not b.rstrip('|'): continue
        if t['type']=='DOCHEAD': doc=json.loads(b.rstrip('|'))['docType']
        if doc!='PCB': continue
        if t['type']=='ATTR': q=json.loads(b[:-1]); q['key']=='Designator' and ref.__setitem__(q['parentId'],q['value'])
        if t['type']=='PAD_NET': i=json.loads(t['id']); o.setdefault((i[1],str(i[2])),set()).add(json.loads(b[:-1])['padNet'] or None)
    return {(ref[a],p):v for (a,p),v in o.items()}
def boards(src,tag):
    s,v=opn(src); os.makedirs(f'{W}/{tag}',exist_ok=True); R={}; print(f'[{tag}]',[(d['itemType'],d['name']) for d in v['p']['data']])
    for n in BO:
        r=run(s,do='board',name=n,more=True); a=pins(r['net']); c=pcbpins(src,n); err=[x for x in r['sch'] or []]; pe=sum(len(y['list']) for x in r['pcb'] or [] for y in x['list'])
        for k,e in(('gerber','zip'),('bom','xlsx'),('pos','xlsx')): open(f'{W}/{tag}/{n}-{k}.{e}','wb').write(base64.b64decode(r[k]))
        diff=[k for k in set(a)&set(c) if c[k]!={a[k]}]; only=[k for k in set(a)^set(c)]
        print(f'  {n}：图页 {r["pages"]}，PCB“{r["title"]}”；原理图查错 {len(err)}，板子查错 {pe}；引脚 {len(a)}，焊盘 {len(c)}，两边网络不同 {len(diff)} {diff[:4]}，只在一边有 {len(only)} {sorted(only)[:6]}',flush=True); R[n]=dict(net=a,err=err,pe=r['pcb'],diff=diff,only=only)
    return s,R
def renumber(src):
    """软件里读新编号 → 写进 pcb/*.epcb2 的元件记录。只改 Channel ID 这一项"""
    s,_=opn(src); M={}
    for n in BO: M[n]={i:c['props'].get('Channel ID') for i,c in json.loads(run(s,do='net',name=n)['net'])['components'].items()}
    lc(20,'stop'); time.sleep(3)
    for n in BO:
        f=f'{os.path.dirname(src)}/pcb/{n}PCB.epcb2'; L=open(f,encoding='utf8').read().split('\n'); k=same=0
        for i,l in enumerate(L):
            if not l.startswith('{"type":"COMPONENT"'): continue
            h,_,b=l.partition('||'); q=json.loads(b.rstrip()[:-1]); u=q['attrs']['Unique ID']; new=M[n].pop(u); same+=q['attrs']['Channel ID']==new; q['attrs']['Channel ID']=new; k+=1
            L[i]=h+'||'+json.dumps(q,ensure_ascii=False,separators=(',',':'))+'|'
        assert not M[n],('图里有、PCB 里没有',M[n]); open(f,'w',encoding='utf8').write('\n'.join(L)); print(f'{n}：{k} 个元件对好编号，其中 {same} 个本来就一样')
if __name__=='__main__' and sys.argv[1]=='对号':
    src,W=[os.path.abspath(p) for p in sys.argv[2:4]]; os.makedirs(W,exist_ok=True)
    try: renumber(src)
    finally: lc(20,'stop')
elif __name__=='__main__' and sys.argv[1]=='图':
    src,dst,W=[os.path.abspath(p) for p in sys.argv[2:5]]; d=W+'/图'; os.makedirs(d,exist_ok=True)
    try:
        s,_=opn(src); z=zipfile.ZipFile(io.BytesIO(base64.b64decode(run(s,do='pdf')['file']))); k=sorted(i for i in z.namelist() if i.endswith('.pdf')); F=[]      # 软件给的是压缩包，一块板一个 PDF
        assert len(k)==4 and all(i.startswith(f'SCH_{j}') for j,i in enumerate(k,1)),k
        for j,i in enumerate(k,1): F.append(f'{d}/{j}.pdf'); open(F[-1],'wb').write(z.read(i))
        subprocess.run([shutil.which('pdfunite') or '/opt/homebrew/bin/pdfunite',*F,dst],check=True); print('原理图',dst,os.path.getsize(dst),'字节')
    finally: lc(20,'stop')
elif __name__=='__main__':
    src,dst,W=[os.path.abspath(p) for p in sys.argv[1:4]]; os.makedirs(W,exist_ok=True); back=W+'/epro导回'; assert not os.path.exists(back),'先清掉 '+back; os.makedirs(back)
    try:
        s,A=boards(src,'原'); bad=[(n,k) for n,r in A.items() for k in('err','pe','diff','only') if r[k]]
        json.dump({n:dict(err=r['err'],pe=r['pe'],only=sorted(map(str,r['only']))) for n,r in A.items()},open(W+'/查错.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
        g,np=gap(src); d=fix(base64.b64decode(run(s,do='export')['file']),g,np); open(dst,'wb').write(d); print('导出',dst,len(d),'字节；',np,'张 PCB 的铺铜间距改成',g,'mil')
        run(s,do='import',b64=base64.b64encode(d).decode(),dir=back); q=[os.path.join(r,f) for r,_,fs in os.walk(back) for f in fs if f.endswith('.eprj3')]; assert len(q)==1,q
        _,B=boards(q[0],'导回'); bad+=[('导回 '+n,k) for n,r in B.items() for k in('err','pe','diff','only') if r[k]]+[('导回 '+n,'网络和原来不同') for n in BO if A[n]['net']!=B[n]['net']]
        if len(sys.argv)>4:                                                          # 四块合起来跟原来的拼板工程比
            P=pcbpins(os.path.abspath(sys.argv[4]),'主板'); assert all(len(v)==1 for v in P.values()); P={k:next(iter(v)) for k,v in P.items()}        # 直接读文件，不在软件里打开，免得软件的工程列表里多一个
            al={k:v for r in A.values() for k,v in r['net'].items()}; df=[k for k in set(P)|set(al) if P.get(k,0)!=al.get(k,0)]; print('四块合起来',len(al),'个引脚，拼板',len(P),'个，不同',len(df),df[:5]); bad+=[('跟拼板不同',k) for k in df[:5]]
        print('★有问题：'+str(bad) if bad else '全部通过')
    finally: lc(20,'stop')
