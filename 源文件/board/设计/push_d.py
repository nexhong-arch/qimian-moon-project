import jsx,json,sys,time
sys.path.insert(1,'lib'); import rules
t=time.time(); v=jsx.run('pcb_rule_body.js',{},60); json.dump(v['cfg'],open('rule_now.json','w'),ensure_ascii=False); print(v['name'],v['bad'],[x[:90] for x in v['lay'][:3]])
c=rules.make(); r=jsx.run('pcb_d2_body.js',{'cfg':c},60); json.dump(r['cfg'],open('rule_after.json','w'),ensure_ascii=False); print({k:r[k] for k in r if k!='cfg'},round(time.time()-t,1),'秒')
q=r['cfg']['config']; print('间距表',[row for row in list(q['Spacing']['Safe Spacing']['copperThickness1oz']['tables'].values())[0]['content']][:8]); print(q['Physics']['Via Size']['viaSize']['form'], list(q['Physics']['Track']['copperThickness1oz']['form']['data'].values())[0])
