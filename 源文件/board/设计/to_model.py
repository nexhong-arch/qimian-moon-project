"""四块板的设计数据 → 整机模型用的 boards.json（板坐标：元件面朝上看，毫米）。
外形连孔、每个零件的位置、插座每个脚的位置和网络、正面印字，全部从画板数据里取，不手抄"""
import json,os,subprocess,sys,math
H=os.path.dirname(os.path.abspath(__file__)); BS=('main','front','inlet','moon')
if len(sys.argv)>1 and sys.argv[1]=='-one':                                          # 子进程：一块板
    b=sys.argv[2]; os.environ['BD']=f'{H}/{b}'; sys.path.insert(0,H+'/lib'); import bd; O=json.load(open(f'{H}/{b}/out.json')); r3=lambda v:round(float(v),3)
    g=bd.BOARD.simplify(.01); assert g.geom_type=='Polygon'; P=[]
    for q in O['parts']:
        p=bd.Part(q['ref'],q['key'],{},q['x'],q['y'],q['rot']); e=dict(ref=q['ref'],key=q['key'],x=r3(q['x']),y=r3(q['y']),rot=r3(q['rot']%360),label=q['label'])
        if q['key'][:2]=='J_':
            by={}
            for n,_,s,_ in bd.Part(q['ref'],q['key'],{},0,0,0).pads(): by.setdefault(n,[]).append(s.centroid)
            e['pin']={n:[r3(sum(c.x for c in v)/len(v)),r3(sum(c.y for c in v)/len(v)),q['nets'].get(n)] for n,v in by.items()}
        P.append(e)
    print(json.dumps(dict(outline=[[r3(x),r3(y)] for x,y in list(g.exterior.coords)[:-1]],holes=[[[r3(x),r3(y)] for x,y in list(k.coords)[:-1]] for k in g.interiors],area=r3(g.area),screw=O['screw'],hole=O['hole'],head=O['head'],parts=P))); raise SystemExit
import panel as PN
D={b:json.loads(subprocess.run([sys.executable,'-B',__file__,'-one',b],capture_output=True,text=True,check=True).stdout) for b in BS}
import re; src=open(H+'/lib/bd.py').read(); g={}; exec(src[src.index('BODY={'):src.index("TP='TP'")],g)                   # 本体尺寸、高度表
D['BODY']={k:([-v[0],-v[1],v[0],v[1]] if len(v)==2 else list(v)) for k,v in g['BODY'].items()}; D['HGT']=g['HGT']; D['HGT']['TP']=.02
T={b:[] for b in BS}
for t in json.load(open(H+'/silk.json'))['L']:                                         # 印字：拼板坐标 → 板坐标；只要正面
    if t['s']!='t': continue
    from shapely.geometry import Point
    b=min(PN.BO,key=lambda k:PN.BO[k].distance(Point(t['x'],t['y'])))
    if PN.BO[b].distance(Point(t['x'],t['y']))>.1: continue
    x,y=PN.inv(b,t['x'],t['y']); T[b].append([t['t'],round(x,2),round(y,2),t['h'],(t['r']-PN.PL[b][0])%360])
for b in BS: D[b]['txt']=T[b]
json.dump(D,open(sys.argv[1] if len(sys.argv)>1 else '../r4/sim/boards.json','w'),ensure_ascii=False,separators=(',',':'))
for b in BS: print(b,'零件',len(D[b]['parts']),'外形点',len(D[b]['outline']),'孔',len(D[b]['holes']),'面积',D[b]['area'],'字',len(D[b]['txt']))
