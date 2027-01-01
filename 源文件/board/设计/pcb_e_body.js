await openPcb(); const LN=eda.pcb_PrimitiveLine,VI=eda.pcb_PrimitiveVia;
if(A.clear){ const a=await T(()=>LN.getAll())||[],b=await T(()=>VI.getAll())||[]; out.had=[a.length,b.length]; if(a.length) await T(()=>LN.delete(a.map(x=>x.primitiveId)),60000); if(b.length) await T(()=>VI.delete(b.map(x=>x.primitiveId)),60000); }
out.fail=[]; 
for(const s of A.seg||[]){ const r=await T(()=>LN.create(s[0],s[1],s[2],s[3],s[4],s[5],s[6])); if(!r) out.fail.push(s); }
for(const v of A.via||[]){ const r=await T(()=>VI.create(v[0],v[1],v[2],v[3],v[4])); if(!r) out.fail.push(v); }
if(A.last){ out.save=await T(()=>eda.pcb_Document.save()); }
out.ms=Date.now()-t0; return out;
