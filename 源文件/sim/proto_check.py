"""洞洞板核对：1 从铜条、刮断的孔、保险和每根线推出“谁跟谁是通的”，跟一份单独写的“每个焊点应该是什么”比对；
2 相邻两条铜要是被锡连上会怎样；3 每段铜、每根线、每只保险走多少电流、掉多少电压。输出 out/proto_check.json"""
import json, math, sys, itertools, collections, numpy as np
import proto as PR
from proto import W, AWG, RHO, FUSE, CUTS, PADS, ROWS, NC, JUMP
import wires as WO
# ---------------- 1 通断。应该是什么：按每块板自己焊点的用途写，不看接线表
SHOULD={'pdin.V+':'15V','pdin.G':'地','mini.IN+':'15V','mini.IN-':'地','mini.OUT+':'5V','mini.OUT-':'地','esp.5Vin':'5V','amp.VIN':'5V','ksd.a':'15V','pd1.IN+':'15V 过温控','ksd.b':'15V 过温控','pd1.IN-':'地','c2.VBUS':'5V C2 口','c2.GND':'地','foc.VM':'15V 电机','foc.GNDP':'地','foc.GND2':'地',
 'fpcb.V1':'5V 月亮','fpcb.V2':'5V 月亮','fpcb.G1':'地','fpcb.G2':'地','fpcb.LED':'灯-','fpcb.TX':'雷达数据','mos.GND':'地','mos.LED-':'灯-','mos.SIG':'灯调光','fpcm.V1':'5V 月亮','fpcm.V2':'5V 月亮','fpcm.G1':'地','fpcm.G2':'地','fpcm.LED':'灯-','fpcm.TX':'雷达数据',
 'rbase.J17_5V':'5V 月亮','rbase.J17_GND':'地','rbase.J16_GND':'地','rbase.J16_TX0':'雷达数据','oled.VCC':'3.3V','oled.GND':'地','oled.SCL':'B 时钟','oled.SDA':'B 数据','mic.VDD':'3.3V','mic.GND':'地','mic.L/R':'地','mic.SCK':'麦 时钟','mic.WS':'麦 左右','mic.SD':'麦 数据','enc.VCC':'3.3V','enc.GND':'地','enc.SDA':'A 数据','enc.SCL':'A 时钟',
 'amp.GND':'地','amp.BCLK':'喇叭 时钟','amp.LRC':'喇叭 左右','amp.DIN':'喇叭 数据','amp.OUT+':'喇叭+','amp.OUT-':'喇叭-','spk.+':'喇叭+','spk.-':'喇叭-','foc.IN1':'电机 1','foc.IN2':'电机 2','foc.IN3':'电机 3','foc.EN':'电机 使能','foc.nFT':'电机 故障','foc.U':'相 U','foc.V':'相 V','foc.W':'相 W','mots.U':'相 U','mots.V':'相 V','mots.W':'相 W',
 'esp.GND':'地','esp.GNDr':'地','esp.GNDr2':'地','esp.GNDr3':'地','esp.3V3':'3.3V','esp.3V3b':'3.3V','esp.4':'麦 时钟','esp.5':'麦 左右','esp.6':'麦 数据','esp.7':'喇叭 时钟','esp.8':'喇叭 左右','esp.9':'喇叭 数据','esp.10':'电机 3','esp.11':'电机 故障','esp.12':'A 数据','esp.13':'A 时钟','esp.15':'电机 使能','esp.16':'雷达数据','esp.17':'电机 2','esp.18':'电机 1','esp.41':'B 时钟','esp.42':'B 数据','esp.47':'灯调光'}
for i in(1,2,3,4):
    for s in'LR': SHOULD[f'led{i}.+{s}']='5V 月亮'; SHOULD[f'led{i}.-{s}']='灯-'
seg=lambda h: 'C'+h[1:] if False else h
par={}
def find(x):
    par.setdefault(x,x)
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
def join(a,b): par[find(a)]=find(b)
for r in ROWS:
    for c in range(1,NC):
        a,b=f'{r}{c}',f'{r}{c+1}'
        if a in CUTS or b in CUTS: continue                                                                     # 刮断的孔两边不通
        join('strip.'+a,'strip.'+b)
