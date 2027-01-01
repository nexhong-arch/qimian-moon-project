"""整机三维里画的元件，跟画板用的真焊盘对一遍：脚底下有没有焊盘、焊盘上有没有脚、贴片件大小对不对、电解电容的黑条在不在负极、二极管的条在不在阴极、芯片的圆点在不在 1 脚那个角。
只管仿真页画得对不对，跟打板文件无关。用法 python 查三维元件.py"""
import json,math,os,subprocess,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H=R+'/board/设计'; BS=('main','front','inlet','moon')
if len(sys.argv)>1:                                                            # 子进程：一块板的焊盘
    b=sys.argv[1]; os.environ['BD']=f'{H}/{b}'; sys.path.insert(0,H+'/lib'); import bd; D={}
    for q in json.load(open(f'{H}/{b}/out.json'))['parts']: D[q['ref']]=[[n,*[round(v,3) for v in s.bounds],q['nets'].get(n) or ''] for n,_,s,_ in bd.Part(q['ref'],q['key'],{},0,0,0).pads()]
    print(json.dumps(D)); raise SystemExit
ps=[(b,subprocess.Popen([sys.executable,'-B',os.path.abspath(__file__),b],stdout=subprocess.PIPE,text=True)) for b in BS]; PAD={b:json.loads(p.communicate()[0]) for b,p in ps}
os.chdir(R+'/sim'); sys.path.insert(0,R+'/sim'); import boards as B
class Rec:
    def __init__(s): s.p=[]
    def c(s,mat,x,y,d,z0,z1,tag=None): s.p.append(('c',mat,x,y,d,d,0,z0,z1,tag))
    def pin(s,*a): pass
    def usbc(s,*a,**k): pass
bad=n=0
def say(*a):
    global bad; bad+=1; print('  ★',*a)
for b in BS:
    for p in B.BD_[b]['parts']:
        k=p['key']; P=PAD[b][p['ref']]; r=Rec(); B.part(r,dict(p,x=0,y=0,rot=0)); n+=1; w=f'{b} {p["ref"]} {k}'; mid=lambda v:((v[1]+v[3])/2,(v[2]+v[4])/2); belly=lambda v: v[1]<0<v[3] and v[2]<0<v[4]
        T=[(q[2]-q[4]/2,q[3]-q[5]/2,q[2]+q[4]/2,q[3]+q[5]/2) for q in r.p if q[0]=='q' and q[1]=='tin' and q[7]<B.TB+.01]; on=lambda t,v: t[0]<v[3] and v[1]<t[2] and t[1]<v[4] and v[2]<t[3]
        for t in T:
            if not any(on(t,v) for v in P): say('脚底下没有焊盘',w,[round(x,2) for x in t])
        if T and k[:2] not in('J_',):
            for v in P:
                if not belly(v) and not any(on(t,v) for t in T): say('焊盘上没有脚',w,'脚',v[0])
        if len(P)==2 and len(T)==1:                                            # 两头的贴片件：盖得住中间的空，又不伸出焊盘
            L=T[0][2]-T[0][0]; o=max(v[3] for v in P)-min(v[1] for v in P); g=max(v[1] for v in P)-min(v[3] for v in P)
            if not g+.15<L<=o+.02: say('长短不对',w,'画的',round(L,2),'焊盘中间空',round(g,2),'外沿',round(o,2))
        for q in r.p:
            if q[0]=='c' and q[1]=='mark':                                     # 圆点和 1 脚在同一个角；芯片另一对角的脚更远
                o=[v for v in P if v[0]=='1'][0]; x,y=mid(o); S=[mid(v) for v in P if not belly(v)]; cx=min(S,key=lambda s:s[0])[0]; cy=(min if y<0 else max)(S,key=lambda s:s[1])[1]
                if not(q[2]*x>0 and q[3]*y>0) or math.hypot(q[2]-cx,q[3]-cy)>min(math.hypot(q[2]-c,q[3]+cy) for c in(cx,-cx)): say('圆点不在 1 脚那个角',w,(q[2],q[3]),'1 脚',(round(x,2),round(y,2)))
            if q[0]=='q' and q[1]=='dark' and k in('C_100U','C_220U') and q[2]*sum(mid(v)[0] for v in P if v[5].startswith('GND'))<=0: say('黑条不在负极',w)
            if q[0]=='q' and q[1]=='mark' and k in('D_TVS','D_SK') and q[2]*sum(mid(v)[0] for v in P if not v[5].startswith('GND'))<=0: say('条不在阴极',w)
print(f'{n} 个元件（含测试点）对完，{"都对" if not bad else str(bad)+" 处不对"}'); sys.exit(bad>0)
