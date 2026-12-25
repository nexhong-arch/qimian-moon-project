"""栖眠 · 掬月  第二版：外形不动，里面按五轮红蓝对抗的结论改  (CadQuery)
单位 mm；z=0 是桌面；正面(充电口) 朝 -Y；月亮绕 Z 轴转动。
所有零件都建在“装配位置”，导出打印件时再摆平。
带 ★ 的尺寸来自照片估算或未购零件，打印前先用卡尺核对。
"""
import math, numpy as np, cadquery as cq
from cadquery import Vector as V

P = dict(
 # ---- 碗（固定外壳）
 Rw=74.0, Hw=27.0, ea=19.5, eb=25.0, zb=5.0, H=42.0, Rl=72.6, wall=2.4,
 # ---- 水面
 water=38.0, ring_bot=34.0, Rs=46.6, gap=0.8, rip_amp=1.75, rip_dec=0.55, rip_pitch=5.75, rip_c0=2.1, rip_low=0.75, rip_peak=1.25,
 # ---- 月亮
 R=64.0, T=66.0, n=2.3, sink=12.0, tilt=8.0, t_lit=1.26, t_dark=1.52,
 # ---- 高度分层
 cover_z=(2.5,5.0), mid_z=(22.0,24.0), deck_z=(34.5,38.0),
 # ---- 轴承 6809ZZ 45x58x7（要买）  配合间隙为 PLA 首样假设
 brg=(45.0,58.0,7.0), brg_z=24.0, seat_d=58.20, shaft_d=44.90,
 # ---- 2804 电机（规格书）
 mot_d=34.5, mot_h=15.0, mag_d=12.0, mag_h=4.5, rotor_z=31.5,
 # ---- 充电口 / 进线
 zport=17.0, port_pitch=17.0, port_plane=65.3, boss_plane=64.5,
 # ---- 屏幕窗（0.91 寸 OLED，藏在碗壁后）
 oled_z=30.0, oled_win=(25.0,8.4), oled_skin=0.60,
 stop_deg=170.0, pin_r=31.0, pin_a=177.0,
)
P['zc'] = P['water']-P['sink']+P['R']*math.cos(math.radians(P['tilt']))   # 月心高度
TOP = P['zc']+P['R']

# ------------------------------------------------------------------ 基础工具
def seg_line(a,b): return cq.Edge.makeLine(a,b)
def edge_spline(pts,t0=None,t1=None):
    v=[V(*p) for p in pts]
    return cq.Edge.makeSpline(v,tangents=(V(*t0),V(*t1)) if t0 else None)
def revolve(parts,axis='Z',angle=360.0,start=0.0):
    """parts: [('L',[p..])|('S',[p..],t0,t1)] 用 (r,h) 坐标；绕 Z 或 Y 轴旋转成实体"""
    f=(lambda p:(p[0],0.0,p[1])) if axis=='Z' else (lambda p:(p[0],p[1],0.0))
    es=[]
    for s in parts:
        q=[f(p) for p in s[1]]
        if s[0]=='L': es+= [seg_line(V(*a),V(*b)) for a,b in zip(q[:-1],q[1:]) if (V(*a)-V(*b)).Length>1e-6]
        else: es.append(edge_spline(q,f(s[2]) if len(s)>2 else None,f(s[3]) if len(s)>2 else None))
    w=cq.Wire.assembleEdges(es)
    ax=V(0,0,1) if axis=='Z' else V(0,1,0)
    s=cq.Workplane(obj=cq.Solid.revolve(w,[],angle,V(0,0,0),ax))
    return s.rotate((0,0,0),(0,0,1),start) if start else s
def poly_rev(pts,**k): return revolve([('L',list(pts)+[pts[0]])],**k)
def ring(r0,r1,z0,z1): 
    w=cq.Workplane('XY',origin=(0,0,z0)).circle(r1)
    return (w.circle(r0) if r0>0 else w).extrude(z1-z0)
def sector(r0,r1,z0,z1,a0,a1): return poly_rev([(r0,z0),(r1,z0),(r1,z1),(r0,z1)],angle=a1-a0,start=a0)
def box(x0,x1,y0,y1,z0,z1): return cq.Workplane('XY').box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
def cyl(x,y,d,z0,z1): return cq.Workplane('XY',origin=(x,y,z0)).circle(d/2).extrude(z1-z0)
def cone(x,y,d0,d1,z0,z1): return cq.Workplane(obj=cq.Solid.makeCone(d0/2,d1/2,z1-z0,V(x,y,z0),V(0,0,1)))
def hexa(x,y,af,z0,z1,rot=0): return cq.Workplane('XY',origin=(x,y,z0)).transformed(rotate=(0,0,rot)).polygon(6,af/math.cos(math.pi/6)).extrude(z1-z0)
def pol(r,a): return r*math.cos(math.radians(a)), r*math.sin(math.radians(a))
def pill_y(L,h,y0,y1,x=0,z=0):   # 沿 Y 方向的胶囊形柱
    return cq.Workplane('XZ',origin=(x,max(y0,y1),z)).slot2D(L,h).extrude(abs(y1-y0))
def slot_xy(L,w,z0,z1,x,y,rot): return cq.Workplane('XY',origin=(x,y,z0)).transformed(rotate=(0,0,rot)).slot2D(L,w).extrude(z1-z0)
def moonframe(w): return w.rotate((0,0,0),(1,0,0),P['tilt']).translate((0,0,P['zc']))   # 月亮局部坐标 -> 世界

# ------------------------------------------------------------------ 碗的轮廓
def bowl_r(z):
    z=np.asarray(z,float); Rc=P['Rw']-P['ea']
    lo=Rc+P['ea']*np.sqrt(np.clip(1-((P['Hw']-z)/P['eb'])**2,0,1)); up=P['Rw']-(P['Rw']-P['Rl'])*((z-P['Hw'])/(P['H']-P['Hw']))**2
    return np.where(z<=P['Hw'],lo,up)
def bowl_slope(z,h=1e-3): return (bowl_r(np.asarray(z)+h)-bowl_r(np.asarray(z)-h))/(2*h)
def bowl_inner(z,t=None):   # 同高度处内壁半径（按法向壁厚折算）
    t=P['wall'] if t is None else t; s=bowl_slope(z); return bowl_r(z)-t*np.sqrt(1+s*s)
WIN_H=11.0; LIP=1.2; RIN=P['Rl']-P['wall']
def outer_solid(dr=0.0,z0=None,z1=None):
    z0=P['zb'] if z0 is None else z0; z1=P['H']-LIP if z1 is None else z1
    z=np.linspace(z0,z1,46); pts=[(float(bowl_r(a))-dr,float(a)) for a in z]
    return revolve([('L',[(0,z0),pts[0]]),('S',pts),('L',[pts[-1],(0,z1),(0,z0)])])