for x in W: join(x['a'],x['b'])
for a,b,_ in JUMP: join(a,b)
for a,b in(('G1','G1'),('V1','V1'),('LED','LED'),('TX','TX'),('V2','V2'),('G2','G2')): join('fpcb.'+a,'fpcm.'+b)   # 软排线
for a,b in(('esp.GND','esp.GNDr'),('esp.GND','esp.GNDr2'),('esp.GND','esp.GNDr3'),('esp.3V3','esp.3V3b'),('mini.IN-','mini.OUT-'),('foc.GND2','foc.GNDP'),('rbase.J17_GND','rbase.J16_GND')): join(a,b)     # 板子自己里面就通的
for i in(1,2,3,4): join(f'led{i}.+L',f'led{i}.+R'); join(f'led{i}.-L',f'led{i}.-R')
bad=[]; g=collections.defaultdict(set); pins={e for x in W for e in(x['a'],x['b']) if not e.startswith('strip.')}|{e for a,b,_ in JUMP for e in(a,b)}
for e in pins:
    if e not in SHOULD: bad.append('没写用途 '+e); continue
    g[find(e)].add(SHOULD[e])
for k,v in g.items():
    if len(v)>1: bad.append('不该通的通了 '+' + '.join(sorted(v)))
name=collections.defaultdict(set)
for k,v in g.items():
    for n in v: name[n].add(k)
for n,k in name.items():
    if len(k)>1: bad.append('该通的没通 '+n+' 分成 '+str(len(k))+' 块')
rail={}
for r in ROWS:
    for c in range(1,NC+1):
        h=f'{r}{c}'
        if h in CUTS: rail[h]='刮断'; continue
        v=g.get(find('strip.'+h),set()); rail[h]=next(iter(v)) if len(v)==1 else '空'
for f,v in FUSE.items():                                                                                         # 保险两头必须一头是总线、一头是去处
    pair=(rail[v['a']],rail[v['b']]); want={'F1':('15V','15V 电机'),'F2':('5V','5V C2 口'),'F3':('5V','5V 月亮')}[f]
    if pair!=want: bad.append(f'{f} 两头不对 {pair}')
print('通断:',bad or f'{len(pins)} 个焊点、{len(name)} 组，全对；没有该通不通、不该通却通的')
print('五条铜:',{r:sorted({rail[f"{r}{c}"] for c in range(1,NC+1)}) for r in ROWS})
# ---------------- 2 焊连了会怎样
def bridge(a,b):
    s={a,b}
    if '刮断' in s or '空' in s: return None
    if a==b: return None
    if '地' in s:
        o=(s-{'地'}).pop(); return {'15V':'15V 直接短路，靠充电头断电','15V 电机':'短路，F1 会断开','5V':'5V 短路，降压板自己保护','5V C2 口':'短路，F2 会断开','5V 月亮':'短路，F3 会断开'}[o]
    if s=={'15V','15V 电机'}: return 'F1 被绕过去，不冒烟但保险没用了'
    if s in({'5V','5V C2 口'},{'5V','5V 月亮'}): return '保险被绕过去，不冒烟但保险没用了'
    if s=={'5V C2 口','5V 月亮'}: return '两路连在一起'
    return '15V 进了 5V：会烧板子'
risk=collections.OrderedDict()
for r in range(PR.NR):
    for c in range(1,NC+1):
        h=ROWS[r]+str(c)
        for q in((r+1,c),):
            if q[0]<PR.NR:
                k=ROWS[q[0]]+str(q[1]); v=bridge(rail[h],rail[k])
                if v: risk.setdefault((ROWS[r]+'–'+ROWS[q[0]],rail[h]+' 碰 '+rail[k],v),[]).append(h)
