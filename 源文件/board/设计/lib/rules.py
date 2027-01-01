"""板子自己的规则：以“嘉立创多层板工艺”的数值为底，只改这几项。格式＝软件当前规则返回的格式"""
import json,copy
CU=['Track','SMD Pad','TH Pad','Via','Fill Region/Teardrop']
def make(smd=1,th=0,cur='rule_now.json'):
    o=json.load(open(cur)); c=o['config']; m=json.load(open('rule_multi.json'))['config']
    for k,t in c['Spacing']['Safe Spacing'].items():
        col,row=t['column'],t['row']; ci={n:i for i,n in enumerate(col)}; ri={n:i for i,n in enumerate(row)}
        src=m['Spacing']['Safe Spacing'].get(k)
        for q in t['tables'].values():
            T=q['content']
            if src: T[:]=copy.deepcopy(src['table'])
            def S(a,b,v):
                i,j=ri[a],ci.get(b,99)
                if j<=i and j<len(T[i]): T[i][j]=v
                else: T[ri[b]][ci[a]]=v
            for i,a in enumerate(CU):
                for b in CU[:i+1]: S(a,b,.12)                                          # 设计里最小 0.125
            for a in CU+['Copper/Plane Zone']: S('Copper/Plane Zone',a,.2)
            for a in CU: S('Board Outline',a,.27)
            S('Board Outline','Copper/Plane Zone',.3); T[ri['Hole']][ci['Copper/Plane Zone']]=.3
    for t in c['Physics']['Track'].values():
        for d in t['form']['data'].values(): d.update(minValue=.12,maxValue=6)
    c['Physics']['Via Size']['viaSize']['form'].update(viaOuterdiameterMin=.45,viaInnerdiameterMin=.2)
    f=c['Plane']['Copper Zone']['copperRegion']['form']
    f['singleLayerPadModel']['data']['1'].update(connectMode=smd)
    f['multiLayerPadModel']['data']['1'].update(connectMode=th,lineClearance=.25,lineWidth=.6)
    c['Spacing']['Other Spacing']['otherClearance']['form'].update(device2device=0)      # 软件按丝印框算，误报；真实外形间距另外查过（≥0.2）
    o['name']='掬月分电板'; return o