def bowl_shell():
    zt=P['H']-LIP; z=np.linspace(P['zb'],zt,46); o=[(float(bowl_r(a)),float(a)) for a in z]; ro=o[-1][0]; ri=ro-P['wall']; led=P['ring_bot']
    zi=np.linspace(P['zb'],led-3.0,34); inn=[(float(bowl_inner(a)),float(a)) for a in zi]
    lip=[(ro-LIP+LIP*math.cos(a),zt+LIP*math.sin(a)) for a in np.linspace(0,math.pi,9)]
    rl=ri-2.1                                                              # 承托水面外圈的台阶
    zc=led-(float(bowl_inner(led-3.0))-rl)                                  # 45° 斜面起点
    k=[p for p in inn if p[1]<zc-0.2]; p0=(float(bowl_inner(zc)),zc)
    k.append(p0)
    return revolve([('S',o),('S',lip,(0,1),(0,-1)),('L',[lip[-1],(ri,led),(rl,led),(rl,led-0.01),p0]),('S',k[::-1]),('L',[k[0],o[0]])]), rl
def ripple(r):
    r=np.asarray(r,float); r0=P['Rs']+P['gap']/2; ph=(r-r0-P['rip_c0'])/P['rip_pitch']; k=np.clip((r-r0)/(RIN-r0),0,1)
    return P['water']-P['rip_low']+P['rip_amp']*(1-P['rip_dec']*k)*(0.5+0.5*np.cos(2*np.pi*ph))**P['rip_peak']

# ------------------------------------------------------------------ 固定部分
TABS=(50,118,230,310); BRK=(27,66,114,142,218,322); BRK_PSB=(66,114,142); POSTS=(45,135,225,315); R_TAB=54.5; R_BRK=64.6; R_POST=58.0; R_FOOT=53.0; FEET=(0,38,90,142,180,218,270,322)
def bowl():
    b,rl=bowl_shell(); solid=outer_solid(dr=0.6,z1=P['mid_z'][0])
    for a in BRK:                                                          # 中层板的支耳：下面 45°，不用支撑
        br=poly_rev([(61.4,22.0),(61.4,18.0),(74.5,4.9),(74.5,22.0)],angle=12.4,start=a-6.2).intersect(solid); x,y=pol(R_BRK,a)
        b=b.union(br).cut(cyl(x,y,2.6,11.5,22.1))
    a=AMP_POS[1]; b=b.cut(sector(66.0,69.3,30.0,34.3,a-9.4,a+9.4))          # 承托台阶在功放板这里让一小段，板子才放得下去
    for a in TABS:                                                         # 底盖的螺母耳：直接贴着热床打
        t=box(50.0,62.0,-6.5,6.5,5.0,8.6).edges('|Z and <X').fillet(3.0).intersect(ring(0,61.8,5.0,8.6)).rotate((0,0,0),(0,0,1),a); x,y=pol(R_TAB,a)
        b=b.union(t).cut(cyl(x,y,3.4,4.9,9)).cut(hexa(x,y,5.75,6.5,9,a))
    # 充电口：内侧平台 + 胶囊窗
    full=outer_solid(dr=0.6,z1=26.0)
    b=b.union(box(-31.5,31.5,-80,-P['boss_plane'],8.0,23.6).intersect(full)); b=b.cut(pill_y(56.0,WIN_H,-90,-40,0,P['zport']))
    b=b.union(box(-17,17,P['boss_plane'],80,8.0,23.6).intersect(full)); b=b.cut(pill_y(24.0,WIN_H,40,90,0,P['zport']))
    b=b.cut(box(-27.6,-24.0,-68.0,-58.0,13.4,15.9).intersect(outer_solid(dr=1.3)))      # 快充小板前角让位：只挖里面，外皮留 1.2
    b=b.cut(box(SPK[0]-.35,SPK[0]+8,SPK[3]-8,SPK[3]+.35,4.0,21.9).intersect(outer_solid(dr=1.35,z1=22.0)))                # 喇叭后角让位
    # 屏幕窗：内侧挖薄到 0.6，外表面完全不动
    w,h=P['oled_win']; zo=P['oled_z']; skin=revolve([('L',[(55,24.0),(float(bowl_r(24.0))-P['oled_skin'],24.0)]),('S',[(float(bowl_r(a))-P['oled_skin'],float(a)) for a in np.linspace(24.0,38.6,16)]),('L',[(float(bowl_r(38.6))-P['oled_skin'],38.6),(55,38.6),(55,24.0)])])
    pk=cq.Workplane('XZ',origin=(0,-60,zo)).rect(w,h).workplane(offset=11.6).rect(w,h).loft(ruled=True)
    wedge=cq.Workplane('YZ',origin=(-w/2,0,0)).polyline([(-60,zo-h/2),(-76,zo-h/2),(-76,zo+h/2),(-71.2,zo+h/2),(-60,zo+h/2+11.2)]).close().extrude(w)
    b=b.cut(wedge.intersect(skin))
    # 屏幕板放进来的让位（含台阶开口），板 38x12★
    seat=cq.Workplane('YZ',origin=(-19.8,0,0)).polyline([(-60,23.7),(-73,23.7),(-73,zo+6.3),(-71.2,zo+6.3),(-70.0,zo+7.4),(-60,zo+7.4)]).close().extrude(39.6)
    b=b.cut(seat.intersect(outer_solid(dr=1.45,z0=20,z1=40)))
    return b
def insert(n=3,rear=False):
    """可换接口片：充电板定型后只重打这一片（正面 3 口 / 背面 1 口进线）。口子是喇叭口，摸黑好插"""
    L=56.0 if not rear else 24.0; cl=0.15; pl=P['port_plane']; bp=P['boss_plane']; z=P['zport']; h=WIN_H-2*cl; bk=-bp+1.7
    b=pill_y(L-2*cl,h,-90,bk,0,z).intersect(outer_solid(dr=0.05))
    b=b.union(box(-(L/2-4.5),L/2-4.5,-bp+0.1,bk,z+4.0,z+6.5))               # 顶上的挡边，从里面顶住碗壁
    b=b.cut(pill_y(L-3.6,8.0,-pl+1.0,-40,0,z))                              # 背面让位：座子能贴到口上
    if not rear:
        b=b.cut(box(-27.9,-24.0,-pl+0.9,-40,13.4,15.9))                            # 20 宽快充小板的外角
        b=b.cut(box(10.4,23.6,-pl+0.9,-40,18.3,20.6))                             # C3 母座板的两个角
    else: b=b.cut(box(-10.45,10.45,-pl+0.9,-40,18.3,20.6))                    # 取电板的两个角
    for i in range(n):
        x=(i-(n-1)/2)*P['port_pitch']; b=b.cut(cq.Workplane('XZ',origin=(x,-pl,z)).slot2D(13.2,7.4).extrude(12,taper=-7)).cut(pill_y(9.5,3.8,-90,-40,x,z))
    return b if not rear else b.rotate((0,0,0),(0,0,1),180)
