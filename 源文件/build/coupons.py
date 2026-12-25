"""试片：先打它，再打正式件"""
import math, cadquery as cq, moon_cad as M
from moon_cad import ring, box, cyl, pol
def fit_rings():
    """轴承配合环。外座 58.10/58.20/58.30 套 58 外圈；内轴 44.85/44.90/44.95 穿 45 内孔。边上 1/2/3 个缺口 = 第 1/2/3 档"""
    o=[]
    for i,(D,d) in enumerate(((58.10,44.85),(58.20,44.90),(58.30,44.95))):
        a=ring(D/2,D/2+2.3,0,5.0); b=ring(d/2-2.3,d/2,0,5.0)
        for k in range(i+1):
            t=math.radians(90+(k-i/2)*12); x,y=(D/2+2.3)*math.cos(t),(D/2+2.3)*math.sin(t); a=a.cut(cyl(x,y,2.0,3.4,6)); x,y=(d/2-2.3)*math.cos(t),(d/2-2.3)*math.sin(t); b=b.cut(cyl(x,y,2.0,3.4,6))
        o+=[(f'座孔 {D:.2f}',a),(f'轴 {d:.2f}',b)]
    return o
def skin_strip():
    """透字条：四格 0.4/0.6/0.8/1.0 mm，竖着打，和碗壁方向一致；屏幕贴在凹槽里看哪格最清楚"""
    b=box(0,62,0,2.4,0,20).union(box(0,62,-4,8,0,1.6))
    for i,t in enumerate((0.4,0.6,0.8,1.0)): b=b.cut(box(3+15*i,14+15*i,t,5,4.5,15.5))
    for i in range(4):
        for k in range(i+1): b=b.cut(cyl(5+15*i+2.2*k,5.6,1.3,0.8,3))
    return b
def tile(t,w=60,h=48,n=1):
    """立着打的平片：1.26 看透光，1.52 挡在雷达前面试信号"""
    b=box(0,w,-t/2,t/2,0,h).union(box(0,w,-6,6,0,1.6))
    for x in (0,w-1.6): b=b.union(cq.Workplane('YZ',origin=(x,0,0)).polyline([(-6,0),(6,0),(6,1.6),(t/2,16),(-t/2,16),(-6,1.6)]).close().extrude(1.6))
    for k in range(n): b=b.cut(cyl(8+4*k,3.8,1.8,0.8,3))
    return b
