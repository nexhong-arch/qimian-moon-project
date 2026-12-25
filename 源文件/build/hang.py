"""逐层看：每层比下一层多伸出去多少，伸出部分离最近的支承边多远；两头都有支承的算“搭桥”"""
import sys, numpy as np, trimesh
from shapely.ops import unary_union, nearest_points
from shapely.geometry import Polygon, LineString
from overhang import oriented
_a=list(sys.argv); from islands import layers; sys.argv=_a

def rep(n, h=0.16):
    L = layers(oriented(n), h); prev = None; out = []
    for z, p in L:
        if prev is not None and not p.is_empty:
            d = p.difference(prev.buffer(0.18))
            for g in (d.geoms if hasattr(d, 'geoms') else [d]):
                if g.area < 0.6: continue
                # 伸出最远的点离支承多远
                b = g.buffer(-0.02); far = 0; pt = None
                xs = np.linspace(g.bounds[0], g.bounds[2], 60); ys = np.linspace(g.bounds[1], g.bounds[3], 60)
                import shapely
                X, Y = np.meshgrid(xs, ys); P = shapely.points(X.ravel(), Y.ravel()); k = shapely.contains(g, P)
                if not k.any(): continue
                D = shapely.distance(P[k], prev); i = int(D.argmax()); far = float(D[i]); c = P[k][i]
                # 搭桥：过最远点画 12 个方向的线，看两端是不是都落在支承上
                br = 99.
                for a in np.linspace(0, np.pi, 18, endpoint=False):
                    v = np.array([np.cos(a), np.sin(a)]); e = []
                    for s in (1, -1):
                        q = None
                        for t in np.arange(0.3, 30, 0.4):
                            w = shapely.Point(c.x + s*v[0]*t, c.y + s*v[1]*t)
                            if prev.contains(w): q = t; break
                            if not p.contains(w): break
                        e.append(q)
                    if e[0] and e[1]: br = min(br, e[0]+e[1])
                out.append((round(float(z), 2), round(g.area, 1), round(far, 2), None if br > 90 else round(br, 1), round(c.x, 1), round(c.y, 1)))
        prev = p
    out.sort(key=lambda r: -(r[2] if r[3] is None else r[3]/4)); return out

if __name__ == '__main__':
    for n in sys.argv[1:]:
        r = rep(n); print(n, '（层高z, 面积, 伸出最远, 搭桥跨度, x, y）')
        for q in r[:7]: print('   ', q, '搭桥' if q[3] else '单边悬空')