def ring_fixed():
    r0=P['Rs']+P['gap']/2; r1=RIN_RING; r=np.linspace(r0,r1,90); z=ripple(r); zb=P['ring_bot']
    b=revolve([('L',[(r1,float(z[-1])),(r1,zb),(r0,zb),(r0,float(z[0]))]),('S',[(float(a),float(c)) for a,c in zip(r,z)])])
    for a in POSTS: x,y=pol(R_POST,a); b=b.cut(cyl(x,y,2.6,zb-1,zb+2.9))
    b=b.cut(box(-19.8,19.8,-75,-66.2,zb-1,zb+2.5))                          # 屏幕板上缘让位
    return b
SLOTS=((54.8,55.5,9.0),(20,55.5,9.0),(-22,55.5,13.0),(196,55.5,10.0),(90,55.4,14.0))          # 走线口 (角度, 半径, 长)
CT_SCR=((30.8,-51.0),(-30.8,-51.0),(30.8,-38.0),(-30.8,-38.0),(-1.7,-40.3)); IT_SCR=((15.0,44.0),(15.0,57.0),(-15.0,57.0))
DRAIN=(64.0,42.0); AMP_POS=(58.6,-4.0); BK_POS=(58.0,160.4)
def midplate():
    z0,z1=P['mid_z']; b=ring(27.2,67.8,z0,z1); rs=P['seat_d']/2; top=P['ring_bot']-0.02
    b=b.union(ring(rs,33.5,z1-0.5,29.6)); b=b.union(ring(45.9,48.4,z1-0.5,top))
    b=b.cut(ring(0,rs,z1,40))
    a0=P['pin_a']+180; h=180-P['stop_deg']-3.0                              # 限位块：两端就是硬限位
    b=b.union(sector(rs+0.2,33.3,28.0,33.9,a0-h,a0+h))
    for a in POSTS: x,y=pol(R_POST,a); b=b.union(cyl(x,y,8.4,z1-0.5,top)).cut(cyl(x,y,3.4,z0-1,40))
    for a in (36,206,294,326): b=b.union(box(48.0,60.0,-1.0,1.0,z1-0.5,z1+3.0).rotate((0,0,0),(0,0,1),a))     # 加强筋（分电板那一侧取消）
    for a in BRK_PSB: x,y=pol(R_BRK,a); b=b.union(cyl(x,y,6.2,z1-0.5,z1+1.0))                                # 分电板垫高 1 mm，借中层板的三颗螺钉压住
    for r,a in ((52.6,72.0),(52.6,131.0),(63.6,100.0)): x,y=pol(r,a); b=b.union(cyl(x,y,3.6,z1-0.5,z1+1.0))
    for a in BRK: x,y=pol(R_BRK,a); b=b.cut(cyl(x,y,3.4,z0-1,z1+2))
    b=b.cut(box(-33,33,-90,-62.6,z0-1,60)).cut(box(-18.5,18.5,62.6,90,z0-1,60))
    for x,y in CT_SCR: b=b.union(cyl(x,y,7.0,z1-0.5,z1+3.0 if math.hypot(x,y)>55 else z1+2.0)).cut(cyl(x,y,2.6,z0-1,z1+1.5))     # 充电托架：盲孔，不漏水
    for x,y in IT_SCR: b=b.union(cyl(x,y,7.0,z1-0.5,z1+(2.0 if math.hypot(x,y)<50 else 0.9)).intersect(ring(30,49.2 if math.hypot(x,y)<50 else 67.8,z1-1,z1+3))).cut(cyl(x,y,2.6,z0-1,z1+(1.4 if math.hypot(x,y)<50 else 0.4)))
    for a,r,L in SLOTS: x,y=pol(r,a); b=b.cut(slot_xy(L,6.4,z0-1,z1+1,x,y,a+90))
    # 软排线：从水槽底钻下去，在外墙底下兜一个 U 形（滴水弯），再翻上来接分电板
    x,y=pol(FFC_R1,FFC_OUT); b=b.union(slot_xy(12.6,4.6,z1-0.5,z1+2.2,x,y,FFC_OUT+90).intersect(ring(40,46.2,z1-0.5,z1+3))).cut(slot_xy(9.8,2.0,z0-1,z1+3,x,y,FFC_OUT+90))    # 洞口一圈 2.2 高的坝
    x,y=pol(FFC_R2,FFC_OUT); b=b.cut(slot_xy(9.4,2.2,z0-1,z1+1,x,y,FFC_OUT+90))
    b=b.cut(box(-9.0,9.0,40.8,52.5,z0-1,z0+0.8))                            # 底面过线槽：取电板背后的五根线从这里走
    x,y=pol(DRAIN[1],DRAIN[0]); b=b.cut(cyl(x,y,4.6,z0-1,z1+1)).cut(cone(x,y,4.6,7.0,z1-0.9,z1+0.01))       # 泄水孔，底下有直通桌面的管子
    for a in (90,270): x,y=pol(31.3,a); b=b.cut(cyl(x,y,2.6,z0-1,28.6))      # 定子托的浮动螺钉
    for a in RET_SCR: x,y=pol(31.3,a); b=b.cut(cyl(x,y,2.1,23.2,30))
    for (r,a),w,l in ((AMP_POS,19.4,17.8),(BK_POS,17.8,20.3)):              # 功放板、降压板四周的小挡块，板子用 0.7 mm 泡棉胶粘
        x,y=pol(r,a)
        for sx,sy in ((1,0),(-1,0),(0,1),(0,-1)):
            if sx: f=box(*sorted((sx*(w/2+.2),sx*(w/2+(1.3 if sx>0 else .75)))),-2.5,2.5,z1-0.5,z1+1.6)
            else: f=box(-2.0,2.0,*sorted((sy*(l/2+.2),sy*(l/2+1.2))),z1-0.5,z1+1.6)
            if sy<0: continue                                                # 出线那一侧不挡
            f=f.rotate((0,0,0),(0,0,1),a).translate((x,y,0)).intersect(ring(48.0,67.8,z1-0.5,z1+3))
            if f.solids().size(): b=b.union(f)
    return b
FFC_R1=44.6; FFC_R2=49.9
RET_SCR=(45,135,225,315)
FFC_IN=21.9; FFC_OUT=110.0
def retainer():
    a0=P['pin_a']+180; h=180-P['stop_deg']-3.0; s0=a0+h+1.2; s1=a0-h-1.2+360; rs=P['seat_d']/2+0.1
    b=poly_rev([(rs,29.72),(34.0,29.72),(34.0,32.3),(27.2,32.3),(27.2,31.06),(rs,31.06)],angle=s1-s0,start=s0)
    for a in RET_SCR: x,y=pol(31.3,a); b=b.cut(cyl(x,y,2.9,29,33)).cut(cyl(x,y,5.0,30.8,33))
    return b
