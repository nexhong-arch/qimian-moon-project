"""自己画的四块板：主板 / 前插口板 / 进线板 / 月亮板。外形、孔、每个零件的位置、插座每个脚的位置全部来自画板数据 boards.json（由 主板/设计脚本/to_model.py 导出），这里只管把零件画成小方块。
局部坐标 = 板坐标：元件面朝上看，板子背面 z=0，元件朝 +z。主板拆成几个“看得见的块”（主控、功放、电机驱动、降压、测温），位置都跟着主板走"""
import json, math, os
from modules import M, Mod, add, D, E, B
BD_=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'boards.json'))); BODY,HGT=BD_['BODY'],BD_['HGT']; TB=1.6
MATED=dict(XH=10.0,PH=8.2,MX=6.2)                                             # 插头插到底以后，线从多高的地方出来（离板面）
PLUG=dict(XH=(2.54,4.9,5.75),PH=(2.0,3.9,4.5),MX=(1.25,3.1,3.6))              # 间距、两头多出来的长度、厚度
# 本体大小照采购清单里的封装画；哪头是负极、1 脚在哪个角，照真焊盘画（board/查三维元件.py 会对一遍）
C04=set('C_100N C_100P C_10N C_1U C_220P C_2N2 C_470N'.split())                  # 0402 的电容，其余是 0603；电阻反过来：只有 R_39K 是 0603
QFN=dict(U_BUCK=(3.0,1),U_EF=(2.0,1),U_INA=(4.0,1),U_AMP=(3.0,-1),U_PD=(3.0,-1))       # 边长；1 脚圆点在左上还是左下
class Draw:
    """零件自己的坐标 → 板坐标"""
    def __init__(s,m,p): s.m,s.x,s.y,s.r=m,p['x'],p['y'],p['rot']; a=math.radians(p['rot']); s.c,s.s=math.cos(a),math.sin(a)
    def at(s,x,y): return s.x+x*s.c-y*s.s, s.y+x*s.s+y*s.c
    def b(s,mat,x0,x1,y0,y1,z0,z1,tag=None):
        x,y=s.at((x0+x1)/2,(y0+y1)/2); s.m.p.append(('q',mat,round(x,3),round(y,3),round(x1-x0,3),round(y1-y0,3),round(s.r%360,2),round(TB+z0,3),round(TB+z1,3),tag)); return s
    def bc(s,mat,cx,cy,l,w,z0,z1,tag=None): return s.b(mat,cx-l/2,cx+l/2,cy-w/2,cy+w/2,z0,z1,tag)
    def cyl(s,mat,x,y,d,z0,z1,tag=None): x,y=s.at(x,y); s.m.c(mat,x,y,d,TB+z0,TB+z1,tag); return s
def two(d,h,L=1.6,W=.8,mat='ceramic',mid=.62): d.bc('tin',0,0,L,W,0,h*.92); d.bc(mat,0,0,L*mid,W*.98,0,h)      # 两头带锡的贴片件
def legs(d,n,pitch,half,wx=.35,ly=.9,h=.35):                                       # 上下两排脚
    for i in range(n):
        for s in(-1,1): d.bc('tin',(i-(n-1)/2)*pitch,s*half,wx,ly,0,h)
def sock(d,p,fam):
    """立式贴片插座 + 已经插好的插头；返回每个脚的出线点"""
    n=sum(1 for k in p['pin'] if int(k)<=int(p['key'][4:])); pit,ex,dp=PLUG[fam]; H=HGT[p['key']]; b=BODY[p['key']]; w=(n-1)*pit+ex; y0=b[1]+(.15 if fam!='XH' else .1); y1=y0+dp; cy=(y0+y1)/2; mt=MATED[fam]
    d.b('plastic_white',-w/2,w/2,y0,y1,0,H,'sock').b('dark',-w/2+.7,w/2-.7,y0+.7,y1-.7,H,H+.02)
    for k,(x,y,_) in p['pin'].items():
        if int(k)<=n: d.bc('tin',x,(y1+b[3])/2,.5,max(b[3]-y1,.3),0,.35)
        else: d.bc('tin',x*.99,y,.9,2.2,0,1.2)
    d.b('plug',-w/2+.55,w/2-.55,y0+.6,y1-.6,H+.02,mt,'plug')
    for k,(x,_,net) in p['pin'].items():
        if int(k)<=n: X,Y=d.at(x,cy); d.m.pin(f"{p['ref']}.{k}",X,Y,TB+mt,(0,0,1)); d.bc('tin',x,cy,.5,.5,H+.02,H+.06).bc('plug_tin',x,cy,.5,.5,mt,mt+.03)      # 插座里的针、插头上的线口