v=bridge(rail['D4'],rail['D6']); risk[('D4–D6',rail['D4']+' 碰 '+rail['D6'],v)]=['D5']
print('相邻的铜要是连上锡:'); [print('  ',*k,'（',len(v),'处）') for k,v in risk.items()]
assert not any('烧' in k[2] for k in risk),'15V 和 5V 挨着'
# ---------------- 3 电流和压降
R={int(k):v for k,v in json.load(open('out/routes_p.json')).items()}
OUTER=('esp','foc','mic','spk','pd1','c2','pdin','ksd','oled','enc','mots')
def cut(w):                                                                                                     # 剪多长：接到中层板以外的留 70，好让那块板能拿到碗外面焊；都在中层板上的留 25
    if w['id'] not in R: return 0
    a,b=w['a'].split('.')[0],w['b'].split('.')[0]; n=(sum(k in OUTER for k in(a,b))>0); extra=15 if w['id']>PR.NB else 70 if n else 25
    L=R[w['id']]['L']; c0=PR.CUT0.get(w['id'],0); return c0 if c0>=L+min(extra,50) else math.ceil((L+extra)/5)*5       # 发出去的长度只要还富余 50 就不改
x=np.linspace(-1.27,1.27,2001); wd=np.where(np.abs(x)<.5,2.0-2*np.sqrt(np.clip(.25-x*x,0,None)),2.0); Rp=1.72e-5/.035*float(np.sum(1/wd)*(x[1]-x[0]))       # 一个孔距的铜条电阻（2 mm 宽、35 µm 厚、1 mm 孔）
NARROW=.035*1.0/(.0254**2); Imax=lambda dT: .048*dT**.44*NARROW**.725                                           # 最窄处能过多少（IPC-2221 外层）
LOAD=dict(esp=(.12,.40),amp=(.12,1.25),c2=(1.0,1.5),moon=(.24,1.0),foc=(.12,.6),pd1=(1.45,1.6),mosG=(.10,.40))
def solve(use,hot,solder=1.0):
    idx={}; G=[]; I=collections.defaultdict(float)
    n=lambda k: idx.setdefault(k,len(idx))
    def res(a,b,r,tag): G.append((n(a),n(b),1/r,tag))
    for r in ROWS:
        for c in range(1,NC):
            a,b=f'{r}{c}',f'{r}{c+1}'
            if a in CUTS or b in CUTS: continue
            res('strip.'+a,'strip.'+b,Rp*solder,('铜',a,b))
    for f,v in FUSE.items(): res('strip.'+v['a'],'strip.'+v['b'],v['R'][hot],('保险',f,''))
    for w in W[:PR.NSTRIP]:
        if w['g'] not in('P15','P5'): continue
        a,b=(e if not e.startswith('mini.') or e.endswith('+') else 'mini.G' for e in(w['a'],w['b'])); res(a,b,RHO*cut(w)/1000/AWG[w['awg']][0]+.004,('线',w['id'],''))
    I5=0
    for it in range(12):
        I=collections.defaultdict(float)
        for k,p,m in(('esp','esp.5Vin','esp.GND'),('amp','amp.VIN','amp.GND'),('c2','c2.VBUS','c2.GND'),('moon','fpcb.V1','fpcb.G1'),('foc','foc.VM','foc.GNDP'),('pd1','pd1.IN+','pd1.IN-')): I[p]-=use[k]; I[m]+=use[k]
        I['fpcb.G1']-=use['mosG']; I['mos.GND']+=use['mosG']                                                     # 灯的回流不走排线的地，走 LED- 再经灯控小板回来
        res_=[*G,(n('ksd.a'),n('ksd.b'),1/.03,('温控','',''))]; N=len(idx); A=np.zeros((N,N)); b=np.zeros(N)
        for i,j,g_,_ in res_: A[i,i]+=g_; A[j,j]+=g_; A[i,j]-=g_; A[j,i]-=g_
        for k,v in I.items(): b[idx[k]]+=v
        b[idx['mini.IN+']]-=I5; b[idx['mini.G']]+=I5                                                             # 降压板进线电流；出线 5V 用一个很硬的电压源
        big=1e6; o,gm=idx['mini.OUT+'],idx['mini.G']; A[o,o]+=big; A[gm,gm]+=big; A[o,gm]-=big; A[gm,o]-=big; b[o]+=big*5.0; b[gm]-=big*5.0
        for k,v in(('pdin.V+',15.0),('pdin.G',0.0)): A[idx[k],idx[k]]+=big; b[idx[k]]+=big*v
        V=np.linalg.solve(A,b); Io=sum(use[k] for k in('esp','amp','c2','moon')); I5=Io*5/(.91*(V[idx['mini.IN+']]-V[gm]))
    cur=[(tag,g_*(V[i]-V[j])) for i,j,g_,tag in res_]; return idx,V,cur,Io,I5
