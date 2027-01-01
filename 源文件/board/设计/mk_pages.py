import run_js as J,json
v=J.run('pg.js',{'go':1,'sch':'862fb0f3571e109d','p1':'7046a07f5c2ef16e'},60); print({k:(v[k] if k!='info2' else [(p['name'],p['uuid']) for p in v[k]]) for k in v if k!='info'})
f=J.run('mkfp2.js',{'F':dict(name='TEST-PAD-1.5',desc='测试点 圆 1.5mm，不上锡膏',pads=[dict(n='1',s='ELLIPSE',x=0,y=0,w=1.5,h=1.5)])},60); print(f)
d=J.run('mkdev2.js',{'D':[dict(name='测试点 圆 1.5',sy='6a40ea22abfd4ee28dd409ca075a01e2',fp=f['id'],desc='测量用的圆焊盘，不贴零件',pre='TP?')]},60); print(d)
json.dump(dict(pages=v.get('info2'),fp=f['id'],dev=d),open('made.json','w'),ensure_ascii=False)
