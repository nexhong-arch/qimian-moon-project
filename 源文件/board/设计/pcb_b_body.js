await openPcb(); const PC=eda.pcb_PrimitiveComponent;
const L=await T(()=>PC.getAll())||[]; out.n=L.length;
for(const c of L){ const p=A.pos[c.designator]; if(!p){ out.bad.push('没有位置 '+c.designator); continue; } await T(()=>PC.modify(c.primitiveId,{x:p[0],y:p[1],rotation:p[2],layer:1})); }
const M=await T(()=>PC.getAll())||[]; out.pads=[]; out.comp={};
for(const c of M){ out.comp[c.designator]=[c.x,c.y,c.rotation,c.primitiveId]; const q=await T(()=>PC.getAllPinsByPrimitiveId(c.primitiveId))||[]; for(const p of q) out.pads.push([c.designator,p.padNumber,p.net,p.x,p.y,p.rotation,p.pad,p.hole,p.layer]); }
out.save=await T(()=>eda.pcb_Document.save()); out.ms=Date.now()-t0; return out;
