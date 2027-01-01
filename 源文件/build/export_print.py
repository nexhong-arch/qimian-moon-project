"""打印姿态 STL（每件都贴床、居中）"""
import numpy as np, trimesh, json, sys
from pathlib import Path
from tess import mesh_of
from build import one
from overhang import oriented
import coupons as C, moon_cad as M
O=Path('../print/stl'); O.mkdir(parents=True,exist_ok=True); [p.unlink() for p in O.glob('*.stl')]; info={}
def put(m,n):
    m.apply_translation([-m.bounds[:,0].mean(),-m.bounds[:,1].mean(),-m.bounds[0,2]]); m.merge_vertices(digits_vertex=5); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    assert m.is_watertight and m.volume>0,n
    m.export(O/f'{n}.stl'); info[n]=dict(size=np.round(m.extents,2).tolist(),cm3=round(m.volume/1000,2),tri=len(m.faces),bodies=int(m.body_count))
ORDER=['bowl','insert_front','insert_rear','charger_tray','spacer_main','spacer_front','spacer_inlet','ring','deck','midplate','hub','retainer','clamp_ring','bracket','enc_tray','bush_in','bush_out','cover','lit','partition','cradle','dark','radar_pads']
FN={n:f'{i+1:02d}_{M.NAMES[n].replace(" ","").replace("（外壳）","")}' for i,n in enumerate(ORDER)}
for n in ORDER: put(oriented(n),FN[n])
for k,s in C.fit_rings(): put(mesh_of(one(s),0.01,0.05),'T1_'+k.replace(' ','_'))
put(mesh_of(one(C.skin_strip()),0.01,0.08),'T2_透字条'); put(mesh_of(one(C.tile(1.26,n=1)),0.01,0.08),'T3_透光片_1.26'); put(mesh_of(one(C.tile(1.52,n=2)),0.01,0.08),'T4_雷达片_1.52')
json.dump(dict(files=FN,info=info),open('../print/parts.json','w'),ensure_ascii=False,indent=1)
for k,v in info.items(): print(f'{k:28s} {v["size"]} {v["cm3"]:6.2f} cm3 {v["tri"]:6d} 面 {v["bodies"]} 体')
print('正式件合计',round(sum(v['cm3'] for k,v in info.items() if k[0]!='T' and '代用' not in k),1),'cm3')
