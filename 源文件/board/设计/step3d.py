"""把嘉立创EDA 导出的整板 STEP（带元件真实外形和颜色）转成带颜色的三角网格。step3d.py <入.step> <出.npz>"""
import sys,time,numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorType
from OCP.TDF import TDF_LabelSequence,TDF_Label
from OCP.Quantity import Quantity_Color,Quantity_TypeOfColor
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE,TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
t=time.time(); app=XCAFApp_Application.GetApplication_s(); doc=TDocStd_Document(TCollection_ExtendedString('XmlXCAF')); app.InitDocument(doc)
r=STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(False); r.ReadFile(sys.argv[1]); print('读',round(time.time()-t,1),flush=True); r.Transfer(doc); print('转',round(time.time()-t,1),flush=True)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
TYP=(XCAFDoc_ColorType.XCAFDoc_ColorSurf,XCAFDoc_ColorType.XCAFDoc_ColorGen,XCAFDoc_ColorType.XCAFDoc_ColorCurv)
def col(sh,df):
    c=Quantity_Color()
    for k in TYP:
        if ct.GetColor(sh,k,c): return (c.Red(),c.Green(),c.Blue())
    return df
P=[];C=[];memo={}
def tri(sh,df):
    BRepMesh_IncrementalMesh(sh,.12,False,.6,False); out=[]; e=TopExp_Explorer(sh,TopAbs_FACE)
    while e.More():
        f=TopoDS.Face_s(e.Current()); L=TopLoc_Location(); T=BRep_Tool.Triangulation_s(f,L)
        if T is not None:
            M=L.Transformation(); V=np.array([[p.X(),p.Y(),p.Z()] for p in (T.Node(i).Transformed(M) for i in range(1,T.NbNodes()+1))]); I=np.array([T.Triangle(i).Get() for i in range(1,T.NbTriangles()+1)])-1
            if f.Orientation()==TopAbs_REVERSED: I=I[:,::-1]
            out.append((V[I].reshape(-1,3),col(f,df)))
        e.Next()
    return out
def walk(l,loc,df):
    if st.IsReference_s(l):
        ref=TDF_Label(); st.GetReferredShape_s(l,ref); c=col(st.GetShape_s(l),df); return walk(ref,loc.Multiplied(st.GetLocation_s(l)),c)
    c=col(st.GetShape_s(l),df)
    if st.IsAssembly_s(l):
        s=TDF_LabelSequence(); st.GetComponents_s(l,s)
        for i in range(1,s.Length()+1): walk(s.Value(i),loc,c)
        return
    k=l.Tag(),l.Father().Tag()
    if k not in memo: memo[k]=tri(st.GetShape_s(l),c)
    T=loc.Transformation(); A=np.array([[T.Value(i,j) for j in(1,2,3,4)] for i in(1,2,3)])
    for V,q in memo[k]: P.append((V@A[:,:3].T+A[:,3]).astype('f4')); C.append(np.repeat([q],len(V),0).astype('f4'))
fr=TDF_LabelSequence(); st.GetFreeShapes(fr)
for i in range(1,fr.Length()+1): walk(fr.Value(i),TopLoc_Location(),(.7,.7,.7))
P=np.concatenate(P);C=np.concatenate(C); np.savez_compressed(sys.argv[2],p=P,c=C); print('三角形',len(P)//3,'范围',P.min(0).round(2),P.max(0).round(2),'颜色',len(np.unique((C*255).round().astype(int),axis=0)),round(time.time()-t,1),'s')
