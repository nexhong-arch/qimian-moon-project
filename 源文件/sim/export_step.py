"""导出整机 STEP：打印件（精确曲面）+ 24 个电子模块（真实尺寸的方块/圆柱）+ 14 根插头线的每一芯（按走线结果扫成圆管）+ 软排线 + 螺钉。月亮停在 0°。
在 sim 文件夹里运行：python export_step.py <输出.step>"""
import sys, time, json, re, math, numpy as np
from pathlib import Path
from layout import *                                   # M=模块, place(), MC=moon_cad（会把 ../build 加进路径）
import cadquery as cq, ffc
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.Interface import Interface_Static
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.BRepTools import BRepTools
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Pnt, gp_Dir, gp_Ax2, gp_Circ
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform, BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepFill import BRepFill
from OCP.TopoDS import TopoDS

OUT = sys.argv[1] if len(sys.argv) > 1 else '栖眠-掬月-装配.step'
B = '../build/'
GEO = json.load(open('../view/geo.json'))
MAT = {k: c for k, c in re.findall(r"(\w+):\['(#[0-9a-f]{6})'", open('../view/page/geom.js').read())}
INFO = dict(re.findall(r"^(\w+):\{n:'([^']*)'", open('../view/page/content.js').read(), re.M))
INFO.update({f'led{i}': f'灯带 {i}' for i in range(1, 5)})
COL = dict(bowl='#c3a07a', insert_front='#c3a07a', insert_rear='#c3a07a', ring='#c3a07a', deck='#c3a07a', cover='#5a4b3f', lit='#fbf8f1', dark='#efe2cc', partition='#f6f2ea', cradle='#f6f2ea')
rgb = lambda h: Quantity_Color(*[int(h[i:i+2], 16)/255 for i in (1, 3, 5)], Quantity_TOC_sRGB)
name = lambda l, s: TDataStd_Name.Set_s(l, TCollection_ExtendedString(s, True))
one = lambda w: w.val() if len(w.vals()) == 1 else cq.Compound.makeCompound(w.vals())
S = cq.Shape.cast
Ax = lambda p, d: gp_Ax2(gp_Pnt(*map(float, p)), gp_Dir(*map(float, d)))
box = lambda x0, x1, y0, y1, z0, z1: S(BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape())
cyl = lambda p, d, r, h: S(BRepPrimAPI_MakeCylinder(Ax(p, d), float(r), float(h)).Shape())

def prim(p, m):
    t = p[0]
    if t == 'b': return box(*p[2:8])
    if t == 'q':
        cx, cy, lr, lt, a, z0, z1 = p[2:9]
        return box(-lr/2, lr/2, -lt/2, lt/2, z0, z1).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), a).translate(cq.Vector(cx, cy, 0))
    if t == 'c':
        x, y, d, z0, z1 = p[2:7]; d0 = p[8] if len(p) > 8 else 0; s = cyl((x, y, z0), (0, 0, 1), d/2, z1-z0)
        return s.cut(cyl((x, y, z0-1), (0, 0, 1), d0/2, z1-z0+2)) if d0 else s
    if t == 'y': x, z, d, y0, y1 = p[2:7]; return cyl((x, y0, z), (0, 1, 0), d/2, y1-y0)
    if t == 'p':
        cx, cz, w, h, y0, y1 = p[2:8]
        return cq.Workplane('XZ', origin=(cx, y0, cz)).slot2D(w, h).extrude(-(y1-y0)).val()
    if t == 'o': cx, cy, a, b, z0, z1 = p[2:8]; return cq.Workplane('XY', origin=(cx, cy, z0)).ellipse(a/2, b/2).extrude(z1-z0).val()
    if t == 'a':
        r0, r1, a0, a1, z0, z1 = p[2:8]; P = lambda r, a: (r*math.cos(math.radians(a)), r*math.sin(math.radians(a))); am = (a0+a1)/2
        s = cq.Workplane('XY', origin=(0, 0, z0)).moveTo(*P(r0, a0)).lineTo(*P(r1, a0)).threePointArc(P(r1, am), P(r1, a1)).lineTo(*P(r0, a1)).threePointArc(P(r0, am), P(r0, a0)).close().extrude(z1-z0).val()
        for c in m.k.get('cut', []):
            x, y = pol(c[1], c[2]); w = cyl((x, y, z0-2), (0, 0, 1), c[3]/2, 6) if c[0] == 'c' else box(-c[3]/2, c[3]/2, -c[4]/2, c[4]/2, z0-2, z0+4).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), c[2]).translate(cq.Vector(x, y, 0))
            s = s.cut(w)
        return s
    if t == 'g':                                                                                                # 自己画的板：外形和孔直接用画板数据
        w = cq.Workplane('XY', origin=(0, 0, p[3])).polyline([tuple(q) for q in p[2]]).close()
        for h in p[6]: w = w.polyline([tuple(q) for q in h]).close()
        return w.extrude(p[4]-p[3]).val()
    raise ValueError(t)

