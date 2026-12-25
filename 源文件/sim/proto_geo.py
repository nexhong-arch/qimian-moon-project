"""样机三维页的数据：在整机数据 view/geo.json 上改——拿掉分电板那一套，放上洞洞板和几块现成小件，换成样机的线、线号、剪线长度。写出 view/geo_p.json"""
import base64, json, math, numpy as np
import proto as PR, proto_draw as DR, ffc
from layout import *
G=json.load(open('../view/geo.json')); W=PR.place_p(); CK=json.load(open('out/proto_check.json')); RT=json.load(open('out/routes_p.json')); CUT={int(k):v for k,v in CK['cut'].items()}
for k in ('psb','ntc','ntcb','bk5','c3'): G['mods'].pop(k)                                                      # C3 先空着，也拿掉
for k in ('strip','mini','fpcb','mos','ksd'):
    m=M[k]; pr=[list(q) for q in m.p if q[1] not in('gold2','void_env')]
    if k=='strip':                                                                                              # 没用到的孔也画出来，好数格子
        for r in PR.ROWS:
            for c in range(1,PR.NC+1):
                x,y=PR.hole(f'{r}{c}'); used=f'{r}{c}' in PR.USED; pr.append(['c','void',round(x,3),round(y,3),1.0,PR.BT,PR.BT+.03,None,0])
                if not used: pr.append(['c','void',round(x,3),round(y,3),1.0,-.08,-.05,None,0])
    G['mods'][k]=dict(title=m.title,status=m.status,src=m.src,mass=m.mass,A=np.round(W[k][:3,:4],5).tolist(),rot=0,p=pr,txt=[list(t) for t in m.txt],pins={n:[*p,*d] for n,(p,d) in m.pins.items()})
e=G['mods']['esp']; e['p']+=[list(q) for q in M['esp'].p[len(e['p']):]]; e['pins'].update({n:[*p,*d] for n,(p,d) in M['esp'].pins.items()}); assert len(e['p'])==len(M['esp'].p) and [list(q) for q in M['esp'].p[:5]]==[list(q) for q in e['p'][:5]]      # 主控：样机多了每个脚上的热缩管和 22 µF
for k in G['mods']: G['mods'][k]['title']=DR.NAME.get(k,G['mods'][k]['title'])
G['mods']['motr']['title']='电机（转的那半）'
mf=MF(); L=[]
for w in PR.W:
    o={k:w[k] for k in('id','a','b','g','awg','col','sig','note','i','pk')}; o.update(an=DR.pin(w['a']) if not w['a'].startswith('strip.') else w['a'][6:]+' 孔',bn=DR.pin(w['b']) if not w['b'].startswith('strip.') else w['b'][6:]+' 孔',od=PR.AWG[w['awg']][1],rot=int(w['id']>PR.NB),st=int(w['step'][0]),cn=w['cn'],cut=CUT.get(w['id'],0))
    r=RT.get(str(w['id']))
    if r: P=np.array(r['pts']); P=(np.c_[P,np.ones(len(P))]@mf.T)[:,:3] if o['rot'] else P; o['p']=np.round(P*100).astype(int).ravel().tolist(); o['L']=r['L']
    L.append(o)
G['wires']=L; G['steps']=['']+[s[2:] for s in(PR.S1,PR.S2,PR.S3,PR.S4,PR.S5)]; G['NB']=PR.NB
# 软排线底座这头：从转接板插座平着出来，折一下，再从缝里下去、绕进水槽
u=np.array([math.cos(rad(PR.FOLD['dir'])),math.sin(rad(PR.FOLD['dir']))]); a=rad(PR.FOLD['a']); er=np.array([math.cos(a),math.sin(a)]); et=np.array([-math.sin(a),math.cos(a)]); q=er*PR.FOLD['r']; end=np.array(PR.POS['fpcb'][:2])-u*13.0; z=25.5
g=2*math.radians((PR.FOLD['a']+PR.FOLD['dir'])/2)-(a+math.pi/2); wb=np.array([math.cos(g),math.sin(g)])                      # 折一次，宽度方向跟着镜像
r1,r2=MC.FFC_R1,MC.FFC_R2; rc=(r1+r2)/2; ru=(r2-r1)/2
rz=np.vstack([ffc._arc((52.2,z-2.3),2.3,math.pi/2,math.pi,10),[[r2,20.]],ffc._arc((rc,20.),ru,0,-math.pi,20)[1:],[[r1,ffc.ZS-3.5]]])
P=[[*end,z+.3],[*(q-u*3.5),z+.3],[*(er*(PR.FOLD['r']+3.5)),z]]; V=[[*wb,0],[*wb,0],[*et,0]]
for r,h in rz: P.append([*(er*r),h]); V.append([*et,0])
P,V=np.array(P),np.array(V); out=float(np.linalg.norm(end-q))+PR.FOLD['r']-52.2+float(np.linalg.norm(np.diff(rz,axis=0),axis=1).sum())+3.5; G['ffc'].update(outer=[np.round(P,3).tolist(),np.round(V,4).tolist()],length=dict(G['ffc']['length'],out=round(out,1)),cores=PR.WO.FFC)
G['heat3']=dict(S=[],n=dict(max=[0]*12,t=[base64.b64encode(bytes(4)).decode()]*3),b=dict(max=[0]*12,t=[base64.b64encode(bytes(4)).decode()]*3),lo=[-76.,-76.,2.],size=[152.,152.,156.],dim=[1,1,1])      # 这块板的发热没重算，不带热图
import proto_text as TX
info={}
for grp,LL in (('已有',TX.HAVE),('第一批买',TX.BUY1),('第二批买',TX.BUY2)):
    for n,sp,qn,do,chk,k,find in LL:
        if k: info[k]=dict(n=n,sp=sp,do=do,chk=chk,grp=grp,find=find)
for a,b in dict(motr='mots',fpcm='fpcb',ld='rbase',led1='led2',led3='led2',led4='led2').items(): info[a]=info[b]
G['info']={k:info.get(k,{}) for k in G['mods']}; assert all(G['info'].values()),[k for k,v in G['info'].items() if not v]
G['ck']=dict(pins=CK['pins'],nets=CK['nets'])
json.dump(G,open('../view/geo_p.json','w'),ensure_ascii=False,separators=(',',':'),default=lambda o:o.item() if hasattr(o,'item') else str(o))
tot=sum(G['ffc']['length'].values()); print('模块',len(G['mods']),'线',len(L),'其中有走线',sum('p' in x for x in L),'；软排线要',round(tot),'mm（买 350，多出',round(350-tot),'）；没有名字的模块',[k for k in G['mods'] if k not in DR.NAME]); print('折角离转接板插座',np.round(q-end,1).tolist())
