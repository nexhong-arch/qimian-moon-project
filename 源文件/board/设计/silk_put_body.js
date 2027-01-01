await openPcb(); const S_=eda.pcb_PrimitiveString,PL=eda.pcb_PrimitivePolyline,MP=eda.pcb_MathPolygon;
const mine=async()=>((await T(()=>PL.getAll(),40000))||[]).filter(x=>x.layer===3||x.layer===4);
if(A.clear){ const a=await T(()=>S_.getAll())||[]; if(a.length) await T(()=>S_.delete(a.map(x=>x.primitiveId)),40000); const b=await mine(); if(b.length) await T(()=>PL.delete(b.map(x=>x.primitiveId)),40000); out.had=[a.length,b.length]; }
out.fail=[];
for(const s of A.str||[]){ const r=await T(()=>S_.create(...s)); if(!r) out.fail.push(s); }
for(const s of A.pl||[]){ const g=await T(async()=>MP.createPolygon(s[1])); const r=g&&await T(()=>PL.create('',s[0],g,s[2],false)); if(!r&&out.fail.length<3) out.fail.push(s); else if(r) out.k=(out.k||0)+1; }
if(A.last){ out.n=[(await T(()=>S_.getAll())||[]).length,(await mine()).length]; out.save=await T(()=>eda.pcb_Document.save()); }
out.bad=out.bad.slice(0,2); out.ms=Date.now()-t0; return out;
