import cadquery as cq, trimesh, numpy as np, time, sys
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
def mesh_of(shape,tol=0.02,ang=0.1,digits=4):
    BRepTools.Clean_s(shape.wrapped); BRepMesh_IncrementalMesh(shape.wrapped,tol,False,ang,True)
    v,t=shape.tessellate(tol,ang); m=trimesh.Trimesh(np.array([p.toTuple() for p in v]),np.array(t),process=False)
    m.merge_vertices(digits_vertex=digits); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices(); return m
if __name__=='__main__':
    for n in sys.argv[1:]:
        s=cq.Shape.importBrep(f'parts/{n}.brep')
        for tol,ang in ((0.02,0.12),(0.01,0.06),(0.005,0.04)):
            t=time.time(); m=mesh_of(s,tol,ang); e=np.sort(m.edges,axis=1); u,c=np.unique(e,axis=0,return_counts=True); bad=u[c!=2]
            print(f'{n:9s} tol={tol} ang={ang} tri={len(m.faces):7d} vol={m.volume/1000:.3f} brep={s.Volume()/1000:.3f} wt={m.is_watertight} badedges={len(bad)} {time.time()-t:.1f}s',flush=True)
            if len(bad) and tol==0.01: print('   bad at',np.round(m.vertices[bad[:6].ravel()][:6],2).tolist())
