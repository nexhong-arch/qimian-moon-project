"""P2S 工程文件（两个：碗和内部件用 PETG，月亮用 PLA）。参数取自 Bambu Studio 界面原生保存过的工程；PETG 的线材参数按软件自带的“Generic PETG @BBL P2S”换上。
不带切片缓存、不带设备/账号信息。用法 make3mf.py <基础工程.3mf> <PETG|PLA> <输出.3mf>"""
import json,zipfile,sys,uuid,math,hashlib,xml.etree.ElementTree as E
from pathlib import Path
import numpy as np, trimesh
from preset import apply
BASE=Path(sys.argv[1]); JOB=sys.argv[2]; OUT=Path(sys.argv[3]); STL=Path('stl'); FN=json.load(open('parts.json'))['files']
s=json.loads(zipfile.ZipFile(BASE).read('Metadata/project_settings.config'))
for k in list(s):
    if any(w in k.lower() for w in('apikey','api_key','access_code','device_id','serial','print_host','user_id')): s.pop(k)
s['filament_colour']=['#C3A07A' if JOB=='PETG' else '#F6F1E7']; ver='02.09.01.70'
if JOB=='PETG':
    keep=s['filament_max_volumetric_speed']; s,_,pre=apply(s,'Generic PETG @BBL P2S'); s['filament_max_volumetric_speed']=keep          # 出料上限沿用原来偏慢的 10，层间粘得牢
    s['filament_settings_id']=['Generic PETG @BBL P2S']; s['filament_ids']=[pre['filament_id']]; d=s['different_settings_to_system']; d[1]='filament_max_volumetric_speed'
    assert s['filament_type']==['PETG'] and s['nozzle_temperature'][0]=='255' and s['supertack_plate_temp']==['70']
SOLID={'sparse_infill_density':'100%','sparse_infill_pattern':'zig-zag'}
SUP=lambda **k:{'enable_support':'1','support_threshold_angle':'25','support_on_build_plate_only':'0','support_remove_small_overhang':'1',**k}
TREE=SUP(support_type='tree(auto)',support_style='default',support_on_build_plate_only='1',support_threshold_angle='22')
BOTH={'brim_type':'outer_and_inner'}
F=lambda n:FN[n]+'.stl'
PL={'PETG':['01 先打·主色 试松紧和接口','02 碗·主色','03 水面·主色','04 结构件·任意色','05 底盖·深色'],'PLA':['01 先打·白色 试透光和雷达','02 亮面+中隔板+月座·白色','03 暗面·象牙白']}[JOB]
L=[]
def add(p,f,x,y,name=None,rot=0,nest=0,**o): L.append(dict(plate=p,file=f,x=x,y=y,name=name or f[:-4],rot=rot,nest=nest,o=o))
SMALL=lambda **k:SUP(support_type='normal(auto)',support_style='snug',support_on_build_plate_only='0',support_interface_top_layers='2',support_interface_spacing='0.5',**k)      # 托架滑槽里那点窄边
if JOB=='PETG':
    for i,(D,d) in enumerate((('58.10','44.85'),('58.20','44.90'),('58.30','44.95'))):          # 轴环套在座环里面，省地方
        add(1,f'T1_座孔_{D}.stl',50+77*i,206,nest=i+1,brim_width='2'); add(1,f'T1_轴_{d}.stl',50+77*i,206,nest=i+1,brim_width='2')
    add(1,F('bush_in'),50,130,brim_width='2',**SOLID); add(1,F('bush_out'),127,130,brim_width='2',**SOLID); add(1,'T2_透字条.stl',204,142,brim_width='3')
    add(1,F('charger_tray'),58,68,brim_width='3',**SOLID,**SMALL()); add(1,F('insert_front'),150,68,brim_width='3',**SOLID); add(1,F('insert_rear'),216,68,brim_width='3',**SOLID)
    add(2,F('bowl'),128,128,brim_width='4',seam_position='back',**SUP(support_type='normal(auto)',support_style='snug'))
    add(3,F('ring'),84,172,brim_width='3',seam_position='back',top_surface_pattern='concentric',**SUP(support_type='normal(auto)',support_style='snug')); add(3,F('deck'),194,62,brim_width='3',seam_position='back',top_surface_pattern='concentric')
    add(4,F('midplate'),86,176); add(4,F('hub'),204,206,wall_loops='5',sparse_infill_density='50%'); add(4,F('retainer'),204,132,brim_width='3',**SOLID); add(4,F('clamp_ring'),146,92,brim_width='3',**SOLID)
    add(4,F('bracket'),200,56,rot=90,sparse_infill_density='60%'); add(4,F('enc_tray'),96,40,rot=90,brim_width='3',**SOLID)
    add(4,F('spacer_main'),40,64,rot=150,brim_width='2',**SOLID); add(4,F('spacer_front'),154,16,brim_width='2',**SOLID); add(4,F('spacer_inlet'),200,15,brim_width='2',**SOLID)      # 三片 1–1.8 mm 的平垫片
    add(5,F('cover'),128,128,brim_width='4')
