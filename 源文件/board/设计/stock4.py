import json,urllib.request,concurrent.futures as cf,xl
U='https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2'
R=list(xl.read('../mb/exp/getBomFile_Export_BOM.xlsx').values())[0]; H={v:k for k,v in R[0].items()}; L=[(r[H['Supplier Part']],r[H['Designator']],int(float(r[H['Quantity']])),r[H['Manufacturer Part']]) for r in R[1:] if r.get(H['Designator'])]
def ask(c):
    for k in range(4):
        try:
            r=urllib.request.Request(U,json.dumps(dict(keyword=c,currentPage=1,pageSize=20)).encode(),{'content-type':'application/json','User-Agent':'Mozilla/5.0'}); d=json.load(urllib.request.urlopen(r,timeout=15)); l=(d['data']['componentPageInfo'] or {}).get('list') or []; return next((x for x in l if x['componentCode']==c),None)
        except Exception as e: err=e
    return {'err':str(err)}
with cf.ThreadPoolExecutor(6) as ex: A=list(ex.map(ask,[l[0] for l in L]))
tot=0; ext=0; out=[]
for (c,d,n,m),a in zip(L,A):
    if not a or 'err' in a: print(c,d,'没查到',a); continue
    p=a.get('componentPrices') or []; pr=p[0]['productPrice'] if p else 0; b=a.get('componentLibraryType')=='base'; pf=bool(a.get('preferredComponentFlag')); ext+=not b; tot+=pr*n; out.append((c,a.get('stockCount'),'基础' if b else '优选扩展' if pf else '扩展',pr)); print(f"{c:10s} {m[:24]:24s} ×{n} 库存 {a.get('stockCount')} {'基础' if b else '优选扩展' if pf else '扩展'} ${pr}")
print('最少库存',min(o[1] for o in out),'；扩展件',sum(o[2]=='扩展' for o in out),'优选扩展',sum(o[2]=='优选扩展' for o in out),'基础',sum(o[2]=='基础' for o in out),'；单板元件约 $',round(tot,2)); json.dump(out,open('../mb/stock.json','w'),ensure_ascii=False)
