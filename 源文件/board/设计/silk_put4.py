import json,jsx,math,time
M=1/.0254; q=json.load(open('silk.json'))['L']; st=[]
for x in q:
    d=x.get('fat') or 0; c,s=math.cos(math.radians(x['r'])),math.sin(math.radians(x['r']))
    for u,v in ([(-d,-d),(d,d)] if d else [(0,0)]): st.append([4 if x['s']=='b' else 3,(x['x']+u*c-v*s)*M,(x['y']+u*s+v*c)*M,x['t'],x['font'],round(x['h']*M),x['lw'],5,(-x['r'] if x['s']=='b' else x['r'])%360,False,0,False,False])
t=time.time(); r=jsx.run('silk_put_body.js',{'str':st,'pl':[],'clear':True,'last':True},110); print(len(st),{k:v for k,v in r.items() if k!='ready'},round(time.time()-t,1),'秒')