MIC=(0.0,-38.0); FOC=(0.0,47.5,6.1); ESP_C=(36.0,-2.9,13.7)
def cover():
    z0,z1=P['cover_z']; b=ring(0,61.0,z0,z1).edges('<Z').chamfer(0.8)
    for a in TABS: x,y=pol(R_TAB,a); b=b.cut(cyl(x,y,3.4,0,6)).cut(cone(x,y,6.6,3.2,z0-0.01,z0+1.7))
    for a in FEET: x,y=pol(R_FOOT,a); b=b.cut(cyl(x,y,1.4,z0-1,z1+1))   # 脚垫定位小孔
    sx=(SPK[0]+SPK[1])/2; sy=(SPK[2]+SPK[3])/2                              # 喇叭：下沉 1 mm，正下方出声
    b=b.cut(box(SPK[0]-0.4,SPK[1]+0.4,SPK[2]-0.4,SPK[3]+0.4,z1-1.0,z1+1))
    for i in range(-5,6): b=b.cut(slot_xy(19-abs(i)*0.9,2.2,z0-1,z1+1,sx,sy-3.0+i*4.4,0))
    for y in (-60,-54,-48,-42):                                             # 充电区进风
        for s in (-1,1): b=b.cut(slot_xy(13,2.2,z0-1,z1+1,s*15.0,y,0)) if abs(y)<56 else b
    ex,ey,ez=ESP_C                                                          # 主控板：两根柱子托底，两侧各一只卡钩，两头挡块
    for y in (-20.0,14.0): b=b.union(box(ex-3,ex+3,ey+y-4,ey+y+4,z1-0.3,ez))
    for s in (-1,1):
        hk=cq.Workplane('XZ',origin=(0,-4.3,0)).polyline([(14.2,z1-0.3),(17.2,z1-0.3),(15.8,ez-2),(15.8,ez+3.4),(14.9,ez+3.4),(13.2,ez+2.4),(13.2,ez+2.2),(14.2,ez+2.2)]).close().extrude(5.6)     # 让开没用到的脚位
        b=b.union((hk if s>0 else hk.mirror('YZ')).translate((ex,0,0)))
    for x0,x1 in ((ex-14.0,ex-10.6),(ex+10.6,ex+14.0)): b=b.union(box(x0,x1,ey+28.75,ey+30.4,z1-0.3,ez+1.8))
    b=b.union(box(ex-1.6,ex+1.6,ey-30.4,ey-28.75,z1-0.3,ez+1.4))
    fx,fy,fz=FOC
    for x in (-11.55,11.55):                                                # 驱动板：四个垫柱，M2 自攻
        for y in (-8.85,8.85): b=b.union(cyl(fx+x,fy+y,4.6,z1-0.3,fz)).cut(cyl(fx+x,fy+y,1.6,z0+0.8,fz+1))
    b=b.cut(cyl(MIC[0],MIC[1],2.0,0,10)).union(ring(7.3,8.5,z1-0.3,z1+1.2).cut(box(-4,4,-20,20,z1,z1+3)).translate((MIC[0],MIC[1],0)))      # 麦克风孔 + 定位圈
    x,y=pol(DRAIN[1],DRAIN[0]); b=b.union(cyl(x,y,6.8,z1-0.3,21.8)).cut(cyl(x,y,4.6,z0-1,22.5)).cut(cone(x,y,4.6,5.8,20.6,21.81))         # 泄水管：水直接落到桌面，不经过电路
    return b
# ------------------------------------------------------------------ 两只托架：板子插拔时的力由它们吃住（都是倒扣着打，不用支撑）
PD_X=(7.0,27.0); PD_Y=(-64.0,-33.2); PD_Z=(13.8,15.4)
def bay_solid(d=0.6,z0=5.4,z1=22.0):
    z=np.linspace(z0,z1,30); pts=[(float(bowl_inner(a))-d,float(a)) for a in z]
    return revolve([('L',[(0,z0),pts[0]]),('S',pts),('L',[pts[-1],(0,z1),(0,z0)])])
def _un(L):
    b=L[0]
    for k in L[1:]: b=b.union(k)
    return b
def prism_y(pts,y0,y1): return cq.Workplane('XZ',origin=(0,y1,0)).polyline(pts).close().extrude(y1-y0)          # (x,z) 轮廓沿 y 拉伸
def charger_tray():
    """顶板贴住中层板底面，5 颗 M3 从下往上拧。左边是快充小板的滑槽，中间、右边是两块 5V 母座板；后面都有挡块"""
    L=[]; yb=PD_Y[1]; Q=lambda pts,y0,y1: prism_y(pts,y0,y1)
    L+=[box(-18.4,21.4,-39.4,yb+4.2,20.0,22.0), box(-28.9,28.9,-39.4,yb-.2,20.0,22.0), box(-6.8,25.2,-43.5,-36.9,19.6,22.0)]       # 顶板
    L+=[box(-28.9,-27.25,-57.5,yb-.2,12.2,22.0), box(-35.0,-27.25,-56.5,yb-.4,20.0,22.0), box(27.25,35.0,-56.5,yb-.4,20.0,22.0), box(23.0,28.0,-43.5,yb-.4,20.0,22.0)]      # 左墙、两侧挂耳
    L+=[Q([(-27.6,12.0),(-27.6,13.8),(-25.7,13.8),(-25.7,12.9),(-26.6,12.0)],-57.5,yb-.2)]                      # 快充小板的下托边、上压边
    for y0,y1 in((-57.5,-50.0),(-44.0,-36.0)): L.append(Q([(-27.6,15.65),(-26.1,15.65),(-26.1,16.2),(-27.6,17.7)],y0,y1))
    L+=[box(-6.8-1.6,-6.7,-43.5,-36.9,12.0,13.8), Q([(-6.7,15.65),(-7.9,15.65),(-7.9,16.2),(-6.7,17.4)],-43.5,-36.9)]
    for a,c_ in((-10.7,-7.2),(-18.4,-14.1)): L.append(box(a,c_,yb+.2,yb+4.2,13.0,22.0))                         # 快充小板的后挡：20 N 的插拔力顶在这里
    L.append(box(-6.8,-4.6,-43.5,-36.9,12.0,22.0)); L.append(box(4.6,6.8,-43.5,-36.9,16.6,22.0))                # C2 的后挡
    for x0,x1 in((10.4,12.6),(21.4,23.6)): L.append(box(x0,x1,-43.5,-37.9,16.6,22.0))                           # C3 的后挡
    for x0,x1 in((-6.2,-4.6),(4.6,6.2),(10.9,12.6),(21.4,23.1)): L.append(box(x0,x1,-45.1,-43.4,16.6,18.55))    # 两块母座板的后托
    b=_un(L).intersect(bay_solid(0.6)).cut(box(-5.7,5.7,-36.7,-20,10,30))                                       # 让开电机托的横臂
    for x,y in CT_SCR[:4]: b=b.cut(cyl(x,y,3.4,10,30)).cut(cyl(x,y,6.2,10,20.6))
    x,y=CT_SCR[4]; b=b.cut(cyl(x,y,3.4,10,30)).cut(cone(x,y,6.4,3.2,19.59,21.2))                                # 中间这颗用沉头
    return b
