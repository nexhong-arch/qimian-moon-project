"""分电板 → 整机模型：把外形、元件方块、焊点、板上印字导成 board.json（整机坐标，毫米；z 从板底算）。
用法 to_model.py <丝印 silk.json> <输出 board.json>"""
import json,sys,math
from bd import *
R4=lambda v: round(float(v),4)
SZ={'0402':(1.0,.5,.35),'0603':(1.6,.8,.5),'0805':(2.0,1.25,1.25),'1206':(3.2,1.6,1.6)}
def dims(p):
    """[(材料, 本体长, 宽, 高, 离板高, 沿本体 x 偏移, y 偏移)]"""
    k=p.key; f=LIB[k]['fpn']; o=[]
    if k[0] in 'RC' and k not in('C_100U','R_050'):
        l,w,h=next(SZ[s] for s in SZ if s in f); h=min(h,.6) if k[0]=='R' else (.5 if '0402' in f else .8 if '0603' in f else h)
        return [('ceramic' if k[0]=='C' else 'dark',l*.62,w,h,0,0,0),('tin',l,w*.98,h*.92,0,0,0)]
    return {'U_BUCK':[('chip',3,3,.95,0,0,0)],'U_EF':[('chip',2,2,.8,0,0,0)],'U_INA':[('chip',4,4,.9,0,0,0)],'U_SW':[('chip',2.9,1.65,1.1,.1,0,0),('tin',2.3,2.8,.2,0,0,0)],'Q_N':[('chip',2.9,1.35,1.0,.1,0,0),('tin',2.3,2.4,.2,0,0,0)],
        'L_33':[('ferrite',8.8,8.2,4.0,0,0,0)],'D_TVS':[('chip',4.3,2.6,2.2,.1,0,0),('tin',5.2,1.5,.5,0,0,0)],'D_SK':[('chip',2.7,1.6,1.1,.1,0,0),('tin',3.7,.6,.3,0,0,0)],'F_4A':[('ceramic',4.2,2.6,2.6,0,0,0),('tin',6.1,2.69,2.68,0,0,0)],
        'F_PTC':[('fuse',2.0,1.6,.7,0,0,0),('tin',3.2,1.58,.62,0,0,0)],'R_050':[('shunt',2.2,1.6,.65,0,0,0),('tin',3.2,1.58,.55,0,0,0)],'J_FFC':[('plastic_white',10.9,4.1,2.0,0,0,.25),('dark',10.4,1.6,1.7,.25,0,-2.6)],
        'C_100U':[('plastic_black',6.6,6.6,.9,0,0,0)]}[k]
P=[];W=[]
for p in PARTS:
    if p.ref[0]=='W': W.append([p.ref,p.nets['1'],R4(p.x),R4(p.y),R4(p.rot%360),p.key,p.note]); continue
    if p.key=='JP':
        for n,m,g,_ in p.pads(): P.append([p.ref,'gold',*map(R4,(g.centroid.x,g.centroid.y,2.4,4.0,p.rot%360,0,.05))])
        continue
    c,s=math.cos(rad(p.rot)),math.sin(rad(p.rot))
    for mat,l,w,h,z,dx,dy in dims(p): P.append([p.ref,mat,*map(R4,(p.x+dx*c-dy*s,p.y+dx*s+dy*c,l,w,p.rot%360,z,z+h))])
    if p.key=='C_100U': P.append([p.ref,'can',R4(p.x),R4(p.y),6.3,0,0,.6,5.5])
desig=set(BYREF); T=[]
for q in json.load(open(sys.argv[1])):
    if q['s']=='t' and (q['t'] not in desig or q['t'] in('JP1',) or q['t'] in('C1','C2','C3') and q['h']>.75 and math.hypot(q['x'],q['y'])>54 and math.degrees(math.atan2(q['y'],q['x']))<70): T.append([q['t'],R4(q['x']),R4(q['y']),round(q['h'],2),R4(q['r'])])
D=dict(T=1.6,R=[R0,R1],A=[A0,A1],cut=[['c',58.0,135,9.6],['c',64.6,66,3.4],['c',64.6,114,3.4],['c',64.6,142,3.4],['s',55.4,90,7.0,14.6],['s',49.0,110,5.0,10.4],['s',68.8,160.4,4.0,8.0]],parts=P,pads=W,txt=T)
json.dump(D,open(sys.argv[2],'w'),ensure_ascii=False,separators=(',',':')); print('方块',len(P),'焊点',len(W),'印字',len(T),[t[0] for t in T]); print('最高',max(q[8] for q in P),'；面积',round(BOARD.area))
