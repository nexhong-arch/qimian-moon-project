await openPcb(); const S_=eda.pcb_PrimitiveString; out.attr=(await T(()=>eda.pcb_PrimitiveAttribute.getAll())||[]).slice(0,4).map(a=>JSON.parse(JSON.stringify(a)));
out.fonts=await T(()=>eda.sys_FontManager&&eda.sys_FontManager.getFontsList()); out.m={};
for(const [t,f,sz,lw] of A.t){ const r=await T(()=>S_.create(3,0,0,t,f,sz,lw,5,0,false,0,false,false)); if(!r) continue; out.m[t+'|'+f+'|'+sz]=[await T(()=>eda.pcb_Primitive.getPrimitivesBBox([r.primitiveId])),r.fontFamily,r.fontSize,r.lineWidth]; await T(()=>S_.delete(r.primitiveId)); }
return out;