IN_Y=(40.7,64.1)
def inlet_tray():
    L=[]; y0=IN_Y[0]
    L.append(box(-11.9,11.9,y0-1.8,y0-.2,17.0,22.0))
    for s in(-1,1):
        X=lambda a,c: sorted((s*a,s*c)); Q=lambda pts,a,c: prism_y([(s*x,z) for x,z in pts],a,c)
        L+=[box(*X(10.3,11.9),y0-1.8,59.5,17.0,22.0), Q([(10.5,17.0),(10.5,18.55),(8.8,18.55),(8.8,17.9),(9.7,17.0)],y0-.3,56.5)]
        for a,c in((44.0,49.5),(53.0,58.5)): L.append(Q([(10.5,20.4),(9.3,20.4),(9.3,20.8),(10.5,22.0)],a,c))
    L+=[box(11.8,18.8,y0-.2,60.8,20.2,22.0), box(-18.8,-11.8,52.4,60.8,20.2,22.0)]
    b=_un(L).intersect(bay_solid(0.6))
    for x,y in IT_SCR: b=b.cut(cyl(x,y,3.4,10,30)).cut(cyl(x,y,6.2,10,20.6))
    x,y=pol(DRAIN[1],DRAIN[0]); b=b.cut(cyl(x,y,7.8,10,30))                    # 给泄水管让位
    return b
def radar_pads():
    """雷达板垫柱：3.2 / 3.7 / 4.2 三种高度各四只；先用 3.7（天线到月壳正好接近 2.5 mm 的整数倍）"""
    L=[]
    for i,h in enumerate((3.2,3.7,4.2)):
        for j in range(4): L.append(ring(1.45,2.6,0,h).translate((i*9,j*9,0)))
        L.append(box(i*9-.8,i*9+.8,0,27,0,0.6).cut(_un([cyl(i*9,j*9,4.2,-1,2) for j in range(4)])))
    L.append(box(0,18,-3.9,-2.5,0,0.6)); return _un(L)
# ------------------------------------------------------------------ 转动部分
BOLTS=((21.4,0),(21.4,60),(21.4,120),(21.4,180))
def hub():
    rs=P['shaft_d']/2; zr=P['rotor_z']; top=P['deck_z'][0]
    b=ring(0,26.4,31.6,top).union(ring(0,24.4,31.0,31.7)).union(ring(0,rs,24.1,31.2)).cut(ring(0,18.4,20,zr))
    b=b.cut(cyl(0,0,10.0,20,40))
    for a in (45,135,225,315): x,y=pol(8,a); b=b.cut(cyl(x,y,2.8,30,40))
    for r,a in BOLTS:                                                       # M3 螺母从侧面滑入，轴承装上后就锁住
        x,y=pol(r,a); s=box(-2.85,8,-2.85,2.85,31.0,33.4).rotate((0,0,0),(0,0,1),a).translate((x,y,0)); b=b.cut(s).cut(cyl(x,y,3.4,31,40))
    for a in CLAMP: x,y=pol(20.4,a); b=b.cut(cyl(x,y,1.7,20,30.4))
    return b
CLAMP=(30,150,240,300)
def clamp_ring():
    b=ring(18.7,24.3,22.1,24.0)
    for a in CLAMP: x,y=pol(20.4,a); b=b.cut(cyl(x,y,2.2,20,26)).cut(cone(x,y,4.2,2.0,22.09,23.25))
    return b
def deck():
    z0,z1=P['deck_z']; r=P['Rs']-P['gap']/2; b=ring(13.0,r,z0,z1).edges('>Z').edges('%CIRCLE').edges(cq.selectors.RadiusNthSelector(-1)).fillet(0.5)
    for rr,a in BOLTS: x,y=pol(rr,a); b=b.cut(cyl(x,y,3.4,30,40))
    x,y=pol(P['pin_r'],P['pin_a']); b=b.cut(cyl(x,y,2.7,30,40))
    x,y=pol(34.8,FFC_IN); b=b.cut(slot_xy(8.8,1.8,30,40,x,y,FFC_IN+90))
    return b
def superell(off=0.0,m=60):
    R,b,n=P['R'],P['T']/2,P['n']; t=np.linspace(0,1,m); th=(np.pi/2)*(1-(1-t)**1.0); r=R*np.cos(np.pi/2-th)**(2/n); y=b*np.sin(np.pi/2-th)**(2/n)
    r[0]=0;y[-1]=0
    if off:                                                                 # 真实法向偏置
        rr=np.linspace(1e-6,1-1e-9,4000); q=np.linspace(0,np.pi/2,6000); r0=R*np.sin(q)**(2/n); y0=b*np.cos(q)**(2/n)
        gx=(np.maximum(r0,1e-9)/R)**(n-1)/R; gy=(np.maximum(y0,1e-9)/b)**(n-1)/b; g=np.hypot(gx,gy); r1=r0-off*gx/g; y1=y0-off*gy/g
        a0=np.arctan2(r1/(R-off),y1/(b-off)); k=np.linspace(0,np.pi/2,m); r=np.interp(k,a0,r1); y=np.interp(k,a0,y1); r[0]=0;y[0]=b-off;y[-1]=0;r[-1]=R-off
    return r,y
def moon_solid(off=0.0):
    r,y=superell(off); a=[(float(i),float(j)) for i,j in zip(r,y)]; lo=[(p[0],-p[1]) for p in a]
    return revolve([('S',a,(1,0),(0,-1)),('S',lo[::-1],(0,-1),(-1,0)),('L',[(0,lo[0][1]),(0,a[0][1])])],axis='Y')
def half(y0,y1,S=200): return box(-S,S,y0,y1,-S,S)
def above(z,S=400): return box(-S/2,S/2,-S/2,S/2,z,z+S)
Z_EDGE=P['water']+0.15
def cap_r(yq,t):      # 局部轴向 y 处的内壁半径
    r,y=superell(t,400); return float(np.interp(-abs(yq),-y,r))
