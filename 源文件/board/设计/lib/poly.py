"""异形焊盘的真实轮廓（从封装源码取），存 board/poly.json"""
import json,os
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/board/'; R=json.load(open(H+'fpsrc.json')); K=.0254; out={}
def flat(p):
    """[x,y,'L',x,y,x,y…]（可能套一层）→ 点列；圆弧 ARC/CARC 不出现时才用"""
    if isinstance(p[0],list): p=p[0]
    v=[]; i=0; assert all(not isinstance(q,str) or q in('L',) for q in p),p[:8]
    q=[x for x in p if not isinstance(x,str)]; return [(round(a*K,4),round(b*K,4)) for a,b in zip(q[::2],q[1::2])]
for k,src in R.items():
    for ln in src.split('\n'):
        if '||' not in ln: continue
        a,b=ln.split('||',1); a=json.loads(a)
        if a['type']!='PAD': continue
        b=json.loads(b.rstrip().rstrip('|')); dp=b.get('defaultPad') or {}
        if 'path' in dp or dp.get('padType')=='POLYGON':
            pts=flat(dp['path']); out[f"{k}.{b['num']}"]=dict(pts=pts,at=(round(b['centerX']*K,4),round(b['centerY']*K,4)),ang=b.get('padAngle')); print(k,b['num'],b['centerX'],b['centerY'],b.get('padAngle'),pts[:5])
json.dump(out,open(H+'poly_new.json','w'))