else:
    add(1,'T3_透光片_1.26.stl',86,150,brim_width='4',**SOLID); add(1,'T4_雷达片_1.52.stl',170,150,brim_width='4',**SOLID); add(1,F('radar_pads'),128,84,brim_width='2',**SOLID)
    add(2,F('partition'),82,176,brim_width='5',**SOLID); add(2,F('lit'),86,58,brim_width='7',wall_loops='3',**BOTH,**TREE); add(2,F('cradle'),204,76,rot=90,brim_width='4')
    add(3,F('dark'),128,128,brim_width='7',**BOTH,**TREE)
L=[a for a in L if a]
CORE='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'; PROD='http://schemas.microsoft.com/3dmanufacturing/production/2015/06'; REL='http://schemas.openxmlformats.org/package/2006/relationships'; BBL='http://schemas.bambulab.com/package/2021'
E.register_namespace('',CORE); E.register_namespace('p',PROD); q=lambda t:'{'+CORE+'}'+t; P=lambda t:'{'+PROD+'}'+t
xml=lambda e:E.tostring(e,encoding='UTF-8',xml_declaration=True)
def md(e,k,v): return E.SubElement(e,'metadata',key=k,value=str(v))
root=E.Element(q('model'),{'unit':'millimeter','{http://www.w3.org/XML/1998/namespace}lang':'en-US','requiredextensions':'p'})
for k,v in (('Application','BambuStudio-'+ver),('BambuStudio:3mfVersion','1'),('CreationDate','2026-12-26'),('ModificationDate','2026-12-26'),('Title','栖眠·掬月 第三版 P2S '+JOB),('Description','先打 01 盘试片。这个文件全部用 '+JOB+'，每盘一种颜色，不需要换色。')): E.SubElement(root,q('metadata'),name=k).text=v
res=E.SubElement(root,q('resources')); bld=E.SubElement(root,q('build'),{P('UUID'):str(uuid.uuid4())}); cfg=E.Element('config'); rel=E.Element('Relationships',xmlns=REL); files={}; box={}
cols=math.ceil(math.sqrt(len(PL))) if math.sqrt(len(PL))>round(math.sqrt(len(PL))) else round(math.sqrt(len(PL))); step=256*1.2
for i,a in enumerate(L):
    m=trimesh.load_mesh(STL/a['file']); assert m.is_watertight and m.volume>0,a['file']
    if a['rot']: m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(a['rot']),[0,0,1]))
    lo,hi=m.bounds; c=(lo+hi)/2; v=m.vertices-c; oid=2*i+2; pid=oid-1; a['oid']=oid; p=a['plate']-1; ox,oy=(p%cols)*step,-(p//cols)*step
    path=f'/3D/Objects/object_{i+1}.model'; ob=E.SubElement(res,q('object'),{'id':str(oid),P('UUID'):f'{i+1:08x}-61cb-4c03-9d28-80fed5dfa1dc','type':'model'}); cs=E.SubElement(ob,q('components'))
    E.SubElement(cs,q('component'),{P('path'):path,'objectid':str(pid),P('UUID'):f'{i+1:04x}0000-b206-40ff-9872-83e8017abed1','transform':'1 0 0 0 1 0 0 0 1 0 0 0'})
    E.SubElement(bld,q('item'),{'objectid':str(oid),P('UUID'):str(uuid.uuid4()),'transform':f'1 0 0 0 1 0 0 0 1 {a["x"]+ox:.6f} {a["y"]+oy:.6f} {c[2]-lo[2]:.6f}','printable':'1'})
    t=['<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="%s" xmlns:BambuStudio="%s" xmlns:p="%s" requiredextensions="p">\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="%d" p:UUID="%s" type="model">\n   <mesh>\n    <vertices>\n'%(CORE,BBL,PROD,pid,f'{i+1:04x}0000-81cb-4c03-9d28-80fed5dfa1dc')]
    t+=[f'     <vertex x="{x:.6g}" y="{y:.6g}" z="{z:.6g}"/>\n' for x,y,z in v]; t.append('    </vertices>\n    <triangles>\n'); t+=[f'     <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>\n' for f in m.faces]; t.append('    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n'); files[path[1:]]=''.join(t).encode()
    E.SubElement(rel,'Relationship',Target=path,Id=f'rel-{i+1}',Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel')
    o=E.SubElement(cfg,'object',id=str(oid)); md(o,'name',a['name']); 
    for k,w in sorted({**a['o'],'extruder':'1'}.items()): md(o,k,w)
    E.SubElement(o,'metadata',face_count=str(len(m.faces))); pt=E.SubElement(o,'part',id=str(pid),subtype='normal_part')
    md(pt,'name',a['name']); md(pt,'matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'); md(pt,'source_file',a['file']); md(pt,'source_object_id','0'); md(pt,'source_volume_id','0')
    for k,w in zip('xyz',c): md(pt,'source_offset_'+k,f'{w:.6g}')
    E.SubElement(pt,'mesh_stat',face_count=str(len(m.faces)),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
    w=float(a['o'].get('brim_width',5)); e=(hi-lo)/2; b=np.array([[a['x']-e[0]-w,a['y']-e[1]-w],[a['x']+e[0]+w,a['y']+e[1]+w]]); assert b.min()>2 and b.max()<254,(a['name'],b.tolist()); box.setdefault(a['plate'],[]).append((a['name'],b,v[:,:2]+[a['x'],a['y']],w,a['nest']))
from shapely.geometry import MultiPoint
for p,bs in box.items():
    for i in range(len(bs)):
        for j in range(i+1,len(bs)):
            if bs[i][4] and bs[i][4]==bs[j][4]: continue
            d=MultiPoint(bs[i][2]).convex_hull.distance(MultiPoint(bs[j][2]).convex_hull); assert d>bs[i][3]+bs[j][3]+1,(p,bs[i][0],bs[j][0],d)
for j,n in enumerate(PL,1):
    p=E.SubElement(cfg,'plate')
    for k,w in (('plater_id',j),('plater_name',n),('locked','false'),('filament_map_mode','Auto For Flush'),('filament_maps','1'),('filament_volume_maps','0')): md(p,k,w)
    for a in L:
        if a['plate']==j: q1=E.SubElement(p,'model_instance'); md(q1,'object_id',a['oid']); md(q1,'instance_id',0); md(q1,'identify_id',100+a['oid'])
E.SubElement(cfg,'assemble')
files['3D/3dmodel.model']=xml(root).replace(b'<model ',b'<model xmlns:BambuStudio="%s" '%BBL.encode(),1); files['3D/_rels/3dmodel.model.rels']=xml(rel); files['Metadata/model_settings.config']=xml(cfg); files['Metadata/project_settings.config']=json.dumps(s,ensure_ascii=False,indent=4).encode()
files['Metadata/slice_info.config']=f'<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n    <header_item key="X-BBL-Client-Type" value="slicer"/>\n    <header_item key="X-BBL-Client-Version" value="{ver}"/>\n  </header>\n</config>\n'.encode()
files['[Content_Types].xml']=b'<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>'
files['_rels/.rels']=b'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>'
with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED) as z:
    for n in ['[Content_Types].xml','_rels/.rels']+[k for k in files if k not in('[Content_Types].xml','_rels/.rels')]: z.writestr(n,files[n])
json.dump(dict(job=JOB,plates=PL,objects=[{k:a[k] for k in('plate','name','file','oid','x','y','rot','o')} for a in L]),open(f'layout-{JOB}.json','w'),ensure_ascii=False,indent=1); print(OUT,round(OUT.stat().st_size/1e6,2),'MB',len(L),'件',len(PL),'盘 列数',cols)
