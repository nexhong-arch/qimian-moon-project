await openPcb(); const PO=eda.pcb_PrimitivePour,MP=eda.pcb_MathPolygon; out.fail=[]; out.id={};
if(A.clear){ const a=await T(()=>PO.getAll())||[]; out.had=a.length; if(a.length) await T(()=>PO.delete(a.map(x=>x.primitiveId)),60000); }
for(const p of A.pours||[]){ const q=await T(async()=>MP.createPolygon(p.src)); const r=q&&await T(()=>PO.create(p.net,p.layer,q,'solid',false,p.name,p.pr,A.lw),30000); if(!r) out.fail.push(p.name); else out.id[p.name]=[r.primitiveId,r.pourPriority,r.lineWidth]; }
if(A.build){ const t=Date.now(); const r=await T(()=>PO.rebuildAllCopperRegions(),A.sec*1000); out.built=r&&r.length; out.buildms=Date.now()-t; }
if(A.save) out.save=await T(()=>eda.pcb_Document.save(),60000);
out.ms=Date.now()-t0; return out;
