"""读回 STEP 的工具：取出每件的名字和形状；和打印网格比表面。给 sim/check_step.py 用"""
import numpy as np, trimesh, cadquery as cq, moon_cad as M
from concurrent.futures import ProcessPoolExecutor
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from tess import mesh_of
def read(f):
    app=XCAFApp_Application.GetApplication_s(); doc=TDocStd_Document(TCollection_ExtendedString('XmlXCAF')); app.InitDocument(doc); r=STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(f); r.Transfer(doc); st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    def nm(l): n=TDataStd_Name(); return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(),n) else '?'
    def comps(l): s=TDF_LabelSequence(); st.GetComponents_s(l,s); return [s.Value(i) for i in range(1,s.Length()+1)]
    fr=TDF_LabelSequence(); st.GetFreeShapes(fr); root=fr.Value(1); tree={}; got={}
    for g in comps(root):
        ref=TDF_Label(); st.GetReferredShape_s(g,ref); c=comps(ref); tree[nm(g)]=len(c); got.update({nm(x):cq.Shape.cast(st.GetShape_s(x)) for x in c})
    return nm(root),tree,got,doc
def mesh_dist(k):
    """一个零件：把 STEP 里取出来的形状转成网格，再和打印网格比（可以几个零件同时算）"""
    mesh_of(cq.Shape.importBrep(f'step_mesh/{k}.brep'),.012,.06).export(f'step_mesh/{k}.ply'); return dist(k)
def dist(k):
    a=trimesh.load_mesh(f'parts/{k}.ply'); b=trimesh.load_mesh(f'step_mesh/{k}.ply'); q=lambda m,o: trimesh.proximity.ProximityQuery(m).on_surface(trimesh.sample.sample_surface(o,1500,seed=1)[0])[1].max(); return k,a.volume,b.volume,float(max(q(a,b),q(b,a)))