def part(m,p,tag=None):
    k=p['key']; d=Draw(m,p); h=HGT.get(k,.55 if k[0]=='R' else .85)
    if k=='TP': return                                                        # 测试点就是一块露铜，贴图里有
    elif k=='U_ESP':
        d.b('pcb_black',-9,9,-9.11,16.39,0,.8,'ant'); d.b('esp_can',-7.9,7.9,-8.35,9.25,.8,3.1,'soc')
        for x in(-6.6,-3.4,-.2,3.0): d.b('gold',x,x+.5,11.2,15.4,.8,.84)
        for a,c in((-6.6,-2.9),(-.2,3.5)): d.b('gold',a,c,15.0,15.5,.8,.84)
        d.b('gold',-3.4,.3,11.0,11.5,.8,.84)
    elif k[:2]=='J_' and k[2:4] in PLUG: sock(d,p,k[2:4])
    elif k=='J_FFC': d.b('plastic_white',-5.45,5.45,-2.0,2.3,0,2.0,'zif').b('dark',-5.2,5.2,-3.45,-2.0,.6,2.0).b('tin',-3,3,1.9,2.6,0,.3)
    elif k=='J_USBC':
        sg=-1 if round(p['rot'])==0 else 1; m.usbc(p['x'],p['y']+sg*5.09,sg,TB+1.63,L=7.35)
        for i in '1234': x,y=p['pin'][i][:2]; d.bc('tin',x,y,.7,1.5,-1.9,.5)
    elif k=='L_33': d.bc('ferrite',0,0,8.0,8.0,0,h).cyl('ferrite2',0,0,5.6,h,h+.05).b('tin',-4.45,-4.0,-1.6,1.6,0,.9).b('tin',4.0,4.45,-1.6,1.6,0,.9)
    elif k in('C_100U','C_220U'): d.bc('plastic_black',0,0,6.6,6.6,0,.9).cyl('alu',0,0,6.3,.6,h).b('dark',1.35,2.4,-1.95,1.95,h,h+.02).b('tin',-3.35,-2.4,-.4,.4,0,.4).b('tin',2.4,3.35,-.4,.4,0,.4)      # 黑条在负极
    elif k=='SW_K': d.bc('steel',0,0,4.0,3.0,0,1.5).cyl('plastic_black',0,0,1.6,1.5,2.0)
    elif k=='F_4A': two(d,h,6.1,2.7,'fuse',.72)
    elif k=='F_PTC': two(d,h,3.2,1.6,'ptc_y',.7)
    elif k=='R_050': two(d,h,3.2,1.6,'shunt',.7)
    elif k=='D_TVS': d.bc('tin',0,0,5.1,1.5,0,.4).bc('chip',0,0,4.3,2.6,.1,h).b('mark',-1.65,-1.2,-1.28,1.28,h,h+.02)
    elif k=='D_SK': d.bc('tin',0,0,3.7,.6,0,.4).bc('chip',0,0,2.7,1.6,.1,h).b('mark',-1.05,-.75,-.78,.78,h,h+.02)
    elif k=='D_LED': two(d,.6,1.6,.8,'led_g',.55)
    elif k in('C_10U50','C_22U25'): two(d,h,3.2,1.6)
    elif k=='C_22U0805': two(d,h,2.0,1.25)
    elif k=='U_LDO': d.bc('chip',0,0,3.5,6.5,.1,h,tag).bc('tin',-2.65,0,1.7,3.0,0,.4); [d.bc('tin',2.65,y,1.6,.75,0,.4) for y in(-2.3,0,2.3)]
    elif k=='U_DRV': d.bc('chip',0,0,9.7,4.4,.1,h,tag).cyl('mark',-4.0,-1.5,.6,h,h+.02); legs(d,14,.65,2.75,.28,1.0,.35)
    elif k in QFN: w,t=QFN[k]; d.bc('chip',0,0,w,w,.05,h,tag).cyl('mark',-w*.33,t*w*.33,.3 if w<2.5 else .4,h,h+.02)
    elif k in('U_SW','U_ESD'): d.bc('chip',0,0,2.9,1.6,.05,h,tag).cyl('mark',-1.05,-.42,.35,h,h+.02); [d.bc('tin',x,t*1.12,.4,.65,0,.3) for t in(-1,1) for x in(-.95,0,.95) if not(k=='U_SW' and t>0 and x==0)]      # U_SW 五只脚
    elif k=='Q_N': d.bc('chip',0,0,1.3,2.9,.05,h,tag).bc('tin',-.95,0,.6,.4,0,.3); [d.bc('tin',.95,y,.6,.4,0,.3) for y in(-.95,.95)]
    elif k=='FB': two(d,h,1.6,.8,'ferrite')
    elif k=='RT_10K': two(d,.8,1.6,.8,'led_g')
    elif k in C04: two(d,.5,1.0,.5)
    elif k[:2]=='C_': two(d,.8,1.6,.8)
    elif k[:2]=='R_': L,w,t=(1.6,.8,.45) if k=='R_39K' else (1.0,.5,.35); d.bc('tin',0,0,L,w,0,t*.9).bc('chip',0,0,L*.62,w,0,t)
    else: raise KeyError(k)