LIT_SCR=((58.4,50),(58.4,130),(58.4,-11),(58.4,191))
def lit():
    s=moon_solid(0).cut(moon_solid(P['t_lit'])).intersect(half(-80,-1.25)); full=moon_solid(0.6)
    for r,a in LIT_SCR:
        x,z=pol(r,a); t=box(-4.5,4.5,-7.2,-1.25,-3.9,8).rotate((0,0,0),(0,1,0),-(a-90)).translate((x,0,z)) 
        if a<20 or a>160:                                                   # 侧面两只下方加 45 度斜撑
            sg=1 if x>0 else -1; xi=x-sg*3.9; w=sg*(64-abs(xi)); zl=z-4.6
            t=t.union(cq.Workplane('XZ',origin=(0,-1.25,0)).polyline([(xi,zl+0.5),(xi+w,zl+0.5),(xi+w,zl-abs(w)),(xi,zl)]).close().extrude(5.95))
        t=t.intersect(full); s=s.union(t).cut(cq.Workplane('XZ',origin=(x,-1.0,z)).circle(1.05).extrude(5.4))
    return moonframe(s).intersect(above(Z_EDGE))
RIB=0.9; 
def dark():
    s=moon_solid(0).cut(moon_solid(P['t_dark'])).intersect(half(0.05,80))
    rb=moon_solid(0.5).intersect(half(0.05,3.6)); ri=cap_r(3.0,P['t_dark'])-RIB
    rb=rb.cut(revolve([('L',[(0,-1),(ri,-1),(ri,2.3),(ri+1.6,3.9),(0,3.9),(0,-1)])],axis='Y')); s=s.union(rb)
    s=moonframe(s).intersect(above(Z_EDGE))
    nk=box(44,70,-0.5,1.5,-41.5,-31.5).cut(moon_solid(1.25).union(box(-1,1,-90,90,-1,1)))   # 开壳用的指甲槽：只挖外面 1.25，里面还有同色的底
    return s.cut(moonframe(nk))
LED_ROWS=(-29.5,-10.0,10.0,32.5); RAD_HOLES=((17.5,24.7),(-17.5,24.7),(17.5,-37.5),(-17.5,-37.5)); UP_SCR=((26.3,-39.5),(-26.3,-39.5),(26.3,-20.0),(-26.3,-20.0)); FING=(90,30,150,-2,182)
def arcring(r0,r1,y0,y1,a0,a1):    # 月亮局部坐标里的圆弧条
    p=poly_rev([(r0,0),(r1,0),(r1,y1-y0),(r0,y1-y0)],angle=a1-a0,start=a0); return p.rotate((0,0,0),(1,0,0),90).translate((0,y1,0))
def partition():
    b=cq.Workplane('XZ',origin=(0,1.2,0)).circle(61.15).extrude(2.4).union(cq.Workplane('XZ',origin=(0,0,0)).circle(P['R']-0.02).extrude(1.2))
    rd=cap_r(3.0,P['t_dark'])-RIB-0.25; g=arcring(rd-1.6,rd,1.1,2.6,-22,202)              # 暗面定位圈 + 5 个卡扣
    for a in FING:
        h=7.5; g=g.union(arcring(rd-1.8,rd,1.1,5.2,a-h,a+h)).union(poly_rev([(rd-0.6,0),(rd-0.1,0),(rd+BUMP,0.7),(rd+BUMP,1.1),(rd-0.1,1.9),(rd-0.6,1.9)],angle=2*h-4,start=a-h+2).rotate((0,0,0),(1,0,0),90).translate((0,5.2,0)))
    for r,a in LIT_SCR: x,z=pol(r,a); g=g.cut(cq.Workplane('XZ',origin=(x,12,z)).circle(3.3).extrude(10.8))
    b=b.union(g)                                                             # 灯面(正面)整面是平的：贴床打，不用支撑
    for r,a in LIT_SCR: x,z=pol(r,a); b=b.cut(cq.Workplane('XZ',origin=(x,12,z)).circle(1.45).extrude(24))
    for x,z in RAD_HOLES: b=b.cut(cq.Workplane('XZ',origin=(x,5,z)).slot2D(6.4,3.4,90).extrude(10))
    for x,z in UP_SCR: b=b.cut(cq.Workplane('XZ',origin=(x,5,z)).circle(1.7).extrude(10)).cut(cq.Workplane(obj=cq.Solid.makeCone(3.2,1.6,1.7,V(x,-1.21,z),V(0,1,0))))
    b=b.cut(cq.Workplane('XZ',origin=(40.0,5,-37.0)).slot2D(8.6,4.0,0).extrude(10))      # 灯线：挪到转接板这一侧，不再横穿雷达背面
    for x0,x1,z0,z1 in ((23.0,24.4,-6,8),(42.4,43.8,-6,8)): b=b.union(box(x0,x1,1.0,3.4,z0,z1))                       # 转接板两侧的挡边
    return moonframe(b).intersect(above(CRADLE_TOP+0.15))
BUMP=0.50
CRADLE_TOP=P['water']+4.0
def cradle():
    z0=P['water']; core=moonframe(moon_solid(max(P['t_dark'],P['t_lit'])+0.35)).intersect(box(-60,60,-60,60,z0,CRADLE_TOP))
    core=core.cut(moonframe(moon_solid(-1.0).cut(moon_solid(P['t_dark']+RIB+0.3)).intersect(half(0.0,4.2)))); rim=moonframe(moon_solid(0.03).intersect(half(-1.2,0.0))).intersect(box(-60,60,-60,60,z0,CRADLE_TOP+0.05)); b=core.union(rim)
    up=None
    for s in (-1,1):                                                        # 月座立柱（在中隔板后面）
        q=cq.Workplane('YZ',origin=(s*26.3-3.2,0,0)).polyline([(1.25,-55),(1.25,-15.5),(6.0,-15.5),(12.6,-47),(12.6,-55)]).close().extrude(6.4); up=q if up is None else up.union(q)
    up=moonframe(up).intersect(above(z0+0.5)); b=b.union(up.intersect(moonframe(moon_solid(2.2))))
    for r,a in BOLTS: x,y=pol(r,a); b=b.cut(cyl(x,y,3.4,30,50)).cut(cyl(x,y,6.4,z0+3.2,60))
    x,y=pol(P['pin_r'],P['pin_a']); b=b.cut(cyl(x,y,3.3,30,50)).cut(cyl(x,y,6.4,z0+2.8,60))
    x,y=pol(34.8,FFC_IN); b=b.cut(slot_xy(9.6,4.6,30,60,x,y,FFC_IN+90)); b=b.cut(slot_xy(9.6,4.6,30,60,x-1.6,y-0.6,FFC_IN+90)).cut(slot_xy(9.6,4.6,30,60,x+2.6,y+1.05,FFC_IN+90))
    b=b.cut(box(-6,6,8.5,18.2,z0+0.8,60))                                     # 雷达板 USB 头让位
    for x,z in UP_SCR: b=b.cut(moonframe(cq.Workplane('XZ',origin=(x,10.2,z)).circle(1.3).extrude(9.2)))
    return cq.Workplane(obj=max(b.solids().vals(),key=lambda q:q.Volume()))                # 排线孔外侧切下来的碎屑不要