def module(k, W):
    """返回 [(颜色, 实体)]，已经摆到整机坐标；安装孔真的挖穿"""
    m = M[k]; T = gp_Trsf(); A = np.asarray(W[k], float)[:3, :4]; U, _, V = np.linalg.svd(A[:, :3]); A = np.c_[U@V, A[:, 3]]; T.SetValues(*A.ravel().tolist())
    vo = [cyl((p[2], p[3], p[5]-3), (0, 0, 1), p[4]/2, p[6]-p[5]+4) for p in m.p if p[1] == 'void']; out = []
    for p in m.p:
        if p[1] in ('void', 'gold2'): continue
        s = prim(p, m)
        if vo and p[0] != 'g' and (p[-1] == 'pcb' or p[1] == 'gold' and p[0] == 'c'):
            b = s.BoundingBox()
            for v in vo:
                c = v.BoundingBox()
                if b.xmin < c.xmax and c.xmin < b.xmax and b.ymin < c.ymax and c.ymin < b.ymax: s = s.cut(v)
        out.append((MAT.get(p[1], '#888888'), S(BRepBuilderAPI_Transform(s.wrapped, T, True).Shape())))
    return out

def frames(P):
    """沿线不打转的方向（双反射法）"""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; r = np.cross(T[0], [0, 0, 1.] if abs(T[0][2]) < .9 else [1., 0, 0]); r /= np.linalg.norm(r); R = [r]
    for i in range(len(P)-1):
        v1 = P[i+1]-P[i]; c1 = v1@v1; rl = R[-1]-2/c1*(v1@R[-1])*v1; tl = T[i]-2/c1*(v1@T[i])*v1; v2 = T[i+1]-tl; c2 = v2@v2; q = rl-2/c2*(v2@rl)*v2 if c2 > 1e-12 else rl; q = q-(q@T[i+1])*T[i+1]; R.append(q/np.linalg.norm(q))
    return T, np.array(R)
def rdp(P, e):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; d = b-a; n = np.linalg.norm(d); q = P[1:-1]-a; h = np.linalg.norm(q-np.outer(q@d/n, d/n), axis=1) if n > 1e-9 else np.linalg.norm(q, axis=1); k = int(h.argmax())+1
    return np.vstack([rdp(P[:k+1], e)[:-1], rdp(P[k:], e)]) if h[k-1] > e else np.vstack([a, b])
def tube(P, d, tol=.12):
    """电线：按弯曲程度取圆截面，相邻截面之间用直纹面连起来，两头封住"""
    P = np.asarray(P, float); P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .02]]; Q = rdp(P, tol); T, R = frames(Q)
    s = np.diff(Q, axis=0); s /= np.linalg.norm(s, axis=1)[:, None]; T[0], T[-1] = s[0], s[-1]; T[1:-1] = s[:-1]+s[1:]; T /= np.linalg.norm(T, axis=1)[:, None]                       # 截面取在两段的角平分面上
    r = R[0]-(R[0]@T[0])*T[0]; ts = BRepOffsetAPI_ThruSections(True, True, 1e-4); ts.CheckCompatibility(False)
    for p, t in zip(Q, T): r = r-(r@t)*t; r /= np.linalg.norm(r); ts.AddWire(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*p.tolist()), gp_Dir(*t.tolist()), gp_Dir(*r.tolist())), d/2)).Edge()).Wire())
    ts.Build(); return cq.Shape.cast(ts.Shape()), float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()), len(Q)

