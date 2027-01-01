await openPcb(); out.had={};
for(const n of ['pcb_PrimitivePour','pcb_PrimitiveLine','pcb_PrimitiveVia','pcb_PrimitiveString','pcb_PrimitiveComponent']){ const L=await T(()=>eda[n].getAll(),40000)||[]; out.had[n]=L.length; if(L.length) await T(()=>eda[n].delete(L.map(x=>x.primitiveId)),60000); }
out.left={}; for(const n of ['pcb_PrimitivePour','pcb_PrimitivePoured','pcb_PrimitiveLine','pcb_PrimitiveVia','pcb_PrimitiveComponent','pcb_PrimitivePad','pcb_PrimitivePolyline']) out.left[n]=((await T(()=>eda[n].getAll(),40000))||[]).length;
out.save=await T(()=>eda.pcb_Document.save()); return out;
