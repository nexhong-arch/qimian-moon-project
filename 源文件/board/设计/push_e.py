import jsx,json,time,pushlib as L
seg,via=L.seg(),L.via(); job=[('seg',seg[i:i+320]) for i in range(0,len(seg),320)]+[('via',via[i:i+320]) for i in range(0,len(via),320)]
for k,(nm,b) in enumerate(job):
    t=time.time(); r=jsx.run('pcb_e_body.js',{nm:b,'clear':k==0,'last':k==len(job)-1},110); print(k,nm,len(b),round(time.time()-t,1),'秒',{q:r[q] for q in r if q!='ready'} if r['bad'] or r['fail'] or k in(0,len(job)-1) else '好',flush=True)
