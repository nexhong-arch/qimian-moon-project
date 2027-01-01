// four.py 用的：按板查错、导出网络表、Gerber、清单、坐标；导出 / 导回工程；全部原理图导成 PDF。参数写在脚本开头的 __ARGS 里
const A=__ARGS,out={bad:[]};
const T=async(f,ms)=>{try{const r=await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('超时'),ms))]); return r===undefined?null:r}catch(e){out.bad.push(typeof e==='string'?e:JSON.stringify(e,Object.getOwnPropertyNames(e||{})).slice(0,700)); return null}};
const b64=async f=>{ if(!f||!f.arrayBuffer) return null; const u=new Uint8Array(await f.arrayBuffer()); let s=''; for(let i=0;i<u.length;i+=8192) s+=String.fromCharCode.apply(null,u.subarray(i,i+8192)); return btoa(s) };
const E=eda.dmt_EditorControl,open=async u=>{const t=await T(()=>E.openDocument(u),20000); await T(()=>E.activateDocument(t),8000); await T(()=>E.waitForDocumentReady(u,15000),16000); return t};
if(A.do==='ready'){ for(let i=0;i<40&&!out.ok;i++){ try{const p=await Promise.race([eda.dmt_Project.getCurrentProjectInfo(),new Promise(r=>setTimeout(r,1500))]); out.ok=!!(p&&p.data&&p.data.length)}catch(e){} await new Promise(r=>setTimeout(r,500)); } out.p=await T(()=>eda.dmt_Project.getCurrentProjectInfo(),10000); }
if(A.do==='export'){ for(let i=0;i<3&&!out.file;i++) out.file=await T(async()=>b64(await eda.sys_FileManager.getProjectFile('g',undefined,A.type||'epro')),20000); if(out.file) out.bad=[]; }
if(A.do==='import'){ const s=atob(A.b64),u=new Uint8Array(s.length); for(let i=0;i<s.length;i++) u[i]=s.charCodeAt(i);
  out.r=await T(()=>eda.sys_FileManager.importProjectByProjectFile(new File([u],'g.epro',{type:'application/zip'}),'JLCEDA Pro',{importOption:'ImportDocument',schematicObjectStyle:'custom',associateFootprint:true,associate3DModel:true,importFootprintNotesLayer:true},{operation:'Offline Client Local Path',folderPath:A.dir,fileFormat:'eprj3'}),60000); }
if(A.do==='board'){ const p=await T(()=>eda.dmt_Project.getCurrentProjectInfo(),15000),b=p.data.filter(d=>d.itemType==='Board').find(d=>d.name===A.name); if(!b){ out.bad.push('没有这块板 '+A.name+'：'+JSON.stringify(p.data.map(d=>[d.itemType,d.name]))); return out; }
  out.pages=b.schematic.page.map(q=>q.name); out.title=b.pcb.name;
  await open(b.schematic.page[0].uuid); out.sch=await T(()=>eda.sch_Drc.check(true,false,true),40000); out.net=await T(()=>eda.sch_Netlist.getNetlist('JLCEDA'),30000);
  await open(b.pcb.uuid); out.pcb=await T(()=>eda.pcb_Drc.check(true,false,true),60000); const M=eda.pcb_ManufactureData;
  out.gerber=await T(async()=>b64(await M.getGerberFile('g')),60000);
  if(A.more){ out.bom=await T(async()=>b64(await M.getBomFile('b')),30000); out.pos=await T(async()=>b64(await M.getPickAndPlaceFile('p')),30000); } }
if(A.do==='net'){ const p=await T(()=>eda.dmt_Project.getCurrentProjectInfo(),15000),b=p.data.filter(d=>d.itemType==='Board').find(d=>!A.name||d.name===A.name); await open(b.schematic.page[0].uuid); out.net=await T(()=>eda.sch_Netlist.getNetlist('JLCEDA'),30000); }
if(A.do==='pdf'){ const p=await T(()=>eda.dmt_Project.getCurrentProjectInfo(),15000),b=p.data.filter(d=>d.itemType==='Board')[0]; await open(b.schematic.page[0].uuid); await new Promise(r=>setTimeout(r,800)); out.file=await T(async()=>b64(await eda.sch_ManufactureData.getExportDocumentFile('sch','PDF',undefined,'All Schematic')),70000); }
return out;
