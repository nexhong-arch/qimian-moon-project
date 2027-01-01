"""摆件，再逐个焊盘对位置和网络"""
import jsx,json,math,time,os,sys
import pushlib as L
K=L.K; t=time.time(); v=jsx.run('pcb_b_body.js',{'pos':L.pos()},110); json.dump(v,open('pcb_b.json','w')); print({k:v[k] for k in v if k not in('pads','comp')},len(v['pads']),round(time.time()-t,1),'秒')
os.environ['BD']=L.P.H+'/main'; import bd
got={}
for r in v['pads']: got.setdefault((r[0],str(r[1])),[]).append((r[3]*K,r[4]*K,r[2]))
bad=[]; mx=0; n=0
for b in L.P.PL:
    for q in L.P.O[b]['parts']:
        p=bd.Part(q['ref'],q['key'],q['nets'],q['x'],q['y'],q['rot'])
        for num,net,g,_ in p.pads():
            c=g.centroid; X,Y=L.P.T(b,c.x,c.y); G=got.get((p.ref,num),[]); n+=1
            if not G: bad.append((p.ref,num,'没有')); continue
            d,nt=min((math.hypot(a-X,e-Y),s) for a,e,s in G)
            if (nt or None)!=net: bad.append((p.ref,num,'网络',net,nt))
            if d>.03: bad.append((p.ref,num,'位置差',round(d,3)))
            mx=max(mx,d if d<.5 else 0)
print('我的焊盘',n,'软件里',len(v['pads']),'最大中心差',round(mx,4),'mm；不对的',len(bad),bad[:30])
