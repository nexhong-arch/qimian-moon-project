from silk4 import *
ctr=lambda r: PNL.T(P[r][0],P[r][1].x,P[r][1].y)
n4=lambda *a:[(str(i+1),t) for i,t in enumerate(a)]
def quiet(fn,*a,**k):
    n=len(miss); l=len(L); z=TOP.txt.copy(); r=fn(*a,**k); bad=len(miss)>n; del miss[n:]
    if bad and len(L)>l: del L[l:]; TOP.txt[:]=z; TOP.re()                               # 没放全就整组撤回
    return None if bad else (r or True)
def each(ref,names,h,lw,rmax=1.6):
    """逐个脚就近放：必须离自己的焊盘比离别的焊盘近"""
    b,p=P[ref]; pad={n:PNL.TG(b,g) for n,_,g,_ in p.pads()}; yy,xx=np.mgrid[0:NY,0:NX]; ok=True
    for n,t in names:
        g=pad[n]; oth=unary_union([pad[m] for m,_ in names if m!=n]); x0,y0,x1,y1=g.bounds; c=g.centroid; d1=np.hypot(np.maximum(np.maximum(x0-xx*G,xx*G-x1),0),np.maximum(np.maximum(y0-yy*G,yy*G-y1),0)); d2=np.full_like(d1,1e9)
        for q in (oth.geoms if hasattr(oth,'geoms') else [oth]):
            a0,b0,a1,b1=q.bounds; d2=np.minimum(d2,np.hypot(np.maximum(np.maximum(a0-xx*G,xx*G-a1),0),np.maximum(np.maximum(b0-yy*G,yy*G-b1),0)))
        w,hh=size(t,h,lw); best=None
        for r in(0,90):
            W,HH=(w,hh) if r==0 else (hh,w); occ=TOP.sm(TOP.bi,W,HH); v=TOP.sm(TOP.vi,W,HH); cst=np.where((occ==0)&(d1<rmax)&(d1<d2-.45),d1+.02*v+(.15 if r else 0),1e9); k=int(np.argmin(cst))
            if cst.flat[k]<1e8 and (best is None or cst.flat[k]<best[0]): best=(cst.flat[k],(k%NX)*G,(k//NX)*G,r)
        if best is None: ok=False; miss.append(f'{ref}.{t}'); continue
        TOP.put(t,best[1],best[2],best[3]+(fr(b) if best[3]%180==0 else 0),h,lw)
    return ok
def name(ref,cn,rmax=9,hs=(1.6,1.4)):
    for h in hs:
        if quiet(near,cn,*ctr(ref),P[ref][0],h,rmax,rp=.3): return
    miss.append(ref+' '+cn)
if __name__=='__main__':
    # ---------------- 正面：要自己焊线的那一头，脚名最要紧
    for r in('J3','J5'): quiet(each,r,n4('+','-'),1.2,8,2.4) or quiet(each,r,n4('+','-'),1.0,7,3.0) or quiet(near,'+ -',*ctr(r),P[r][0],1.1,6,rots=(0,),lw=7) or miss.append(r+' 正负')
    for r in('J303','J304','J305','J306'):
        quiet(each,r,n4('+','-'),1.1,7,2.0) or quiet(near,'+ -',*ctr(r),P[r][0],1.1,5,rots=(0,),lw=7) or near('+ -',*ctr(r),P[r][0],.9,6.5,rots=(0,),lw=6)
    for r,ns in(('J10',('3V3','G','SCK','WS','SD')),('J8',('G','3V3','SCL','SDA')),('J9',('G','3V3','SCL','SDA')),('J7',('1','2','3')),('J4',('G','C2','C3','G')),('J203',('G','C2','C3','G'))):
        if quiet(pins,r,n4(*ns)): continue
        if r in('J8','J9') and quiet(near,' '.join(ns),*ctr(r),P[r][0],.8,5.2,rots=(0,)): continue
        miss.append(r+' 脚名')
    quiet(near,'5V G TX G',*ctr('J302'),'moon',.8,6.5,rots=(-90,)) or miss.append('J302 脚名')
    for r,t in(('TP1','15V'),('TP2','GND'),('TP3','5V'),('TP4','3V3')): near(t,*ctr(r),P[r][0],1.0,2.5,rots=(0,))
    for r,t in(('J3','C1快充板'),('J4','前插口'),('J10','麦克风'),('J9','屏'),('J8','编码器'),('J7','电机'),('J6','测温'),('J5','喇叭'),('J1','月亮排线'),('J2','后进线'),('SW1','复位'),('SW2','下载'),('J102','接主板'),('J203','接主板'),('J301','接主板'),('J302','雷达'),('J303','灯1'),('J304','灯2'),('J305','灯3'),('J306','灯4')): name(r,t)
    for r,t in(('J201','C2'),('J202','C3'),('J101','充电口')): name(r,t)
    for r in P:
        if r[0]=='J' or r in('SW1','SW2'): quiet(near,r,*ctr(r),P[r][0],1.0,6,rp=.2)
    for r in P:
        if r[0]=='U' or r in('L1','F2','F101','CE1','CE2','D3'): quiet(near,r,*ctr(r),P[r][0],.8,4.5,rp=.2)
    near('主板',*PNL.T('main',20,-20),'main',2.2,30); near('进线板',*PNL.T('inlet',0,-52),'inlet',1.8,14); near('前插口板',*PNL.T('front',14,49),'front',1.8,14); near('月亮板',*PNL.T('moon',-40,14),'moon',1.8,18)
    # ---------------- 工艺边上的填充块
    def line(S,ps,x,y,gap=.8):
        for t,h,lw in ps: w,hh=size(t,h,lw); S.put(t,x+w/2 if S.side=='t' else x-w/2,y,0,h,lw); x+=(w+gap)*(1 if S.side=='t' else -1)
    line(TOP,(('栖眠·掬月',2.4,8),('四块板拼一张',2.0,8),('2026-12-26',1.6,8)),12,86.6); line(TOP,(('JLCJLCJLCJLC',1.6,8),),24,83.2)
    # ---------------- 背面：对照表（从背后看是正的）
    TB=[('J1','月亮排线',''),('J2','后进线','G 15V SDA D+ D- SCL 15V G'),('J3','C1快充板','+ -'),('J4','前插口','G C2 C3 G'),('J5','喇叭','+ -'),('J6','测温',''),('J7','电机','1 2 3'),('J8','编码器','G 3V3 SCL SDA'),('J9','屏','G 3V3 SCL SDA'),('J10','麦克风','3V3 G SCK WS SD')]
    q=lambda I,x,y,w,h: (lambda i,j,a,b: I[j+b+1,i+a+1]-I[j-b,i+a+1]-I[j+b+1,i-a]+I[j-b,i-a] if a<=i<NX-a-1 and b<=j<NY-b-1 else 10**6)(round(x/G),round(y/G),round(w/G/2),round(h/G/2))
    T=[('栖眠·掬月',2.6,8,0,5.4),('主板',2.6,8,16.5,5.4)]
    for i,(jn,cn,pn) in enumerate(TB): T+=[(jn,1.2,8,0,-2.5*i),(cn.replace('C1',''),1.7,6,4.0,-2.5*i)]+([(pn,1.0,7,12.2,-2.5*i)] if pn else [])
    T+=[('脚名从三角标记的一头数起',1.7,6,0,-25.3),('第一次通电先接电脑',1.7,6,0,-27.8),('只有5V',1.7,6,17.2,-27.8)]
    best=(1e9,)
    for x0 in np.arange(38,57,.2):                                                    # 整张表一起平移，挑压过孔最少的地方（x0＝从背面看的左边线）
        for y0 in np.arange(36,69,.2):
            c=0
            for t,h,lw,u,v in T:
                w,hh=size(t,h,lw); X,Y=x0-u-w/2,y0+v
                if q(BOT.bi,X,Y,w,hh): c=1e9; break
                c+=q(BOT.vi,X,Y,w,hh)*(1 if h>1.5 else 2)
                if c>=best[0]: break
            if c<best[0]: best=(c,x0,y0)
    if best[0]>=1e9: miss.append('背面表')
    else:
        _,x0,y0=best; print('背面表',best)
        for t,h,lw,u,v in T:
            w,hh=size(t,h,lw); X,Y=x0-u-w/2,y0+v; o=min(((q(BOT.vi,X-dx,Y+dy,w,hh)*(1 if h>1.5 else 2)+4*(abs(dx)+abs(dy)),dx,dy) for dx in np.arange(-.3,.31,.1) for dy in(-.2,-.1,0,.1,.2) if not q(BOT.bi,X-dx,Y+dy,w,hh)),default=(0,0,0)); BOT.put(t,X-o[1],Y+o[2],0,h,lw)
    def plate(b,t,x,y,h=2.0): u=PNL.T(b,x,y); w,hh=size(t,h,6); q=BOT.spot(w,hh,*u,12,0); (BOT.put(t,q[1],q[2],fr(b),h,6) if q[0]<1e8 else miss.append('背面 '+t))
    plate('inlet','进线板',0,-52); plate('inlet','接充电器',0,-60,1.7); plate('front','前插口板',9,54); plate('moon','月亮板',-33,8); plate('moon','雷达和灯',-33,2,1.7)
    json.dump(dict(L=L),open(H+'/silk.json','w'),ensure_ascii=False); json.dump(sorted(NEED),open(H+'/txtneed.json','w'),ensure_ascii=False); print('字',len(L),'没放下',miss,'要量',len(NEED))
