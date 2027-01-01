await openPcb(); const AT=eda.pcb_PrimitiveAttribute; const L=(await T(()=>AT.getAll(),40000)||[]).filter(a=>a.key==='Designator'); out.n=L.length; out.ids={};
for(const a of L){ out.ids[a.value]=a.primitiveId; if(a.valueVisible) await T(()=>AT.modify(a.primitiveId,{valueVisible:false,keyVisible:false})); }
out.vis=(await T(()=>AT.getAll(),40000)||[]).filter(a=>a.valueVisible).length; out.save=await T(()=>eda.pcb_Document.save()); return out;
