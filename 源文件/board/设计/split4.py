"""把“四块拼一张”的嘉立创工程拆成四块独立的板，都不带边：split4.py <拼板工程.eprj3> <放新工程的文件夹> [工程名]
每块板一份原理图、一张 PCB。元件、走线、过孔、铺铜、字，一条条照原样搬，坐标不挪，所以跟“分开打板”的文件是同一个原点；
去掉边框、邮票孔、定位孔、对位点，外形换成每块板自己的。原理图第 3 页（三块小板）按框拆成三页，挪到图纸上方，“怎么下单”那框换成新的说法；主板第 1 页的“说明”里加一行怎么下单。
只读原工程，不改它。拆完用 four.py 在软件里打开核对，再导出 .epro。"""
import json,os,sys,re,math,hashlib,collections,shutil,time
from pathlib import Path
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H),str(H/'lib')]
import panel as PN
from shapely.geometry import Point,LineString,Polygon
from shapely.strtree import STRtree
NOW=int(time.time()*1000); STAMP=dict(updateTime=NOW,version=str(NOW))                     # 图纸标题栏的“更新日期”从这里来
K=25.4/1000                                                                         # 软件里是 mil，板子数据是毫米
NAME={'main':'1-主板','inlet':'2-进线板','moon':'3-月亮板','front':'4-前插口板'}
WHAT={'inlet':'到主板：PH2.0 8 芯线，两头带插头（主板 J2）。','moon':'到主板：1.0 间距 6 芯软排线（主板 J1）。','front':'到主板：XH2.54 4 芯线，两头带插头（主板 J4）。'}
NUM={'inlet':'这块板的位号都是 1xx。','moon':'这块板的位号都是 3xx。','front':'这块板的位号都是 2xx。'}
OWN={p['ref']:b for b in PN.PL for p in PN.O[b]['parts']}
uid=lambda *a: hashlib.sha256('|'.join(('掬月四块板',)+a).encode()).hexdigest()[:16]       # 编号固定，重跑还是同一套
dump=lambda q: json.dumps(q,ensure_ascii=False,separators=(',',':'))
def docs(path):
    """文件 → [(文档类型, uuid, [(类型,id,头,内容)])]。删掉的记录（内容是空的）不要，同一个 id 以最后一次为准"""
    D=[]
    for l in open(path,encoding='utf8'):
        l=l.rstrip('\n')
        if not l.strip(): continue
        h,_,b=l.partition('||'); t=json.loads(h); b=b.rstrip(); b=b[:-1] if b.endswith('|') else b; q=json.loads(b) if b else None
        if t['type']=='DOCHEAD': D.append([q['docType'],q['uuid'],collections.OrderedDict()])
        k=(t['type'],t.get('id')); m=D[-1][2]; m.pop(k,None)
        if q is not None: m[k]=(t,q)
    return D
def write(path,D):
    path.parent.mkdir(parents=True,exist_ok=True)
    with open(path,'w',encoding='utf8') as f:
        for _,_,m in D:
            for t,q in m.values(): f.write(dump(t)+'||'+dump(q)+'|\n')
def used(lib,seed):
    """要带上的符号、封装、器件：从用到的编号出发，一层层找下去"""
    ids={u for _,u,_ in lib}; txt={u:' '.join(dump(q) for _,q in m.values()) for _,u,m in lib}; got=set(); go=[u for u in ids if u in seed]
    while go:
        u=go.pop()
        if u in got: continue
        got.add(u); go+=[v for v in re.findall(r'[0-9a-f]{16}',txt[u]) if v in ids and v not in got]
    return [d for d in lib if d[1] in got or d[0] in('FONT','BLOB')]
