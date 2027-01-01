import jsx,json
v=jsx.run('pcb_g_body.js',{'lines':1,'pour':1,'poured':1},100); json.dump({'seg':v['seg'],'via':v['via']},open('back_lines.json','w')); json.dump({'pour':v['pour'],'poured':v['poured']},open('poured.json','w')); print(len(v['seg']),len(v['via']),len(v['pour']),len(v['poured']),v['bad'])
