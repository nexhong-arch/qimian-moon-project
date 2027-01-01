import jsx,json,time,pushlib as L
o=L.pours(); t=time.time(); r=jsx.run('pcb_f_body.js',{'pours':o,'clear':1,'build':1,'save':1,'lw':8,'sec':80},115); json.dump(r['id'],open('pour_id.json','w')); print({k:v for k,v in r.items() if k!='id'},len(r['id']),round(time.time()-t,1),'秒')