def pcb(src,b,ub,up):
    lib=[d for d in src if d[0]!='PCB']; P=next(d for d in src if d[0]=='PCB')[2]; Z=PN.BO[b]; zone=Z.buffer(.02); out=collections.OrderedDict(); n=collections.Counter(); nets={''}
    inside=lambda g: zone.contains(g)
    comp={i for (t,i),(_,q) in P.items() if t=='ATTR' and q['key']=='Designator' and OWN.get(q['value'])==b for i in[q['parentId']]}
    keep=set()
    for (t,i),(h,q) in P.items():
        if t=='COMPONENT': ok=i in comp
        elif t=='ATTR': ok=q['parentId'] in comp or not q['parentId']
        elif t=='PAD_NET': ok=json.loads(i)[1] in comp; ok and nets.add(q['padNet'] or '')
        elif t=='LINE': ok=inside(LineString([(q['startX']*K,q['startY']*K),(q['endX']*K,q['endY']*K)]))
        elif t=='VIA': ok=inside(Point(q['centerX']*K,q['centerY']*K))
        elif t=='POUR': ok=inside(Polygon([(x*K,y*K) for x,y in pts(q['path'][0])]).buffer(0)) if q['netName'] else False
        elif t=='FILL':                                                              # 12 层的圆是不镀铜的孔：螺丝孔、定位孔留下，邮票孔不要
            c=q['path'][0]; p=Point(c[1]*K,c[2]*K) if c[0]=='CIRCLE' else None; ok=p is not None and q['layerId']==12 and Z.contains(p) and Z.exterior.distance(p)>c[3]*K+.2
        elif t=='STRING': ok=Z.buffer(.05).contains(Point(q['x']*K,q['y']*K))
        elif t in('PAD','POLY'): ok=False                                            # 边框上的对位点、拼板的外形
        elif t in('POURED','NET','RULE_SELECTOR'): continue                          # 等一下再看
        elif t in('PRIMITIVE','LAYER','LAYER_PHYS','CANVAS','ACTIVE_LAYER','RULE_TEMPLATE','RULE','SILK_OPTS','D3_ATTRIBUTE','PREFERENCE','PANELIZE','DOCHEAD','META'): ok=True
        else: raise SystemExit(f'★不认识的记录 {t}')
        if ok:
            keep.add((t,i)); n[t]+=1
            if t in('LINE','VIA','POUR'): nets.add(q['netName'])
    keep|={k for k in P if k[0]=='POURED' and ('POUR',json.loads(k[1])[1]) in keep}|{k for k in P if k[0]=='NET' and json.loads(k[1])[1] in nets}
    keep|={k for k in P if k[0]=='RULE_SELECTOR' for s in[json.loads(k[1])[1]] if s[0]!='NET' or s[1] in nets}; last=0
    for k,(h,q) in P.items():
        if k not in keep: continue
        h,q=dict(h),dict(q); last=max(last,h.get('ticket',0))
        if k[0]=='DOCHEAD': q.update(STAMP,uuid=up)
        if k[0]=='META': q.update(title=NAME[b]+'PCB',board=ub)
        out[k]=(h,q)
    c=[(round(x/K,3),round(y/K,3)) for x,y in Z.exterior.coords]; c=[p for i,p in enumerate(c) if i==0 or p!=c[i-1]]; assert c[0]==c[-1] and not Z.interiors
    i=uid(b,'外形'); out[('POLY',i)]=({'type':'POLY','ticket':last+1,'id':i},dict(partitionId='',groupId=0,netName='',layerId=11,width=10,path=[*c[0],'L',*(v for p in c[1:] for v in p)],locked=False,zIndex=-1,specialColor=None,polyType='NORMAL'))
    seed=set(re.findall(r'[0-9a-f]{16}',' '.join(dump(q) for (t,_),(_,q) in out.items() if t in('COMPONENT','ATTR')))); n['POURED']=sum(1 for k in keep if k[0]=='POURED'); n['NET']=len(nets)-1
    return used(lib,seed)+[['PCB',up,out]],n,keep
def pts(p):
    """铺铜外框的写法：x y L x y x y … ；带圆弧的按端点算，只用来看它在哪块板上"""
    v=[x for x in p if not isinstance(x,str)]; assert 'ARC' not in p and 'C' not in p,p[:8]; return list(zip(v[::2],v[1::2]))
