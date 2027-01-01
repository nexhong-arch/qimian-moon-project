// 第二步：摆位号/数值、写说明文字、图纸信息
const A=__CLI__.args,out={bad:[],n:0}; const T=async(f,ms=9000)=>{try{const r=await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('超时'),ms))]); return r}catch(e){return {err:typeof e==='string'?e:JSON.stringify(e,Object.getOwnPropertyNames(e||{})).slice(0,260)}}};
const D=eda.dmt_EditorControl,PA=eda.sch_PrimitiveAttribute; const t0=Date.now();
const tab=await T(()=>D.openDocument(A.doc)); await T(()=>D.activateDocument(tab)); await T(()=>D.waitForDocumentReady(A.doc,8000)); if(eda.sch_Document.waitForAllDocsConsistent) await T(()=>eda.sch_Document.waitForAllDocsConsistent(),8000);
for(const c of A.comps){ const L=await T(()=>PA.getAll(c.id)); if(!Array.isArray(L)||!L.length){ out.bad.push(c.ref+' 没读到属性'); continue; }
  for(const [k,p] of [['Designator',c.des],['Name',c.name]]){ const a=L.find(x=>x.key===k); if(!a){ out.bad.push(c.ref+' 没有 '+k); continue; } const o={x:p[0],y:p[1],rotation:0,alignMode:p[2],valueVisible:!(k==='Name'&&c.hide)}; if(k==='Name'&&c.val) o.value=c.val;  const r=await T(()=>PA.modify(a.primitiveId,o)); out.n++; if(!r||r.err) out.bad.push(c.ref+' '+k+' '+JSON.stringify(r)); } }
for(const t of A.texts){ const r=await T(()=>eda.sch_PrimitiveText.create(t.x,t.y,t.s,0,t.c||null,null,t.z||null,!!t.b,false,false,t.a||3)); if(!r||r.err) out.bad.push('字 '+JSON.stringify(r)); }
out.tb=await T(()=>eda.dmt_Schematic.modifySchematicPageTitleBlock(true,{'Page Size':{showTitle:false,showValue:false,value:'A3'},'Version':{showTitle:false,showValue:false,value:'V1.0'}}));
out.save=await T(()=>eda.sch_Document.save(),9000); out.ms=Date.now()-t0; return out;