rep={}
for nm,use,hot in(('平时',{k:v[0] for k,v in LOAD.items()},0),('最大（全都同时到头）',{k:v[1] for k,v in LOAD.items()},1)):
    idx,V,cur,Io,I5=solve(use,hot); v=lambda a,b: V[idx[a]]-V[idx[b]]; Iin=I5+use['pd1']+use['foc']
    ends=dict(主控=v('esp.5Vin','esp.GND'),功放=v('amp.VIN','amp.GND'),C2口=v('c2.VBUS','c2.GND'),月亮=v('fpcb.V1','fpcb.G1'),电机=v('foc.VM','foc.GNDP'),C1板=v('pd1.IN+','pd1.IN-'),降压板=v('mini.IN+','mini.G'))
    st=sorted([(abs(i),t[1]+'–'+t[2]) for t,i in cur if t[0]=='铜'],reverse=True); fz={t[1]:(abs(i),i*i*FUSE[t[1]]['R'][hot]) for t,i in cur if t[0]=='保险'}
    print(f'{nm}: 5V 一共 {Io:.2f} A，降压板进 {I5:.2f} A，充电头要给 {Iin:.2f} A（{Iin*15:.0f} W）'); print('   到各板的电压',{k:round(x,2) for k,x in ends.items()}); print('   铜条最忙的几段',[(b,round(a,2)) for a,b in st[:4]],'；保险',{k:(round(a,2),f'{p*1000:.0f} mW') for k,(a,p) in fz.items()})
    rep[nm]=dict(I5=Io,Iin=Iin,ends=ends,strip=[(b,a) for a,b in st[:6]],fuse=fz)
    if hot==0: assert min(ends[k] for k in('主控','功放','C2口','月亮'))>4.8
    else: assert min(ends[k] for k in('主控','功放','C2口','月亮'))>4.5
chg=[(w['id'],PR.CUT0.get(w['id']),cut(w)) for w in W if w['id'] in R and cut(w)!=PR.CUT0.get(w['id'])]; low=min((cut(w)-R[w['id']]['L'],w['id']) for w in W if w['id'] in R and w['id']<=PR.NB and any(e.split('.')[0] in OUTER for e in(w['a'],w['b']))); print('剪线长度跟发出去的表比:',chg or '没变',f'；要拿到碗外面焊的线，最少还富余 {low[0]:.0f} 毫米（{low[1]} 号）')
print(f'一个孔距的铜条 {Rp*1000:.2f} mΩ；最窄处升 10 °C 能过 {Imax(10):.1f} A、升 20 °C 能过 {Imax(20):.1f} A')
HOT=.72; print('保险在 50 °C 里还能一直过:',{k:f"{v['hold']*HOT:.2f} A（要 {dict(F1=.12,F2=1.5,F3=.24)[k]}，短时 {dict(F1=.6,F2=1.5,F3=1.0)[k]}）" for k,v in FUSE.items()})
assert FUSE['F2']['hold']*HOT>=1.5 and FUSE['F3']['hold']*HOT>=.24 and FUSE['F1']['hold']*HOT>=.12
json.dump(dict(rail=rail,risk=[[*k,len(v)] for k,v in risk.items()],rep=rep,cut={w['id']:cut(w) for w in W if w['id'] in R},nets=len(name),pins=len(pins)),open('out/proto_check.json','w'),ensure_ascii=False,default=float)
sys.exit(1 if bad else 0)