def sheets(src,ub,us,ug):
    """第 3 页 → 三页。按框的上下范围分，图框每页一份"""
    lib=[d for d in src if d[0]!='SCH_PAGE']; P=next(d for d in src if d[0]=='SCH_PAGE')[2]; R={}
    box={i:(q['dotX1'],q['dotY1'],q['dotX2'],q['dotY2']) for (t,i),(_,q) in P.items() if t=='RECT'}; head={}
    for (t,i),(_,q) in P.items():
        if t=='TEXT':
            m=re.match(r'\d  (进线板|前插口板|月亮板|怎么下单)',q['value'])
            if m: head[m[1]]=next(k for k,(a,b,c,d) in box.items() if a<=q['x']<=c and b<=q['y']<=d)
    assert set(head)=={'进线板','前插口板','月亮板','怎么下单'} and len(box)==4
    spot={i:(q['x'],q['y']) for (t,i),(_,q) in P.items() if t=='COMPONENT'}
    for (t,i),(_,q) in P.items():
        if t=='LINE': spot.setdefault(q['lineGroup'],(q['startX'],q['startY']))
    at=lambda x,y: next((k for k,(a,b,c,d) in box.items() if a<=x<=c and b<=y<=d),None); frame=[i for i,p in spot.items() if p==(0,0)]; assert len(frame)==1
    for b,w in(('inlet','进线板'),('front','前插口板'),('moon','月亮板')):
        me=head[w]; x0,y0,x1,y1=box[me]; dy=1150-y1; out=collections.OrderedDict(); last=0; cnt=collections.Counter(); wide=1635-x1
        for (t,i),(h,q) in P.items():
            h,q=dict(h),dict(q)
            if t=='DOCHEAD': q.update(STAMP,uuid=ug[b])
            elif t=='META': q.update(title='1 '+w,schematic=us[b],zIndex=1)
            else:
                o=i if t in('COMPONENT','WIRE') else q['parentId'] if t=='ATTR' else q['lineGroup'] if t=='LINE' else None
                if o and o not in spot: o=o.split('-')[0]                            # 引脚上的属性，前半截是元件的编号
                if o==frame[0]: pass                                                 # 图框和它的标题栏不动
                elif (at(*spot[o]) if o else i if t=='RECT' else at(q['x'],q['y']))!=me: continue
                else:
                    for k in('y','startY','endY','dotY1','dotY2'):
                        if q.get(k) is not None: q[k]=q[k]+dy
                    if t=='TEXT': q['value']=re.sub(r'^\d  '+w,'1  '+w,q['value'])
                    if t=='RECT': q['dotX2']=1635
            out[(t,i)]=(h,q); cnt[t]+=1; last=max(last,h.get('ticket',0))
        rk=('RECT',head['怎么下单']); tk=next(k for k,(_,q) in P.items() if k[0]=='TEXT' and '怎么下单' in q['value']); sk=next(k for k,(_,q) in P.items() if k[0]=='TEXT' and q['value'].startswith('四块板拼成一张')); y=y0+dy-10
        def put(k,**a):
            nonlocal last; last+=1; h,q=dict(P[k][0]),dict(P[k][1]); i=uid(b,'说明',str(last)); h.update(id=i,ticket=last); q.update(a); out[(k[0],i)]=(h,q); cnt[k[0]]+=1
        put(rk,dotX1=20,dotX2=1635,dotY1=y-115,dotY2=y); put(tk,x=28,y=y-22,value='2  说明')
        for j,s in enumerate(('这块板单独下单：4 层、1.6 毫米厚，不带工艺边，贴片选经济型，只贴正面。','零件都由工厂贴好，不用自己焊任何贴片。'+WHAT[b],NUM[b])): put(sk,x=35,y=y-50-18*j,value=s)
        seed=set(re.findall(r'[0-9a-f]{16}',' '.join(dump(q) for (t,_),(_,q) in out.items() if t in('COMPONENT','ATTR')))); R[b]=(used(lib,seed)+[['SCH_PAGE',ug[b],out]],cnt,'1 '+w)
    return R
