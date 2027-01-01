await openPcb(); const g=async(n,f)=>{const L=await T(()=>eda[n].getAll(),40000)||[]; return L.map(f)};
if(A.lines){ out.seg=await g('pcb_PrimitiveLine',p=>[p.net,p.layer,p.startX,p.startY,p.endX,p.endY,p.lineWidth]); out.via=await g('pcb_PrimitiveVia',p=>[p.net,p.x,p.y,p.holeDiameter,p.diameter,p.viaType]); }
if(A.pour){ out.pour=await g('pcb_PrimitivePour',p=>[p.primitiveId,p.net,p.layer,p.pourPriority,p.pourName,p.lineWidth,p.preserveSilos,p.pourFillMethod]); }
if(A.poured){ const L=await T(()=>eda.pcb_PrimitivePoured.getAll(),60000)||[]; out.poured=L.map(p=>JSON.parse(JSON.stringify(p))); }
return out;