# ------------------------------------------------------------------ 电机浮动托 / 编码器托
def bracket():
    b=ring(6.8,18.0,13.5,16.5)
    for s in (-1,1):
        b=b.union(box(-5,5,min(s*10,s*36.3),max(s*10,s*36.3),13.5,21.4).edges('|Z').fillet(1.5))
    b=b.cut(ring(0,18.7,16.5,30)).cut(cyl(0,0,13.6,10,20))
    for a in (45,135,225,315): x,y=pol(9.5,a); b=b.cut(cyl(x,y,2.8,10,20))
    for s in (-1,1): b=b.cut(cyl(0,s*31.3,6.2,10,30)); b=b.cut(cyl(0,s*22.0,2.1,13,20))
    return b
ENC_W=23.0
def enc_tray():
    """AS5600 小板托★ 按常见 23x23 板；实物量过再打。磁环到芯片只留 0.7 mm（0.4–1.0 可用）：带孔磁环在 1.5 mm 处只剩 19 mT，低于芯片要的 30 mT；读芯片自动增益值，用垫片细调"""
    k=ENC_W/2+.25; b=box(-16.4,16.4,-14.6,14.6,6.3,11.0).cut(box(-k,k,-20,k,8.1,9.8)).cut(box(-k+2,k-2,-20,k-2,0,20))
    for s in (-1,1): b=b.union(box(-4.6,4.6,min(s*13.6,s*25.4),max(s*13.6,s*25.4),6.3,13.4)) if s>0 else b.union(box(-16.4,-11.6,-25.4,-13.5,6.3,11.0)).union(box(11.6,16.4,-25.4,-13.5,6.3,11.0)).union(box(-16.4,16.4,-25.4,-18.6,6.3,11.0)).union(box(-4.6,4.6,-25.4,-18.6,6.3,13.4))
    q=lambda j:[(-k+j,-20.0),(k-j,-20.0),(k-j,k-j),(-k+j,k-j)]                 # 压边做成 45 度斜面，不用支撑
    b=b.cut(cq.Workplane('XY',origin=(0,0,9.78)).polyline(q(0)).close().workplane(offset=1.27).polyline(q(1.27)).close().loft(ruled=True))
    b=b.cut(box(k-3.2,20,-5.6,5.6,9.7,12.8))                                    # 朝主控板这一侧开口，线直接出去
    b=b.cut(slot_xy(3.4,2.8,0,20,0,22.0,90)).cut(slot_xy(3.4,2.8,0,20,0,-22.0,90))
    return b
# ------------------------------------------------------------------ 占位零件（真实器件外包络）
SPK=(-48.0,-18.8,-32.7,37.3); ESP=(22.0,50.0,-31.75,31.75); CHG=((-25.0,25.0,-60.4,-36.8,10.0,21.5),(-23.0,23.0,-65.6,-60.3,13.4,20.6))
def hardware():
    h={}; mz=P['rotor_z']-P['mot_h']
    d,D,w=P['brg']; h['轴承 6809ZZ']=ring(d/2,D/2,P['brg_z'],P['brg_z']+w)
    h['2804 电机']=ring(3.2,P['mot_d']/2,mz,P['rotor_z']).union(ring(2.75,P['mag_d']/2,mz-P['mag_h'],mz))
    h['AS5600 板']=box(-13.5,13.5,-13.5,13.5,7.35,8.95).union(box(-2.5,2.5,-2,2,8.95,10.5))
    h['喇叭 70x30x17']=box(*SPK,4.5,21.5)
    h['ESP32-S3 板']=box(ESP[0],ESP[1],ESP[2],ESP[3],5.8,21.6)
    h['充电板预留']=box(*CHG[0]).union(box(*CHG[1]))
    h['驱动板 SimpleFOC']=box(-13.3,13.3,37.0,58.0,5.6,15.6)
    h['进线板预留']=box(-9,9,50.0,62.6,16.0,20.4)
    zo=P['oled_z']; h['0.91 屏']=box(-19,19,-68.9,-67.7,zo-6,zo+6).union(box(-15,15,-70.4,-68.9,zo-5.75,zo+5.75))
    h['功放 MAX98357A']=box(49.0,67.0,-9.5,9.5,24.2,33.6).rotate((0,0,0),(0,0,1),7.5)
    h['降压板预留']=box(49.5,66.5,-11,11,24.2,32.2).rotate((0,0,0),(0,0,1),-18.5)
    h['灯带驱动预留']=box(-66.0,-49.0,-13,13,24.2,33.4)
    # 雷达总成（局部坐标）
    r=box(-21,21,4.2,5.8,-43,29).union(box(-12.5,12.5,16.8,17.8,12.0,37.0)).union(box(-10.5,10.5,5.8,16.8,18.0,21.0)).union(box(-4.6,4.6,5.8,9.0,-45.5,-38)).union(box(6,14,5.8,19.8,-40,-37.5)).union(box(-6,5.0,5.8,19.8,-10,-7.5))
    h['雷达总成']=moonframe(r)
    for i,z in enumerate(LED_ROWS):
        w=min(50.0,math.sqrt(55.5**2-(abs(z)+4.75)**2)); h[f'灯带{i+1}']=moonframe(box(-w,w,-3.4,-1.2,z-4.75,z+4.75))
    return h
def screws_rot():
    h={}
    for i,(r,a) in enumerate(BOLTS): x,y=pol(r,a); h[f'M3x10-{i}']=cyl(x,y,3.0,31.2,41.2).union(cyl(x,y,5.5,41.2,44.2)); h[f'M3螺母-{i}']=hexa(x,y,5.5,31.02,33.4,a).cut(cyl(x,y,3.0,30,40))
    x,y=pol(P['pin_r'],P['pin_a']); h['限位销 M3x8']=cyl(x,y,3.0,32.8,40.8).union(cyl(x,y,5.5,40.8,42.8))
    for i,a in enumerate((45,135,225,315)): x,y=pol(8,a); h[f'转子M2.5x5-{i}']=cyl(x,y,2.5,29.5,34.5).union(cyl(x,y,4.5,34.5,37.0))
    for i,a in enumerate(CLAMP): x,y=pol(20.4,a); h[f'内压环M2x8-{i}']=cyl(x,y,2.0,22.2,30.2)
    for i,(x,z) in enumerate(RAD_HOLES): h[f'雷达M2.5x12-{i}']=moonframe(cq.Workplane('XZ',origin=(x,6.5,z)).circle(1.25).extrude(12.0).union(cq.Workplane('XZ',origin=(x,8.3,z)).circle(2.25).extrude(1.8)).union(cq.Workplane('XZ',origin=(x,-1.2,z)).polygon(6,5.77).extrude(2.0)))     # 小头朝元件面，螺母在灯那一面
    for i,(x,z) in enumerate(RAD_HOLES): h[f'雷达垫柱-{i}']=moonframe(cq.Workplane('XZ',origin=(x,4.9,z)).circle(2.6).circle(1.5).extrude(3.7))
    for i,(x,z) in enumerate(UP_SCR): h[f'立柱M3x8-{i}']=moonframe(cq.Workplane('XZ',origin=(x,6.8,z)).circle(1.45).extrude(8.0))
    for i,(r,a) in enumerate(LIT_SCR): x,z=pol(r,a); h[f'亮面M2.5x8-{i}']=moonframe(cq.Workplane('XZ',origin=(x,1.2,z)).circle(1.0).extrude(7.4).union(cq.Workplane('XZ',origin=(x,2.9,z)).circle(2.4).extrude(1.7)))
    return h