def main(src,dst,title='栖眠掬月-四块板'):
    src=Path(src); root=src.parent; J=json.load(open(src,encoding='utf8')); pr=J['profile']; new=Path(dst)/title
    if new.exists(): raise SystemExit(f'已经有 {new}，先挪开再拆')
    ub={b:uid(b,'板') for b in NAME}; up={b:uid(b,'PCB') for b in NAME}; us={b:uid(b,'原理图') for b in NAME}; ug={b:uid(b,'图页') for b in NAME}; us['main']=next(iter(pr['schematics'])); C=collections.Counter()
    P=docs(next((root/'pcb').glob('*.epcb2'))); K_=set()
    for b,n in NAME.items():
        D,c,keep=pcb(P,b,ub[b],up[b]); write(new/'pcb'/f'{n}PCB.epcb2',D); C.update(c); dup=[k for k in keep&K_ if k[0] in('COMPONENT','LINE','VIA','POUR','FILL','STRING','PAD_NET','ATTR','POURED')]; assert not dup,dup[:3]; K_|=keep; print(n,dict(c),'；带的库',len(D)-1)
    old=next(d for d in P if d[0]=='PCB')[2]; left=collections.Counter(k[0] for k in old if k not in K_); print('四块合计',dict(C)); print('没搬的（边框、邮票孔、拼板外形）',dict(left)); print('   没搬的字',[q['text'] for k,(_,q) in old.items() if k not in K_ and k[0]=='STRING']); print('   没搬的铺铜',[q['name'] for k,(_,q) in old.items() if k not in K_ and k[0]=='POUR'],'线',left['LINE'],'过孔',left['VIA'],'元件',left['COMPONENT'])
    S=root/'sch'/pr['schematics'][us['main']]['name']; pages=sorted(pr['sheets'].values(),key=lambda s:s['zIndex']); assert [s['zIndex'] for s in pages]==[1,2,3]
    day=time.strftime('%Y-%m-%d %H:%M:%S'); sh={}; sc={}; pc={}; bo={}
    def ecfg(b):
        f=next(S.glob('*.ecfg')); L=[l for l in f.read_text(encoding='utf8').split('\n') if l.strip()]; o=[]
        for l in L:
            h,_,q=l.partition('||'); t=json.loads(h); q=json.loads(q.rstrip()[:-1] if q.rstrip().endswith('|') else q)
            if t['type']=='DOCHEAD': q.update(STAMP,uuid=us[b],user={'uuid':us[b]})
            if t['type']=='META': q.update(title=NAME[b]+'原理图',board=ub[b])
            o.append(dump(t)+'||'+dump(q)+'|')
        d=new/'sch'/(NAME[b]+'原理图'); d.mkdir(parents=True,exist_ok=True); (d/(NAME[b]+'原理图.ecfg')).write_text('\n'.join(o)+'\n',encoding='utf8')
    for b in NAME: ecfg(b)
    for s in pages[:2]:
        D=docs(S/(s['title']+'.esch2')); m=D[-1][2]; m[('DOCHEAD',None)][1].update(STAMP); k=next((k for k,(_,q) in m.items() if k[0]=='TEXT' and q['value'].startswith('两头带插头的 8 芯线')),None)
        if k: h,q=dict(m[k][0]),dict(m[k][1]); i=uid('main','说明'); h.update(id=i,ticket=max(t.get('ticket',0) for t,_ in m.values())+1); q.update(y=q['y']-32,value='这块板单独下单：4 层、1.6 毫米厚，文件里不带工艺边，贴片选标准型，只贴正面。'); m[('TEXT',i)]=(h,q)
        assert (k is not None)==(s['zIndex']==1); write(new/'sch'/(NAME['main']+'原理图')/(s['title']+'.esch2'),D); sh[s['uuid']]=dict(s,**STAMP)
    for b,(D,c,t) in sheets(docs(S/(pages[2]['title']+'.esch2')),ub,us,ug).items(): write(new/'sch'/(NAME[b]+'原理图')/(t+'.esch2'),D); print(NAME[b],'原理图',dict(c)); sh[ug[b]]=dict(pages[2],uuid=ug[b],title=t,schematic_uuid=us[b],zIndex=1,**STAMP)
    for z,(b,n) in enumerate(NAME.items(),1):
        bo[ub[b]]=dict(uuid=ub[b],title=n,zIndex=z); sc[us[b]]=dict(next(iter(pr['schematics'].values())),uuid=us[b],name=n+'原理图',board=ub[b],**STAMP); pc[up[b]]=dict(uuid=up[b],title=n+'PCB',board=ub[b],parent_uuid='',source='',**STAMP)
    pr.update(boards=bo,schematics=sc,sheets=sh,pcbs=pc,panels={}); J.update(name=title,updated_at=day,content='床头机“掬月”的四块板：主板、进线板、月亮板、前插口板。各自独立，都不带工艺边，分开下单'); (new/f'{title}.eprj3').write_text(json.dumps(J,ensure_ascii=False,indent=2),encoding='utf8')
    m=root/'eprj3-intro.md'
    if m.exists(): shutil.copyfile(m,new/m.name)
    print('新工程',new/f'{title}.eprj3')
if __name__=='__main__': main(*sys.argv[1:])
