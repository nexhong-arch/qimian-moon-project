import jsx,json
v=jsx.run('pcb_a_body.js',{'sch':'862fb0f3571e109d'},120); print({k:(v[k] if k!='first' else '…') for k in v}); print(v['first'][0][:500])