def screws_fix():
    h={}; mz=16.5
    for i,a in enumerate(RET_SCR): x,y=pol(31.3,a); h[f'外压圈M2.5x8-{i}']=cyl(x,y,2.0,22.9+0.5,30.8).union(cyl(x,y,4.6,30.8,32.25))
    for i,s in enumerate((-1,1)): h[f'浮动M3x16-{i}']=cyl(0,s*31.3,2.5,12.5,28.5).union(cyl(0,s*31.3,5.6,10.5,12.5))
    for i,a in enumerate((45,135,225,315)): x,y=pol(9.5,a); h[f'定子M2.5x6-{i}']=cyl(x,y,2.5,13.5,19.5).union(cyl(x,y,4.5,11.2,13.5))
    for i,s in enumerate((-1,1)): h[f'编码器M2.5x10-{i}']=cyl(0,s*22,2.0,6.0,16.0).union(cyl(0,s*22,4.6,4.3+0.9,6.2))
    for i,a in enumerate(POSTS): x,y=pol(R_POST,a); h[f'水面M3x14-{i}']=cyl(x,y,2.5,22,36).union(cyl(x,y,5.5,19.6,22))
    for i,a in enumerate(BRK): x,y=pol(R_BRK,a); u=2.6 if a in BRK_PSB else 0.0; h[f'中层M3x{12 if u else 10}-{i}']=cyl(x,y,2.5,14.0+u*.23,24+u).union(cyl(x,y,5.5,24+u,26+u))
    for i,a in enumerate(TABS): x,y=pol(R_TAB,a); h[f'底盖M3x6-{i}']=cyl(x,y,3.0,2.6,8.6); h[f'底盖螺母-{i}']=hexa(x,y,5.5,6.52,8.9,a).cut(cyl(x,y,3.0,0,10))
    for i,(x,y) in enumerate(CT_SCR[:4]): h[f'充电托架M3x6-{i}']=cyl(x,y,2.6,18.6,25.0).union(cyl(x,y,5.5,18.6,20.6))
    x,y=CT_SCR[4]; h['充电托架沉头M3x6-4']=cyl(x,y,2.6,19.7,25.2).union(cone(x,y,5.6,2.8,19.7,21.1))
    for i,(x,y) in enumerate(IT_SCR): h[f'进线托架M3x6-{i}']=cyl(x,y,2.6,18.6,24.6 if math.hypot(x,y)<50 else 24.2).union(cyl(x,y,5.5,18.6,20.6))
    for i,(x,y) in enumerate(((-11.55,-8.85),(11.55,-8.85),(-11.55,8.85),(11.55,8.85))): h[f'驱动板M2x5-{i}']=cyl(FOC[0]+x,FOC[1]+y,1.6,3.6,7.7).union(cyl(FOC[0]+x,FOC[1]+y,3.6,7.7,9.0))
    return h
def feet():
    b=None
    for a in FEET: x,y=pol(R_FOOT,a); c=cyl(x,y,8.0,0,2.5); b=c if b is None else b.union(c)
    return b
def ribbon(theta=0.0,w=7.0,t=0.35):
    """盘线示意：里端跟着转，外端固定，中间一个 U 形回弯"""
    ri,ro=35.0,44.6; ub=(ro-ri)/2; psi=lambda th:(C0+ri*(FFC_IN+th)+ro*FFC_OUT2)/(ri+ro); C0=0
    return ri,ro
_z=P['H']-LIP; RIN_RING=float(bowl_r(_z))-P['wall']-0.25
FIXED=dict(bowl=bowl,insert_front=lambda:insert(3),insert_rear=lambda:insert(1,True),ring=ring_fixed,midplate=midplate,retainer=retainer,cover=cover,bracket=bracket,enc_tray=enc_tray,charger_tray=charger_tray,inlet_tray=inlet_tray)
ROTATE=dict(hub=hub,clamp_ring=clamp_ring,deck=deck,cradle=cradle,partition=partition,lit=lit,dark=dark)
NAMES=dict(bowl='碗（外壳）',insert_front='充电口片',insert_rear='进线口片',ring='水面外圈',midplate='中层板',retainer='轴承外压圈',cover='底盖',bracket='定子浮动托',enc_tray='编码器托',charger_tray='充电板托架',inlet_tray='进线板托架',radar_pads='雷达垫柱',hub='转轴套',clamp_ring='轴承内压环',deck='水面内盘',cradle='月座',partition='中隔板',lit='月亮亮面',dark='月亮暗面')

# ------------------------------------------------------------------ 没买轴承前的代用滑环（两件，抹一点润滑脂）
def bush_in():
    z=P['brg_z']; return ring(22.55,25.6,z+0.05,z+7).union(ring(22.55,28.4,z+5.25,z+6.95))
def bush_out():
    z=P['brg_z']; return ring(25.95,28.98,z,z+5.15)
EXTRA=dict(bush_in=bush_in,bush_out=bush_out,radar_pads=radar_pads)
NAMES.update(bush_in='代用轴承 内环',bush_out='代用轴承 外环')
FFC_LEN=232.0                                                               # 槽内长度；两头各留引出段，用 350 mm 的软排线
def ribbon(theta=0.0,n=160):
    """盘线：里端跟着月亮转，外端固定在中层板，中间一个 U 形回弯。返回折线(xy)、里圈/外圈占用角度"""
    ri,ro=35.2,44.4; ub=(ro-ri)/2; pi=-math.radians(FFC_IN+theta); po=-math.radians(FFC_OUT)
    psi=(FFC_LEN-math.pi*ub+ri*pi+ro*po)/(ri+ro)
    a=np.linspace(pi,psi,n); A=np.c_[ri*np.cos(a),-ri*np.sin(a)]; c=np.array([math.cos(psi),math.sin(psi)]); tn=np.array([-c[1],c[0]]); q=np.linspace(0,math.pi,40)[1:-1]
    U=np.array([c*(ri+ub-ub*math.cos(k))+tn*ub*math.sin(k) for k in q])*[1,-1]; b=np.linspace(psi,po,n); B=np.c_[ro*np.cos(b),-ro*np.sin(b)]
    return np.vstack([A,U,B]), (math.degrees(psi-pi), math.degrees(psi-po))
