// 参数 {pid, sch, page, clear:{comp,flag,wire,text,rect}, add:[{t:'c'|'g'|'p'|'w'|'t'|'r'|'nc', ...}]}
const A=__CLI__.args,out={bad:[],ids:{},n:0}; const T=async(f,ms=15000)=>{let r;try{r=await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('超时'),ms))])}catch(e){r={ok:false,error:{message:typeof e==='string'?e:JSON.stringify(e,Object.getOwnPropertyNames(e||{})).slice(0,300)}}}return r};
const LU='0819f05c4eef4c71ace90d822a990e87',tg={projectId:A.pid,schematicName:A.sch,pageName:A.page},C=eda.sch_SourcePrimitiveComponent; const t0=Date.now();
const need=async(tag,f)=>{const r=await T(f); out.n++; if(!r||r.ok!==true){ out.bad.push(tag+' '+JSON.stringify(r&&r.error||r).slice(0,260)); if(out.bad.length>12) throw new Error('太多错误 '+JSON.stringify(out.bad)); } return r&&r.ok?r.value:null};
const c=A.clear||{};
for(const id of c.wire||[]) await need('删线',()=>eda.sch_SourcePrimitiveWire.remove({...tg,primitiveId:id}));
for(const id of c.flag||[]) await need('删网络符号',()=>C.removeNetFlag({...tg,primitiveId:id}));
for(const id of c.comp||[]) await need('删元件',()=>C.remove({...tg,primitiveId:id}));
for(const id of c.text||[]) await need('删字',()=>eda.sch_SourcePrimitiveText.remove({...tg,primitiveId:id}));
for(const id of c.rect||[]) await need('删框',()=>eda.sch_SourcePrimitiveRectangle.remove({...tg,primitiveId:id}));
out.tclear=Date.now()-t0;
for(const o of A.add||[]){
  if(o.t==='c'){ const v=await need(o.ref,()=>C.add({...tg,libraryUuid:o.own?A.pid:LU,name:o.name,x:o.x,y:o.y,designator:o.ref,rotation:o.rot||0,mirror:!!o.mir,...(o.prop?{properties:o.prop}:{})})); if(v){ out.ids[o.ref]=v.primitiveId; if(v.designator!==o.ref) out.bad.push(o.ref+' 位号变成 '+v.designator); } }
  else if(o.t==='g'||o.t==='p') await need('符号'+o.net,()=>C.addNetFlag({...tg,type:o.t==='g'?'Ground':'Power',net:o.net,x:o.x,y:o.y,rotation:o.rot||0}));
  else if(o.t==='w') await need('线'+(o.net||''),()=>eda.sch_SourcePrimitiveWire.add({...tg,line:o.line,...(o.net?{net:o.net}:{})}));
  else if(o.t==='t') await need('字',()=>eda.sch_SourcePrimitiveText.add({...tg,text:o.text,x:o.x,y:o.y,rotation:o.rot||0}));
  else if(o.t==='r') await need('框',()=>eda.sch_SourcePrimitiveRectangle.add({...tg,x:o.x,y:o.y,width:o.w,height:o.h}));
  else if(o.t==='nc'){ const pid=out.ids[o.ref]; const g=await need('引脚',()=>eda.sch_SourcePin.getGeometry({...tg,primitiveId:pid})); const p=(g||[]).find(q=>q.pinNumber===o.pin); if(!p) out.bad.push('找不到脚 '+o.ref+'.'+o.pin); else await need('空脚',()=>eda.sch_SourcePin.setNoConnect({...tg,primitiveId:pid,pinId:p.pinId,noConnect:true})); }
}
out.ms=Date.now()-t0; out.save=await T(()=>eda.sch_SourceDocument.waitForPersistReady({projectId:A.pid}),12000);
return out;
