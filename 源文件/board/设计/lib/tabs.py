"""邮票孔连接位（各板自己的坐标）：(x,y,朝外方向)。孔 0.6，孔边距 0.35，5 个一组，圆心在板边线上"""
from shapely.geometry import box as _b
TW=5.0; HD=.6; HP=.95; HN=5; DEEP=.6
TABS={'main':[(10.2,36,'u'),(43.4,36,'u'),(12.5,-33.2,'d'),(43.4,-36,'d')],'front':[(8.5,64.1,'u'),(23.3,47.5,'r'),(19.8,43.7,'d')],'inlet':[(7.9,-64.1,'d'),(-12,-59.0,'l'),(-12,-44.6,'l')],'moon':[(-42.9,-13,'d'),(-26.5,20.4,'u'),(-23,14.5,'r'),(-23,-9.9,'r')]}
DIR={'u':(0,1),'d':(0,-1),'l':(-1,0),'r':(1,0)}
def zone(t,deep=DEEP,w=TW/2+.2):
    x,y,d=t; u=DIR[d]; return _b(min(x-w*abs(u[1]),x-u[0]*deep,x),min(y-w*abs(u[0]),y-u[1]*deep,y),max(x+w*abs(u[1]),x-u[0]*deep,x),max(y+w*abs(u[0]),y-u[1]*deep,y))
def holes(t): x,y,d=t; u=DIR[d]; return [(x+(i-(HN-1)/2)*HP*abs(u[1]),y+(i-(HN-1)/2)*HP*abs(u[0])) for i in range(HN)]
def bar(t,ln,over=.5):
    """连接位实体：从板内 over 到板外 ln"""
    x,y,d=t; u=DIR[d]; w=TW/2; a=(x-u[0]*over,y-u[1]*over); b=(x+u[0]*ln,y+u[1]*ln); return _b(min(a[0],b[0])-w*abs(u[1]),min(a[1],b[1])-w*abs(u[0]),max(a[0],b[0])+w*abs(u[1]),max(a[1],b[1])+w*abs(u[0]))
