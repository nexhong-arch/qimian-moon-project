import sys,time,traceback,cadquery as cq,numpy as np
from pathlib import Path
import moon_cad as M
from tess import mesh_of
O=Path('parts'); O.mkdir(exist_ok=True); H=Path('hw'); H.mkdir(exist_ok=True)
TOL=dict(bowl=(0.03,0.14))
def one(w): return w.val() if len(w.vals())==1 else cq.Compound.makeCompound(w.vals())
def save(s,p,tol=0.02,ang=0.1):
    m=mesh_of(s,tol,ang); m.export(str(p)); return m
if __name__=='__main__':
    allp={**M.FIXED,**M.ROTATE,**M.EXTRA}
    fail=0
    for n in sys.argv[1:]:
        t=time.time()
        try:
            if n=='hw':
                [p.unlink() for p in H.glob('*.ply')]
                for g,d in (('hw',M.hardware()),('sr',M.screws_rot()),('sf',M.screws_fix()),('ft',{'脚垫':M.feet()})):
                    for k,w in d.items(): m=save(one(w),H/f'{g}__{k}.ply',0.03,0.2); assert m.is_watertight or g!='hw',k
                print('hw ok',time.time()-t); continue
            s=one(allp[n]()); m=save(s,O/f'{n}.ply',*TOL.get(n,(0.012,0.06))); s.exportBrep(str(O/f'{n}.brep')); lo,hi=m.bounds
            fail|=not(s.isValid() and len(s.Solids())==1 and m.is_watertight and m.body_count==1)
            print(f'{n:13s} solids={len(s.Solids())} valid={s.isValid()} vol={m.volume/1000:7.2f} wt={m.is_watertight} bodies={m.body_count} tri={len(m.faces):6d} z[{lo[2]:.2f},{hi[2]:.2f}] xy[{hi[0]-lo[0]:.1f}x{hi[1]-lo[1]:.1f}] {time.time()-t:.1f}s',flush=True)
        except Exception as e: print(n,'FAILED',repr(e)[:300]); traceback.print_exc(limit=3); fail=1
    sys.exit(int(fail))
