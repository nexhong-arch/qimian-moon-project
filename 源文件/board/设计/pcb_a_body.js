await openPcb();
out.layers=await T(()=>eda.pcb_Layer.setTheNumberOfCopperLayers(4));
out.imp=await T(()=>eda.pcb_Document.importChanges(A.sch,true),60000);
const L=await T(()=>eda.pcb_PrimitiveComponent.getAll())||[]; out.n=L.length; out.first=L.slice(0,2).map(c=>JSON.stringify(c).slice(0,900));
out.save=await T(()=>eda.pcb_Document.save(),20000); out.ms=Date.now()-t0; return out;