def pcb(m,b,mat='pcb_green'):
    q=BD_[b]; m.T=TB; m.p.append(('g',mat,q['outline'],0,TB,'pcb',q['holes']))
SEE=dict(esp={'U10'},amp={'U9','C36','C37','C38','C39','R22','FB1','FB2'},foc={'U8','C30','C31','C32','C33','C34','C35','R20','R21','F2'},bk5={'U1','L1','C1','C2','C3','C4','C5','C6','C7','C8','C9','C10','C11','R1','R2','R3','R4','R5'},ntcb={'RT1'})
OWN={r:k for k,v in SEE.items() for r in v}
m=add(Mod('main','主板',D,'自己画的四层板：主控、功放、电机驱动、5V 降压、三路开关都在上面，出线全是插座',31)); pcb(m,'main'); m.heat={'pcb':1.0}
add(Mod('esp','主控 ESP32-S3（在主板上）',D,'ESP32-S3-WROOM-1 模组，天线伸出板边',3)).heat={'soc':1.0}
add(Mod('amp','功放（在主板上）',D,'MAX98357A 裸芯片',.2)).heat={'chip':1.0}
add(Mod('foc','电机驱动（在主板上）',D,'MS8313 裸芯片，和你手上那块 SimpleFOC Mini 同一颗',.6)).heat={'chip':1.0}
add(Mod('bk5','5V 降压（在主板上）',D,'TPS56836 + 3.3 µH 电感，15V 转 5.1V',2.2)).heat={'chip':1.0}
add(Mod('ntcb','板上测温电阻（在主板上）',D,'10k 3435，焊在降压芯片旁边',.1))
for p in BD_['main']['parts']:
    k=OWN.get(p['ref'],'main'); M[k].T=TB; part(M[k],p,'chip' if p['ref'] in('U1','U8','U9') else None)
U1_=Mod('u1','降压芯片',D,'TPS56836',.1); U1_.T=TB; [part(U1_,p) for p in BD_['main']['parts'] if p['ref']=='U1']                 # 发热计算要单独知道芯片在哪
for key,b,t,src,g in (('front','front','前插口板（C2、C3）','自己画的小板：两个 Type-C 母座 + 一个 4 芯插座',7),('inlet','inlet','进线板','自己画的小板：Type-C 进线、取电芯片、保险、防静电 + 一个 8 芯插座',7),('moonb','moon','月亮板','自己画的小板：软排线座、储能电容、调光管、雷达和 4 段灯带的插座',6)):
    m=add(Mod(key,t,D,src,g,**({'rot':1} if key=='moonb' else {}))); pcb(m,b); [part(m,p) for p in BD_[b]['parts']]; m.heat={'pcb':1.0}
# 板面的铜皮、焊盘、印字不在这里画：展示页用 board/板面贴图.py 从打板文件画出来的真实贴图
M['esp'].t('ESP32-S3-WROOM-1',49.2,-10,TB+3.12,1.3,0,'#4a4a4a')
if __name__=='__main__':
    for k in('main','esp','amp','foc','bk5','ntcb','front','inlet','moonb'): print(k,'小块',len(M[k].p),'出线点',len(M[k].pins),'字',len(M[k].txt))