def strip(P, W_, w):
    """软排线：一条 7 mm 宽的面（实物厚约 0.3 mm）"""
    a, b = [cq.Edge.makeSpline([cq.Vector(*q) for q in np.asarray(P, float)+s*np.asarray(W_, float)*w/2]).wrapped for s in (1, -1)]
    return S(BRepFill.Face_s(TopoDS.Edge_s(a), TopoDS.Edge_s(b)))

if __name__ == '__main__':
    t = time.time(); app = XCAFApp_Application.GetApplication_s(); doc = TDocStd_Document(TCollection_ExtendedString('XmlXCAF')); app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main()); st.SetAutoNaming_s(False)
    root = st.NewShape(); name(root, '栖眠·掬月 整机 第三版'); SURF = XCAFDoc_ColorType.XCAFDoc_ColorSurf; n = {}
    def grp(title): g = st.NewShape(); name(g, title); name(st.AddComponent(root, g, TopLoc_Location()), title); n[title] = 0; return g, title
    def add(g, title, shape, color, sub=None):
        BRepTools.Clean_s(shape.wrapped); l = st.AddShape(shape.wrapped, False); name(l, title); ct.SetColor(l, rgb(color), SURF)
        for c, s in sub or []: ct.SetColor(st.AddSubShape(l, s.wrapped), rgb(c), SURF)
        name(st.AddComponent(g[0], l, TopLoc_Location()), title); n[g[1]] += 1
    gf, gr, gm, gw, gc, gs = [grp(x) for x in ('不动的部分', '跟着月亮转的部分', '电子模块', '电线（编号同接线表）', '软排线', '轴承、螺钉和脚垫')]
    for g, d in ((gf, MC.FIXED), (gr, MC.ROTATE)):
        for k in d: add(g, MC.NAMES[k], S(cq.Shape.importBrep(f'{B}parts/{k}.brep').wrapped), COL.get(k, '#d9d2c6'))
    W = place(2)
    for k in GEO['mods']: q = module(k, W); add(gm, INFO[k], cq.Compound.makeCompound([s for _, s in q]), '#9aa4ae', q)
    print('模块好了', round(time.time()-t, 1), 's'); dv = []; bad = []
    for w in GEO['wires']:
        if 'p' not in w: continue
        s, L, k = tube(np.array(w['p']).reshape(-1, 3)/100, w['od']); dv.append(k); v = s.Volume()/(math.pi*w['od']**2/4*L)
        if not s.isValid() or abs(v-1) > .25: bad.append((w['id'], s.isValid(), round(v, 3)))
        add(gw, f"{w['cab']} 芯{w['id']:02d} {w['sig']}", s, w['col'])
    print('电线', len(dv), '芯，截面', sum(dv), '个；有问题的:', bad, round(time.time()-t, 1), 's')
    F = GEO['ffc']; sl, sw, _, _ = ffc.trough(0, 120)
    add(gc, '软排线 固定段', strip(*F['outer'], F['w']), '#e9e6df'); add(gc, '软排线 月亮段', strip(*F['inner'], F['w']), '#e9e6df')
    add(gc, '软排线 槽里那段', strip(sl, sw, F['w']), '#e9e6df')
    add(gs, '轴承 6809ZZ', one(MC.hardware()['轴承 6809ZZ']), '#c8ccd2')
    for d in (MC.screws_fix(), MC.screws_rot()):
        for k, w in d.items(): add(gs, k, one(w), '#8d9298')
    add(gs, '硅胶脚垫 x8', one(MC.feet()), '#222222'); st.UpdateAssemblies()
    w = STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True); Interface_Static.SetIVal_s('write.surfacecurve.mode', 0); Interface_Static.SetCVal_s('write.step.schema', 'AP214IS')
    w.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs); r = w.Write(OUT); print(r, n, '共', sum(n.values()), '件', round(Path(OUT).stat().st_size/1e6, 1), 'MB', round(time.time()-t, 1), 's')
