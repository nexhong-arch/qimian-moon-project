"""外形、孔、光学点、边框铜、规则"""
import jsx,json,time,sys
sys.path.insert(0,'lib'); import pushlib as L, rules
t=time.time(); o,_=L.outline(); F=[[f'MK{i+1}',L.r4(x),L.r4(y)] for i,(x,y) in enumerate(L.P.FID)]
v=jsx.run('pcb_c_body.js',{'paths':o,'holes':L.holes(),'fid':F,'exp':{'topSolderMask':19.685,'bottomSolderMask':0,'topPasteMask':-1000,'bottomPasteMask':-1000},'rail':[L.src(k.exterior.coords) for k in L.rail()]},110); print(v,round(time.time()-t,1),'秒')
